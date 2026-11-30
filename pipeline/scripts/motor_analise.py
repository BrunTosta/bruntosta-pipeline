"""Execução da análise do motor editorial (F5, 14/11) sobre UMA partida de uma gravação já existente — MODO ANÁLISE E RECOMENDAÇÃO.
Calcula os sinais reais, roda os detectores, cria e pontua as cenas, escolhe ~10 (entra / talvez / sai) e gera:
  trabalho\\<projeto>\\motor\\sinais_j<n>.npz     cache dos sinais (para repetir sem reler a gravação de 16 GB)
  trabalho\\<projeto>\\motor\\analise_j<n>.json   TODAS as cenas avaliadas + detectores + resumo
  saida\\motor_f5\\previas\\NN_<papel>.mp4        prévias CURTAS (<= 25 s, 854x480) das cenas escolhidas, para o Bruno assistir (não são edição)
  saida\\motor_f5\\marcacao_bruno.md             tabela para o Bruno marcar entra / sai / talvez
  referencias\\MOTOR_PRIMEIRO_TESTE_<data>.md    relatório do teste
Não renderiza vídeo editado, não publica, não altera o pipeline. Desativado por padrão: só roda com --teste.
Uso: .venv\\Scripts\\python.exe scripts\\motor_analise.py --teste analisar <projeto> [n_partida]
"""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motor_detectores as D  # noqa: E402
import motor_editorial as M  # noqa: E402
import motor_sinais as S  # noqa: E402

SAIDA = M.RAIZ / "saida" / "motor_f5"
REL = M.RAIZ / "referencias"


def calcular_sinais(c, usar_cache=True):
    pasta = c.pasta / "motor"
    pasta.mkdir(exist_ok=True)
    arq = pasta / f"sinais_j{c.n}.npz"
    if usar_cache and arq.exists():
        z = np.load(arq)
        return {k: z[k] for k in z.files}
    t0, dur = c.ini_rec, c.dur_jogo
    v = S.estatisticas_video(c.pasta / "proxy.mp4", t0, dur)
    mic_db, mic_pico = S.audio_db(c.video, t0, dur, "0:a:1")
    mix_db, _ = S.audio_db(c.video, t0, dur, "0:a:0")
    piso = float(np.percentile(mic_db, 10)) if len(mic_db) else -60.0
    voz = (mic_db > max(piso + 10.0, -52.0)) if len(mic_db) else np.array([], dtype=bool)
    s = {"t0": np.array(t0), "luma": v["luma"], "escuro_centro": v["escuro_centro"], "movimento": v["movimento"], "saturacao": v["saturacao"],
         "mic_db": mic_db, "mic_pico": mic_pico, "mix_db": mix_db, "voz": voz, "piso": np.array(piso),
         "voz_mediana": np.array(float(np.median(mic_db[voz])) if voz.any() else piso)}
    np.savez_compressed(arq, **s)
    return s


def voz10(s):
    """Voz (0,25 s) reamostrada para 10 por segundo, alinhada ao vídeo."""
    n = len(s["luma"])
    idx = np.minimum((np.arange(n) * 0.1 / 0.25).astype(int), max(0, len(s["voz"]) - 1))
    return s["voz"][idx] if len(s["voz"]) else np.zeros(n, dtype=bool)


def detetar(c, s, ev):
    t0 = float(s["t0"])
    eventos_s = [e["t"] for e in ev]
    todos_audio = D.problemas_audio(s["mic_db"], s["mic_pico"], s["mix_db"], 0.25, t0) if len(s["mic_db"]) else []
    det = {"tela_preta": D.tela_preta(s["luma"], 0.1, t0),
           "placar_aberto": D.placar_aberto(s["escuro_centro"], s["luma"], 0.1, t0, fim_jogo=c.fim_rec),
           "monotonia": D.monotonia(s["movimento"], voz10(s), eventos_s, 0.1, t0),
           "audio": [x for x in todos_audio if x[2]["tipo"] != "salto_de_volume"]}
    det["_info_saltos_de_volume"] = [x for x in todos_audio if x[2]["tipo"] == "salto_de_volume"]     # início de fala com o gate: informativo
    sil = D.silencios(voz10(s), 0.1, t0)
    det["silencio"] = [x for x in sil if not any(x[0] - 5 <= e <= x[1] + 5 for e in eventos_s)]      # silêncio COM ação não é defeito
    return det


