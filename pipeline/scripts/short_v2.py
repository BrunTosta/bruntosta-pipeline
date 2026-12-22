"""Short v2 (09/11) — Arquitetura v2 do CLAUDE.md. SOMA ao pipeline: não mexe no editar.py nem no short_dinamico.py
(reaproveita deles o rastreamento, as legendas karaokê e o kit).

O que muda em relação aos Shorts antigos:
- Layout 62/38: jogo em cima (1080x1190, recortado no campeão, que a câmara segue pela barra de vida verde —
  mediana + média do short_dinamico e uma média móvel exponencial por cima), webcam em baixo (1080x730).
- Corte pelos eventos (sem janela fixa): kills do campeão com < 12 s entre si viram um clipe; começa na frase do Bruno
  antes da luta (ou 6 s antes da 1.ª kill); acaba 0,6 s depois da reação dele (sem reação: 2,5 s depois da última
  kill); buracos > 3,5 s sem fala e fora da luta são cortados (jump-cut). Máximo 30 s.
- Tempo da Riot calibrado pelo placar lido na tela (kda.json): o 'inicio_jogo_na_gravacao_s' da Riot pode vir uns
  segundos errado (09/11: 6 s).
- Zoom 1,25x no jogo de -1,2 s a +1,0 s de cada kill; tremor de 0,3 s + boom.wav (-12 dB) em cada kill; emoji 🔥
  (assets/emojis) com pop.wav no fim do multikill; zoom 1,18x na webcam no pico de voz logo a seguir à kill.
- Legendas karaokê com o dicionário LoL (config/dicionario_lol.json) e sem as falas da dublagem do jogo.

Uso:
  .venv/Scripts/python.exe scripts/short_v2.py <projeto> [n ...]

projeto.json → "shorts_v2": [{
   "riot_t": 1470.0,            segundo de JOGO (Riot) de uma kill do lance; o resto do grupo vem sozinho
   "topo": "DOUBLE KILL\\nEM 4 SEGUNDOS",
   "emoji": "fire",             assets/emojis/<emoji>_512.png (ou <emoji>.png)
   "rosto": [x, y, w, h],       recorte da CAM (opcional)
   "variante": "V2", "nota": "..." }]
"""
import json
import subprocess
import sys
import unicodedata
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import editar as E  # noqa: E402
import kit_hf  # noqa: E402
import short_dinamico as S  # noqa: E402

W, H = 1080, 1920
JOGO_H = 1190                    # 62 %
CAM_H = H - JOGO_H               # 730 (38 %)
FONTE_ALTURA = 860               # parte do jogo usada (o HUD de baixo fica de fora no recorte vertical)
CW = int(round(FONTE_ALTURA * W / JOGO_H / 2)) * 2
ASSETS = E.PASTA / "assets"
DIC = E.PASTA / "config" / "dicionario_lol.json"
GRUPO_S, BURACO_S, MAX_S = 12.0, 3.5, 30.0
ZOOM_JOGO, ZOOM_CAM = 0.25, 0.18
SFX_DB = 0.25                    # -12 dB


# ------------------------------------------------------------------ dicionário e falas do jogo

def _norm(t):
    t = unicodedata.normalize("NFKD", t.lower())
    return "".join(c for c in t if not unicodedata.combining(c)).strip(" ,.!?…\"'")


def aplicar_dicionario(transcricao, extra=None):
    dic = json.loads(DIC.read_text(encoding="utf-8"))
    frases = {tuple(k.split()): v.split() for k, v in dic["frases"].items()}
    palavras = {**{k: v for k, v in dic["palavras"].items()}, **{_norm(k): v for k, v in (extra or {}).items()}}
    jogo = [_norm(f) for f in dic["falas_do_jogo"]]
    out = []
    for s in transcricao:
        txt = _norm(s["texto"])
        curto = len(txt.split()) <= 6
        if s.get("do_jogo") or any(txt == f or (curto and f in txt) for f in jogo):
            continue
        ws, novo, i = s.get("palavras") or [], [], 0
        while i < len(ws):
            feito = False
            for chave, alvo in frases.items():
                n = len(chave)
                if tuple(_norm(w["p"]) for w in ws[i:i + n]) == chave:
                    a, b = ws[i]["i"], ws[i + n - 1]["f"]
                    passo = (b - a) / len(alvo)
                    novo += [{"i": round(a + k * passo, 2), "f": round(a + (k + 1) * passo, 2), "p": p}
                             for k, p in enumerate(alvo)]
                    i += n
                    feito = True
                    break
            if feito:
                continue
            w = dict(ws[i])
            troca = palavras.get(_norm(w["p"]))
            if troca and " " in troca:
                a, b = w["i"], w["f"]
                partes = troca.split()
                passo = (b - a) / len(partes)
                novo += [{"i": round(a + k * passo, 2), "f": round(a + (k + 1) * passo, 2), "p": p}
                         for k, p in enumerate(partes)]
            else:
                if troca:
                    w["p"] = troca
                novo.append(w)
            i += 1
        out.append({**s, "palavras": novo, "texto": " ".join(w["p"] for w in novo)})
    return out


# ------------------------------------------------------------------ tempo da Riot e plano do corte

def offset_riot(pasta, riot):
    """gravação = jogo + offset. Calibrado pelas kills lidas no placar (kda.json); sem leitura → valor da Riot − 2."""
    base = riot["inicio_jogo_na_gravacao_s"] - 2
    rk = [k["t"] for k in riot["kills"] if k.get("assassino") == riot["campeao"]]
    f = pasta / "kda.json"
    if not f.exists() or not rk:
        return base
    difs = []
    for t in json.loads(f.read_text(encoding="utf-8")).get("kills", []):
        r = min(rk, key=lambda x: abs(t - x - base))
        if abs(t - r - base) < 15:
            difs.append(t - r - 0.25)  # o placar é lido de 0,5 em 0,5 s: a mudança aparece até 0,5 s depois
    return float(np.median(difs)) if len(difs) >= 3 else base


def grupo_de(riot, riot_t):
    rk = sorted(k["t"] for k in riot["kills"] if k.get("assassino") == riot["campeao"])
    grupos = []
    for t in rk:
        if grupos and t - grupos[-1][-1] < GRUPO_S:
            grupos[-1].append(t)
        else:
            grupos.append([t])
    return min(grupos, key=lambda g: min(abs(x - riot_t) for x in g))


def falas(transcricao):
    """Frases do Bruno pelas palavras: parte em pausas > 0,7 s ou fim de frase (.?!), máx. 5 s cada —
    um segmento longo do Whisper (ex.: 23 s de conversa depois do jogo) não pode esticar o corte."""
    out = []
    for s in transcricao:
        ws = s.get("palavras") or []
        a = None
        for k, w in enumerate(ws):
            if a is None:
                a = w["i"]
            fim_frase = (k + 1 == len(ws) or ws[k + 1]["i"] - w["f"] > 0.7 or w["p"].rstrip()[-1:] in ".?!"
                         or w["f"] - a >= 5.0)
            if fim_frase:
                out.append((a, w["f"]))
                a = None
    return sorted(out)


