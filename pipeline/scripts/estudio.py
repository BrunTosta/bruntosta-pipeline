"""BrunTosta AI Studio — orquestrador multiagente (21/11).

O Bruno fala só com o coordenador (Claude Code). O coordenador edita com os scripts do pipeline e usa este
arquivo para pôr os outros agentes a trabalhar e a revisar uns aos outros:

  Gemini (vídeo)  -> assiste ao vídeo renderizado e aponta gancho, tempo morto, problemas, nota.
  Codex  (texto)  -> lê os fatos + o parecer do Gemini, critica a narrativa e escreve títulos/descrições.
  Codex  (imagem) -> gera as miniaturas.
  Gemini (imagem) -> compara as miniaturas em tamanho de celular e escolhe; confere se o título é fiel ao vídeo.
  Claude          -> decide o que aplicar, re-edita, monta a prévia e só publica depois do "aprovado".

Comandos:
  .venv\\Scripts\\python.exe scripts\\estudio.py status
  .venv\\Scripts\\python.exe scripts\\estudio.py revisar <video.mp4> --fatos <fatos.json> [--tipo short|longo]
  .venv\\Scripts\\python.exe scripts\\estudio.py embalar <video.mp4> --fatos <fatos.json> [--tipo short|longo]
                                                        [--rosto <frame_webcam.png>] [--miniaturas 2]
  .venv\\Scripts\\python.exe scripts\\estudio.py previa <video.mp4> [<video2.mp4> ...]
  .venv\\Scripts\\python.exe scripts\\estudio.py armazenamento
  .venv\\Scripts\\python.exe scripts\\estudio.py relatorio

fatos.json = o que é VERDADE no vídeo (o coordenador escreve a partir do riot.json/transcrição):
  {"campeao": "Miss Fortune", "resumo": "...", "fatos": ["quadra kill aos 31 min", ...],
   "falas": ["Rita: ...", "Bruno: ..."], "plataformas": ["youtube", "tiktok"], "horario": "29/11 21:00"}

Tudo vai para trabalho/estudio/<nome_do_video>/. Limites: 1 rodada de revisão por chamada (o coordenador decide
se re-edita), timeouts por agente, no máximo 3 miniaturas. Nada aqui publica, apaga ou mexe em config/.
"""
import html
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agentes as ag  # noqa: E402

PASTA = Path(__file__).resolve().parent.parent
EST = PASTA / "trabalho" / "estudio"
# Fotos reais do rosto do Bruno (só o rosto, da webcam) usadas como referência nas miniaturas (21/11).
ROSTOS = sorted((PASTA / "assets" / "rosto").glob("ref_frente_*.jpg"))[:2]
REGRAS = """Regras do canal @bruntosta (League of Legends, Bruno joga ADC; comentaristas de IA Rita e Gomes):
- Português do Brasil, gíria real de LoL: kill, double/triple/quadra/penta kill, first blood, outplay, farm.
  NUNCA "abate", "eliminação"; nunca KDA entre parênteses.
- Só fatos reais: nada de kill, dano, resultado ou fala que não esteja nos FATOS ou no vídeo.
- Títulos com curiosidade/gancho, curtos, sem clickbait mentiroso. Shorts no YouTube terminam com #Shorts.
- Nunca mencionar empresa onde o Bruno trabalha, companheira, dívidas.
- Edição leve: sem efeitos exagerados; webcam gravada no jogo fica como está (não pedir para borrar o fundo)."""


def _regras_das_diretrizes():
    """21/11: a fonte única é o bloco PARA_AGENTES do DIRETRIZES.md; o texto acima só vale se o arquivo sumir."""
    try:
        t = (PASTA / "DIRETRIZES.md").read_text(encoding="utf-8")
        a, b = t.index("<!-- PARA_AGENTES"), t.index("<!-- FIM_PARA_AGENTES -->")
        bloco = t[t.index("-->", a) + 3:b].strip()
        return bloco or None
    except (OSError, ValueError):
        return None