def analisar(projeto, n=1, usar_cache=True):
    c = M.carregar(projeto, n)
    s = calcular_sinais(c, usar_cache)
    c.sinais = s
    ev = M.eventos(c)
    det = detetar(c, s, ev)
    pri = M.primeiros(ev)
    cenas = [M.criar_cena(c, g, pri, ev) for g in M.agrupar(ev, c.cfg["cluster_lacuna_s"])]
    historia = M.cenas_de_historia(c, cenas)
    avaliadas = []
    for i, cena in enumerate(cenas + historia):
        m = M.avaliar(c, cena, det)
        if cena.get("historia"):                                     # blocos de fala sem evento: pontuação própria (duração da fala + reação)
            seg = cena["fim"] - cena["ini"]
            m["score"] = round(min(60.0, 12 + seg * 0.8 + 10 * m["features"]["reacao"] - sum(m["penalidades"].values())), 1)
            m["relevancia"] = M.relevancia(m["score"], c)
            m["papel"] = "contexto / história"
            m["razoes_entrar"] = [f"fala contínua de {seg:.0f} s do Bruno (pausas ≤ 3 s), sem evento da Riot"]
        avaliadas.append({"id": i, "ini": cena["ini"], "fim": cena["fim"], "m": m, "cena": cena})
    M.refinar_papeis(c, avaliadas)
    sel = M.selecionar(c, avaliadas, M.cortes(c, det))
    return c, s, ev, det, avaliadas, sel


def previa(c, x, k, pasta):
    pasta.mkdir(parents=True, exist_ok=True)
    papel = ("corte_" + x["corte"]["tipo"]) if "corte" in x else x["m"]["papel"]
    nome = f"{k:02d}_{x['rotulo'].lower()}_{papel.replace(' / ', '_').replace(' ', '_').replace('(', '').replace(')', '')}.mp4"
    ini, dur = max(0.0, x["ini"] - 2), min(25.0, x["fim"] - x["ini"] + 4)
    destino = pasta / nome
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{ini:.2f}", "-i", str(c.video), "-t", f"{dur:.2f}",
                    "-vf", "scale=854:480", "-c:v", "libx264", "-crf", "27", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k",
                    str(destino)], check=True)
    return destino


def linha_cena(c, x, k):
    ini, fim = x["ini"], x["fim"]
    cab = (f"**{k}. {x['rotulo']}** · jogo {M.mmss(M.jogo(c, ini))}–{M.mmss(M.jogo(c, fim))} "
           f"(gravação {M.hmmss(ini)}–{M.hmmss(fim)}, {fim - ini:.0f} s)")
    if x["rotulo"] == "SAI" and "corte" in x:
        k_ = x["corte"]
        info = k_["info"]
        nomes = {"monotonia": "momento monótono", "placar_aberto": "placar (TAB) aberto", "tela_preta": "tela preta", "silencio": "silêncio sem ação",
                 "audio": "problema de áudio"}
        det = {"monotonia": "sem evento da Riot a menos de 8 s, sem voz e com movimento abaixo do percentil 75 (mediana de 5 s) por " + f"{k_['fim'] - k_['ini']:.0f} s",
               "placar_aberto": f"centro da tela escuro (TAB) por {k_['fim'] - k_['ini']:.1f} s",
               "tela_preta": f"luminância média {info.get('luma_media')} por {k_['fim'] - k_['ini']:.1f} s",
               "silencio": f"{k_['fim'] - k_['ini']:.0f} s sem voz do Bruno e sem nenhum evento da Riot por perto",
               "audio": json.dumps(info, ensure_ascii=False)}[k_["tipo"]]
        return "\n".join([cab, f"- **O que é:** {nomes[k_['tipo']]}: {det}.",
                          "- **Razão para sair:** não acrescenta informação nem emoção; o espectador só espera.",
                          "- **Relevância:** baixa · **Confiança:** " + ("alta" if k_["tipo"] in ("tela_preta", "placar_aberto") else "média") +
                          " (medida direta do vídeo/áudio; se é *defeito* ou *respiro bem-vindo* depende do ritmo do vídeo)",
                          "- **Papel possível:** respiro/corte; só deveria ficar se houver fala/história sua cobrindo o trecho."])
    m = x["m"]
    L = [cab,
         f"- **O que acontece:** {m['descricao']}",
         f"- **Por que {'entra' if x['rotulo'] == 'ENTRA' else 'pode entrar'}:** " + ("; ".join(m["razoes_entrar"]) or "nenhuma razão forte") + ".",
         f"- **Pontos contra:** " + ("; ".join(m["razoes_sair"]) or "nenhum relevante") + ".",
         f"- **Relevância:** {m['relevancia']} (score {m['score']}/100) · **Confiança:** {m['confianca']} (fontes: {', '.join(m['fontes']) or 'nenhuma'})",
         f"- **Papel na narrativa:** {m['papel']}",
         f"- **Características:** " + ", ".join(f"{k_} {v}" for k_, v in m["features"].items())]
    return "\n".join(L)