def plano(kills, transcricao, reacao_min=0.0, janela=6.0):
    """Trechos [(a, b)] da gravação: frase antes → luta → reação, com jump-cut nos buracos.
    reacao_min: segundos mínimos depois da última kill (modelo referência: espaço para a webcam em tela cheia)."""
    k0, k1 = kills[0], kills[-1]
    luta = (k0 - 6.0, max(k1 + 1.5, k1 + reacao_min))
    fz = falas(transcricao)
    antes = [f for f in fz if k0 - 20 <= f[0] <= k0 - 1]
    ini = (antes[-1][0] - 0.2) if antes else luta[0]
    depois = [f for f in fz if k1 - 0.5 <= f[0] <= k1 + janela]
    # reação = a 1.ª frase depois da kill + as que vêm logo a seguir (pausa ≤ 2,5 s), até 10 s depois da kill —
    # "E… esse jogo foi perfeito," vem partido pelo Whisper e tem de entrar inteiro
    reacao = None
    if depois:
        ra, rb = depois[0]
        for a, b in [f for f in fz if f[0] > depois[0][0]]:
            if a - rb > 2.5 or b > k1 + max(10.0, janela + 4):
                break
            rb = b
        reacao = (ra, rb)
        # a palavra solta do começo ("E…") não conta para a tela cheia: começa na frase com mais de 1 s
        frases_r = [f for f in fz if ra <= f[0] and f[1] <= rb + 0.01]
        principal = next((f for f in frases_r if f[1] - f[0] >= 0.8), frases_r[0] if frases_r else reacao)
        reacao = (principal[0], rb)
    fim = (reacao[1] + 0.6) if reacao else k1 + 2.5
    fim = max(fim, k1 + reacao_min)
    plano.reacao = reacao
    ativos = sorted([luta] + [f for f in fz if f[1] > ini and f[0] < fim])
    blocos = []
    for a, b in ativos:
        a, b = max(a, ini), min(b, fim)
        if b <= a:
            continue
        if blocos and a - blocos[-1][1] <= BURACO_S:
            blocos[-1][1] = max(blocos[-1][1], b)
        else:
            blocos.append([a, b])
    trechos = [(max(ini, a - 0.25), min(fim, b + 0.25)) for a, b in blocos]
    # máximo 30 s: corta pelo começo (a luta e a reação ficam sempre)
    while sum(b - a for a, b in trechos) > MAX_S and len(trechos) > 1 and trechos[0][1] < luta[0]:
        trechos.pop(0)
    total = sum(b - a for a, b in trechos)
    if total > MAX_S:
        a, b = trechos[0]
        trechos[0] = (a + (total - MAX_S), b)
    return trechos


def tab_intervalos(video, trechos, kills, fim_jogo=1e9, passo=0.25, minimo=1.0):
    """Trechos com o placar (TAB) aberto mais de 1 s: o centro da tela fica escuro (>40 % dos pixels com V < 45;
    medido a 09/11: 0,58–0,65 com TAB, < 0,10 sem). Nunca corta 1 s à volta de uma kill nem depois do fim do
    jogo (a tela de vitória/derrota também escurece o centro)."""
    import cv2
    cap = cv2.VideoCapture(str(video))
    marcas = []
    for a, b in trechos:
        t = a
        while t <= b:
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            ok, fr = cap.read()
            if ok:
                v = cv2.cvtColor(fr[200:760, 380:1540], cv2.COLOR_BGR2HSV)[:, :, 2]
                marcas.append((t, float((v < 45).mean()) > 0.25 and t < fim_jogo + 1.2))
            t += passo
    cap.release()
    cortes, ini = [], None
    fim_amostras = (marcas[-1][0] + passo) if marcas else 0.0
    for t, tab in marcas + [(fim_amostras, False)]:
        if tab and ini is None:
            ini = t
        elif not tab and ini is not None:
            if t - ini >= minimo:
                a, b = ini - passo - 0.35, t + 0.1  # folga: o TAB entra em fade entre duas amostras
                if not any(a - 1.0 < k < b + 1.0 for k in kills):
                    cortes.append((a, b))
            ini = None
    return cortes


def tirar(trechos, cortes, minimo=0.3):
    out = []
    for a, b in trechos:
        pedacos = [(a, b)]
        for ca, cb in cortes:
            novo = []
            for x, y in pedacos:
                if cb <= x or ca >= y:
                    novo.append((x, y))
                    continue
                if ca > x:
                    novo.append((x, ca))
                if cb < y:
                    novo.append((cb, y))
            pedacos = novo
        out += [(x, y) for x, y in pedacos if y - x >= minimo]
    return out


# ------------------------------------------------------------------ voz (webcam) e efeitos sonoros