REGRAS = _regras_das_diretrizes() or REGRAS


def pasta_de(video):
    p = EST / Path(video).stem
    p.mkdir(parents=True, exist_ok=True)
    return p


def ler_fatos(caminho):
    if not caminho:
        return {}
    return json.loads(Path(caminho).read_text(encoding="utf-8"))


def duracao(video):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                          str(video)], capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def copia_leve(video, pasta, sha=None):
    """22/11 (regra 10): cópia de REVISÃO derivada do MASTER/VERTICAL final — 720p no lado menor, 30 fps, CRF 23
    (antes: 480p 15 fps CRF 34 no longo, e reaproveitava qualquer _leve_ antigo com o mesmo nome).
    O nome leva os 12 primeiros dígitos do sha256 do MASTER: cópia de outra versão nunca é reaproveitada."""
    import integridade
    sha = sha or integridade.sha256(video)
    destino = pasta / f"_rev720_{Path(video).stem}_{sha[:12]}.mp4"
    if destino.exists():
        return destino
    info = integridade.sonda(video)
    escala = "scale=720:-2" if info["altura"] > info["largura"] else "scale=-2:720"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-vf",
                    f"{escala}:flags=lanczos,fps=30", "-c:v", "libx264", "-preset", "medium", "-crf", "23",
                    "-c:a", "aac", "-b:a", "128k", str(destino)], check=True)
    return destino


PAPEIS = {
    "gemini": "ASSISTIU à cópia de revisão 720p30 derivada do MASTER (imagem + áudio): análise editorial e audiovisual.",
    "codex": "NÃO viu o vídeo. Crítica textual do parecer do Gemini, dos fatos e do guia de referências.",
    "local": "Checagem técnica no MASTER em resolução original (scripts/checagem_tecnica.py → tecnica.json + quadros).",
}


def _arquivar_antigos(pasta):
    """Revisões anteriores (ou copiadas de outra pasta) não são apagadas: vão para _antigas/<data>/."""
    velhos = [pasta / n for n in ("revisao.json", "parecer_gemini.json", "parecer_codex.md") if (pasta / n).exists()]
    if velhos:
        dest = pasta / "_antigas" / datetime.now().strftime("%Y-%m-%d_%H%M%S")
        dest.mkdir(parents=True, exist_ok=True)
        for v in velhos:
            v.rename(dest / v.name)
    return velhos


def args_opcao(a, nome, padrao=None):
    return a[a.index(nome) + 1] if nome in a else padrao


