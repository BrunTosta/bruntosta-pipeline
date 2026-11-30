"""LONGO da partida de 30/11 01:49 (Veigar mid 6/4/3, vitória por rendição aos 15:50, double kill na luta do dragão).
Produção própria (como as de 24/11), porque esta gravação não tem arquivo CAM, nem Rita/Gomes, nem trilha licenciada
restaurada depois da formatação (a Biblioteca de Áudio do YouTube precisa ser baixada de novo):
  - fala do Bruno a 100% e inteira; time lapse 500% só no silêncio; tela cinza (morto) e carregamento cortados;
  - abertura fria com o double kill; cartão RUNAS no começo e FIM DE PARTIDA no fim (os 2 aprovados em 26/11);
  - webcam embutida só com fundo levemente desfocado (Bruno 27/11), sem recorte;
  - chips só com dados oficiais (cliente do LoL / riot_lcu.py) nos tempos lidos no HUD (kda.json);
  - termina no banner VITÓRIA (pós-jogo tem nicks + lista de amigos: nunca entra);
  - sem música: só som do jogo, voz do Bruno e efeitos sintetizados próprios (sons.py).
Uso: .venv\\Scripts\\python.exe -X utf8 trabalho\\producao_2026-11-30\\longo.py  → saida/producao_2026-11-30/<NOME>.mp4 (MASTER)"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

AQUI = Path(__file__).parent
RAIZ = AQUI.parents[1]
PROJ = RAIZ / "trabalho" / "2026-11-30_01-49-46"
REC = RAIZ / "entrada" / "2026-11-30 01-49-46.mp4"
OUT = RAIZ / "saida" / "producao_2026-11-30"
TMP = AQUI / "longo"
sys.path.insert(0, str(RAIZ / "trabalho" / "amostras_2026-11-24" / "cartoes_animados"))
import sons  # noqa: E402
sys.path.insert(0, str(Path(__file__).parent))
import normaliza  # noqa: E402  (efeitos sintetizados, sem terceiros)

NOME = "longo_veigar_mid_double_dragao"
FPS, SR = 60, 48000
CAM = (1263, 914, 294, 166)            # webcam embutida (medida no quadro de 40 s; altura par: o alphamerge recusa ímpar)
ROSTO = (122, 86)                    # centro do rosto dentro dela
SIGMA = 6
RIOT_TELA = 56.9                       # tela = tempo da Riot (cliente) + 56,9 s (kills da Riot x kills no HUD)

# (a, b, vel, capítulo) em segundos da gravação. "CARTAO:x" = cartão animado.
EDL = [
    (845.0, 858.0, 100, None),                     # abertura fria: luta do dragão, double kill, dragão
    (864.3, 872.4, 100, None),                     # "Que isso, hein, Bruno? / É o que o Gomes diria."
    ("CARTAO:runas", None, None, None),
    (64.0, 76.0, 100, "O COMEÇO"),                 # "Olha ele, todo empolgado, no mid lane."
    (76.0, 130.0, 1350, "A ROTA CONTRA\\NA SYNDRA"),   # 30/11, decisão 4 do Bruno: lapso de 10,8 s -> 4,0 s
    (346.0, 361.0, 100, None),                     # assist no Pyke + morte pro Pyke (corta antes da tela cinza)
    (400.0, 480.0, 500, None),                     # dragão do oceano pro time (440,4 na tela)
    (480.0, 496.5, 100, None),                     # morte pra Syndra
    (497.0, 555.0, 500, None),
    (555.0, 574.5, 100, None),                     # kill no Pyke e morte pro Nasus na mesma troca
    (630.0, 656.0, 100, None),                     # assist + kill no Aatrox
    (656.0, 700.0, 500, None),
    (728.0, 745.5, 100, None),                     # morte pro Pyke
    (746.0, 835.0, 500, "A LUTA\\NDO DRAGÃO"),
    (835.0, 872.4, 100, None),                     # luta do dragão completa + falas
    (872.4, 950.0, 500, None),
    (950.0, 1011.9, 100, "O FINAL"),               # luta final, nexus, banner VITÓRIA (termina antes do pós-jogo)
    ("CARTAO:fim", None, None, None),
]
GANCHO = "DOUBLE KILL NA LUTA DO DRAGÃO"
ENQUETE = ("VEIGAR É MAIS FORTE NO…", ["A  MID", "B  BOT"])
CONGELA = 4.3                                       # quadro do cartão FIM que fica parado sob a enquete
SEGURA = 6.0

# Música de fundo dos time-lapses (30/11): só faixas da Biblioteca de Áudio do YouTube com licença registrada em
# assets/music/LICENCAS.md. Só no longo (YouTube); a licença não cobre o TikTok.
MUSICA_DIR = RAIZ / "assets" / "music" / "biblioteca_2026-11-11"
MUSICAS = [MUSICA_DIR / n for n in ("acao_Like_That__Anno_Domini_Beats.mp3", "acao_Getaway_Powder__DJ_Freedem.mp3",
                                     "acao_Drop__Anno_Domini_Beats.mp3")]
MUSICA_GANHO = 0.30
USADAS, POS, _CACHE = [], {}, {}


def musica(p):
    if p not in _CACHE:
        b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                           capture_output=True, check=True).stdout
        _CACHE[p] = np.frombuffer(b, "<f4").reshape(-1, 2)
    return _CACHE[p]


def run(*a, cwd=None):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *map(str, a)], check=True, cwd=cwd)


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True).stdout)


def mascara():
    m = TMP / "mascara_cam.png"
    w, h = CAM[2], CAM[3]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - ROSTO[0]) / 64.0) ** 2 + ((yy - ROSTO[1]) / 84.0) ** 2)
    a = np.clip((d - 1.0) / 0.9, 0, 1)
    Image.fromarray((a * 255).astype("uint8")).filter(ImageFilter.GaussianBlur(5)).save(m)
    return m


def nv(dest, extra=()):
    return [*extra, "-c:v", "h264_nvenc", "-preset", "p5", "-cq", "16", "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", str(FPS), dest]


def video_trechos(mask):
    pasta = TMP / "trechos"
    pasta.mkdir(parents=True, exist_ok=True)
    x, y, w, h = CAM
    itens, t_out = [], 0.0
    for i, (a, b, vel, cap) in enumerate(EDL):
        dest = pasta / f"t{i:02d}.mp4"
        pronto = dest.exists() and dest.stat().st_size > 0      # trecho já renderizado (sem --refazer) é reaproveitado
        if isinstance(a, str):
            if pronto:
                d = dur(dest)
                itens.append({"tipo": "cartao", "nome": a.split(":")[1], "out": t_out, "dur": d, "arq": dest})
                t_out += d
                continue
            nome = a.split(":")[1]
            src = AQUI / f"{nome}.mp4"
            if nome == "fim":   # cartão até CONGELA, depois quadro parado sob a enquete e fade
                f = (f"[0:v]trim=0:{CONGELA},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={SEGURA},"
                     f"fade=t=out:st={CONGELA + SEGURA - 0.6}:d=0.6,format=yuv420p[v]")
                run("-i", src, "-filter_complex", f, "-map", "[v]", *nv(dest))
            else:
                run("-i", src, "-vf", "format=yuv420p", *nv(dest))
            d = dur(dest)
            itens.append({"tipo": "cartao", "nome": nome, "out": t_out, "dur": d, "arq": dest})
            t_out += d
            continue
        k = 100.0 / vel
        n = int(round((b - a) * FPS * k))
        f = (f"[0:v]setpts=(PTS-STARTPTS)*{k:.6f},fps={FPS},split[o][c];"
             f"[c]crop={w}:{h}:{x}:{y},gblur=sigma={SIGMA},format=rgba[bl];[1:v]format=gray,scale={w}:{h}[m];[bl][m]alphamerge[bm];"
             f"[o][bm]overlay={x}:{y}:shortest=1,format=yuv420p[v]")
        if not pronto:
            run("-ss", f"{a:.3f}", "-t", f"{b - a + 0.5:.3f}", "-i", REC, "-loop", "1", "-i", mask, "-an", "-filter_complex", f,
                "-map", "[v]", "-frames:v", n, *nv(dest))
        itens.append({"tipo": "jogo", "a": a, "b": b, "vel": vel, "cap": cap, "out": t_out, "dur": n / FPS, "arq": dest})
        t_out += n / FPS
    (TMP / "trechos.txt").write_text("".join(f"file '{it['arq'].as_posix()}'\n" for it in itens), encoding="utf-8")
    run("-f", "concat", "-safe", "0", "-i", TMP / "trechos.txt", "-c", "copy", TMP / "video_bruto.mp4")
    return itens, t_out


def audio(itens, total):
    def faixa(k):
        b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(REC), "-map", f"0:a:{k}", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"],
                           capture_output=True, check=True).stdout
        return np.frombuffer(b, "<f4").reshape(-1, 2)
    jogo, mic = faixa(0), faixa(1)
    falas = json.loads((PROJ / "transcricao_medium.json").read_text(encoding="utf-8"))["segmentos"]
    # voz do Bruno: só nas janelas das falas, com ganho até pico ~ -6 dBFS (ele falou baixinho)
    voz = np.zeros_like(mic)
    for s in falas:
        i0, i1 = int((s["inicio"] - 0.25) * SR), int((s["fim"] + 0.3) * SR)
        seg = mic[i0:i1].copy()
        g = min(30.0, 0.5 / max(1e-4, np.abs(seg).max()))
        env = np.ones(len(seg))
        r = int(0.08 * SR)
        env[:r], env[-r:] = np.linspace(0, 1, r), np.linspace(1, 0, r)
        voz[i0:i1] += seg * g * env[:, None]
    n = int(total * SR) + SR
    mix = np.zeros((n, 2), np.float32)
    fx = sons.FX
    for it in itens:
        o = int(it["out"] * SR)
        if it["tipo"] == "cartao":
            cfg = json.loads((AQUI / it["nome"] / "sons.json").read_text(encoding="utf-8"))
            for kk, ts in cfg["sons"].items():
                for t in ts:
                    if it["nome"] == "fim" and t > CONGELA:
                        continue
                    s = fx[kk]() * 2.2
                    i = o + int(t * SR)
                    mix[i:i + len(s)] += np.stack([s, s], 1)[:n - i]
            if it["nome"] == "fim":   # enquete: pop na entrada de cada opção
                for t in (CONGELA + 0.3, CONGELA + 0.9, CONGELA + 1.3):
                    s = fx["pops"]() * 2.2
                    i = o + int(t * SR)
                    mix[i:i + len(s)] += np.stack([s, s], 1)[:n - i]
            continue
        a, b, vel = it["a"], it["b"], it["vel"]
        m = int(it["dur"] * SR)
        if vel == 100:
            # jogo abaixa um pouco embaixo da voz (ducking simples; média móvel de 0,25 s por soma acumulada)
            vz = (np.abs(voz[int(a * SR):int(a * SR) + m]).max(1) > 0.02).astype(float)
            w = int(0.25 * SR)
            cs = np.concatenate([[0.0], np.cumsum(vz)])
            idx = np.arange(len(vz))
            duck = (cs[np.minimum(idx + w // 2, len(vz))] - cs[np.maximum(idx - w // 2, 0)]) / w
            seg = jogo[int(a * SR):int(a * SR) + m] * (0.9 - 0.45 * np.clip(duck, 0, 1))[:, None] + voz[int(a * SR):int(a * SR) + m]
        else:   # time lapse: jogo mudo, música de fundo, whoosh na entrada e na saída, tique leve marcando o avanço
            seg = np.zeros((m, 2), np.float32)
            # 30/11 (Bruno: "time-lapse com uma musiquinha de fundo correndo"): faixas da Biblioteca de Áudio do YouTube
            # (assets/music/biblioteca_2026-11-11, LICENCAS.md), uma por lapso em rodízio, retomando de onde parou.
            faixa_m = MUSICAS[len(USADAS) % len(MUSICAS)]
            USADAS.append({"faixa": faixa_m.name, "out": it["out"], "dur": it["dur"]})
            trilha = musica(faixa_m)
            pos = POS.get(faixa_m.name, int(8 * SR))           # pula a introdução
            tr = trilha[pos:pos + m]
            if len(tr) < m:
                tr = np.concatenate([tr, trilha[:m - len(tr)]])
            POS[faixa_m.name] = (pos + m) % len(trilha)
            env = np.ones(m, np.float32)
            fi, fo = int(0.35 * SR), int(0.6 * SR)
            env[:fi], env[-fo:] = np.linspace(0, 1, fi), np.linspace(1, 0, fo)
            seg += tr * (MUSICA_GANHO * env)[:, None]
            for t, kk, g in [(0.0, "whoosh", 1.6), (max(0, it["dur"] - 0.55), "whoosh", 1.2)]:
                s = fx[kk]() * g
                i = int(t * SR)
                seg[i:i + len(s)] += np.stack([s, s], 1)[:m - i]
            for t in np.arange(0.6, it["dur"] - 0.6, 0.5):
                s = fx["ticks"]() * 0.5
                i = int(t * SR)
                seg[i:i + len(s)] += np.stack([s, s], 1)[:m - i]
        r = int(0.03 * SR)
        seg = seg.copy()
        seg[:r] *= np.linspace(0, 1, r)[:, None]
        seg[-r:] *= np.linspace(1, 0, r)[:, None]
        mix[o:o + len(seg)] += seg[:n - o]
    wav = TMP / "mix.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-t", f"{total:.3f}", str(wav)],
                   input=np.clip(mix, -1, 1).astype("<f4").tobytes(), check=True)
    return wav


def hhmmss(t):
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def rec_para_out(itens, t, so_100=True):
    for it in itens:
        if it["tipo"] == "jogo" and it["a"] <= t <= it["b"] and (it["vel"] == 100 or not so_100):
            return it["out"] + (t - it["a"]) * 100.0 / it["vel"]
    return None


def legendas(itens, total):
    r = json.loads((PROJ / "riot_j1.json").read_text(encoding="utf-8"))
    ex = json.loads((PROJ / "riot_extra_j1.json").read_text(encoding="utf-8"))
    kda = json.loads((PROJ / "kda.json").read_text(encoding="utf-8"))
    falas = json.loads((PROJ / "transcricao_medium.json").read_text(encoding="utf-8"))["segmentos"]

    def placar(t_tela):
        p = [x for x in ex["placar_kills"] if x["t"] + RIOT_TELA <= t_tela + 0.5]
        return f"{p[-1]['meu_time']} x {p[-1]['inimigo']}" if p else "0 x 0"

    NOMES = {"MissFortune": "MISS FORTUNE", "DrMundo": "DR. MUNDO", "MonkeyKing": "WUKONG"}
    FEM = {"Syndra", "Nidalee", "MissFortune", "Rell", "Ahri", "Akali", "Ashe", "Caitlyn", "Jinx", "Lux", "Leona", "Morgana",
           "Katarina", "Kaisa", "Tristana", "Vayne", "Seraphine", "Sona", "Soraka", "Zyra", "Mel", "Evelynn", "Nami", "Janna"}

    def nm(c):
        return NOMES.get(c, c.upper())

    def no(c, m="NO", f="NA"):
        return f"{f if c in FEM else m} {nm(c)}"

    ev = []   # (tempo na tela da gravação, texto, estilo)
    for t, k in zip(kda["kills"], r["kills"]):
        ev.append((t, f"KILL {no(k['vitima'])}  ·  PLACAR {placar(t)}", "Kill"))
    for mk in kda["multikills"]:
        ev.append((mk["fim_s"] + 0.2, "DOUBLE KILL", "Grande"))
    for t, k in zip(kda["mortes"], r["mortes"]):
        ev.append((t + 0.4, f"MORTE {no(k['assassino'], 'PRO', 'PRA')}", "Morte"))
    for t, k in zip(kda["assists"], r["assists"]):
        ev.append((t - 0.6, f"ASSISTÊNCIA · {nm(k['assassino'])} {no(k['vitima'])}", "Assist"))
    nomes = {"WATER_DRAGON": "DRAGÃO DO OCEANO", "EARTH_DRAGON": "DRAGÃO DA MONTANHA", "FIRE_DRAGON": "DRAGÃO INFERNAL",
             "AIR_DRAGON": "DRAGÃO DAS NUVENS", "CHEMTECH_DRAGON": "DRAGÃO QUIMTEC", "HEXTECH_DRAGON": "DRAGÃO HEXTEC"}
    for mo in r["monstros"]:
        if mo["monstro"] in nomes:
            ev.append((mo["t"] + RIOT_TELA, f"{nomes[mo['monstro']]} {'PRO NOSSO TIME' if mo['nossa'] else 'PRO TIME DELES'}", "Obj"))
    for es in r["estruturas"]:
        rota = {"TOP_LANE": "TOP", "MID_LANE": "MID", "BOT_LANE": "BOT"}.get(es["rota"], "")
        ev.append((es["t"] + RIOT_TELA, f"TORRE DO {rota} {'PERDIDA' if es['perdemos'] else 'DERRUBADA'}", "Obj"))

    cab = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Gancho,Bahnschrift,92,&H0066D1FF,&H00FFFFFF,&H00140C1E,&H96000000,1,0,0,0,100,100,1,0,1,7,3,8,60,60,70,1
Style: Cap,Bahnschrift,58,&H00FFFFFF,&H00FFFFFF,&H00140C1E,&H96000000,1,0,0,0,100,100,2,0,1,6,2,7,64,64,64,1
Style: Kill,Bahnschrift,44,&H0066D1FF,&H00FFFFFF,&H64140C1E,&H64140C1E,1,0,0,0,100,100,1,0,3,10,0,8,60,60,200,1
Style: Morte,Bahnschrift,40,&H008080FF,&H00FFFFFF,&H64140C1E,&H64140C1E,1,0,0,0,100,100,1,0,3,10,0,8,60,60,200,1
Style: Assist,Bahnschrift,36,&H00FFF0E0,&H00FFFFFF,&H64140C1E,&H64140C1E,1,0,0,0,100,100,1,0,3,9,0,8,60,60,262,1
Style: Obj,Bahnschrift,36,&H00FFD7A9,&H00FFFFFF,&H64140C1E,&H64140C1E,1,0,0,0,100,100,1,0,3,9,0,8,60,60,262,1
Style: Grande,Bahnschrift,120,&H0066D1FF,&H00FFFFFF,&H00140C1E,&H96000000,1,0,0,0,100,100,2,0,1,9,4,5,60,60,0,1
Style: Fala,Bahnschrift,54,&H00FFFFFF,&H00FFFFFF,&H00140C1E,&H96000000,1,0,0,0,100,100,0,0,1,6,2,2,200,200,190,1
Style: Lapso,Bahnschrift,38,&H00FFFFFF,&H00FFFFFF,&H64140C1E,&H64140C1E,1,0,0,0,100,100,2,0,3,9,0,9,60,60,60,1
Style: Enq,Bahnschrift,64,&H00FFFFFF,&H00FFFFFF,&H00140C1E,&H96000000,1,0,0,0,100,100,1,0,1,7,3,2,60,60,120,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    L = []

    def add(t0, t1, est, txt, lay=0):
        if t0 is None:
            return
        L.append(f"Dialogue: {lay},{hhmmss(max(0, t0))},{hhmmss(min(total, t1))},{est},,0,0,0,,{txt}")

    abertura = itens[0]
    add(0.15, abertura["dur"] + itens[1]["dur"] - 0.2, "Gancho", "{\\fad(200,250)}" + GANCHO)
    usados = set()
    for t, txt, est in sorted(ev):
        for it in itens:
            if it["tipo"] == "jogo" and it["vel"] == 100 and it["a"] <= t <= it["b"]:
                o = it["out"] + t - it["a"]
                if (round(o, 1), est) in usados:
                    continue
                usados.add((round(o, 1), est))
                d = 1.6 if est == "Grande" else 3.0
                fx = "{\\fad(120,200)\\t(0,180,\\fscx112\\fscy112)\\t(180,360,\\fscx100\\fscy100)}" if est == "Grande" else "{\\fad(150,250)}"
                add(o, o + d, est, fx + txt, 2 if est == "Grande" else 1)
    for it in itens:
        if it["tipo"] != "jogo":
            continue
        if it["cap"]:
            add(it["out"] + 0.1, it["out"] + 3.2, "Cap", "{\\fad(200,300)}" + it["cap"])
        if it["vel"] > 100:
            mid = (it["a"] + it["b"]) / 2 - RIOT_TELA
            om = min(ex["ouro_por_min"], key=lambda o: abs(o["min"] * 60 - mid))
            mm, ss = divmod(int(it["b"] - it["a"]), 60)
            sinal = ("EMPATADO" if abs(om["diff"]) < 150 else f"+{om['diff'] / 1000:.1f}K".replace(".", ",") if om["diff"] > 0 else f"{om['diff'] / 1000:.1f}K".replace(".", ","))
            add(it["out"] + 0.2, it["out"] + it["dur"] - 0.2, "Lapso",
                "{\\fad(150,150)}▶▶ " + f"{it['vel'] / 100:g}".replace(".", ",") + "x  ·  "
                + (f"{mm} MIN EM {round(it['dur'])} S" if mm else f"{ss} S EM {round(it['dur'])} S")
                + f"\\NOURO DO TIME AOS {int(om['min'])} MIN: {sinal}")
    for s in falas:
        texto = s["texto"].strip()
        for it in itens:
            if it["tipo"] == "jogo" and it["vel"] == 100 and it["a"] - 0.2 <= s["inicio"] and s["fim"] <= it["b"] + 0.3:
                o0 = it["out"] + s["inicio"] - it["a"]
                add(o0, o0 + (s["fim"] - s["inicio"]) + 0.4, "Fala", "{\\fad(80,120)}“" + texto + "”", 1)
    f = itens[-1]
    q, ops = ENQUETE
    t0, t1 = f["out"] + CONGELA, f["out"] + f["dur"] - 0.5
    # painel escuro sobre a metade de baixo do quadro parado (a build já apareceu nos 4,3 s do cartão)
    add(t0, t1, "Enq", "{\\fad(250,300)\\an7\\pos(0,560)\\bord0\\shad0\\1c&H0D0607&\\1a&H28&\\p1}m 0 0 l 1920 0 l 1920 520 l 0 520{\\p0}", 3)
    add(t0 + 0.1, t1, "Enq", "{\\fad(200,300)\\an5\\pos(960,680)\\c&H0066D1FF&}" + q, 4)
    for j, o in enumerate(ops):
        add(t0 + 0.7 + j * 0.4, t1, "Enq", "{\\fad(200,300)\\an5\\pos(" + str(700 + j * 520) + ",820)}" + o, 4)
    add(t0 + 1.4, t1, "Lapso", "{\\fad(200,300)\\an5\\pos(960,950)}COMENTA A SUA AÍ EMBAIXO", 4)
    ass = TMP / "legendas.ass"
    ass.write_text(cab + "\n".join(L) + "\n", encoding="utf-8")
    return ass


def main():
    if TMP.exists() and "--refazer" in sys.argv:
        shutil.rmtree(TMP)
    TMP.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (TMP / "fonts").mkdir(exist_ok=True)
    shutil.copy("C:/Windows/Fonts/bahnschrift.ttf", TMP / "fonts" / "bahnschrift.ttf")
    itens, total = video_trechos(mascara())
    print(f"vídeo: {len(itens)} trechos, {total:.1f} s")
    wav = audio(itens, total)
    ass = legendas(itens, total)
    final = OUT / f"{NOME}.mp4"
    # MASTER (regra 10): 1080p60, ~20 Mbps, áudio normalizado a -14 LUFS / -1,5 dBTP
    run("-i", "video_bruto.mp4", "-i", "mix.wav", "-filter_complex",
        "[0:v]subtitles=legendas.ass:fontsdir=fonts[v];[1:a]" + normaliza.filtro(TMP / "mix.wav") + "[a]",
        "-map", "[v]", "-map", "[a]", "-c:v", "h264_nvenc", "-preset", "p6", "-profile:v", "high", "-rc", "vbr", "-b:v", "20M",
        "-maxrate", "30M", "-bufsize", "40M", "-pix_fmt", "yuv420p", "-r", str(FPS), "-g", str(FPS * 2),
        "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", final, cwd=TMP)
    roteiro = [{k: (str(v) if isinstance(v, Path) else v) for k, v in it.items()} for it in itens]
    (TMP / "roteiro.json").write_text(json.dumps({"total": total, "trechos": roteiro, "musica_lapsos": USADAS},
                                                 ensure_ascii=False, indent=1), encoding="utf-8")
    print(final, f"{dur(final):.1f} s")


if __name__ == "__main__":
    main()
