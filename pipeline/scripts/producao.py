"""REGRA PERMANENTE DE PRODUÇÃO (Bruno, 21/11) — o vídeo principal nunca pode ser esquecido.

"Edita a partida" / "faz a edição" / produção completa =
    VÍDEO PRINCIPAL (longo) + SHORTS + MINIATURA + TÍTULOS + DESCRIÇÕES + REVISÃO + PRÉVIA + LOTE PREPARADO.

Cada produção tem um manifesto em trabalho/producoes/<id>.json. Este script:
  nova <id> --gravacao <arquivo> [--campeao X]   cria o manifesto com TODOS os espaços obrigatórios vazios
  checar <id>                                    roda a validação; sai com código 1 se faltar qualquer coisa
  listar                                         mostra todas as produções e o estado

`processar.py --publicar` chama checar() e RECUSA lotes novos (data >= 2026-11-21) sem produção completa.

Regras da validação:
  - longo: existe, é horizontal, tem pelo menos 5 min e é mais longo que 3x o maior Short (não é compilação de Shorts).
  - shorts: pelo menos 1, verticais, 15–60 s, da MESMA gravação do longo (campo "gravacao" de cada Short). Se a partida não tiver momentos bons, o coordenador escreve
    "sem_shorts_motivo" (texto) em vez de inventar Short.
  - miniatura do longo: arquivo de imagem 16:9 com pelo menos 1280 px de largura.
  - fatos: títulos/descrições não podem citar multikill/resultado acima do que a Riot registra (partida.riot).
  - títulos e descrições: preenchidos, sem "abate"/KDA entre parênteses; títulos de Short com #Shorts.
  - revisão de qualidade: trabalho/estudio/<nome>/revisao.json existe para o longo e para cada Short.
  - prévia: arquivo existe.  - lote: existe e contém o longo e todos os Shorts.
"""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from agentes import checar_texto  # noqa: E402

PASTA = Path(__file__).resolve().parent.parent
PROD = PASTA / "trabalho" / "producoes"
EST = PASTA / "trabalho" / "estudio"
DATA_REGRA = "2026-11-21"


def caminho(p):
    if not p:
        return None
    p = Path(p)
    return p if p.is_absolute() else PASTA / p


def sonda(video):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height:format=duration", "-of", "json", str(video)],
                         capture_output=True, text=True).stdout
    d = json.loads(out or "{}")
    st = (d.get("streams") or [{}])[0]
    return st.get("width", 0), st.get("height", 0), float(d.get("format", {}).get("duration", 0))


def tam_imagem(img):
    try:
        from PIL import Image
        with Image.open(img) as im:
            return im.size
    except Exception:
        return (0, 0)


def ler(id_):
    f = PROD / f"{id_}.json"
    if not f.exists():
        raise SystemExit(f"Produção '{id_}' não existe ({f}). Crie com: producao.py nova {id_} --gravacao ...")
    return f, json.loads(f.read_text(encoding="utf-8"))


def nova(id_, gravacao, campeao=""):
    PROD.mkdir(parents=True, exist_ok=True)
    f = PROD / f"{id_}.json"
    if f.exists():
        raise SystemExit(f"Já existe: {f}")
    m = {"id": id_, "criada": datetime.now().isoformat(timespec="seconds"),
         "regra": "VÍDEO PRINCIPAL + SHORTS + MINIATURA + TÍTULOS + DESCRIÇÕES + REVISÃO + PRÉVIA + LOTE",
         "partida": {"gravacao": gravacao, "campeao": campeao},
         "longo": {"video": None, "miniatura": None, "titulo": None, "descricao": None},
         "shorts": [], "sem_shorts_motivo": None,
         "previa": None, "lote": None, "publicado": [], "concluida": False}
    f.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    return f


