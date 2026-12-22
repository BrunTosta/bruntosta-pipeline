"""Deteta as melhores jogadas de cada gravação.

Uso:
  .venv\\Scripts\\python.exe scripts\\detetar_jogadas.py                 (todas as gravações em entrada\\)
  .venv\\Scripts\\python.exe scripts\\detetar_jogadas.py "C:\\...\\video.mp4"

Para cada gravação:
  1. Cria uma cópia leve (só a zona do jogo, 320x180 a 10 fps) e extrai o áudio, com a placa gráfica.
  2. Áudio: volume acima do "normal" da partida (anunciador, lutas, gritos) + impactos (onsets).
  3. Imagem: movimento no ecrã do jogo + mudanças de cena (PySceneDetect).
  4. Descobre onde está a partida (salta lobby, seleção de campeões e ecrã final).
  5. Junta picos próximos num "momento", pontua-o e aplica as margens (5 s antes, 4 s depois).
  6. Grava trabalho\\<projeto>\\momentos.json e uma imagem por momento em trabalho\\<projeto>\\previa\\.
"""
import json
import re
from datetime import datetime
import subprocess
import sys
from pathlib import Path

import cv2
import librosa
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scenedetect import ContentDetector, detect
from scipy.ndimage import median_filter, uniform_filter1d

import ler_kda

PASTA = Path(__file__).resolve().parent.parent
ENTRADA = PASTA / "entrada"
TRABALHO = PASTA / "trabalho"
LAYOUTS = json.loads((PASTA / "config" / "layouts.json").read_text(encoding="utf-8"))

PASSO = 0.5          # segundos por "bloco" de análise
FPS_PROXY = 10
MARGEM_ANTES = 5.0   # regra fixa: nunca menos de 5 s antes do lance
MARGEM_DEPOIS = 4.0  # regra fixa: nunca menos de 4 s depois do lance
JUNTAR_SE_MENOS_DE = 8.0  # picos a menos de 8 s um do outro são o mesmo momento
EXTENSOES = {".mp4", ".mkv", ".mov"}
# 18/12 (Bloco 3): clipes que a Rita marcou ao vivo, voz isolada, pós-morte e aptidão para Short
CLIPES_RITA = TRABALHO / "coach_lol" / "clipes.jsonl"
BONUS_CLIPE_RITA = 4.5
POS_MORTE_GUARDA_S = 6.0     # os primeiros 6 s depois de morrer ficam (é onde sai a bronca/zoeira da Rita)
SAIDA_FONTE_S = 15.0         # depois de renascer, 15 s saindo da fonte não contam
SATURACAO_MIN_SHORT = 18.0   # janela do jogo escura/preta
MOVIMENTO_MIN_SHORT = 1.2    # tela parada


def mmss(seg):
    seg = int(seg)
    return f"{seg // 3600}:{seg % 3600 // 60:02d}:{seg % 60:02d}" if seg >= 3600 else f"{seg // 60}:{seg % 60:02d}"


def nome_projeto(video):
    return re.sub(r"[^\w\-]+", "_", video.stem).strip("_")


def info_video(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height:format=duration", "-of", "json", str(video)],
                       capture_output=True, text=True, check=True)
    j = json.loads(r.stdout)
    s = j["streams"][0]
    return int(s["width"]), int(s["height"]), float(j["format"]["duration"])


# ---------------------------------------------------------------- 1. extração

def extrair(video, pasta, layout):
    proxy, audio = pasta / "proxy.mp4", pasta / "audio.wav"
    if proxy.exists() and audio.exists():
        return proxy, audio
    x, y, w, h = layout["jogo"]
    print("  a preparar cópia leve e áudio (placa gráfica)...")
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-hwaccel", "cuda", "-i", str(video),
        "-map", "0:v:0", "-vf", f"fps={FPS_PROXY},crop={w}:{h}:{x}:{y},scale=320:180",
        "-c:v", "h264_nvenc", "-preset", "p1", "-cq", "30", str(proxy),
        "-map", "0:a:0", "-ac", "1", "-ar", "16000", str(audio),
    ], check=True)
    return proxy, audio


def n_faixas_audio(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                        "-of", "csv=p=0", str(video)], capture_output=True, text=True)
    return len([l for l in r.stdout.split() if l.strip()])


