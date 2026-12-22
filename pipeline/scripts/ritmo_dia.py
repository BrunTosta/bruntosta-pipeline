"""Ritmo + marcadores + candidatos a Short para um DIA com várias gravações (19/11: "Sim por favor").
Mesmas regras de scripts/ritmo_live_18-11.py (diretrizes do Bruno de 19/11), que é reaproveitado sem mudar a lógica:
  100% em toda fala e em kill/luta/objetivo/torre · time lapse 300/400/500% só no silêncio · carregamento/lobby/tela cinza cortados.
Tudo em HORA DO RELÓGIO (hh:mm:ss de Lisboa) para cruzar gravações diferentes.

Uso:
  .venv\\Scripts\\python.exe -X utf8 scripts\\ritmo_dia.py 2026-11-19 roteiro   → trabalho/dia_<data>/roteiro.txt (falas + Riot)
  .venv\\Scripts\\python.exe -X utf8 scripts\\ritmo_dia.py 2026-11-19 mapa      → ritmo_jN.json em cada projeto
  .venv\\Scripts\\python.exe -X utf8 scripts\\ritmo_dia.py 2026-11-19 longa     → DaVinci BrunTosta_<data>: timeline longa marcada
  .venv\\Scripts\\python.exe -X utf8 scripts\\ritmo_dia.py 2026-11-19 shorts    → DaVinci: timeline com os candidatos a Short
Marcadores: trabalho/dia_<data>/marcadores.json (escrito pelo Claude depois de ler o roteiro). Nada é renderizado nem publicado.
"""
import glob
import importlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
rl = importlib.import_module("ritmo_live_18-11")

DATA = sys.argv[1]
DIA = RAIZ / "trabalho" / f"dia_{DATA}"
DIA.mkdir(parents=True, exist_ok=True)
PRIVADO_DIA = {}          # {projeto: [(a, b), ...]} — preenchido depois de ler o roteiro (regra 3)
FPS = rl.FPS
# recorte só do rosto por gravação (o Bruno muda de lugar na cadeira; o sofá fica sempre fora)
CAM_ROSTO = {"2026-11-19_16-20-25": (680, 160, 720, 720), "2026-11-19_17-12-17": (680, 160, 720, 720),
             "2026-11-19_17-46-08": (680, 160, 720, 720), "2026-11-19_18-45-35": (780, 260, 720, 720)}


def achar_cam(p):
    """A webcam às vezes começa 1 s depois do jogo (CAM_..._16-20-26 para 16-20-25): pega a de horário mais próximo."""
    g0 = datetime.strptime(p, "%Y-%m-%d_%H-%M-%S")
    cands = [(abs((datetime.strptime(f.stem[4:], "%Y-%m-%d_%H-%M-%S") - g0).total_seconds()), f)
             for f in (RAIZ / "entrada").glob(f"CAM_{p[:10]}_*.mp4")]
    return min(cands)[1]


def projetos():
    out = []
    for f in sorted((RAIZ / "trabalho").glob(f"{DATA}_*/riot_j1.json")):
        p = f.parent.name
        rec = RAIZ / "entrada" / (p.replace("_", " ", 1) + ".mp4")
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(rec)],
                                   capture_output=True, text=True).stdout)
        g0 = datetime.strptime(p, "%Y-%m-%d_%H-%M-%S").replace(tzinfo=timezone.utc).timestamp()   # Lisboa = UTC em novembro
        out.append({"p": p, "rec": rec, "cam": achar_cam(p), "dur": dur, "g0": g0})
    return out


def usar(pr):
    rl.PROJ, rl.T, rl.REC, rl.CAM, rl.DUR = pr["p"], RAIZ / "trabalho" / pr["p"], pr["rec"], pr["cam"], pr["dur"]
    rl.PRIVADO = PRIVADO_DIA.get(pr["p"], [])
    rl.CAM_ROSTO_LIVE = CAM_ROSTO.get(pr["p"], (680, 160, 720, 720))
    atraso = (datetime.strptime(pr["cam"].stem[4:], "%Y-%m-%d_%H-%M-%S") - datetime.strptime(pr["p"], "%Y-%m-%d_%H-%M-%S")).total_seconds()
    rl.CAM_OFF_FR = -6 - int(round(atraso * FPS))      # webcam que começou depois: puxa o ponto de entrada pra trás


def relogio(pr, t):
    return datetime.fromtimestamp(pr["g0"] + t, timezone.utc).strftime("%H:%M:%S")