def checar(id_, imprimir=True):
    f, m = ler(id_)
    itens = []  # (ok, descrição)

    def item(ok, txt):
        itens.append((bool(ok), txt))

    # A. vídeo principal
    lg = m.get("longo") or {}
    v = caminho(lg.get("video"))
    dur_longo = 0
    if v and v.exists():
        w, h, dur_longo = sonda(v)
        item(w > h and dur_longo >= 300, f"Vídeo principal renderizado ({v.name}: {w}x{h}, {dur_longo / 60:.1f} min)")
    else:
        item(False, "Vídeo principal renderizado (FALTA o longo da partida)")

    # B. shorts
    shorts = m.get("shorts") or []
    motivo = (m.get("sem_shorts_motivo") or "").strip()
    durs = []
    if shorts:
        ok_todos, det = True, []
        for s in shorts:
            sv = caminho(s.get("video"))
            if not (sv and sv.exists()):
                ok_todos = False
                det.append(f"{s.get('video')} não existe")
                continue
            w, h, d = sonda(sv)
            durs.append(d)
            if not (h > w and 15 <= d <= 60):
                ok_todos = False
                det.append(f"{sv.name}: {w}x{h} {d:.0f}s")
        item(ok_todos, f"Shorts renderizados ({len(shorts)})" + (f" — problemas: {'; '.join(det)}" if det else ""))
    else:
        item(bool(motivo), "Shorts renderizados" + (f" — sem Shorts, motivo: {motivo}" if motivo else " (FALTA: nenhum Short e nenhum motivo)"))
    grav = Path((m.get("partida") or {}).get("gravacao") or "").stem.replace(" ", "_")
    outras = [Path(s["video"]).stem for s in shorts
              if s.get("gravacao") and grav and Path(s["gravacao"]).stem.replace(" ", "_") != grav]
    if shorts:
        item(not outras, "Shorts são da mesma partida do longo" + (f" (de outra partida: {', '.join(outras)})" if outras else ""))
    if durs and dur_longo:
        item(dur_longo >= 3 * max(durs), "Longo não é uma compilação dos Shorts (≥ 3x o maior Short)")

    # C. miniatura + textos
    mini = caminho(lg.get("miniatura"))
    if mini and mini.exists():
        w, h = tam_imagem(mini)
        item(w >= 1280 and abs(w / max(h, 1) - 16 / 9) < 0.05, f"Miniatura do longo ({mini.name}, {w}x{h})")
    else:
        item(False, "Miniatura do longo (FALTA)")
    textos = [lg.get("titulo") or "", lg.get("descricao") or ""]
    falt = [] if all(textos) else ["longo"]
    for s in shorts:
        if not (s.get("titulo") and s.get("descricao")):
            falt.append(Path(s.get("video") or "?").stem)
        elif "#shorts" not in s["titulo"].lower():
            falt.append(f"{Path(s['video']).stem} (título sem #Shorts)")
        textos += [s.get("titulo") or "", s.get("descricao") or ""]
    item(not falt, "Títulos e descrições" + (f" (FALTA: {', '.join(falt)})" if falt else ""))
    ling = checar_texto("\n".join(textos))
    item(not ling, "Linguagem dos textos" + (f" ({'; '.join(ling)})" if ling else ""))
    # fatos dos textos contra a Riot (21/11: "quadra kill" que era triple)
    riot = caminho((m.get("partida") or {}).get("riot"))
    if riot and riot.exists():
        from fatos_riot import checar_texto as checar_fatos
        fx = checar_fatos("\n".join(textos), riot)
        item(not fx, "Textos batem com os dados da Riot" + (f" ({'; '.join(fx)})" if fx else ""))
    else:
        item(False, "Textos batem com os dados da Riot (FALTA partida.riot no manifesto)")

    # revisão de qualidade (estudio.py revisar)
    vids = ([v] if v else []) + [caminho(s.get("video")) for s in shorts]
    # 22/11 (regra 10): a revisão só vale se tiver a ficha do MASTER com o MESMO sha256 do arquivo atual
    # (revisão antiga, copiada de outra pasta ou feita sobre PREVIEW não conta), e a checagem técnica local também.
    import integridade
    regra10 = str(m.get("criada", "")) >= integridade.DATA_REGRA   # produções anteriores (MF 19/11) seguem a regra antiga
    sem_rev, sem_tec = [], []
    for x in vids:
        if not x:
            continue
        if not regra10:
            if not (EST / x.stem / "revisao.json").exists():
                sem_rev.append(f"{x.stem}: sem revisão")
            continue
        rj, tj = EST / x.stem / "revisao.json", EST / x.stem / "tecnica.json"
        if not x.exists():
            sem_rev.append(f"{x.stem}: arquivo não existe")
            sem_tec.append(x.stem)
            continue
        rev = json.loads(rj.read_text(encoding="utf-8")) if rj.exists() else None
        ok, motivo = integridade.revisao_vale(rev, x) if rev else (False, "sem revisão")
        if not ok:
            sem_rev.append(f"{x.stem}: {motivo}")
        tec = json.loads(tj.read_text(encoding="utf-8")) if tj.exists() else {}
        sha_rev = ((rev or {}).get("master") or {}).get("sha256")
        if not tec.get("aprovado_tecnico") or not sha_rev or (tec.get("master") or {}).get("sha256") != sha_rev:
            sem_tec.append(x.stem)
    item(vids and not sem_rev, "Qualidade audiovisual revisada no MASTER atual (Gemini viu; Codex criticou o parecer)"
         + (f" (FALTA: {'; '.join(sem_rev)})" if sem_rev else ""))
    if regra10:
        item(vids and not sem_tec, "Checagem técnica local no MASTER em resolução original"
             + (f" (FALTA/reprovada: {', '.join(sem_tec)})" if sem_tec else ""))

    # 21/11: cada crítica dos agentes precisa de decisão (aplicado/rejeitado/adiado) com motivo
    sem_trat, pendentes = [], []
    for x in vids:
        if not x:
            continue
        tf = EST / x.stem / "tratamento.json"
        if not tf.exists():
            sem_trat.append(x.stem)
            continue
        for it_ in json.loads(tf.read_text(encoding="utf-8")).get("itens", []):
            if it_.get("decisao") not in ("aplicado", "rejeitado", "adiado") or not (it_.get("motivo") or "").strip():
                pendentes.append(f"{x.stem}: {it_.get('critica', '')[:60]}")
            elif it_.get("bloqueia") and it_.get("decisao") != "aplicado":   # defeito real conhecido: só passa corrigido
                pendentes.append(f"{x.stem} (defeito, precisa corrigir): {it_.get('critica', '')[:60]}")
    item(not sem_trat and not pendentes, "Críticas dos agentes tratadas (decisão + motivo)"
         + (f" (sem tratamento: {', '.join(sem_trat)})" if sem_trat else "")
         + (f" ({len(pendentes)} pendente(s), ex.: {pendentes[0]})" if pendentes else ""))

    # 21/11: consistência longo x Shorts x lote x Riot
    prob = []
    if riot and riot.exists():
        r = json.loads(riot.read_text(encoding="utf-8"))
        import re as _re
        # 22/11: vídeo com várias partidas da mesma gravação ("riot_outras" no manifesto): vale o KDA de qualquer uma delas
        kdas = {r.get("kda")} | {json.loads(caminho(x).read_text(encoding="utf-8")).get("kda")
                                 for x in (m.get("partida") or {}).get("riot_outras", []) if caminho(x) and caminho(x).exists()}
        for t_ in textos:
            for kda in _re.findall(r"\b\d{1,2}/\d{1,2}/\d{1,2}\b", t_):
                if kda not in kdas:
                    prob.append(f"KDA {kda} ≠ Riot {r.get('kda')}")
        nome_c = {"MissFortune": "Miss Fortune"}.get(r.get("campeao", ""), r.get("campeao", ""))
        for t_ in textos:
            for c_ in _re.findall(r"🎮\s*([A-Za-zÀ-ÿ' ]+?)\s+(?:ADC|MID|TOP|JUNGLE|SUP)", t_):
                if c_.strip().lower() != nome_c.lower():
                    prob.append(f"campeão '{c_.strip()}' ≠ Riot '{nome_c}'")
    lt = caminho(m.get("lote"))
    if lt and lt.exists():
        lote = json.loads(lt.read_text(encoding="utf-8"))
        por_nome = {Path(i.get("ficheiro", "")).stem: i for i in lote.get("itens", [])}
        for x, meta in ([(v, lg)] if v else []) + [(caminho(s_.get("video")), s_) for s_ in shorts]:
            li = por_nome.get(x.stem) if x else None
            if li and (li.get("titulo") != meta.get("titulo") or li.get("descricao") != meta.get("descricao")):
                prob.append(f"{x.stem}: título/descrição do lote diferente do manifesto")
    if regra10 and lt and lt.exists():   # 22/11: lote selado com o sha256 de cada MASTER
        prob += integridade.conferir_lote(json.loads(lt.read_text(encoding="utf-8")))
    item(not prob, "Consistência entre longo, Shorts, lote e Riot" + (f" ({'; '.join(sorted(set(prob))[:4])})" if prob else ""))

    # prévia e lote
    pv = caminho(m.get("previa"))
    item(pv and pv.exists(), "Prévia disponível para aprovação" + ("" if pv and pv.exists() else " (FALTA)"))
    lt = caminho(m.get("lote"))
    if lt and lt.exists():
        lote = json.loads(lt.read_text(encoding="utf-8"))
        nomes = {Path(i.get("ficheiro", "")).stem for i in lote.get("itens", [])}
        # Shorts já agendados/publicados por outro lote (campo "publicado") não precisam estar neste lote.
        ja = {Path(s_["video"]).stem for s_ in shorts if s_.get("publicado")}
        precisa = {x.stem for x in vids if x} - ja
        faltam = sorted(precisa - nomes)
        item(not faltam, f"Publicação preparada ({lt.name})" + (f" — lote não tem: {', '.join(faltam)}" if faltam else ""))
    else:
        item(False, "Publicação preparada (FALTA o lote)")

    concluida = all(ok for ok, _ in itens)
    m["concluida"] = concluida
    m["checado"] = datetime.now().isoformat(timespec="seconds")
    m["checklist"] = [f"[{'x' if ok else ' '}] {t}" for ok, t in itens]
    f.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    if imprimir:
        print(f"Produção {id_}:")
        for linha in m["checklist"]:
            print("  " + linha)
        print("  => CONCLUÍDA" if concluida else "  => INCOMPLETA: a tarefa não pode ser dada como concluída")
    return concluida, m["checklist"]