def main(projeto, n=1):
    c, s, ev, det, av, sel = analisar(projeto, n)
    SAIDA.mkdir(parents=True, exist_ok=True)
    pasta_previas = SAIDA / "previas"
    for velho in pasta_previas.glob("*.mp4") if pasta_previas.exists() else []:
        velho.unlink()                         # só as prévias que ESTE script gerou antes (pasta própria, regenerável)
    previas = []
    for k, x in enumerate(sel, 1):
        previas.append(previa(c, x, k, pasta_previas))
        print(f"  prévia {k}: {x['rotulo']} {M.mmss(M.jogo(c, x['ini']))} -> {previas[-1].name}", flush=True)
    resumo = {"projeto": projeto, "partida": n, "campeao": c.riot["campeao"], "vitoria": c.riot["vitoria"], "kda": c.riot["kda"],
              "detectores": {k: len(v) for k, v in det.items() if not k.startswith("_")}, "saltos_de_volume_informativos": len(det["_info_saltos_de_volume"]), "n_cenas": len(av), "offset_gravacao_jogo_s": round(c.off, 1),
              "microfone": "faixa 2 (microfone)" if len(s["mic_db"]) else "indisponível", "piso_mic_db": round(float(s["piso"]), 1)}
    out = {"resumo": resumo, "selecionadas": [{"rotulo": x["rotulo"], "ini": x["ini"], "fim": x["fim"],
                                               **({"corte": x["corte"]} if "corte" in x else {"m": x["m"]})} for x in sel],
           "cenas": [{"id": x["id"], "ini": x["ini"], "fim": x["fim"], "m": x["m"]} for x in av],
           "detectores": {k: [[a, b, i] for a, b, i in v] for k, v in det.items()}}
    (c.pasta / "motor" / f"analise_j{n}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    # comparação com o detector antigo (momentos.json de detetar_jogadas)
    antigos = [m for m in c.momentos_antigos if c.ini_rec <= m["inicio_s"] <= c.fim_rec]
    evt = [e["t"] for e in ev]
    sem_evento = [m for m in antigos if not any(m["inicio_s"] - 3 <= t <= m["fim_s"] + 3 for t in evt)]
    altas = [x for x in av if x["m"]["relevancia"] == "alta"]
    cobertas = [x for x in altas if any(D.sobrepoe((x["ini"], x["fim"]), (m["inicio_s"], m["fim_s"])) for m in antigos)]
    comp = {"momentos_antigos_na_partida": len(antigos), "sem_nenhum_evento_riot": len(sem_evento), "cenas_alta_relevancia": len(altas),
            "alta_relevancia_cobertas_pelo_detector_antigo": len(cobertas)}
    (c.pasta / "motor" / f"comparacao_antigo_j{n}.json").write_text(json.dumps(comp, ensure_ascii=False, indent=1), encoding="utf-8")
    escrever_relatorio(c, s, det, av, sel, resumo, comp, previas)
    print(json.dumps({"resumo": resumo, "comparacao_detector_antigo": comp}, ensure_ascii=False, indent=1))
    return c, av, sel


def escrever_relatorio(c, s, det, av, sel, resumo, comp, previas):
    L = [f"# Motor editorial — primeiro teste ({date.today().strftime('%d/%m/%Y')})", "",
         "**Modo análise e recomendação.** Nada foi cortado, publicado, renderizado como edição ou alterado no pipeline; o motor está **desativado por padrão** "
         "(`config/motor_editorial.json`, `ligado: false`). As prévias são **recortes brutos** de 25 s no máximo para você assistir, não edição.", "",
         f"**Gravação:** `{c.projeto}`, partida {c.n}: {c.riot['campeao']} {c.riot['kda']}, {'vitória' if c.riot['vitoria'] else 'derrota'}, "
         f"{c.dur_jogo / 60:.1f} min (gravação {M.hmmss(c.ini_rec)}–{M.hmmss(c.fim_rec)}).",
         f"**Sinais lidos:** Riot (kills, mortes, assistências, objetivos, placar de kills do time, ouro por minuto), transcrição Whisper ({len(c.segs)} trechos na partida), "
         f"microfone ({resumo['microfone']}, piso {resumo['piso_mic_db']} dB), vídeo (cópia 320×180 a 10 fps) e mistura de áudio.", "",
         "## Detectores na partida inteira",
         "| Detector | Ocorrências | Observação |", "|---|---|---|"]
    obs = {"tela_preta": "luminância média < 14 por ≥ 0,5 s", "placar_aberto": "centro escuro > 50% por ≥ 1,5 s (a tela de morte não conta)",
           "monotonia": "sem evento a ±8 s, sem voz, movimento (mediana de 5 s) abaixo do percentil 75, ≥ 25 s", "silencio": "≥ 20 s sem voz **e sem evento da Riot** por perto",
           "audio": "mic mudo global (o OBS tem noise gate) ou estouro (pico ≥ 0,98 por ≥ 0,75 s); os 'saltos de volume' são só início de fala e ficam fora"}
    for k, v in det.items():
        if k.startswith("_"):
            continue
        tot = sum(b - a for a, b, _ in v)
        L.append(f"| {k} | {len(v)} ({tot:.0f} s no total) | {obs[k]} |")
    L += ["", f"**Cenas candidatas:** {len(av)} (alta relevância: {comp['cenas_alta_relevancia']}). **Comparação com o detector antigo** (`momentos.json`): "
          f"{comp['momentos_antigos_na_partida']} momentos antigos na partida, **{comp['sem_nenhum_evento_riot']} sem nenhum evento da Riot por perto**; "
          f"das {comp['cenas_alta_relevancia']} cenas de alta relevância do motor, **{comp['alta_relevancia_cobertas_pelo_detector_antigo']}** já tinham um momento antigo sobreposto.", "",
          "## As 10 cenas para você comparar com a sua avaliação", "",
          "Pesos e limiares são **hipóteses iniciais**; o ranking só vale depois da sua marcação. Em cada cena a descrição vem de eventos reais da Riot, de trechos "
          "literais da transcrição (Whisper, pode errar palavras) e de medidas de áudio/vídeo; **nada foi inventado**. Humor e 'erro engraçado' são heurísticas "
          "(léxico + morte para torre/monstro + morte logo depois de uma kill), por isso sempre com confiança baixa quando sozinhos.", ""]
    for k, x in enumerate(sel, 1):
        L += [linha_cena(c, x, k), f"- **Prévia:** `saida/motor_f5/previas/{previas[k - 1].name}`", ""]
    L += ["## Limitações conhecidas",
          "- **Uma partida, uma gravação:** o teste não prova generalização.",
          "- **Humor e reação** dependem de voz, léxico e contexto do jogo; **não há detecção de risada** nem de tom de voz além do volume.",
          "- **Frame a frame:** só a cópia 320×180; efeitos pequenos na tela (ex.: o aviso de um objetivo) não são lidos.",
          "- **Pesos e limiares** são hipóteses; **relevância** = score do motor, não a opinião do espectador.",
          "- **Whisper** erra palavras; o léxico só sugere, nunca decide.",
          "- O ouro por minuto tem resolução de 1 minuto.", ""]
    (REL / f"MOTOR_PRIMEIRO_TESTE_{date.today().isoformat()}.md").write_text("\n".join(L), encoding="utf-8")
    t = ["# Marcação do Bruno — 10 cenas do motor editorial", "",
         "Assista às prévias em `saida/motor_f5/previas/` e preencha. **Não precisa concordar com o motor**: a sua marcação calibra os pesos.", "",
         "| # | Rótulo do motor | Jogo | Relevância do motor | Sua marcação (entra / sai / talvez) | Papel que você daria | Por quê |", "|---|---|---|---|---|---|---|"]
    for k, x in enumerate(sel, 1):
        rel = x["m"]["relevancia"] if "m" in x and "corte" not in x else "baixa (corte)"
        t.append(f"| {k} | {x['rotulo']} | {M.mmss(M.jogo(c, x['ini']))}–{M.mmss(M.jogo(c, x['fim']))} | {rel} | | | |")
    (SAIDA / "marcacao_bruno.md").write_text("\n".join(t) + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--teste" not in sys.argv:
        raise SystemExit("Motor editorial desativado por padrão: rode com --teste (modo análise; nada é cortado nem publicado).")
    args = [a for a in sys.argv[1:] if a not in ("--teste", "analisar")]
    main(args[0], int(args[1]) if len(args) > 1 else 1)
