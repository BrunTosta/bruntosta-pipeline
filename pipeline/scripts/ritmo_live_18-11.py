"""Mapa de ritmo da live de 18/11 (diretrizes novas do Bruno, 19/11): velocidade normal / time lapse / corte seco.

Regras (texto do Bruno):
- 100%: kills, teamfights, objetivos (dragão/barão/arauto), torres — e SEMPRE que ele ou as IAs estiverem falando.
- Time lapse 300–600%: deslocamento e farm sem ameaça, sem fala.
- Corte seco: tela cinza (morte → renascer) e trechos parados.
Tudo vem de dados: Riot (todas as kills dos 10 jogadores + estruturas + monstros), Whisper (palavras), sinais.npz (tela cinza).

Uso:
  .venv\\Scripts\\python.exe -X utf8 scripts\\ritmo_live_18-11.py mapa        → trabalho/<proj>/ritmo_jN.json + resumo
  .venv\\Scripts\\python.exe -X utf8 scripts\\ritmo_live_18-11.py davinci [N]  → timelines marcadas no DaVinci (projeto BrunTosta_live_18-11)
Nada é renderizado nem publicado.
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
PROJ = "2026-11-18_21-22-16"
T = RAIZ / "trabalho" / PROJ
REC = RAIZ / "entrada" / "2026-11-18 21-22-16.mp4"
CAM = RAIZ / "entrada" / "CAM_2026-11-18_21-22-16.mp4"
FPS = 60
PASSO = 0.5                       # sinais.npz: 1 amostra a cada 0,5 s
ANTES, DEPOIS = 8.0, 4.0          # janela de ação em volta de cada kill (a luta começa antes da kill)
FALA_PRE, FALA_POS = 0.4, 0.6     # respiro em volta das palavras (não cortar fala)
MIN_LAPSO = 6.0                   # trecho silencioso menor que isso fica em 100% (acelerar 2 s não vale)
MIN_CORTE = 4.0
CAM_ROSTO = (360, 90, 720, 720)   # só o rosto do Bruno (privacidade: sofá à direita)
CAM_OFF_FR = -6
# regra 3: trechos que nunca entram (segundos da gravação). 3:13:19–3:13:33 = "filme com a minha namorada" + resposta do Gomes;
# 0:01:00–0:02:20 e 4:02:00+ ficam fora das janelas das partidas de qualquer forma.
PRIVADO = [(11599.0, 11613.5)]
DUR = 14612.0                    # duração da gravação (s); ritmo_dia.py troca por gravação
PAN_CAM = 1712 - 960 - (720 - 960) * 0.5
TILT_CAM = -((862 - 540) - (450 - 540) * 0.5)


def fmt(t):
    t = max(0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:04.1f}"


def jogos():
    out = []
    for n in range(1, 10):
        f = T / f"riot_j{n}.json"
        if not f.exists():
            break
        r = json.loads(f.read_text(encoding="utf-8"))
        ex = json.loads((T / f"riot_extra_j{n}.json").read_text(encoding="utf-8"))
        out.append((n, r, ex))
    return out


def offset_log(r):
    """game_time do log de voz → segundo da gravação (mais preciso que o início da Riot)."""
    U = json.loads((T / "falas_log.json").read_text(encoding="utf-8"))
    a, b = r["inicio_jogo_na_gravacao_s"] - 60, r["inicio_jogo_na_gravacao_s"] + 60
    offs = [e["t"] - e["g"] for e in U if e["g"] and a < e["t"] - e["g"] < b]
    return float(np.median(offs)) if offs else r["inicio_jogo_na_gravacao_s"]


def palavras():
    d = json.loads((T / "transcricao_medium.json").read_text(encoding="utf-8"))
    return [(w[0], w[1], w[2]) for s in d["segmentos"] for w in s["palavras"] if w[1] - w[0] < 3.0]


def mapa_jogo(n, r, ex, ws, sin):
    off = offset_log(r)
    ini, fim = off, off + r["duracao_s"]
    a0, a1 = max(0.0, ini - 75), min(DUR, fim + 45)  # 75 s antes e 45 s depois (veredito); partida gravada pela metade: corta na gravação
    N = int((a1 - a0) / PASSO)
    tt = a0 + np.arange(N) * PASSO
    acao = np.zeros(N, bool)
    fala = np.zeros(N, bool)
    eventos = []
    for k in ex.get("placar_kills", []):
        eventos.append((k["t"], "kill"))
    for k in r["kills"]:
        if "vitima" in k:
            eventos.append((k["t"], f"KILL Bruno→{k['vitima']}"))
    for k in r["mortes"]:
        eventos.append((k["t"], f"MORTE ({k['assassino']})"))
    for k in r["estruturas"]:
        eventos.append((k["t"], f"{k['tipo'].split('_')[0].lower()} {'perdida' if k.get('perdemos') else 'nossa'}"))
    for k in r["monstros"]:
        eventos.append((k["t"], f"{k['monstro'].lower()} {'nosso' if k.get('nossa') else 'deles'}"))
    for t, _ in eventos:
        g = off + t
        acao |= (tt >= g - ANTES) & (tt <= g + DEPOIS)
    for w0, w1, _ in ws:
        if w1 < a0 or w0 > a1:
            continue
        fala |= (tt >= w0 - FALA_PRE) & (tt <= w1 + FALA_POS)
    i0 = int(a0 / PASSO)
    morto = sin["morto"][i0:i0 + N].astype(bool)
    if len(morto) < N:
        morto = np.pad(morto, (0, N - len(morto)))
    # classe por amostra
    cls = np.where(acao, "acao", np.where(fala, "fala", np.where(morto, "cinza", "lapso")))
    # antes do jogo começar (carregamento) e depois do nexus: o que não é fala vira corte
    # diretriz 19/11 (2.ª): carregamento / lobby / fila saem sempre (mesmo com fala); depois do nexus fica só a fala (veredito)
    cls = np.where(tt < ini, "cinza", cls)
    cls = np.where(tt > fim + 3, np.where(fala, "fala", "cinza"), cls)
    # regra 3 (privacidade): falas sobre a companheira / empresa saem sempre, mesmo no meio de ação
    for pa, pb in PRIVADO:
        cls = np.where((tt >= pa) & (tt < pb), "privado", cls)
    # agrupar
    segs = []
    for i in range(N):
        if segs and segs[-1]["c"] == cls[i]:
            segs[-1]["b"] = tt[i] + PASSO
        else:
            segs.append({"c": str(cls[i]), "a": float(tt[i]), "b": float(tt[i] + PASSO)})
    # trechos curtos de lapso/cinza viram 100% (junto com o vizinho)
    for s in segs:
        d = s["b"] - s["a"]
        if s["c"] == "lapso" and d < MIN_LAPSO or s["c"] == "cinza" and d < MIN_CORTE:
            s["c"] = "normal"
    final = []
    for s in segs:
        modo = {"acao": "normal", "fala": "normal", "normal": "normal", "lapso": "lapso", "cinza": "corte",
                "privado": "corte"}[s["c"]]
        motivo = s["c"]
        if final and final[-1]["modo"] == modo:
            final[-1]["b"] = s["b"]
            final[-1]["motivos"].add(motivo)
        else:
            final.append({"modo": modo, "a": s["a"], "b": s["b"], "motivos": {motivo}})
    for s in final:
        d = s["b"] - s["a"]
        s["motivos"] = sorted(s["motivos"])
        s["vel"] = 100 if s["modo"] == "normal" else (0 if s["modo"] == "corte" else (500 if d >= 40 else 400 if d >= 20 else 300))
        s["ev"] = [f"{fmt(off + t)} {e}" for t, e in sorted(eventos) if s["a"] <= off + t <= s["b"] and e != "kill"]
    dur_out = sum((s["b"] - s["a"]) * 100 / s["vel"] for s in final if s["vel"])
    # lutas: 3+ kills (qualquer time) com menos de 12 s entre elas; multikills do Bruno
    ks = sorted(off + k["t"] for k in ex.get("placar_kills", []))
    lutas, i = [], 0
    while i < len(ks):
        j = i
        while j + 1 < len(ks) and ks[j + 1] - ks[j] < 12:
            j += 1
        if j - i >= 2:
            lutas.append([round(ks[i], 1), f"Luta: {j - i + 1} kills em {ks[j] - ks[i]:.0f} s"])
        i = j + 1
    for k in r["kills"]:
        if k.get("multikill"):
            lutas.append([round(off + k["t"], 1), f"MULTIKILL do Bruno (x{k['multikill']})"])
    res = {"lutas": lutas,"jogo": n, "campeao": r["campeao"], "kda": r["kda"], "vitoria": r["vitoria"], "offset": round(off, 1),
           "inicio_rec": round(ini, 1), "nexus_rec": round(fim, 1), "bruto_s": round(a1 - a0, 1),
           "saida_s": round(dur_out, 1), "segmentos": final}
    (T / f"ritmo_j{n}.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


def cmd_mapa():
    ws = palavras()
    sin = np.load(T / "sinais.npz")
    linhas = []
    for n, r, ex in jogos():
        m = mapa_jogo(n, r, ex, ws, sin)
        tot = {k: sum(s["b"] - s["a"] for s in m["segmentos"] if s["modo"] == k) for k in ("normal", "lapso", "corte")}
        linhas.append(f"Partida {n} · {m['campeao']} {m['kda']} {'vitória' if m['vitoria'] else 'derrota'} · "
                      f"bruto {m['bruto_s']/60:.1f} min → {m['saida_s']/60:.1f} min · 100% {tot['normal']/60:.1f} min · "
                      f"lapso {tot['lapso']/60:.1f} min · corte {tot['corte']/60:.1f} min · {len(m['segmentos'])} trechos")
    print("\n".join(linhas))


# ---------------------------------------------------------------- DaVinci
def resolve():
    os.environ.setdefault("RESOLVE_SCRIPT_API", r"C:\ProgramData\Blackmagic Design\DaVinci Resolve\Support\Developer\Scripting")
    os.environ.setdefault("RESOLVE_SCRIPT_LIB", r"C:\Program Files\Blackmagic Design\DaVinci Resolve\fusionscript.dll")
    sys.path.append(os.environ["RESOLVE_SCRIPT_API"] + r"\Modules")
    import DaVinciResolveScript as dvr
    r = dvr.scriptapp("Resolve")
    if not r:
        raise SystemExit("DaVinci não respondeu (aberto? External scripting = Local?)")
    return r


COR = {"normal": "Green", "lapso": "Blue", "corte": "Red"}


def cmd_davinci(so=None):
    r = resolve()
    pm = r.GetProjectManager()
    proj = pm.LoadProject("BrunTosta_live_18-11") or pm.CreateProject("BrunTosta_live_18-11")
    for k, v in (("timelineFrameRate", str(FPS)), ("timelinePlaybackFrameRate", str(FPS)),
                 ("timelineResolutionWidth", "1920"), ("timelineResolutionHeight", "1080")):
        proj.SetSetting(k, v)
    mp = proj.GetMediaPool()
    raiz = mp.GetRootFolder()
    itens = {c.GetClipProperty("File Name"): c for c in raiz.GetClipList()}
    novos = [str(p) for p in (REC, CAM) if p.name not in itens]
    if novos:
        for c in mp.ImportMedia(novos) or []:
            itens[c.GetClipProperty("File Name")] = c
    jogo, cam = itens[REC.name], itens[CAM.name]
    x, y, w, h = CAM_ROSTO
    for f in sorted(T.glob("ritmo_j*.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        if so and m["jogo"] != so:
            continue
        nome = f"j{m['jogo']}_{m['campeao']}_{m['kda'].replace('/', '-')}"
        velhas = [proj.GetTimelineByIndex(i + 1) for i in range(proj.GetTimelineCount())]
        velhas = [t for t in velhas if t and t.GetName() == nome]
        if velhas:
            mp.DeleteTimelines(velhas)
        tl = mp.CreateEmptyTimeline(nome)
        proj.SetCurrentTimeline(tl)
        tl.AddTrack("video")
        t0 = tl.GetStartFrame()
        rec = t0
        ok = falhas = 0
        for s in m["segmentos"]:
            f0, f1 = int(round(s["a"] * FPS)), int(round(s["b"] * FPS))
            if s["modo"] == "corte":
                tl.AddMarker(rec - t0, "Red", "CORTE SECO", f"{fmt(s['a'])}–{fmt(s['b'])} · {'/'.join(s['motivos'])}", 1)
                continue
            n_out = int(round((f1 - f0) * 100 / s["vel"]))
            if n_out < 2:
                continue
            res = mp.AppendToTimeline([{"mediaPoolItem": jogo, "startFrame": f0, "endFrame": f1,
                                        "trackIndex": 1, "recordFrame": rec}])
            resc = mp.AppendToTimeline([{"mediaPoolItem": cam, "startFrame": f0 + CAM_OFF_FR, "endFrame": f1 + CAM_OFF_FR,
                                         "trackIndex": 2, "recordFrame": rec, "mediaType": 1}])
            if not res:
                falhas += 1
                continue
            ok += 1
            for it in (res or []) + (resc or []):
                if s["vel"] != 100:
                    it.SetSpeed({"Percentage": float(s["vel"]), "PitchCorrection": False, "RippleTimeline": True})
                it.SetClipColor({"normal": "Green", "lapso": "Blue"}[s["modo"]])
            for it in resc or []:
                for k, v in (("CropLeft", x), ("CropRight", 1920 - x - w), ("CropTop", y), ("CropBottom", 1080 - y - h),
                             ("ZoomX", 0.5), ("ZoomY", 0.5), ("Pan", PAN_CAM), ("Tilt", TILT_CAM)):
                    it.SetProperty(k, v)
            nota = f"{fmt(s['a'])}–{fmt(s['b'])} · {'/'.join(s['motivos'])}" + ("\n" + "\n".join(s["ev"]) if s["ev"] else "")
            tl.AddMarker(rec - t0, COR[s["modo"]], "100%" if s["vel"] == 100 else f"TIME LAPSE {s['vel']}%", nota, max(1, n_out))
            rec += n_out
        tl.AddMarker(rec - t0 - 1, "Yellow", "FIM", "", 1)
        print(f"DaVinci: timeline {nome} · {ok} trechos ({falhas} falhas) · {(rec - t0) / FPS / 60:.1f} min")
    pm.SaveProject()


# ---------------------------------------------------------------- 2.ª diretriz (19/11): timeline longa única + marcadores + Shorts
def hms(s):
    h, m, x = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(x)


def abrir_projeto():
    r = resolve()
    pm = r.GetProjectManager()
    proj = pm.LoadProject("BrunTosta_live_18-11") or pm.CreateProject("BrunTosta_live_18-11")
    mp = proj.GetMediaPool()
    itens = {c.GetClipProperty("File Name"): c for c in mp.GetRootFolder().GetClipList()}
    novos = [str(p) for p in (REC, CAM) if p.name not in itens]
    if novos:
        for c in mp.ImportMedia(novos) or []:
            itens[c.GetClipProperty("File Name")] = c
    return pm, proj, mp, itens[REC.name], itens[CAM.name]


def timeline_nova(proj, mp, nome):
    velhas = [proj.GetTimelineByIndex(i + 1) for i in range(proj.GetTimelineCount())]
    velhas = [t for t in velhas if t and t.GetName() == nome]
    if velhas:
        mp.DeleteTimelines(velhas)
    tl = mp.CreateEmptyTimeline(nome)
    proj.SetCurrentTimeline(tl)
    tl.AddTrack("video")
    return tl


def por_trecho(mp, jogo, cam, rec, a, b, vel, cor):
    """Põe [a, b) da gravação (jogo em V1 + áudio, webcam só-rosto em V2) em `rec`, na velocidade `vel`. Devolve nº de quadros."""
    f0, f1 = int(round(a * FPS)), int(round(b * FPS))
    n_out = int(round((f1 - f0) * 100 / vel))
    if n_out < 2:
        return 0
    res = mp.AppendToTimeline([{"mediaPoolItem": jogo, "startFrame": f0, "endFrame": f1, "trackIndex": 1, "recordFrame": rec}])
    resc = mp.AppendToTimeline([{"mediaPoolItem": cam, "startFrame": f0 + CAM_OFF_FR, "endFrame": f1 + CAM_OFF_FR,
                                 "trackIndex": 2, "recordFrame": rec, "mediaType": 1}])
    x, y, w, h = CAM_ROSTO_LIVE
    for it in (res or []) + (resc or []):
        if vel != 100:
            it.SetSpeed({"Percentage": float(vel), "PitchCorrection": False, "RippleTimeline": True})
        it.SetClipColor(cor)
    for it in resc or []:
        for k, v in (("CropLeft", x), ("CropRight", 1920 - x - w), ("CropTop", y), ("CropBottom", 1080 - y - h),
                     ("ZoomX", 0.5), ("ZoomY", 0.5), ("Pan", 1712 - 960 - (x + w / 2 - 960) * 0.5),
                     ("Tilt", -((862 - 540) - (y + h / 2 - 540) * 0.5))):
            it.SetProperty(k, v)
    return n_out if res else 0


CAM_ROSTO_LIVE = (850, 300, 720, 720)   # nesta live o Bruno senta mais à direita (sofá fora, x > 1720)


def cmd_longa():
    M = json.loads((T / "marcadores_18-11.json").read_text(encoding="utf-8"))
    picos = [m["pico_s"] for m in json.loads((T / "momentos.json").read_text(encoding="utf-8"))["momentos"]]
    pm, proj, mp, jogo, cam = abrir_projeto()
    tl = timeline_nova(proj, mp, "live_18-11_longa")
    t0 = tl.GetStartFrame()
    rec = t0
    mapa = []                                    # (rec_a, rec_b, vel, quadro_inicial) para converter tempo da gravação → quadro
    for f in sorted(T.glob("ritmo_j*.json")):
        m = json.loads(f.read_text(encoding="utf-8"))
        tl.AddMarker(rec - t0, "Lavender", f"PARTIDA {m['jogo']} · {m['campeao']} {m['kda']}",
                     "vitória" if m["vitoria"] else "derrota", 1)
        for s in m["segmentos"]:
            if s["modo"] == "corte":
                continue
            n = por_trecho(mp, jogo, cam, rec, s["a"], s["b"], s["vel"], "Green" if s["vel"] == 100 else "Blue")
            mapa.append((s["a"], s["b"], s["vel"], rec))
            rec += n
    usados = set()

    def marcar(t, cor, nome, nota, dur=1):
        for a, b, vel, q in mapa:
            if a <= t < b:
                fr = q - t0 + int((t - a) * FPS * 100 / vel)
                while fr in usados:
                    fr += 1
                usados.add(fr)
                return tl.AddMarker(fr, cor, nome, nota, max(1, dur))
        return False

    def dur_q(a, b):
        return int(sum(max(0.0, min(b, y) - max(a, x)) * FPS * 100 / v for x, y, v, _ in mapa))

    cont = {"luta": 0, "tirada": 0, "voz": 0, "short": 0, "fora": []}
    for f in sorted(T.glob("ritmo_j*.json")):
        for t, txt in json.loads(f.read_text(encoding="utf-8"))["lutas"]:
            cont["luta"] += bool(marcar(t - 2, "Red", "LUTA / MULTIKILL", txt))
    for t in picos:
        cont["luta"] += bool(marcar(t, "Red", "PICO DE VOZ", "volume do Bruno bem acima do normal (detetar_jogadas)"))
    for t, txt in M["tiradas"]:
        ok = marcar(hms(t) - 3, "Pink", "TIRADA", txt)
        cont["tirada"] += bool(ok)
        if not ok:
            cont["fora"].append(t)
    for t, txt in M["chat_de_voz"]:
        ok = marcar(hms(t) - 2, "Yellow", "CHAT DE VOZ / LOL NOVO", txt)
        cont["voz"] += bool(ok)
        if not ok:
            cont["fora"].append(t)
    for s in M["shorts"]:
        a, b = hms(s["trechos"][0][0]), hms(s["trechos"][-1][1])
        ok = marcar(a, "Purple", f"SHORT: {s['nome']}", s["arco"] + " · " + " + ".join(f"{x}–{y}" for x, y in s["trechos"]), dur_q(a, b))
        cont["short"] += bool(ok)
        if not ok:
            cont["fora"].append(s["nome"])
    print(f"DaVinci: live_18-11_longa · {(rec - t0) / FPS / 60:.1f} min · marcadores: {cont['luta']} lutas/picos, "
          f"{cont['tirada']} tiradas, {cont['voz']} chat de voz, {cont['short']} Shorts · fora da timeline (cortados): {cont['fora']}")
    pm.SaveProject()


def encaixar_palavras(a, b, ws):
    """Começo/fim do Short nunca no meio de uma palavra (respiro 0,3 s)."""
    for w0, w1, _ in ws:
        if w0 - 0.3 < a < w1:
            a = w0 - 0.3
        if w0 < b < w1 + 0.3:
            b = w1 + 0.3
    return a, b


def cmd_shorts():
    """Timeline 'shorts_candidatos': cada candidato em 100%, um atrás do outro, com marcador roxo (nome + arco)."""
    M = json.loads((T / "marcadores_18-11.json").read_text(encoding="utf-8"))
    ws = palavras()
    pm, proj, mp, jogo, cam = abrir_projeto()
    tl = timeline_nova(proj, mp, "shorts_candidatos_18-11")
    t0 = tl.GetStartFrame()
    rec = t0
    linhas = []
    for s in M["shorts"]:
        ini = rec
        tot = 0.0
        for x, y in s["trechos"]:
            a, b = encaixar_palavras(hms(x), hms(y), ws)
            rec += por_trecho(mp, jogo, cam, rec, a, b, 100, "Purple")
            tot += b - a
        tl.AddMarker(ini - t0, "Purple", s["nome"], s["arco"], max(1, rec - ini))
        rec += FPS                                   # 1 s de respiro entre candidatos
        linhas.append(f"  {s['nome']:22s} {tot:5.1f} s  {' + '.join(f'{x}–{y}' for x, y in s['trechos'])}")
    print("DaVinci: shorts_candidatos_18-11\n" + "\n".join(linhas))
    pm.SaveProject()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "mapa":
        cmd_mapa()
    elif sys.argv[1] == "davinci":
        cmd_davinci(int(sys.argv[2]) if len(sys.argv) > 2 else None)
    elif sys.argv[1] == "longa":
        cmd_longa()
    elif sys.argv[1] == "shorts":
        cmd_shorts()