def de_relogio(s, prs):
    h, m, x = (float(v) for v in s.split(":"))
    ep = datetime.strptime(DATA, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp() + h * 3600 + m * 60 + x
    for pr in prs:
        if pr["g0"] <= ep <= pr["g0"] + pr["dur"]:
            return pr, ep - pr["g0"]
    return None, None


def logs_do_dia():
    L = []
    for f in sorted(glob.glob(str(RAIZ / "entrada" / f"ai_voice_log_{DATA.replace('-', '')}_*.json"))) + [str(RAIZ / "entrada" / "ai_voice_log.json")]:
        try:
            L += json.loads(Path(f).read_text(encoding="utf-8"))
        except Exception:
            pass
    vistos, U = set(), []
    for e in sorted(L, key=lambda e: e["wall_epoch"]):
        k = (round(e["wall_epoch"], 1), e["text"])
        if k not in vistos:
            vistos.add(k)
            U.append(e)
    return U


def falas_por_projeto(prs):
    U = logs_do_dia()
    for pr in prs:
        F = [dict(t=round(e["wall_epoch"] - pr["g0"], 1), s=e["speaker"], x=e["text"], g=e.get("game_time"))
             for e in U if pr["g0"] - 120 <= e["wall_epoch"] <= pr["g0"] + pr["dur"] + 60]
        (RAIZ / "trabalho" / pr["p"] / "falas_log.json").write_text(json.dumps(F, ensure_ascii=False, indent=0), encoding="utf-8")


def cmd_roteiro():
    prs = projetos()
    falas_por_projeto(prs)
    SP = {"Bruno": "B", "AI": "R", "GOMES": "G", "YOUTUBE": "chat", "CHAT": "chat"}
    linhas = []
    for pr in prs:
        usar(pr)
        F = json.loads((rl.T / "falas_log.json").read_text(encoding="utf-8"))
        for n, r, ex in rl.jogos():
            off = rl.offset_log(r)
            a, b = max(0, off - 75), min(pr["dur"], off + r["duracao_s"] + 45)
            ev = [(off + k["t"], "E", f"KILL {k['vitima']}") for k in r["kills"] if "vitima" in k]
            ev += [(off + k["t"], "E", f"MULTI x{k['multikill']}") for k in r["kills"] if k.get("multikill")]
            ev += [(off + k["t"], "E", f"MORREU p/ {k['assassino']}") for k in r["mortes"]]
            ks = sorted(off + k["t"] for k in ex["placar_kills"])
            i = 0
            while i < len(ks):
                j = i
                while j + 1 < len(ks) and ks[j + 1] - ks[j] < 12:
                    j += 1
                if j - i >= 2:
                    ev.append((ks[i], "E", f"LUTA {j - i + 1} kills"))
                i = j + 1
            ev += [(off, "E", "INÍCIO"), (off + r["duracao_s"], "E", "NEXUS " + ("VITÓRIA" if r["vitoria"] else "DERROTA"))]
            L = [(e["t"], SP[e["s"]], e["x"]) for e in F if a <= e["t"] <= b and e["s"] in SP and not e["x"].startswith("Ideia de fala")]
            linhas.append(f"\n=== {pr['p']} · partida {n} · {r['campeao']} {r['kda']} {'V' if r['vitoria'] else 'D'} "
                          f"(gravação cobre {relogio(pr, a)}–{relogio(pr, b)})")
            for t, s, x in sorted(L + [e for e in ev if a <= e[0] <= b]):
                linhas.append(f"{relogio(pr, t)} {s} {x[:105]}".replace("\n", " "))
    (DIA / "roteiro.txt").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(DIA / "roteiro.txt", len(linhas), "linhas")


def cmd_mapa():
    for pr in projetos():
        usar(pr)
        ws = rl.palavras()
        sin = np.load(rl.T / "sinais.npz")
        for n, r, ex in rl.jogos():
            m = rl.mapa_jogo(n, r, ex, ws, sin)
            tot = {k: sum(s["b"] - s["a"] for s in m["segmentos"] if s["modo"] == k) for k in ("normal", "lapso", "corte")}
            print(f"{pr['p']} j{n} {m['campeao']} {m['kda']} · bruto {m['bruto_s']/60:.1f} → {m['saida_s']/60:.1f} min · "
                  f"100% {tot['normal']/60:.1f} · lapso {tot['lapso']/60:.1f} · corte {tot['corte']/60:.1f}")


def abrir(prs):
    r = rl.resolve()
    pm = r.GetProjectManager()
    nome = f"BrunTosta_{DATA[8:]}-{DATA[5:7]}"
    proj = pm.LoadProject(nome) or pm.CreateProject(nome)
    for k, v in (("timelineFrameRate", str(FPS)), ("timelinePlaybackFrameRate", str(FPS)),
                 ("timelineResolutionWidth", "1920"), ("timelineResolutionHeight", "1080")):
        proj.SetSetting(k, v)
    mp = proj.GetMediaPool()
    itens = {c.GetClipProperty("File Name"): c for c in mp.GetRootFolder().GetClipList()}
    novos = [str(x) for pr in prs for x in (pr["rec"], pr["cam"]) if x.name not in itens]
    if novos:
        for c in mp.ImportMedia(novos) or []:
            itens[c.GetClipProperty("File Name")] = c
    return pm, proj, mp, itens


def cmd_longa():
    prs = projetos()
    M = json.loads((DIA / "marcadores.json").read_text(encoding="utf-8"))
    pm, proj, mp, itens = abrir(prs)
    tl = rl.timeline_nova(proj, mp, f"dia_{DATA}_longa")
    t0 = tl.GetStartFrame()
    rec, mapa = t0, []
    for pr in prs:
        usar(pr)
        for f in sorted(rl.T.glob("ritmo_j*.json")):
            m = json.loads(f.read_text(encoding="utf-8"))
            tl.AddMarker(rec - t0, "Lavender", f"{m['campeao']} {m['kda']} ({'V' if m['vitoria'] else 'D'})", pr["p"], 1)
            for s in m["segmentos"]:
                if s["modo"] == "corte":
                    continue
                n = rl.por_trecho(mp, itens[pr["rec"].name], itens[pr["cam"].name], rec, s["a"], s["b"], s["vel"],
                                  "Green" if s["vel"] == 100 else "Blue")
                mapa.append((pr["p"], s["a"], s["b"], s["vel"], rec))
                rec += n
    usados = set()

    def marcar(relo, cor, nome, nota, dur_s=0.0, recuo=0.0):
        pr, t = de_relogio(relo, prs)
        if pr is None:
            return False
        t -= recuo
        for p, a, b, vel, q in mapa:
            if p == pr["p"] and a <= t < b:
                fr = q - t0 + int((t - a) * FPS * 100 / vel)
                while fr in usados:
                    fr += 1
                usados.add(fr)
                return tl.AddMarker(fr, cor, nome, nota, max(1, int(dur_s * FPS)))
        return False

    cont = {"luta": 0, "tirada": 0, "tema": 0, "short": 0, "fora": []}
    for pr in prs:
        usar(pr)
        for f in sorted(rl.T.glob("ritmo_j*.json")):
            for t, txt in json.loads(f.read_text(encoding="utf-8"))["lutas"]:
                cont["luta"] += bool(marcar(relogio(pr, t), "Red", "LUTA / MULTIKILL", txt, recuo=2))
        mom = rl.T / "momentos.json"
        if mom.exists():
            for mm in json.loads(mom.read_text(encoding="utf-8"))["momentos"]:
                cont["luta"] += bool(marcar(relogio(pr, mm["pico_s"]), "Red", "PICO DE VOZ", "volume do Bruno bem acima do normal"))
    for chave, cor, rot in (("tiradas", "Pink", "TIRADA"), ("temas", "Yellow", "TEMA")):
        for relo, txt in M.get(chave, []):
            ok = marcar(relo, cor, rot, txt, recuo=3)
            cont["tirada" if chave == "tiradas" else "tema"] += bool(ok)
            if not ok:
                cont["fora"].append(relo)
    for s in M["shorts"]:
        ok = marcar(s["trechos"][0][0], "Purple", f"SHORT: {s['nome']}", s["arco"] + " · " + " + ".join(f"{x}–{y}" for x, y in s["trechos"]),
                    dur_s=sum(sum(float(v) * k for v, k in zip(y.split(":"), (3600, 60, 1))) - sum(float(v) * k for v, k in zip(x.split(":"), (3600, 60, 1)))
                              for x, y in s["trechos"]))
        cont["short"] += bool(ok)
        if not ok:
            cont["fora"].append(s["nome"])
    print(f"DaVinci: dia_{DATA}_longa · {(rec - t0) / FPS / 60:.1f} min · {cont['luta']} lutas/picos · {cont['tirada']} tiradas · "
          f"{cont['tema']} temas · {cont['short']} Shorts · fora (cortados): {cont['fora']}")
    pm.SaveProject()


def cmd_shorts():
    prs = projetos()
    M = json.loads((DIA / "marcadores.json").read_text(encoding="utf-8"))
    pm, proj, mp, itens = abrir(prs)
    tl = rl.timeline_nova(proj, mp, f"dia_{DATA}_shorts")
    t0 = tl.GetStartFrame()
    rec = t0
    for s in M["shorts"]:
        ini, tot = rec, 0.0
        for x, y in s["trechos"]:
            pr, a = de_relogio(x, prs)
            _, b = de_relogio(y, prs)
            usar(pr)
            a, b = rl.encaixar_palavras(a, b, rl.palavras())
            rec += rl.por_trecho(mp, itens[pr["rec"].name], itens[pr["cam"].name], rec, a, b, 100, "Purple")
            tot += b - a
        tl.AddMarker(ini - t0, "Purple", s["nome"], s["arco"], max(1, rec - ini))
        rec += FPS
        print(f"  {s['nome']:24s} {tot:5.1f} s  {' + '.join(f'{x}–{y}' for x, y in s['trechos'])}")
    pm.SaveProject()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    {"roteiro": cmd_roteiro, "mapa": cmd_mapa, "longa": cmd_longa, "shorts": cmd_shorts}[sys.argv[2]]()