# ------------------------------------------------------------------ revisão cruzada
def revisar(video, fatos, tipo="short"):
    import integridade
    integridade.exigir_final(video)          # 22/11: celular_/leve_ nunca são fonte de revisão final
    pasta = pasta_de(video)
    master = integridade.ficha(video)
    _arquivar_antigos(pasta)
    leve = copia_leve(video, pasta, master["sha256"])
    copia = integridade.ficha(leve)
    fj = json.dumps(fatos, ensure_ascii=False, indent=1)
    pedido_g = f"""{REGRAS}

Você é o revisor AUDIOVISUAL. Assista ao vídeo ({tipo}, {duracao(video):.0f} s) do começo ao fim.
FATOS confirmados (Riot/transcrição): {fj}

Responda em JSON com estas chaves:
 "gancho": o que aparece nos primeiros 3 s e se prende (segundo exato),
 "tempo_morto": lista de {{"de": s, "ate": s, "motivo": "..."}} com trechos > 4 s sem nada acontecer,
 "problemas": lista de {{"segundo": s, "tipo": "visual|audio|legenda|sincronia", "descricao": "..."}},
 "momentos_fortes": lista de {{"segundo": s, "o_que": "..."}},
 "nota": 1-10, "mudanca_principal": a UMA mudança que mais subiria a retenção,
 "fidelidade": algo no vídeo contradiz os FATOS? (texto curto).
Não invente nada que não viu. Seja direto."""
    # 22/11: resolução de mídia normal também no longo; só cai para LOW se a cota grátis recusar (e fica registrado)
    media = "normal"
    try:
        txt_g, mod_g = ag.gemini(pedido_g, arquivos=[leve], json_saida=True, timeout=900 if tipo == "longo" else 300,
                                 tarefa=f"revisar:{pasta.name}")
    except ag.AgenteIndisponivel:
        if tipo != "longo":
            raise
        media = "LOW (cota grátis recusou a normal)"
        txt_g, mod_g = ag.gemini(pedido_g, arquivos=[leve], json_saida=True, timeout=900,
                                 tarefa=f"revisar:{pasta.name}", media_baixa=True)
    parecer_g = json.loads(txt_g)
    if isinstance(parecer_g, list):   # 21/11: às vezes o Gemini devolve [ {...} ] (quebrava no longo de 20/11)
        parecer_g = next((x for x in parecer_g if isinstance(x, dict)), {})
        txt_g = json.dumps(parecer_g, ensure_ascii=False)
    (pasta / "parecer_gemini.json").write_text(json.dumps(parecer_g, ensure_ascii=False, indent=1), encoding="utf-8")

    pedido_c = f"""{REGRAS}

Você é o diretor CRIATIVO e revisor crítico. Não viu o vídeo; o revisor audiovisual (Gemini) viu e deu o parecer
em parecer_gemini.json. Os fatos estão em fatos.json. Avalie com espírito crítico (inclusive o parecer do Gemini:
discorde quando ele exagerar ou contradizer os fatos/regras).
Responda em PT-BR, em Markdown curto:
## Narrativa  (o arco setup -> punchline funciona? onde perde o espectador?)
## O que aplicar  (até 3 mudanças concretas na edição, com segundos, por ordem de impacto)
## O que NÃO aplicar do parecer do Gemini  (e porquê)
## Nota  (1-10)"""
    import referencias  # Diretor de Referências: o guia entra em toda revisão criativa
    guia = referencias.resumo()
    if guia:
        pedido_c += ("\n\nO Diretor de Referências mantém um guia em guia_referencias.md (técnicas observadas em vídeos de "
                     "outros criadores). Use-o como régua: diga quais itens do guia este vídeo já cumpre e qual falta.")
    txt_c, _ = ag.codex(pedido_c, anexos_texto={"fatos.json": fj, "parecer_gemini.json": txt_g, "guia_referencias.md": guia},
                        timeout=600, tarefa=f"revisar:{pasta.name}")
    (pasta / "parecer_codex.md").write_text(txt_c, encoding="utf-8")
    resumo = {"video": str(video), "quando": datetime.now().isoformat(timespec="seconds"),
              "master": master, "copia_revisada_pelo_gemini": copia, "gemini_media_resolution": media,
              "papeis": PAPEIS, "modelo_gemini": mod_g,
              "nota_gemini": parecer_g.get("nota"), "mudanca_principal": parecer_g.get("mudanca_principal"),
              "linguagem": ag.checar_texto(txt_g + txt_c)}
    (pasta / "revisao.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=1), encoding="utf-8")
    tratamento_esqueleto(pasta)
    return pasta, parecer_g, txt_c


def tratamento_esqueleto(pasta):
    """21/11: cada crítica dos agentes vira um item com decisão ("pendente" até o coordenador decidir:
    aplicado / rejeitado / adiado + motivo). producao.py checar não aceita item pendente nem sem motivo.
    Rodar de novo mantém as decisões já tomadas."""
    import re
    pasta = Path(pasta)
    arq = pasta / "tratamento.json"
    atual = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {"itens": []}
    feitos = {i["critica"]: i for i in atual.get("itens", [])}
    criticas = []
    g = pasta / "parecer_gemini.json"
    if g.exists():
        pg = json.loads(g.read_text(encoding="utf-8"))
        if pg.get("mudanca_principal"):
            criticas.append(("gemini", f"Mudança principal: {pg['mudanca_principal']}"))
        for p in pg.get("problemas", []) or []:
            criticas.append(("gemini", f"Problema {p.get('segundo')} s ({p.get('tipo')}): {p.get('descricao')}"))
        for t in pg.get("tempo_morto", []) or []:
            criticas.append(("gemini", f"Tempo morto {t.get('de')}–{t.get('ate')} s: {t.get('motivo')}"))
    c = pasta / "parecer_codex.md"
    if c.exists():
        bloco = re.search(r"## O que aplicar\s*(.*?)(\n## |\Z)", c.read_text(encoding="utf-8"), re.S)
        for linha in re.findall(r"^\s*\d+\.\s*(.+)$", bloco.group(1) if bloco else "", re.M):
            criticas.append(("codex", linha.strip()))
    itens = [feitos.get(txt, {"origem": org, "critica": txt, "decisao": "pendente", "motivo": ""}) for org, txt in criticas]
    itens += [i for i in atual.get("itens", []) if i.get("origem") == "coordenador"]   # defeitos vistos pelo coordenador ficam
    arq.write_text(json.dumps({"video": pasta.name, "itens": itens}, ensure_ascii=False, indent=1), encoding="utf-8")
    return arq


# ------------------------------------------------------------------ embalagem (títulos, textos, miniaturas)
def _integrar_rosto_real(cenario_png, rosto_img):
    """Se o Bruno passou --rosto (frame real da CAM_ sem óculos), recorta com rembg e integra no canto direito da capa
    para que a IA nunca mais entregue capa só de boneco sem o criador."""
    try:
        from PIL import Image, ImageFilter
        from rembg import new_session, remove
        base = Image.open(cenario_png).convert("RGBA")
        w, h = base.size
        src = Image.open(rosto_img).convert("RGB")
        rec = remove(src, session=new_session("birefnet-portrait")).convert("RGBA")
        bb = rec.split()[-1].getbbox()
        if not bb:
            return
        rec = rec.crop((bb[0], bb[1], bb[2], bb[1] + int((bb[3] - bb[1]) * 0.68)))
        alt = int(h * 0.56)
        rec = rec.resize((int(rec.width * alt / max(rec.height, 1)), alt), Image.LANCZOS)
        px, py = w - rec.width + int(rec.width * 0.06), h - rec.height + int(rec.height * 0.03)
        sombra = rec.split()[-1].filter(ImageFilter.GaussianBlur(16))
        camada_s = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        camada_s.paste((0, 0, 0, 165), (px - 12, py + 8), sombra)
        out = Image.alpha_composite(base, camada_s)
        out.paste(rec, (px, py), rec.split()[-1])
        out.convert("RGB").save(cenario_png)
    except Exception as e:
        print(f"  aviso: não deu para sobrepor recorte real da CAM ({e}); mantendo arte gerada")


def embalar(video, fatos, tipo="short", rosto=None, n_mini=2):
    import textos as tx
    pasta = pasta_de(video)
    fj = json.dumps(fatos, ensure_ascii=False, indent=1)
    parecer = (pasta / "parecer_gemini.json").read_text(encoding="utf-8") if (pasta / "parecer_gemini.json").exists() else "{}"
    plataformas = fatos.get("plataformas", ["youtube", "tiktok"])
    pedido = f"""{REGRAS}

Vídeo: {tipo} de {duracao(video):.0f} s. Fatos em fatos.json; parecer do revisor que assistiu em parecer_gemini.json.
REGRAS DURAS DE EMBALAGEM (B10/B10b):
- TÍTULOS DE LONGO: formato obrigatório [minha IA / IA de coach] + [conflito/ação] + [risco], até 70 caracteres.
  PROIBIDO entregar se ganhou ou perdeu ("terminou em vitória", "perdi"), PROIBIDO KDA/placar entre parênteses ("(17 kills, 11 mortes)"),
  e PROIBIDO repetir palavras ou números do texto da miniatura.
- DESCRIÇÃO YOUTUBE: abrir OBRIGATORIAMENTE nas 2 primeiras linhas com UMA pergunta binária ligada à decisão da cena
  (ex.: "Ia na torre ou recuava?"), SEM estragar o resultado final na 1.ª linha e SEM "ativa o sininho".
- MINIATURAS: MÁXIMO 3 PALAVRAS de conflito fiel ao diálogo real, que NÃO se repitam no título, e ROSTO HUMANO REAL E EXPRESSIVO
  do streamer SEM ÓCULOS ESCUROS (olhos visíveis) + 1 elemento claro da cena (nunca só boneco sem o rosto do streamer).

Escreva APENAS um JSON válido (sem markdown) com:
 "pergunta_binaria": "a pergunta curta de 2 opções para fixar nos comentários",
 "titulos": 4 opções diferentes (curiosidade, fiéis aos fatos; {"com #Shorts no fim" if tipo == "short" else "até 70 caracteres, com 'minha IA' ou 'IA de coach', sem spoiler de vitória/derrota"}),
 "descricoes": {{plataforma: texto}} para {plataformas} (YouTube: abrir com a pergunta binária + 2 linhas naturais{"" if tipo == "short" else " + capítulos se houver"};
               TikTok: 1 linha de gancho + pergunta curta + 4 hashtags; Facebook: 1-2 linhas). CAPÍTULOS: copie EXATAMENTE fatos.capitulos se existir;
               se não existir, NÃO escreva capítulos (nunca invente minutos),
 "miniaturas": {n_mini} conceitos diferentes, cada um {{"texto": "MÁX 3 PALAVRAS (sem repetir o título)", "prompt": "prompt de imagem em inglês,
               cena vibrante do conflito da partida, {"vertical 9:16 1080x1920, texto no terço do meio" if tipo == "short" else "16:9 1280x720, deixando espaço limpo à direita para o rosto humano expressivo"},
               rosto humano real e expressivo do streamer SEM ÓCULOS ESCUROS (cabelo cacheado escuro, barba curta, olhos bem visíveis, headset), IGUAL às fotos de referência anexadas, campeões 'inspired by' sem copiar splash oficial"}}."""
    txt, _ = ag.codex(pedido, anexos_texto={"fatos.json": fj, "parecer_gemini.json": parecer},
                      timeout=600, tarefa=f"embalar:{pasta.name}")
    ini, fim = txt.find("{"), txt.rfind("}")
    emb = json.loads(txt[ini:fim + 1])
    for k in ("titulos",):
        emb[k] = [ag.corrigir_texto(t) for t in emb[k]]
    emb["descricoes"] = {k: ag.corrigir_texto(v) for k, v in emb["descricoes"].items()}
    if fatos.get("_riot_arquivo"):  # títulos que contradizem a Riot saem antes de qualquer avaliação
        import fatos_riot
        emb["titulos_rejeitados_riot"] = [t for t in emb["titulos"] if fatos_riot.checar_texto(t, fatos["_riot_arquivo"])]
        emb["titulos"] = [t for t in emb["titulos"] if t not in emb["titulos_rejeitados_riot"]]
    texto_capa_ref = ((emb.get("miniaturas") or [{}])[0]).get("texto", "")
    rejeitados_b10 = {}
    aprovados_b10 = []
    for t in emb["titulos"]:
        probs = tx.validar_embalagem_b10(t, texto_capa=texto_capa_ref if tipo == "longo" else "", short=(tipo == "short"))
        if probs:
            rejeitados_b10[t] = probs
        else:
            aprovados_b10.append(t)
    emb["titulos_rejeitados_b10"] = rejeitados_b10
    if aprovados_b10:
        emb["titulos"] = aprovados_b10

    # Gemini (que pode ver o vídeo) confere fidelidade e escolhe os 2 melhores títulos
    leve = copia_leve(video, pasta)
    try:
        txt_g, _ = ag.gemini(f"""{REGRAS}
Assista ao vídeo. Estes são títulos candidatos: {json.dumps(emb['titulos'], ensure_ascii=False)}.
Responda JSON: {{"avaliacao": [{{"titulo": "...", "fiel": true/false, "motivo": "..."}}], "melhores": [2 títulos fiéis,
o melhor primeiro]}}""", arquivos=[leve], json_saida=True, timeout=600 if tipo == "longo" else 300,
                             tarefa=f"titulos:{pasta.name}", media_baixa=(tipo == "longo"))
        emb["avaliacao_titulos"] = json.loads(txt_g)
        if tipo == "longo":  # 21/11: o Gemini às vezes cola #Shorts em título de longo
            emb["avaliacao_titulos"]["melhores"] = [t.replace("#Shorts", "").strip()
                                                    for t in emb["avaliacao_titulos"].get("melhores", [])]
    except (ag.AgenteIndisponivel, json.JSONDecodeError) as e:
        emb["avaliacao_titulos"] = {"indisponivel": str(e)[:200]}  # segue sem a conferência; a prévia avisa

    # Miniaturas pelo Codex (+ recorte real da CAM_ se --rosto foi passado)
    minis = []
    for i, m in enumerate(emb.get("miniaturas", [])[:min(n_mini, 3)], 1):
        palavras = m.get("texto", "").strip().split()
        if len(palavras) > 3:
            m["texto"] = " ".join(palavras[:3])
        try:
            p = ag.codex_imagem(m["prompt"] + f'\nExact text on image (MAX 3 WORDS): "{m["texto"]}". Must visibly feature the human streamer face WITHOUT sunglasses.',
                                pasta / f"miniatura_{i}.png",
                                referencias=[rosto] if rosto else ROSTOS, tarefa=f"miniatura:{pasta.name}:{i}")
            if rosto and Path(rosto).exists() and tipo == "longo":
                _integrar_rosto_real(p, rosto)
            minis.append(str(p))
        except ag.AgenteIndisponivel as e:
            print(f"  miniatura {i} falhou: {e}")
    emb["arquivos_miniatura"] = minis

    # Gemini compara as miniaturas como se fosse no celular (reprovando se faltar rosto humano ou tiver óculos escuros)
    if len(minis) >= 2:
      try:
        txt_m, _ = ag.gemini(f"""Estas são {len(minis)} miniaturas candidatas para um vídeo de LoL ({tipo}).
Fatos: {fj}
Avalie a 168x94 px (celular): 1) legibilidade em 1 s (<=3 palavras); 2) presença OBRIGATÓRIA do rosto humano expressivo do streamer SEM óculos escuros (reprove nota <=4 se tiver só boneco/robô ou óculos escuros); 3) conflito claro sem repetir o título.
Responda JSON: {{"notas": [{{"miniatura": 1, "nota": 1-10, "tem_rosto_sem_oculos": true/false, "motivo": "..."}}], "escolhida": número}}""",
                             arquivos=minis, json_saida=True, timeout=300, tarefa=f"miniaturas:{pasta.name}")
        emb["avaliacao_miniaturas"] = json.loads(txt_m)
      except (ag.AgenteIndisponivel, json.JSONDecodeError) as e:
        emb["avaliacao_miniaturas"] = {"indisponivel": str(e)[:200]}
    emb["linguagem"] = ag.checar_texto(json.dumps(emb, ensure_ascii=False))
    (pasta / "embalagem.json").write_text(json.dumps(emb, ensure_ascii=False, indent=1), encoding="utf-8")
    return pasta, emb


# ------------------------------------------------------------------ prévia para aprovação
def previa(videos):
    blocos = []
    for v in videos:
        pasta = pasta_de(v)
        emb = json.loads((pasta / "embalagem.json").read_text(encoding="utf-8")) if (pasta / "embalagem.json").exists() else {}
        rev = json.loads((pasta / "revisao.json").read_text(encoding="utf-8")) if (pasta / "revisao.json").exists() else {}
        fat = json.loads((pasta / "fatos.json").read_text(encoding="utf-8")) if (pasta / "fatos.json").exists() else {}
        melhores = emb.get("avaliacao_titulos", {}).get("melhores") or emb.get("titulos", [])[:2]
        esc = emb.get("avaliacao_miniaturas", {}).get("escolhida")
        minis = "".join(
            f'<figure class="{"esc" if esc == i else ""}"><img src="{Path(m).as_uri()}"><figcaption>{i}'
            f'{" — escolhida pelo Gemini" if esc == i else ""}</figcaption></figure>'
            for i, m in enumerate(emb.get("arquivos_miniatura", []), 1))
        descs = "".join(f"<h4>{html.escape(k)}</h4><pre>{html.escape(t)}</pre>" for k, t in emb.get("descricoes", {}).items())
        blocos.append(f"""<section><h2>{html.escape(Path(v).name)}</h2>
<video controls src="{Path(v).resolve().as_uri()}"></video>
<p><b>Plataformas e horário:</b> {html.escape(", ".join(fat.get("plataformas", ["youtube", "tiktok"])))} — {html.escape(str(fat.get("horario", "a definir")))}</p>
<p><b>Nota do Gemini:</b> {rev.get("nota_gemini", "—")} · <b>Mudança principal:</b> {html.escape(str(rev.get("mudanca_principal", "—")))}</p>
<h3>Títulos {"(os 2 mais fiéis, conferidos pelo Gemini)" if emb.get("avaliacao_titulos", {}).get("melhores") else "(NÃO conferidos pelo Gemini: indisponível)"}</h3><ol>{"".join(f"<li>{html.escape(t)}</li>" for t in melhores)}</ol>
<h3>Miniaturas</h3><div class="minis">{minis or "<i>nenhuma</i>"}</div>
<h3>Descrições</h3>{descs}</section>""")
    saida = EST / f"previa_{datetime.now():%Y-%m-%d_%H%M}.html"
    saida.write_text(f"""<!doctype html><meta charset="utf-8"><title>Prévia para aprovação</title>
<style>body{{font-family:system-ui;background:#111;color:#eee;max-width:980px;margin:auto;padding:16px}}
section{{border:1px solid #333;border-radius:12px;padding:16px;margin:20px 0}} video{{max-height:520px;max-width:100%}}
.minis{{display:flex;gap:12px;flex-wrap:wrap}} figure{{margin:0;width:300px}} img{{width:100%;border-radius:8px}}
figure.esc img{{outline:4px solid #7c3aed}} pre{{white-space:pre-wrap;background:#1d1d1d;padding:8px;border-radius:6px}}</style>
<h1>Prévia para aprovação</h1><p>Nada foi publicado. Para publicar, o Bruno escreve "aprovado" no chat.</p>
{"".join(blocos)}""", encoding="utf-8")
    return saida


# ------------------------------------------------------------------ armazenamento (só relatório)
def tamanho(p):
    if p.is_file():
        return p.stat().st_size
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())