def pico_voz(video, a, b):
    """Segundo (da gravação) do pico da faixa 2 (microfone) em [a, b], se for claramente voz/risada."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", str(video),
                        "-map", "0:a:1", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True)
    y = np.frombuffer(r.stdout, dtype=np.float32)
    if len(y) < 1600:
        return None
    jan = 1600  # 0,1 s
    rms = np.sqrt(np.mean(y[: len(y) // jan * jan].reshape(-1, jan) ** 2, axis=1)) + 1e-9
    db = 20 * np.log10(rms)
    k = int(np.argmax(db))
    if db[k] < -32 or db[k] - np.median(db) < 10:
        return None
    return a + k * 0.1


def trilha_sfx(eventos, total, destino):
    import librosa
    import soundfile as sf
    sr = 48000
    pista = np.zeros(int((total + 2) * sr), dtype=np.float32)
    cache = {}
    for nome, t in eventos:
        f = ASSETS / "sfx" / nome
        if not f.exists():
            print(f"    aviso: falta {f.relative_to(E.PASTA)} (efeito saltado)")
            continue
        if nome not in cache:
            cache[nome], _ = librosa.load(str(f), sr=sr, mono=True)
        som = cache[nome] * SFX_DB
        i = int(max(0.0, t) * sr)
        pista[i:i + len(som)] += som[: len(pista) - i]
    sf.write(str(destino), np.stack([pista, pista], axis=1)[: int(total * sr)], sr)
    return destino


def garantir_assets(sons=("boom.wav", "pop.wav", "error.wav"), emojis=("fire",)):
    """Regra 9 do CLAUDE.md: antes de renderizar, gera/baixa o que faltar (SFX sintetizados, emojis). Música não."""
    falta_som = [s for s in sons if not (ASSETS / "sfx" / s).exists()]
    if falta_som:
        import setup_assets
        rel = {"ok": [], "falhou": [], "nota": ""}
        setup_assets.sfx(rel)
        print(f"    assets: SFX gerados {rel['ok']}" + (f" · falhou {rel['falhou']}" if rel["falhou"] else ""))
    for e in emojis:
        emoji_png(e)  # baixa o de 512 px se faltar


MUSICA_DB = 10 ** (-27 / 20)      # -27 dB (regra 11: -25 a -30 dB)
DUCK_DB = 10 ** (-8 / 20)         # desce mais 8 dB quando o Bruno fala


def escolher_musica(contexto="acao"):
    """Uma música de assets/music (por prefixo de contexto, senão aleatória), sem repetir a última usada."""
    import random
    pasta = ASSETS / "music"
    musicas = sorted(p for p in pasta.glob("*") if p.suffix.lower() in {".mp3", ".wav", ".m4a", ".ogg", ".flac"})
    if not musicas:
        print("    aviso: assets/music está vazia — vídeo sem música (regra 9: música não é baixada sozinha)")
        return None
    ultima_f = pasta / ".ultima.txt"
    ultima = ultima_f.read_text(encoding="utf-8").strip() if ultima_f.exists() else ""
    pref = [m for m in musicas if m.name.lower().startswith(contexto)] or musicas
    escolha = [m for m in pref if m.name != ultima] or pref
    m = random.choice(escolha)
    ultima_f.write_text(m.name, encoding="utf-8")
    return m


def trilha_musica(musica, total, t_kill, falas_out, destino):
    """Música a -27 dB com o drop (pico de energia/onset mais forte) no segundo t_kill do vídeo e ducking nas falas."""
    import librosa
    import soundfile as sf
    sr = 48000
    y, _ = librosa.load(str(musica), sr=sr, mono=True)
    env = librosa.onset.onset_strength(y=y, sr=sr)
    tempos = librosa.times_like(env, sr=sr)
    validos = tempos >= 2.0  # o drop não é o primeiro golpe da música
    drop = float(tempos[validos][np.argmax(env[validos])]) if validos.any() else 0.0
    ini = drop - t_kill                       # segundo da música que entra no 0 do vídeo
    n = int(total * sr)
    pista = np.zeros(n, dtype=np.float32)
    a = int(max(0.0, ini) * sr)
    off = int(max(0.0, -ini) * sr)
    pedaco = y[a:a + n - off]
    pista[off:off + len(pedaco)] = pedaco
    ganho = np.full(n, MUSICA_DB, dtype=np.float32)
    for fa, fb in falas_out:
        i0, i1 = int(max(0, fa - 0.15) * sr), int(min(total, fb + 0.25) * sr)
        ganho[i0:i1] = MUSICA_DB * DUCK_DB
    ganho = np.convolve(ganho, np.ones(2400) / 2400, mode="same")  # 50 ms de suavização no ducking
    pista *= ganho
    k = int(0.03 * sr)
    pista[:k] *= np.linspace(0, 1, k)
    pista[-int(0.4 * sr):] *= np.linspace(1, 0, int(0.4 * sr))
    sf.write(str(destino), np.stack([pista, pista], axis=1), sr)
    print(f"    música: {musica.name} · drop aos {drop:.1f} s da faixa → {t_kill:.1f} s do vídeo")
    return destino


def achar_meme(meme):
    """Arquivo do meme: 'arquivo' em assets/vfx ou assets/memes, ou 'busca' (palavras) no catálogo
    assets/memes/catalogo.json — só GIF/imagem/vídeo SEM travas (TV/filme, outro jogo, ofensivo, drogas)."""
    if not meme:
        return None
    if meme.get("arquivo"):
        for base in (ASSETS / "vfx", ASSETS / "memes"):
            if (base / meme["arquivo"]).exists():
                return base / meme["arquivo"]
        return None
    cat = ASSETS / "memes" / "catalogo.json"
    if not meme.get("busca") or not cat.exists():
        return None
    palavras = [_norm(w) for w in meme["busca"].split()]
    itens = [i for i in json.loads(cat.read_text(encoding="utf-8"))
             if i["tipo"] in {"gif", "imagem_meme", "video_meme"} and not i["travas"]
             and (i["duracao_s"] is None or i["duracao_s"] <= 6)]
    def nota(i):
        nome = _norm(i["arquivo"].rsplit("/", 1)[-1])
        return sum(w in nome for w in palavras)
    melhores = sorted((i for i in itens if nota(i) > 0), key=lambda i: (-nota(i), len(i["arquivo"])))
    return ASSETS / "memes" / melhores[0]["arquivo"] if melhores else None


def emoji_png(nome):
    """PNG grande do emoji (Noto 512 px, Apache 2.0) — baixa uma vez para assets/emojis; senão o Twemoji 72 px."""
    codigos = {"fire": "1f525", "skull": "1f480", "clown": "1f921", "joy": "1f602", "sunglasses": "1f60e"}
    grande = ASSETS / "emojis" / f"{nome}_512.png"
    if not grande.exists() and nome in codigos:
        import urllib.request
        url = f"https://cdn.jsdelivr.net/gh/googlefonts/noto-emoji@v2.047/png/512/emoji_u{codigos[nome]}.png"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "bruntosta-pipeline/1.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                grande.write_bytes(r.read())
        except Exception as e:
            print(f"    aviso: emoji grande indisponível ({e}); uso o de 72 px")
    for f in (grande, ASSETS / "emojis" / f"{nome}.png"):
        if f.exists():
            return f
    return None


# ------------------------------------------------------------------ render

def render(projeto, i, s, proj, transcricao, video, cam, pasta, riot):
    campeao = proj["campeao"]
    nome = f"{projeto}_v2_{i}"
    off = offset_riot(pasta, riot)
    grupo = grupo_de(riot, s["riot_t"])
    kills = [t + off for t in grupo]
    trechos = plano(kills, transcricao)
    mapa, t_out = [], 0.0
    for a, b in trechos:
        mapa.append((a, b, t_out))
        t_out += b - a
    total = t_out
    kout = [x for x in (S.mapear(t, mapa) for t in kills) if x is not None]
    print(f"    offset Riot {off:.1f} s · kills na gravação {[round(k, 1) for k in kills]}")
    print(f"    trechos {[(round(a, 1), round(b, 1)) for a, b in trechos]} · {total:.1f} s")

    # câmara a seguir o campeão (+ média móvel exponencial por cima da suavização do short_dinamico)
    xs = []
    for a, b in trechos:
        pts = S.seguir(video, a, b)
        ema, sm = None, []
        for t, x in pts:
            ema = x if ema is None else 0.6 * ema + 0.4 * x
            sm.append((t, ema))
        xs.append(S.expr_x(sm, CW))

    # webcam: zoom 1,18x no pico de voz logo a seguir a cada kill
    picos = []
    for k in kills:
        p = pico_voz(video, k, k + 3.0)
        po = S.mapear(p, mapa) if p is not None else None
        if po is not None:
            picos.append(po)

    # kit: título dos 3 primeiros s + card do multikill
    kit = pasta / "kit"
    jobs = []
    if not s.get("sem_kit"):
        p_tit, _ = kit_hf.titulo(kit, f"v2_{i}", s["topo"], campeao, W, H, y=70, segura=False, dur=3.0,
                                 kicker=f"{campeao} {proj['funcao']}", fonte_max=84)
        jobs.append(p_tit)
    card = None
    if len(grupo) >= 2:
        jobs.append(kit_hf.multikill(kit, riot, grupo[-1], len(grupo), f"{campeao} {proj['funcao']}"))
        card = kout[-1] + 0.4
    webms = kit_hf.renderizar(jobs) if jobs else []

    # legendas (karaokê do short_dinamico, por baixo do jogo, logo acima da webcam)
    S.LEG_Y = JOGO_H - 40
    ass_nome = f"v2_{i}.ass"
    tem_leg = S.ass_karaoke(transcricao, mapa, [], pasta / ass_nome, proj.get("correcoes_legenda"))

    # efeitos: boom + tremor em cada kill, emoji + pop no fim do multikill
    emo = emoji_png(s.get("emoji", "fire"))
    t_emo = kout[-1] + 0.1 if kout else None
    ev = [("boom.wav", k - 0.05) for k in kout]
    if emo and t_emo is not None:
        ev.append(("pop.wav", t_emo))
    sfx = trilha_sfx(ev, total, pasta / f"v2_{i}_sfx.wav")

    # entradas
    inp, offs, cam_offs, k_cam = [], [], [], []
    for a, b in trechos:
        e, o = E.entrada(video, a)
        inp += e
        offs.append(o)
    if cam:
        for a, b in trechos:
            e, o = E.entrada(cam, a)
            k_cam.append(sum(1 for x in inp if x == "-i"))
            inp += e
            cam_offs.append(o)

    def idx():
        return sum(1 for x in inp if x == "-i")

    n = len(trechos)
    rx, ry, rw, rh = s.get("rosto") or [294, 120, 1332, 900]
    zj = "+".join(f"{ZOOM_JOGO}*between(t\\,{k - 1.2:.3f}\\,{k + 1.0:.3f})*sin(PI*(t-{k - 1.2:.3f})/2.2)"
                  for k in kout) or "0"
    tremor_x = "+".join(f"14*sin(2*PI*28*t)*between(t\\,{k:.3f}\\,{k + 0.3:.3f})" for k in kout) or "0"
    tremor_y = "+".join(f"10*cos(2*PI*31*t)*between(t\\,{k:.3f}\\,{k + 0.3:.3f})" for k in kout) or "0"
    zc = "+".join(f"{ZOOM_CAM}*between(t\\,{p - 0.4:.3f}\\,{p + 0.8:.3f})*sin(PI*(t-{p - 0.4:.3f})/1.2)"
                  for p in picos) or "0"
    f = ""
    for j, (a, b) in enumerate(trechos):
        d = b - a
        f += (f"[{j}:v]trim=start={offs[j]:.3f}:duration={d:.3f},setpts=PTS-STARTPTS,"
              f"crop={CW}:{FONTE_ALTURA}:'{xs[j]}':0,scale={W}:{JOGO_H}:flags=lanczos[g{j}];"
              f"[{j}:a]atrim=start={offs[j]:.3f}:duration={d:.3f},asetpts=PTS-STARTPTS,"
              f"afade=t=in:d=0.02,afade=t=out:st={d - 0.02:.3f}:d=0.02[a{j}];")
        if cam:
            f += (f"[{k_cam[j]}:v]trim=start={cam_offs[j]:.3f}:duration={d:.3f},setpts=PTS-STARTPTS,"
                  f"crop={rw}:{rh}:{rx}:{ry},scale={W}:{CAM_H}:flags=lanczos[c{j}];")
    f += "".join(f"[g{j}][a{j}]" for j in range(n)) + f"concat=n={n}:v=1:a=1[gv][ga];"
    # zoom 1,25x nas kills + tremor (o tremor só acontece com zoom, por isso há sempre margem para mexer)
    f += (f"[gv]scale=w='2*trunc({W}*(1+{zj})/2)':h='2*trunc({JOGO_H}*(1+{zj})/2)':eval=frame,"
          f"crop={W}:{JOGO_H}:'(iw-{W})/2+({tremor_x})':'(ih-{JOGO_H})/2+({tremor_y})'[gz];")
    cor = kit_hf.tema(campeao).get("cor", "#8A4DFF").replace("#", "0x")
    f += f"color=c=black:s={W}x{H}:r=60:d={total:.3f}[base];[base][gz]overlay=0:0[b1];"
    if cam:
        f += ("".join(f"[c{j}]" for j in range(n)) + f"concat=n={n}:v=1:a=0[cv0];"
              f"[cv0]scale=w='2*trunc({W}*(1+{zc})/2)':h='2*trunc({CAM_H}*(1+{zc})/2)':eval=frame,"
              f"crop={W}:{CAM_H}:(iw-{W})/2:(ih-{CAM_H})/2[cv];[b1][cv]overlay=0:{JOGO_H}[b2];")
    else:
        f += "[b1]null[b2];"
    f += f"[b2]drawbox=x=0:y={JOGO_H - 2}:w={W}:h=4:color={cor}@0.95:t=fill[b3]"
    ult, nv = "b3", 0

    def sobrepor(fonte, t0, x, y, extra_in=None, filtro=""):
        nonlocal f, ult, nv
        k = idx()
        inp.extend((extra_in or []) + ["-i", str(fonte)])
        nv += 1
        f += (f";[{k}:v]{filtro}setpts=PTS-STARTPTS+{t0:.3f}/TB[w{nv}];"
              f"[{ult}][w{nv}]overlay={x}:{y}:eof_action=pass[o{nv}]")
        ult = f"o{nv}"

    if webms:
        sobrepor(webms[0], 0.0, 0, 0, ["-c:v", "libvpx-vp9"])
    if card is not None:
        sobrepor(webms[1], card, (W - 840) // 2 - 70, 60, ["-c:v", "libvpx-vp9"])
    if emo and t_emo is not None:
        # emoji: entra com fade + sobe 30 px (pop) e sai 1,3 s depois
        sobrepor(emo, t_emo, W - 300, f"'{JOGO_H - 560}+30*max(0\\,1-(t-{t_emo:.3f})/0.15)'",
                 ["-loop", "1", "-t", "1.4"],
                 "format=rgba,scale=230:230,fade=t=in:st=0:d=0.12:alpha=1,fade=t=out:st=1.1:d=0.3:alpha=1,")
    f += f";[{ult}]subtitles={ass_nome}[v]" if tem_leg is not False else f";[{ult}]null[v]"
    k = idx()
    inp += ["-i", str(sfx)]
    f += f";[{k}:a]volume=1.0[sx];[ga][sx]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[am]"

    E.SAIDA.mkdir(exist_ok=True)
    saida = E.SAIDA / f"{nome}.mp4"
    E.ffmpeg(inp + ["-filter_complex", f, "-map", "[v]", "-map", "[am]"] + E.NVENC + E.AUDIO +
             ["-t", f"{total:.3f}", "-movflags", "+faststart", str(saida)], cwd=pasta)
    if not E.primeiro_frame_ok(saida):
        raise RuntimeError(f"{saida.name} começa com ecrã preto")
    v = {"tipo": "short", "ficheiro": str(saida.relative_to(E.PASTA)), "duracao_s": round(E.duracao(saida), 1),
         "texto_topo": s["topo"], "nota": s.get("nota", ""), "variante": s.get("variante", "V2"),
         "legendas": tem_leg is not False, "trechos": trechos, "kills_gravacao": kills, "offset_riot": off,
         "zoom_webcam": picos}
    v["tiktok"] = E.versao_tiktok(v, nome, pasta)
    return v


# ------------------------------------------------------------------ modelo "referência" (Short oficial do LoL, 09/11)
# webcam em cima (640) · jogo em baixo (1080) + HUD nítido (200) · rótulo fixo de tema com 1 emoji na junção ·
# balão de pergunta aos ~1,5–3,5 s · sem zoom/tremor no jogo · reação = webcam em TELA CHEIA ~3 s depois da última
# kill · card do multikill no momento · legendas palavra a palavra DESLIGADAS por defeito ("legendas": true liga).

R_CAM_H, R_JOGO_H, R_HUD_H = 640, 1080, 200

# ---- enquadramento que abre na luta (09/11, Bruno: "o campeão que eu matei foi cortado da tela; deixa o mapa menor
# para caber os dois, três, cinco"). O jogo (sem o HUD de baixo) é posto num quadro 1920x1920 com fundo desfocado;
# o zoompan escolhe por frame uma janela quadrada: 860 px (normal, só o campeão) até 1920 px (ecrã inteiro, mapa
# pequeno com faixas desfocadas). Na luta a janela cresce para caber o Bruno + os inimigos perto (barras vermelhas).
QUADRO = 1920
JOGO_SRC_H = 860                 # parte da gravação acima da webcam do OBS (y≈862) e do HUD
Y0_QUADRO = (QUADRO - JOGO_SRC_H) // 2
JANELA_MIN = 860


def _barras(fr):
    """Barras de vida de campeão: (x_centro, y) da verde (Bruno) e das vermelhas (inimigos)."""
    import cv2
    hsv = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)
    h, s_, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    out = {}
    for nome, m in {"verde": (h > 45) & (h < 70) & (s_ > 110) & (v > 120),
                    "vermelho": ((h < 8) | (h > 172)) & (s_ > 130) & (v > 120)}.items():
        m = m.astype(np.uint8)
        m[JOGO_SRC_H - 80:, :] = 0
        m[:60, :] = 0
        m[:, 1640:] = 0
        _, _, st, _ = cv2.connectedComponentsWithStats(m)
        pecas = sorted((int(a[0]), int(a[1]), int(a[2])) for a in st[1:]
                       if 7 <= a[3] <= 12 and 12 <= a[2] <= 115 and a[4] > 0.7 * a[2] * a[3])
        # a barra vem partida em segmentos: junta peças na mesma linha e encostadas
        juntas = []
        for x, y, w in pecas:
            if juntas and abs(juntas[-1][1] - y) <= 3 and x - (juntas[-1][0] + juntas[-1][2]) <= 12:
                juntas[-1][2] = x + w - juntas[-1][0]
            else:
                juntas.append([x, y, w])
        out[nome] = [(x + w / 2, y) for x, y, w in juntas]
    return out


def seguir_luta(video, a, b, luta, passo=0.25):
    """[(t, lado, x, y)] da janela no quadro 1920x1920 ao longo de [a, b] (t relativo a 'a').
    luta = (ini, fim) na gravação: só aí a janela abre para caber os inimigos."""
    import cv2
    cap = cv2.VideoCapture(str(video))
    pts, eu = [], None
    t = a
    while t <= b + 1e-6:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        br = _barras(fr) if ok else {"verde": [], "vermelho": []}
        if br["verde"]:
            eu = min(br["verde"], key=lambda p: abs(p[0] - eu[0]) if eu else -p[0]) if eu else br["verde"][0]
        centro = eu or (960.0, 400.0)
        alvos = [centro]
        if luta[0] <= t <= luta[1]:
            alvos += [p for p in br["vermelho"] if abs(p[0] - centro[0]) < 1100 and abs(p[1] - centro[1]) < 700]
        xs = [p[0] for p in alvos]
        ys = [p[1] for p in alvos]
        x0, x1 = min(xs) - 170, max(xs) + 170           # margem para o corpo e as skills
        y0, y1 = min(ys) - 110, max(ys) + 230           # a barra fica por cima da cabeça
        lado = min(QUADRO, max(JANELA_MIN, x1 - x0, y1 - y0))
        pts.append([t - a, lado, (x0 + x1) / 2, Y0_QUADRO + (y0 + y1) / 2])
        t += passo
    cap.release()
    arr = np.array([p[1:] for p in pts], dtype=float)
    if len(arr) > 4:
        from scipy.ndimage import median_filter
        arr = median_filter(arr, size=(5, 1), mode="nearest")
    # abre depressa e fecha devagar (EMA assimétrica no tamanho) + EMA no centro
    sm, ult = [], None
    for (tt, *_), (lado, cx, cy) in zip(pts, arr):
        if ult is None:
            ult = [lado, cx, cy]
        else:
            k = 0.55 if lado > ult[0] else 0.15
            ult = [ult[0] + k * (lado - ult[0]), 0.6 * ult[1] + 0.4 * cx, 0.6 * ult[2] + 0.4 * cy]
        lado_s = ult[0]
        x = max(0.0, min(QUADRO - lado_s, ult[1] - lado_s / 2))
        if lado_s <= JOGO_SRC_H:   # janela pequena: fica dentro da imagem do jogo (sem mostrar o desfocado)
            y = max(Y0_QUADRO, min(Y0_QUADRO + JOGO_SRC_H - lado_s, ult[2] - lado_s / 2))
        else:                      # janela grande: centra na faixa do jogo (desfocado em cima e em baixo)
            y = QUADRO / 2 - lado_s / 2
        sm.append((tt, lado_s, x, y))
    return sm


def _expr_pl(pts, var="it"):
    """Expressão linear por partes de pontos (t, v)."""
    if len(pts) == 1:
        return f"{pts[0][1]:.2f}"
    e = f"{pts[-1][1]:.2f}"
    for (t0, v0), (t1, v1) in reversed(list(zip(pts, pts[1:]))):
        if abs(v1 - v0) < 0.05 and e == f"{v1:.2f}":
            e = f"{v0:.2f}" if abs(v1 - v0) < 0.05 else e
            continue
        e = f"if(lt({var}\\,{t1:.2f})\\,{v0:.2f}+({v1 - v0:.2f})*({var}-{t0:.2f})/{t1 - t0:.2f}\\,{e})"
    return e
R_CW = int(round(FONTE_ALTURA * W / R_JOGO_H / 2)) * 2
HUD = S.HUD                      # barra de skills/itens na gravação 1920x1080


def _ass_extra(destino, rotulo, balao, base=None, cta=None):
    """ASS com o rótulo fixo e o balão; se 'base' (legendas karaokê) existir, junta-lhe os estilos e falas."""
    estilos = [
        "Style: Rotulo,Segoe UI Black,62,&H00FFFFFF,&H00FFFFFF,&H00101010,&H78000000,1,0,0,0,100,100,0,0,1,3,3,5,20,20,0,1",
        "Style: Balao,Segoe UI Black,48,&H00FFFFFF,&H00FFFFFF,&HC8150808,&HC8150808,1,0,0,0,100,100,0,0,3,14,0,5,20,20,0,1",
        "Style: Cta,Segoe UI Black,54,&H004AD8FF,&H004AD8FF,&H00101010,&H78000000,1,1,0,0,100,100,0,0,1,4,3,5,40,40,0,1",
    ]
    falas_ = []
    if rotulo:
        falas_.append(f"Dialogue: 2,0:00:00.00,9:00:00.00,Rotulo,,0,0,0,,{{\\pos(540,{R_CAM_H - 46})}}{rotulo}")
    if balao:
        a, b, txt = balao
        falas_.append(f"Dialogue: 2,{S._ts(a)},{S._ts(b)},Balao,,0,0,0,,"
                      f"{{\\pos(540,{R_CAM_H + R_JOGO_H - 120})\\fscx70\\fscy70\\t(0,120,\\fscx100\\fscy100)}}{txt}")
    if cta:  # regra 8: convite curto depois do clímax, na fase final em que a webcam já voltou ao split
        a, b, txt, y_cta = cta
        falas_.append(f"Dialogue: 2,{S._ts(a)},{S._ts(b)},Cta,,0,0,0,,"
                      f"{{\\pos(540,{y_cta})\\fad(150,150)\\fscx80\\fscy80\\t(0,150,\\fscx100\\fscy100)}}{txt}")
    if base and base.exists():
        t = base.read_text(encoding="utf-8")
        t = t.replace("\n\n[Events]", "\n" + "\n".join(estilos) + "\n\n[Events]")
        destino.write_text(t.rstrip("\n") + "\n" + "\n".join(falas_) + "\n", encoding="utf-8")
        return
    linhas = ["[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "WrapStyle: 2", "",
              "[V4+ Styles]",
              "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
              "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
              "MarginL, MarginR, MarginV, Encoding"] + estilos + [
              "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"] + falas_
    destino.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def render_ref(projeto, i, s, proj, transcricao, video, cam, pasta, riot):
    campeao = proj["campeao"]
    nome = f"{projeto}_ref_{i}"
    off = offset_riot(pasta, riot)
    grupo = grupo_de(riot, s["riot_t"])
    kills = [t + off for t in grupo]
    # 09/11 (Bruno): a webcam maximiza COM tremor e depois VOLTA ao split para fechar a jogada
    tela_cheia = s.get("tela_cheia", 1.6)
    depois_s = s.get("depois_tela_cheia", 1.8)
    janela_r = float(s.get("janela_reacao", 6.0))
    trechos = plano(kills, transcricao, reacao_min=0.3 + tela_cheia + depois_s, janela=janela_r)
    # Um Short de identidade precisa mostrar a preparação, não apenas o último projétil. Quando o projeto pede
    # contexto editorial, preserva uma janela contínua antes/depois da jogada; o tracking abre o enquadramento
    # durante a luta e mantém Veigar, os alvos e o desfecho visíveis.
    reacao = plano.reacao
    if reacao:  # com fala de reação: a tela cheia acompanha a frase (até 2,6 s) e o corte acaba 1,8 s depois de voltar
        tela_cheia = min(2.6, max(tela_cheia, reacao[1] - reacao[0]))
        trechos = plano(kills, transcricao, reacao_min=max(0.3 + tela_cheia + depois_s,
                                                           reacao[0] - kills[-1] + tela_cheia + depois_s),
                        janela=janela_r)
    contexto_antes = float(s.get("contexto_antes", 0))
    contexto_depois = float(s.get("contexto_depois", 0))
    if contexto_antes or contexto_depois:
        trechos = [(max(off, kills[0] - contexto_antes),
                    min(off + riot["duracao_s"], kills[-1] + contexto_depois))]
    tabs = tab_intervalos(video, trechos, kills, fim_jogo=riot["duracao_s"] + off)
    # 12/11: as magias do Veigar (jaula do E, R) enganam o detector; um "TAB" nunca corta a fala do Bruno
    # (o Short do Ancião perdeu "esse ancião roubado aqui...") e só conta com mais de 1,5 s
    fz_tab = falas(transcricao)
    tabs = [(ta, tb) for ta, tb in tabs if tb - ta > 1.5
            and not any(fa < tb and fb > ta for fa, fb in fz_tab)]
    protegido = (reacao[0] - 0.2, reacao[1] + 0.3) if reacao else None
    if tabs and protegido:
        tabs = tirar(tabs, [protegido], minimo=0.5)
    if tabs:
        print(f"    TAB aberto cortado: {[(round(a, 1), round(b, 1)) for a, b in tabs]}")
        trechos = tirar(trechos, tabs)
    mapa, t_out = [], 0.0
    for a, b in trechos:
        mapa.append((a, b, t_out))
        t_out += b - a
    total = t_out
    kout = [x for x in (S.mapear(t, mapa) for t in kills) if x is not None]
    print(f"    offset Riot {off:.1f} s · kills {[round(k, 1) for k in kills]} · trechos "
          f"{[(round(a, 1), round(b, 1)) for a, b in trechos]} · {total:.1f} s")

    # janela por trecho: (zoom, x, y) do zoompan — abre na luta para caber os inimigos
    luta = (kills[0] - 4.0, kills[-1] + 1.5)
    janelas = []
    for a, b in trechos:
        # Em cortes narrativos de 25–45 s, 0,25 s cria uma expressão zoompan grande demais para o ffmpeg.
        # 0,75 s continua suave graças à interpolação e deixa o filtro estável.
        passo_tracking = 0.75 if b - a > 20 else 0.5
        sm = seguir_luta(video, a, b, luta, passo=passo_tracking)
        janelas.append((_expr_pl([(t, QUADRO / lado) for t, lado, _, _ in sm]),
                        _expr_pl([(t, x) for t, _, x, _ in sm]),
                        _expr_pl([(t, y) for t, _, _, y in sm])))
        print(f"    trecho {a:.1f}–{b:.1f}: janela {min(l for _, l, _, _ in sm):.0f}–{max(l for _, l, _, _ in sm):.0f} px")

    kit = pasta / "kit"
    webms = []
    card = None
    if len(grupo) >= 2:
        webms = kit_hf.renderizar([kit_hf.multikill(kit, riot, grupo[-1], len(grupo), f"{campeao} {proj['funcao']}")])
        card = kout[-1] + 0.4

    # reação em tela cheia: 0,3 s depois da última kill, dura 'tela_cheia' e volta ao split antes do fim
    fc_a = min(total - depois_s - 0.5, kout[-1] + 0.3) if kout else total
    if reacao:
        ra_out = S.mapear(reacao[0], mapa)
        if ra_out is not None:
            fc_a = min(total - depois_s - 0.5, max(fc_a, ra_out - 0.1))
    fc_b = min(total - 0.8, fc_a + tela_cheia)
    # 11/11: só fecha na webcam cheia se sobrar menos de 1 s; com frase longa, volta ao split e a fala continua
    if protegido and trechos and trechos[-1][1] <= protegido[1] + 0.05 and total - (fc_a + tela_cheia) < 1.0:
        fc_b = total  # depois da frase só havia tela cinza/TAB: fecha com a reação (sem voltar a uma tela morta)

    # textos: rótulo fixo + balão de pergunta (+ legendas karaokê só se pedidas)
    ass_nome = f"ref_{i}.ass"
    base = None
    if s.get("legendas"):
        S.LEG_Y = R_CAM_H + R_JOGO_H - 40
        if S.ass_karaoke(transcricao, mapa, [], pasta / f"ref_{i}_leg.ass", proj.get("correcoes_legenda")) is not False:
            base = pasta / f"ref_{i}_leg.ass"
    balao = s.get("balao")
    cta = s.get("cta")
    cta_t = None
    if cta:
        ini_cta = max(fc_b + 0.1, total - 1.8)
        if ini_cta > total - 0.8:      # acabou com a webcam cheia: o convite entra por cima dela, mais em baixo
            cta_t = (max(0.0, total - 1.6), total, cta, H - 260)
        else:
            cta_t = (ini_cta, total, cta, R_CAM_H + R_JOGO_H - 330)
    _ass_extra(pasta / ass_nome, s.get("rotulo", ""), (1.5, 3.5, balao) if balao else None, base, cta_t)

    garantir_assets(emojis=(s.get("emoji", "fire"),))
    emo = emoji_png(s.get("emoji", "fire"))
    ev = [("boom.wav", k - 0.05) for k in kout]
    if balao:
        ev.append(("pop.wav", 1.5))
    meme = s.get("meme")
    meme_arq = achar_meme(meme)
    if meme and meme_arq:
        q = meme.get("quando", "kill")
        dur_m = min(2.0, float(meme.get("dur", 1.5)))
        t_pop = (kout[-1] + 0.2 if q == "kill" and kout else fc_b + 0.1 if q == "reacao" else float(q))
        ev.append(("pop.wav", max(0.0, min(total - dur_m, t_pop))))
    sfx = trilha_sfx(ev, total, pasta / f"ref_{i}_sfx.wav")

    # regra 11: música a -27 dB, drop na kill principal (a última do lance), ducking nas falas
    musica = None if s.get("musica") is False else escolher_musica(s.get("musica_contexto", "acao"))
    mus_wav = None
    if musica and kout:
        falas_out = []
        for fa, fb in falas(transcricao):
            a_o, b_o = S.mapear(fa, mapa), S.mapear(fb, mapa)
            if a_o is not None or b_o is not None:
                falas_out.append((a_o if a_o is not None else 0.0, b_o if b_o is not None else total))
        mus_wav = trilha_musica(musica, total, kout[-1], falas_out, pasta / f"ref_{i}_musica.wav")
    cortes_out = [so for _, _, so in mapa[1:]]  # regra 10: flash de 0,2 s em cada corte entre trechos

    inp, offs, cam_offs, k_cam = [], [], [], []
    for a, b in trechos:
        e, o = E.entrada(video, a)
        inp += e
        offs.append(o)
    for a, b in trechos:
        e, o = E.entrada(cam, a)
        k_cam.append(sum(1 for x in inp if x == "-i"))
        inp += e
        cam_offs.append(o)

    def idx():
        return sum(1 for x in inp if x == "-i")

    n = len(trechos)
    rx, ry, rw, rh = s.get("rosto") or [294, 150, 1332, 790]
    fx, fy, fw, fh = s.get("rosto_cheio") or [656, 0, 608, 1080]
    f = ""
    for j, (a, b) in enumerate(trechos):
        d = b - a
        zj, xj, yj = janelas[j]
        f += (f"[{j}:v]trim=start={offs[j]:.3f}:duration={d:.3f},setpts=PTS-STARTPTS,split[s{j}][h{j}];"
              f"[s{j}]crop=1920:{JOGO_SRC_H}:0:0,split[jf{j}][jb{j}];"
              f"[jb{j}]scale=480:480,boxblur=20:2,scale={QUADRO}:{QUADRO},eq=brightness=-0.12[jd{j}];"
              f"[jd{j}][jf{j}]overlay=0:{Y0_QUADRO}[q{j}];"
              f"[q{j}]zoompan=z='{zj}':x='{xj}':y='{yj}':d=1:s={W}x{R_JOGO_H}:fps=60[g{j}];"
              f"[h{j}]crop={HUD[2]}:{HUD[3]}:{HUD[0]}:{HUD[1]},scale={W}:{R_HUD_H}:flags=lanczos[u{j}];"
              f"[{j}:a]atrim=start={offs[j]:.3f}:duration={d:.3f},asetpts=PTS-STARTPTS,"
              f"afade=t=in:d=0.02,afade=t=out:st={d - 0.02:.3f}:d=0.02[a{j}];"
              f"[{k_cam[j]}:v]trim=start={cam_offs[j]:.3f}:duration={d:.3f},setpts=PTS-STARTPTS[c{j}];")
    f += "".join(f"[g{j}][a{j}]" for j in range(n)) + f"concat=n={n}:v=1:a=1[gv][ga];"
    f += "".join(f"[u{j}]" for j in range(n)) + f"concat=n={n}:v=1:a=0[hud];"
    f += "".join(f"[c{j}]" for j in range(n)) + f"concat=n={n}:v=1:a=0,split[ct][cf];"
    f += f"[ct]crop={rw}:{rh}:{rx}:{ry},scale={W}:{R_CAM_H}:flags=lanczos[cam];"
    # zoom de 8 % → 14 % (a margem de 8 % deixa a imagem tremer sem mostrar bordas) + tremor nos primeiros 0,45 s
    zf = f"0.08+0.06*min(1\\,max(0\\,(t-{fc_a:.3f})/{max(0.1, fc_b - fc_a):.3f}))"
    tx = f"22*sin(2*PI*26*t)*between(t\\,{fc_a:.3f}\\,{fc_a + 0.45:.3f})"
    ty = f"16*cos(2*PI*29*t)*between(t\\,{fc_a:.3f}\\,{fc_a + 0.45:.3f})"
    f += (f"[cf]crop={fw}:{fh}:{fx}:{fy},scale=w='2*trunc({W}*(1+{zf})/2)':h='2*trunc({H}*(1+{zf})/2)':eval=frame,"
          f"crop={W}:{H}:'(iw-{W})/2+({tx})':'(ih-{H})/2+({ty})'[full];")
    cor = kit_hf.tema(campeao).get("cor", "#8A4DFF").replace("#", "0x")
    f += (f"color=c=black:s={W}x{H}:r=60:d={total:.3f}[base];[base][cam]overlay=0:0[b1];"
          f"[b1][gv]overlay=0:{R_CAM_H}[b2];[b2][hud]overlay=0:{R_CAM_H + R_JOGO_H}[b3];"
          f"[b3]drawbox=x=0:y={R_CAM_H - 2}:w={W}:h=4:color={cor}@0.95:t=fill[b4]")
    ult, nv = "b4", 0

    def sobrepor(fonte, t0, x, y, extra_in, filtro=""):
        nonlocal f, ult, nv
        k = idx()
        inp.extend(extra_in + ["-i", str(fonte)])
        nv += 1
        f += (f";[{k}:v]{filtro}setpts=PTS-STARTPTS+{t0:.3f}/TB[w{nv}];"
              f"[{ult}][w{nv}]overlay={x}:{y}:eof_action=pass[o{nv}]")
        ult = f"o{nv}"

    if card is not None:
        # O card é confirmação, não protagonista: ocupa menos de 60% da largura e deixa a jogada legível.
        sobrepor(webms[0], card, (W - 620) // 2, R_CAM_H + 54, ["-c:v", "libvpx-vp9"], "scale=620:-2,")
    if fc_b > fc_a:
        f += f";[{ult}][full]overlay=0:0:enable='between(t\\,{fc_a:.3f}\\,{fc_b:.3f})'[fc]"
        ult = "fc"
    f += f";[{ult}]subtitles={ass_nome}[t1]"
    ult = "t1"
    if emo and s.get("rotulo"):
        largura = int(len(s["rotulo"]) * 62 * 0.66)
        sobrepor(emo, 0.0, min(W - 90, 540 + largura // 2 + 14), R_CAM_H - 46 - 38, ["-loop", "1", "-t", f"{total:.3f}"],
                 "format=rgba,scale=76:76,")
    # meme (regra 10, opção 3 do Bruno): 1 GIF/PNG de assets/vfx, até 2 s, no clímax ou na reação, canto do jogo
    meme = s.get("meme")
    if meme:
        arq = meme_arq
        if arq is None:
            print(f"    aviso: meme não encontrado ({meme.get('arquivo') or meme.get('busca')}) — Short sai sem o meme")
        else:
            dur = min(2.0, float(meme.get("dur", 1.5)))
            q = meme.get("quando", "kill")
            t_m = (kout[-1] + 0.2 if q == "kill" and kout else fc_b + 0.1 if q == "reacao" else float(q))
            t_m = max(0.0, min(total - dur, t_m))
            ext = arq.suffix.lower()
            if ext == ".gif":
                extra = ["-ignore_loop", "0", "-t", f"{dur:.2f}"]
            elif ext in {".mp4", ".mov", ".webm", ".mkv", ".wmv", ".avi"}:
                extra = ["-t", f"{dur:.2f}"]          # vídeo: só a imagem (o som do meme não entra por enquanto)
            else:
                extra = ["-loop", "1", "-t", f"{dur:.2f}"]
            larg = int(meme.get("largura", 380))
            sobrepor(arq, t_m, W - larg - 30, R_CAM_H + 330, extra,  # abaixo do card do multikill
                     f"format=rgba,scale={larg}:-2,fade=t=in:st=0:d=0.12:alpha=1,"
                     f"fade=t=out:st={dur - 0.2:.2f}:d=0.2:alpha=1,")
            # 'sobrepor' abre a camada às t_m; fecha depois de 'dur' (eof_action=pass)
            ev_meme = pasta / f"ref_{i}_meme.txt"
            ev_meme.write_text(f"{arq.name} {t_m:.2f}-{t_m + dur:.2f}", encoding="utf-8")
            print(f"    meme: {arq.name} de {t_m:.1f} a {t_m + dur:.1f} s")

    # flash branco de 0,2 s nos cortes (pico no corte, some em 0,1 s para cada lado)
    for nc, c in enumerate(cortes_out):
        f += (f";[{ult}]drawbox=x=0:y=0:w={W}:h={H}:color=white@0.55:t=fill:"
              f"enable='between(t\\,{c - 0.06:.3f}\\,{c + 0.06:.3f})',"
              f"drawbox=x=0:y=0:w={W}:h={H}:color=white@0.25:t=fill:"
              f"enable='between(t\\,{c - 0.1:.3f}\\,{c - 0.06:.3f})+between(t\\,{c + 0.06:.3f}\\,{c + 0.1:.3f})'[fl{nc}]")
        ult = f"fl{nc}"
    f += f";[{ult}]null[v]"
    k = idx()
    inp += ["-i", str(sfx)]
    f += f";[{k}:a]volume=1.0[sx]"
    if mus_wav:
        k2 = idx()
        inp += ["-i", str(mus_wav)]
        f += f";[{k2}:a]volume=1.0[mu];[ga][sx][mu]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.95[am]"
    else:
        f += ";[ga][sx]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[am]"

    saida = E.SAIDA / f"{nome}.mp4"
    E.ffmpeg(inp + ["-filter_complex", f, "-map", "[v]", "-map", "[am]"] + E.NVENC + E.AUDIO +
             ["-t", f"{total:.3f}", "-movflags", "+faststart", str(saida)], cwd=pasta)
    if not E.primeiro_frame_ok(saida):
        raise RuntimeError(f"{saida.name} começa com ecrã preto")
    v = {"tipo": "short", "ficheiro": str(saida.relative_to(E.PASTA)), "duracao_s": round(E.duracao(saida), 1),
         "texto_topo": s.get("rotulo", ""), "nota": s.get("nota", ""), "variante": "REF",
         "legendas": bool(base), "trechos": trechos, "kills_gravacao": kills, "offset_riot": off,
         "tela_cheia": [round(fc_a, 2), round(fc_b, 2)]}
    v["tiktok"] = E.versao_tiktok(v, nome, pasta)
    return v


def main(projeto, so=None):
    pasta = E.TRABALHO / projeto
    info = json.loads((pasta / "momentos.json").read_text(encoding="utf-8"))
    proj = json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))
    tr_nome = proj.get("transcricao_din", "transcricao.json")
    transcricao = json.loads((pasta / tr_nome).read_text(encoding="utf-8"))["segmentos"]
    transcricao = [s for s in transcricao if s["fim"] - s["inicio"] <= 30 and s.get("palavras")]
    transcricao = aplicar_dicionario(transcricao, proj.get("correcoes_legenda"))
    riot_base = json.loads((pasta / "riot.json").read_text(encoding="utf-8")) if (pasta / "riot.json").exists() else None
    video = Path(info["gravacao"])
    video = video if video.is_absolute() else E.PASTA / video
    cam = video.parent / f"CAM_{video.stem.replace(' ', '_')}.mp4"
    cam = cam if cam.exists() else None
    out = []
    for i, s in enumerate(proj["shorts_v2"], 1):
        if so and i not in so:
            continue
        # gravação com várias partidas (11/11): "partida": n → riot_j<n>.json
        riot = (json.loads((pasta / f"riot_j{s['partida']}.json").read_text(encoding="utf-8"))
                if s.get("partida") else riot_base)
        if s.get("modelo") == "referencia":
            print(f"  Short referência {i}: {s.get('rotulo', '')}...")
            v = render_ref(projeto, i, s, proj, transcricao, video, cam, pasta, riot)
            print(f"    {v['duracao_s']} s · TikTok {v['tiktok']['mb']} MB · tela cheia {v['tela_cheia']}")
            out.append(v)
            continue
        print(f"  Short v2 {i}: {s['topo'].splitlines()[0]}...")
        v = render(projeto, i, s, proj, transcricao, video, cam, pasta, riot)
        print(f"    {v['duracao_s']} s · TikTok {v['tiktok']['mb']} MB · legendas: {'sim' if v['legendas'] else 'não'}"
              f" · zoom na webcam: {len(v['zoom_webcam'])}")
        out.append(v)
    (pasta / "edicao_v2.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    main(sys.argv[1], so=[int(x) for x in sys.argv[2:]] or None)