def exigir_para_lote(dados):
    """Chamado por processar.py --publicar. Lotes antigos (antes da regra) passam; novos precisam de produção completa."""
    if str(dados.get("data", "")) < DATA_REGRA:
        return
    pid = dados.get("producao")
    if not pid:
        raise RuntimeError('Lote novo sem "producao": desde 21/11 todo lote precisa da produção completa '
                           '(longo + Shorts + miniatura + textos + revisão + prévia). Use scripts/producao.py.')
    ok, lista = checar(pid, imprimir=False)
    if not ok:
        raise RuntimeError("Produção incompleta, publicação bloqueada:\n" + "\n".join(lista))


DATA_EQUIPE = "2026-12-08"


def faltas_equipe(lote):
    """08/12 (Bruno: "o ChatGPT e o Gemini trabalhavam juntos... não é isso que está acontecendo"): todo vídeo de lote
    novo precisa da equipe registrada em trabalho/estudio/<nome do MASTER>/: revisao.json (Gemini viu + Codex criticou)
    e embalagem.json (Codex propôs títulos/textos + Gemini conferiu a fidelidade). Vale para qualquer IA que monte o lote."""
    if str(lote.get("data", "")) < DATA_EQUIPE:
        return []
    faltas = []
    for it in lote.get("itens", []):
        nome = Path(it.get("ficheiro", "")).stem
        for arq, quem in (("revisao.json", "revisão Gemini+Codex"), ("embalagem.json", "títulos/textos Codex+Gemini")):
            if not (EST / nome / arq).exists():
                faltas.append(f"{nome}: falta {quem} (scripts/estudio.py {'revisar' if arq == 'revisao.json' else 'embalar'})")
        emb = EST / nome / "embalagem.json"
        if emb.exists() and "indisponivel" in (json.loads(emb.read_text(encoding="utf-8")).get("avaliacao_titulos") or {}):
            faltas.append(f"{nome}: o Gemini não conferiu os títulos (rodar embalar de novo)")
    return faltas


def listar():
    for f in sorted(PROD.glob("*.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        print(f"  {m['id']:<28} {'CONCLUÍDA' if m.get('concluida') else 'incompleta'}  "
              f"longo={'sim' if (m.get('longo') or {}).get('video') else 'NÃO'}  shorts={len(m.get('shorts') or [])}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
    elif a[0] == "nova":
        g = a[a.index("--gravacao") + 1] if "--gravacao" in a else ""
        c = a[a.index("--campeao") + 1] if "--campeao" in a else ""
        print(nova(a[1], g, c))
    elif a[0] == "checar":
        sys.exit(0 if checar(a[1])[0] else 1)
    elif a[0] == "listar":
        listar()