def armazenamento():
    gb = lambda b: f"{b / 1e9:,.1f} GB"  # noqa: E731
    cats = {}
    def soma(cat, p):
        if p.exists():
            cats.setdefault(cat, []).append((p, tamanho(p)))
    for f in (PASTA / "entrada").glob("*"):
        soma("Originais (entrada/)", f)
    for d in (PASTA / "trabalho").iterdir():
        if d.is_dir():
            tmp = [x for x in d.rglob("*") if x.is_file() and (x.suffix in (".part", ".tmp") or "tmp" in x.parts
                   or "_tmp" in x.name or "trechos" in x.parts or x.name.startswith("_leve_"))]
            t = sum(x.stat().st_size for x in tmp)
            if t:
                cats.setdefault("Temporários / renderizações intermediárias (trabalho/*/tmp, trechos, cópias leves)", []).append((d, t))
            cats.setdefault("Projetos (trabalho/, sem os temporários)", []).append((d, tamanho(d) - t))
    for d in (PASTA / "saida").iterdir():
        cat = "Prontos para publicar / prévias (saida/)" if not d.name.startswith("_pendentes") else "Aguardando decisão (saida/_pendentes_decisao)"
        soma(cat, d)
    for nome, cat in (("assets", "Recursos reutilizáveis (assets/)"), ("recursos", "Recursos reutilizáveis (recursos/)"),
                      ("_arquivo", "Arquivo antigo (_arquivo/)"), (".venv", "Programas (.venv)")):
        soma(cat, PASTA / nome)
    for f in PASTA.rglob("*.bak*"):
        if ".venv" not in f.parts:
            soma("Backups de código (*.bak)", f)
    linhas = [f"# Armazenamento do pipeline — {datetime.now():%d/%m/%Y %H:%M}", "",
              f"Disco C: livre: {gb(shutil.disk_usage('C:/').free)} de {gb(shutil.disk_usage('C:/').total)}", "",
              "Só relatório: nada foi apagado. Limpeza real = `scripts/storage_manager.py --aplicar` (Lixeira, "
              "só projetos 100% publicados) e com o \"aprovado\" do Bruno.", ""]
    for cat, itens in sorted(cats.items(), key=lambda kv: -sum(t for _, t in kv[1])):
        tot = sum(t for _, t in itens)
        linhas.append(f"## {cat}: {gb(tot)}")
        for p, t in sorted(itens, key=lambda x: -x[1])[:8]:
            if t > 50e6:
                linhas.append(f"- {p.relative_to(PASTA)} — {gb(t)}")
        linhas.append("")
    out = PASTA / "relatorios" / f"armazenamento_{datetime.now():%Y-%m-%d}.md"
    out.write_text("\n".join(linhas), encoding="utf-8")
    return out