def extrair_voz(video, pasta):
    """18/12: faixa 0:a:1 (vozes sem o jogo) quando a gravação tem; None se não tem."""
    voz = pasta / "voz.wav"
    if voz.exists():
        return voz
    if n_faixas_audio(video) < 2:
        return None
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(video), "-map", "0:a:1",
                    "-ac", "1", "-ar", "16000", str(voz)], check=True)
    return voz


# ---------------------------------------------------------------- 2. áudio

def sinais_audio(audio, n_blocos):
    y, sr = librosa.load(str(audio), sr=16000, mono=True)
    hop = int(sr * PASSO)
    rms = librosa.feature.rms(y=y, frame_length=hop * 2, hop_length=hop)[0]
    db = librosa.amplitude_to_db(rms + 1e-9)
    base = median_filter(db, size=int(60 / PASSO), mode="nearest")  # o "normal" do último minuto
    excesso = np.clip(db - base, 0, None)
    onset = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop // 4)
    onset = onset[: len(onset) // 4 * 4].reshape(-1, 4).max(axis=1)  # agrega para blocos de 0,5 s
    return _ajustar(excesso, n_blocos), _ajustar(onset, n_blocos)


def sinal_voz(voz, n_blocos):
    """Quanto a voz (Bruno + Rita) está acima do normal dela, por bloco de 0,5 s."""
    if voz is None:
        return np.zeros(n_blocos)
    y, sr = librosa.load(str(voz), sr=16000, mono=True)
    hop = int(sr * PASSO)
    db = librosa.amplitude_to_db(librosa.feature.rms(y=y, frame_length=hop * 2, hop_length=hop)[0] + 1e-9)
    base = median_filter(db, size=int(60 / PASSO), mode="nearest")
    return _ajustar(np.clip(db - base, 0, None), n_blocos)


def inicio_gravacao(video):
    """Hora de início pelo nome que o OBS dá (2026-12-12 16-12-41.mp4); None se o nome não segue o padrão."""
    m = re.search(r"(\d{4}-\d{2}-\d{2})[ _](\d{2})-(\d{2})-(\d{2})", Path(video).stem)
    if not m:
        return None
    return datetime.fromisoformat(f"{m.group(1)}T{m.group(2)}:{m.group(3)}:{m.group(4)}")


def clipes_da_rita(video, duracao, arquivo=None):
    """18/12: lê trabalho/coach_lol/clipes.jsonl (antes nenhum script lia) e devolve os clipes que caem nesta
    gravação, em segundos do vídeo: hora do clipe - início da gravação."""
    arquivo = Path(arquivo) if arquivo else CLIPES_RITA
    ini = inicio_gravacao(video)
    if ini is None or not arquivo.exists():
        return []
    achados = []
    for linha in arquivo.read_text(encoding="utf-8").splitlines():
        try:
            c = json.loads(linha)
            t = (datetime.fromisoformat(c["hora"]) - ini).total_seconds()
        except Exception:
            continue
        if not 0 <= t <= duracao:
            continue
        achados.append({"t_s": round(t, 1), "de_s": round(max(0.0, t - float(c.get("de_s_atras", 30))), 1),
                        "ate_s": round(min(duracao, t + float(c.get("ate_s_depois", 5))), 1),
                        "tipo": c.get("tipo", "clipe"), "o_que": c.get("o_que", "")})
    return achados


def bonus_clipes(clipes, n):
    bonus = np.zeros(n)
    for c in clipes:
        bonus[int(c["de_s"] / PASSO):min(n, int(c["ate_s"] / PASSO) + 1)] += BONUS_CLIPE_RITA
    return bonus


def aptidao_short(m, saturacao, movimento, vertical_cru=False):
    """18/12: marca apto_short=False com o motivo (jogo escuro/preto, tela parada, gravação vertical crua)."""
    a, b = int(m["inicio_s"] / PASSO), max(int(m["inicio_s"] / PASSO) + 1, int(m["fim_s"] / PASSO))
    sat = float(np.mean(saturacao[a:b])) if a < len(saturacao) else 0.0
    mov = float(np.mean(movimento[a:b])) if a < len(movimento) else 0.0
    motivos = []
    if vertical_cru:
        motivos.append("gravação vertical crua da live (barra de meta/webcam): não reciclar")
    if sat < SATURACAO_MIN_SHORT:
        motivos.append(f"jogo escuro ou preto (saturação {sat:.1f} < {SATURACAO_MIN_SHORT:g})")
    if mov < MOVIMENTO_MIN_SHORT:
        motivos.append(f"tela parada (movimento {mov:.2f} < {MOVIMENTO_MIN_SHORT:g})")
    m["saturacao_media"], m["movimento_medio"] = round(sat, 1), round(mov, 2)
    m["apto_short"] = not motivos
    if motivos:
        m["motivo_nao_apto"] = "; ".join(motivos)
    return m


def _ajustar(a, n):
    return np.pad(a, (0, max(0, n - len(a))))[:n].astype(float)


# ---------------------------------------------------------------- 3. imagem

def sinais_imagem(proxy, n_blocos):
    """Movimento, "verde do mapa" e saturação por bloco, a partir da cópia leve."""
    cap = cv2.VideoCapture(str(proxy))
    movimento, verde, saturacao, anterior = [], [], [], None
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        cinza = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.int16)
        movimento.append(0.0 if anterior is None else float(np.abs(cinza - anterior).mean()))
        anterior = cinza
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        # relva/selva do Summoner's Rift: tons verdes a castanhos, com alguma saturação
        mascara = (hsv[..., 0] >= 25) & (hsv[..., 0] <= 95) & (hsv[..., 1] > 45) & (hsv[..., 2] > 35)
        verde.append(float(mascara.mean()))
        saturacao.append(float(hsv[..., 1].mean()))
    cap.release()
    por_bloco = int(FPS_PROXY * PASSO)
    agrega = lambda a: _ajustar(np.array(a[: len(a) // por_bloco * por_bloco]).reshape(-1, por_bloco).mean(axis=1), n_blocos)
    return agrega(movimento), agrega(verde), agrega(saturacao)


def mascara_morte(saturacao, em_jogo):
    """Ecrã cinzento de morte: saturação abaixo de 72 % do normal da partida (medido: morto 44–64, vivo 95–113)."""
    if not em_jogo.any():
        return np.zeros_like(em_jogo)
    morto = (saturacao < 0.72 * np.median(saturacao[em_jogo])) & em_jogo
    morto = _fechar(morto, int(3 / PASSO), True)    # junta pedaços separados por menos de 3 s
    morto = _fechar(morto, int(4 / PASSO), False)   # ignora quedas com menos de 4 s (efeitos, base)
    return morto


def cortes_de_cena(proxy, n_blocos):
    cenas = detect(str(proxy), ContentDetector(threshold=27.0), show_progress=False)
    marca = np.zeros(n_blocos)
    for inicio, _ in cenas[1:]:
        i = int(inicio.seconds / PASSO)
        if i < n_blocos:
            marca[i] = 1
    return marca


# ---------------------------------------------------------------- 4. onde está a partida

def mascara_partida(verde):
    """Blocos em jogo: o mapa (verde) domina numa janela de 20 s. Fecha buracos curtos (mortes, loja)."""
    suave = uniform_filter1d(verde, size=int(20 / PASSO))
    em_jogo = suave > 0.12
    # fecha buracos até 60 s (ecrã cinzento de morte, base) e remove ilhas com menos de 60 s
    em_jogo = _fechar(em_jogo, int(60 / PASSO), True)
    em_jogo = _fechar(em_jogo, int(60 / PASSO), False)
    return em_jogo


def _fechar(mask, tamanho, valor_buraco):
    m = mask.copy()
    i = 0
    while i < len(m):
        if m[i] != valor_buraco:
            j = i
            while j < len(m) and m[j] != valor_buraco:
                j += 1
            if j - i < tamanho and i > 0 and j < len(m):
                m[i:j] = valor_buraco
            i = j
        else:
            i += 1
    return m


def segmentos(mask):
    segs, i = [], 0
    while i < len(mask):
        if mask[i]:
            j = i
            while j < len(mask) and mask[j]:
                j += 1
            segs.append((i * PASSO, j * PASSO))
            i = j
        else:
            i += 1
    return segs


# ---------------------------------------------------------------- 5. momentos

def zscore(a, mask):
    v = a[mask]
    if len(v) == 0 or v.std() == 0:
        return np.zeros_like(a)
    return (a - np.median(v)) / (v.std() + 1e-9)


def bonus_kda(kda, n):
    """Kills lidos no HUD valem muito mais do que barulho: +3 nos 4 s antes de cada kill, +2 extra por kill em multikill."""
    bonus = np.zeros(n)
    if not kda:
        return bonus
    em_multi = {t for m in kda["multikills"] for t in kda["kills"] if m["inicio_s"] <= t <= m["fim_s"]}
    for t in kda["kills"]:
        a, b = max(0, int((t - 4) / PASSO)), min(n, int((t + 1) / PASSO))
        bonus[a:b] += 3 + (2 if t in em_multi else 0)
    for t in kda["assists"]:
        a, b = max(0, int((t - 4) / PASSO)), min(n, int((t + 1) / PASSO))
        bonus[a:b] += 1
    return bonus


def encontrar_momentos(excesso, onset, movimento, cenas, em_jogo, morto, duracao, kda=None, voz=None, clipes=None):
    vivo = em_jogo & ~morto
    pont = (1.0 * zscore(excesso, vivo) + 0.5 * zscore(onset, vivo)
            + 0.4 * zscore(movimento, vivo) + 0.3 * cenas)
    pont = uniform_filter1d(pont, size=3)  # suaviza 1,5 s
    pont += bonus_kda(kda, len(pont))
    if voz is not None and np.any(voz):
        # 18/12: voz isolada só conta onde há movimento real no jogo (conversa com a tela parada não vira Short)
        pont += 0.5 * np.clip(zscore(voz, vivo), 0, None) * (movimento >= MOVIMENTO_MIN_SHORT)
    if clipes:
        pont += bonus_clipes(clipes, len(pont))
    # morto: depois dos primeiros 6 s (bronca/zoeira da Rita) o lance já acabou; só a espera cinza é suprimida
    guarda = int(POS_MORTE_GUARDA_S / PASSO)
    espera = morto.copy()
    for ini, _ in segmentos(morto):
        a = int(ini / PASSO)
        espera[a:a + guarda] = False
    pont[espera] = np.minimum(pont[espera], 0) - 1
    # 15 s depois de renascer: a sair da fonte
    for _, fim in segmentos(morto):
        b = int(fim / PASSO)
        pont[b:b + int(SAIDA_FONTE_S / PASSO)] = -np.inf
    # primeiros 90 s de cada partida: saída da fonte, nunca há luta
    for ini, _ in segmentos(em_jogo):
        a = int(ini / PASSO)
        pont[a:a + int(90 / PASSO)] = -np.inf
    pont[~em_jogo] = -np.inf
    limiar = np.percentile(pont[em_jogo], 92) if em_jogo.any() else np.inf
    picos = np.where(pont >= limiar)[0]

    grupos = []
    for i in picos:
        if grupos and (i - grupos[-1][-1]) * PASSO <= JUNTAR_SE_MENOS_DE:
            grupos[-1].append(i)
        else:
            grupos.append([i])

    momentos = []
    for g in grupos:
        lance_ini, lance_fim = g[0] * PASSO, (g[-1] + 1) * PASSO
        valores = pont[g[0]:g[-1] + 1]
        valores = valores[np.isfinite(valores)]
        pico = (g[0] + int(np.argmax(valores))) * PASSO
        # pontuação: intensidade do pico + quanto tempo a ação se manteve acima do limiar
        score = float(valores.max() + 0.25 * np.clip(valores - limiar, 0, None).sum())
        # morreu no lance ou até 6 s depois? (bom para "piores jogadas", mau para Shorts de destaque)
        a, b = int(lance_ini / PASSO), int((lance_fim + 6) / PASSO)
        morreu = bool(morto[a:b].any())
        kills = mortes = 0
        multikill = None
        if kda:  # o HUD manda: mortes e kills lidos no KDA
            kills = int(sum(lance_ini - 4 <= t <= lance_fim + 1 for t in kda["kills"]))
            mortes = int(sum(lance_ini - 2 <= t <= lance_fim + 6 for t in kda["mortes"]))
            morreu = mortes > 0
            multi = [m for m in kda["multikills"] if m["inicio_s"] <= lance_fim + 1 and m["fim_s"] >= lance_ini - 4]
            multikill = max(multi, key=lambda m: m["kills"]) if multi else None
        de_rita = [c for c in (clipes or []) if c["de_s"] <= lance_fim and c["ate_s"] >= lance_ini]
        momentos.append({
            "clipe_rita": de_rita[0] if de_rita else None,
            "kills": kills, "mortes": mortes, "multikill": multikill,
            "terminou_em_morte": morreu,
            "lance_inicio_s": round(lance_ini, 1),
            "lance_fim_s": round(lance_fim, 1),
            "pico_s": round(pico, 1),
            "inicio_s": round(max(0.0, lance_ini - MARGEM_ANTES), 1),
            "fim_s": round(min(duracao, lance_fim + MARGEM_DEPOIS), 1),
            "pontuacao": round(score, 2),
            "sinais_no_pico": {
                "volume_acima_normal_db": round(float(excesso[int(pico / PASSO)]), 1),
                "movimento": round(float(movimento[int(pico / PASSO)]), 1),
            },
        })
    momentos.sort(key=lambda m: -m["pontuacao"])
    for n, m in enumerate(momentos, 1):
        m["n"] = n
        m["duracao_s"] = round(m["fim_s"] - m["inicio_s"], 1)
        m["minuto"] = mmss(m["pico_s"])
    return momentos


# ---------------------------------------------------------------- 6. pré-visualização

def _fonte(tamanho):
    for f in ("C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf"):
        if Path(f).exists():
            return ImageFont.truetype(f, tamanho)
    return ImageFont.load_default()


def previa(video, momentos, pasta, layout, maximo=20):
    """Uma imagem por momento (frame do pico, zona do jogo) + folha com todas."""
    destino = pasta / "previa"
    destino.mkdir(exist_ok=True)
    for f in destino.glob("*.jpg"):
        f.unlink()
    x, y, w, h = layout["jogo"]
    fonte = _fonte(30)
    imagens = []
    for m in momentos[:maximo]:
        ficheiro = destino / f"{m['n']:02d}_{m['minuto'].replace(':', '-')}.jpg"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", str(m["pico_s"]),
                        "-i", str(video), "-frames:v", "1", "-vf", f"crop={w}:{h}:{x}:{y},scale=640:-2",
                        str(ficheiro)], check=True)
        im = Image.open(ficheiro).convert("RGB")
        d = ImageDraw.Draw(im)
        texto = f"#{m['n']}  {m['minuto']}   corte {mmss(m['inicio_s'])}-{mmss(m['fim_s'])}" + \
                (f"  {m['multikill']['tipo'].upper()}" if m.get("multikill") else f"  {m['kills']} KILL" if m.get("kills") else "") + \
                ("  [morreu]" if m["terminou_em_morte"] else "")
        d.rectangle([0, 0, im.width, 42], fill=(0, 0, 0))
        d.text((10, 5), texto, font=fonte, fill=(255, 215, 0))
        im.save(ficheiro, quality=88)
        m["previa"] = str(ficheiro.relative_to(PASTA))
        imagens.append(im)
    if imagens:
        colunas = 4
        linhas = (len(imagens) + colunas - 1) // colunas
        cw, ch = imagens[0].size
        folha = Image.new("RGB", (cw * colunas, ch * linhas), (20, 20, 20))
        for i, im in enumerate(imagens):
            folha.paste(im.resize((cw, ch)), ((i % colunas) * cw, (i // colunas) * ch))
        folha.save(pasta / "previa_todos.jpg", quality=85)


# ---------------------------------------------------------------- principal

def processar(video):
    video = Path(video)
    w, h, duracao = info_video(video)
    layout = LAYOUTS.get(f"{w}x{h}")
    if h > w:
        # 18/12: gravação vertical crua da live (barra de meta, webcam gigante) nunca vira Short reciclado
        raise SystemExit(f"{video.name} é vertical ({w}x{h}): gravação crua da live não é reciclada em Short. "
                         "Use a gravação horizontal da mesma partida.")
    if not layout:
        raise SystemExit(f"Formato {w}x{h} desconhecido: acrescenta-o a config\\layouts.json")
    projeto = nome_projeto(video)
    pasta = TRABALHO / projeto
    pasta.mkdir(parents=True, exist_ok=True)
    print(f"\n== {video.name}  ({w}x{h}, {mmss(duracao)})  → trabalho\\{projeto}")

    proxy, audio = extrair(video, pasta, layout)
    n = int(duracao / PASSO) + 1
    print("  a analisar áudio...")
    excesso, onset = sinais_audio(audio, n)
    print("  a analisar imagem e mudanças de cena...")
    movimento, verde, saturacao = sinais_imagem(proxy, n)
    cenas = cortes_de_cena(proxy, n)
    em_jogo = mascara_partida(verde)
    morto = mascara_morte(saturacao, em_jogo)
    partidas = segmentos(em_jogo)
    print("  partidas encontradas:", ", ".join(f"{mmss(a)}–{mmss(b)}" for a, b in partidas) or "nenhuma")
    print(f"  mortes detetadas: {len(segmentos(morto))}")

    kda = None
    if ler_kda.tem_modelos(f"{w}x{h}"):
        print("  a ler o KDA do HUD...")
        kda = ler_kda.ler_video(video, f"{w}x{h}")
        (pasta / "kda.json").write_text(json.dumps(kda, ensure_ascii=False, indent=1), encoding="utf-8")
        if kda.get("hud_inicio_s") is not None:  # partida = onde o HUD existe (o verde enganava na seleção)
            fora = np.ones(n, bool)
            fora[int(max(0, kda["hud_inicio_s"] - 5) / PASSO):int((kda["hud_fim_s"] + 5) / PASSO)] = False
            em_jogo &= ~fora
            morto &= em_jogo
            partidas = segmentos(em_jogo)
            print("  partida pelo HUD:", ", ".join(f"{mmss(a)}–{mmss(b)}" for a, b in partidas))
    voz_wav = extrair_voz(video, pasta)
    voz = sinal_voz(voz_wav, n)
    clipes = clipes_da_rita(video, duracao)
    print(f"  voz isolada: {'sim (0:a:1)' if voz_wav else 'não'} | clipes da Rita nesta gravação: {len(clipes)}")
    momentos = encontrar_momentos(excesso, onset, movimento, cenas, em_jogo, morto, duracao, kda, voz, clipes)
    for m in momentos:
        aptidao_short(m, saturacao, movimento)
    previa(video, momentos, pasta, layout)
    np.savez_compressed(pasta / "sinais.npz", excesso=excesso, onset=onset, movimento=movimento,
                        verde=verde, saturacao=saturacao, cenas=cenas, em_jogo=em_jogo, morto=morto)
    resultado = {
        "gravacao": str(video), "projeto": projeto, "formato": f"{w}x{h}", "layout": layout["nome"],
        "duracao_s": round(duracao, 1), "partidas": [{"inicio_s": a, "fim_s": b} for a, b in partidas],
        "mortes": [{"inicio_s": a, "fim_s": b} for a, b in segmentos(morto)],
        "margens": {"antes_s": MARGEM_ANTES, "depois_s": MARGEM_DEPOIS}, "clipes_rita": clipes, "momentos": momentos,
    }
    (pasta / "momentos.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"  {len(momentos)} momentos. Top 5:")
    for m in momentos[:5]:
        print(f"   #{m['n']}  pico {m['minuto']:>7}  corte {mmss(m['inicio_s'])}–{mmss(m['fim_s'])} "
              f"({m['duracao_s']:.0f} s)  pontuação {m['pontuacao']}"
              + (f"  [{m['multikill']['tipo']}]" if m.get("multikill") else f"  [{m['kills']} kill]" if m.get("kills") else "")
              + ("  [morreu]" if m["terminou_em_morte"] else "")
              + ("  [Rita marcou]" if m.get("clipe_rita") else "")
              + ("" if m.get("apto_short", True) else f"  [NÃO APTO: {m.get('motivo_nao_apto')}]"))
    return resultado


if __name__ == "__main__":
    alvos = sys.argv[1:] or sorted(str(p) for p in ENTRADA.iterdir() if p.suffix.lower() in EXTENSOES)
    if not alvos:
        raise SystemExit("Não há gravações em entrada\\.")
    for alvo in alvos:
        processar(alvo)