# ------------------------------------------------------------------ relatório de atividade
def relatorio():
    log = PASTA / "relatorios" / "agentes_log.jsonl"
    regs = [json.loads(l) for l in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
    por = {}
    for r in regs:
        k = r["agente"]
        d = por.setdefault(k, {"chamadas": 0, "ok": 0, "seg": 0.0})
        d["chamadas"] += 1
        d["ok"] += bool(r.get("ok"))
        d["seg"] += r.get("seg") or 0
    return por, [r for r in regs if not r.get("ok")][-5:]


def main(a):
    if not a or a[0] == "status":
        for k, v in ag.status().items():
            print(f"  {k:<7} {v}")
        return
    cmd = a[0]
    if cmd in ("revisar", "embalar"):
        video = Path(a[1])
        fatos = ler_fatos(args_opcao(a, "--fatos"))
        if args_opcao(a, "--riot"):  # 21/11: fatos oficiais da Riot entram sempre que houver (evita "quadra" falso)
            import fatos_riot
            fatos["riot_oficial"] = fatos_riot.fatos(args_opcao(a, "--riot"))
            fatos["_riot_arquivo"] = args_opcao(a, "--riot")
        tipo = args_opcao(a, "--tipo", "short" if duracao(video) < 70 else "longo")
        (pasta_de(video) / "fatos.json").write_text(json.dumps(fatos, ensure_ascii=False, indent=1), encoding="utf-8")
        if cmd == "revisar":
            pasta, pg, pc = revisar(video, fatos, tipo)
            print(f"Gemini nota {pg.get('nota')}: {pg.get('mudanca_principal')}\n\n{pc}\n\n-> {pasta}")
        else:
            pasta, emb = embalar(video, fatos, tipo, args_opcao(a, "--rosto"), int(args_opcao(a, "--miniaturas", 2)))
            print(json.dumps({k: emb.get(k) for k in ("titulos", "avaliacao_titulos", "arquivos_miniatura",
                                                     "avaliacao_miniaturas", "linguagem")}, ensure_ascii=False, indent=1))
    elif cmd == "tratamento":   # estudio.py tratamento <video.mp4>  (lista as críticas para decidir)
        print(tratamento_esqueleto(pasta_de(a[1])))
    elif cmd == "previa":
        print(previa(a[1:]))
    elif cmd == "armazenamento":
        print(armazenamento())
    elif cmd == "relatorio":
        por, falhas = relatorio()
        print(json.dumps({"por_agente": por, "ultimas_falhas": falhas}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
