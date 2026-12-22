"""Gerenciador de efeitos sonoros (15/11) — catálogo com licença + gatilhos por evento + mixagem numpy.

Regras (projeto + Bruno): só toca som com direito verificado. Este módulo NÃO baixa nada da internet.
Origem de cada som, por ordem de preferência:
  1. arquivo em assets/sfx/<nome>.wav registrado no catálogo com licença verde (CC0, Biblioteca de Áudio do YouTube,
     ou gravação do próprio Bruno) — entra pelo importar_manual() ou extrair_da_gravacao();
  2. versão SINTETIZADA aqui (matemática pura = verde), desenhada para soar como o papel pedido.
Sons de meme (vine boom, record scratch "de verdade") e sons da Riot baixados de terceiros ficam FORA (amarelo/vermelho):
o substituto sintetizado faz o mesmo papel sem risco de reclamação de direitos.

Uso típico:
    import sfx_manager as SM
    eventos = SM.eventos([("ON_COUNTER_INCREMENT", 4.55, {"valor": 3}), ("ON_PING_ICON_SHOW", 10.4, {}), ...])
    trilha = SM.build_sfx_audio_track(eventos, total_s, sr=48000)       # numpy (n, 2)
"""
import json
import subprocess
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "assets" / "sfx"
CATALOGO = PASTA / "catalogo_sfx.json"
SR = 48000
_rng = np.random.default_rng(2026)

# ------------------------------------------------------------------ catálogo
LICENCAS_VERDES = {"sintetizado", "gravacao_propria", "cc0", "youtube_audio_library"}


def catalogo():
    if CATALOGO.exists():
        return json.loads(CATALOGO.read_text(encoding="utf-8"))
    return {"_nota": "Só entram sons com licença verde. Campos: arquivo, origem, licenca, verificado_em.", "sons": {}}


def salvar_catalogo(c):
    PASTA.mkdir(parents=True, exist_ok=True)
    CATALOGO.write_text(json.dumps(c, ensure_ascii=False, indent=1), encoding="utf-8")


def _duracao(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def _ffmpeg_norm(entrada, destino, extra=""):
    # 18/12: loudnorm erra em som curto (< 3 s: mede pouca coisa e bombeia); SFX curto usa só o limitador em -1 dBFS.
    # O nível final de cada som ainda passa por _norm() na mixagem.
    final = "alimiter=limit=0.891:level=false" if _duracao(entrada) < 3.0 else "loudnorm=I=-16:TP=-1"
    af = "silenceremove=start_periods=1:start_threshold=-50dB," + (extra + "," if extra else "") + final
    r = subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(entrada), "-af", af,
                        "-ar", str(SR), "-ac", "2", str(destino)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-800:])


def validar(arquivo, min_s=0.03, max_s=8.0):
    """arquivo existe, abre, tem duração plausível e não é silêncio"""
    x = ler_wav(arquivo)
    dur = len(x) / SR
    pico = float(np.abs(x).max()) if len(x) else 0.0
    ok = min_s <= dur <= max_s and pico > 0.01
    return ok, {"duracao_s": round(dur, 3), "pico": round(pico, 3)}


def importar_manual(arquivo, nome, origem, licenca):
    """Registra um som que o Bruno trouxe de fonte com licença verde (ex.: Biblioteca de Áudio do YouTube, pacote CC0)."""
    if licenca not in LICENCAS_VERDES:
        raise ValueError(f"licença '{licenca}' não é verde: o som não entra no catálogo")
    destino = PASTA / f"{nome}.wav"
    _ffmpeg_norm(arquivo, destino)
    ok, info = validar(destino)
    if not ok:
        destino.unlink(missing_ok=True)
        raise ValueError(f"arquivo inválido/silencioso: {info}")
    c = catalogo()
    c["sons"][nome] = {"arquivo": destino.name, "origem": origem, "licenca": licenca, **info}
    salvar_catalogo(c)
    return destino


def extrair_da_gravacao(video, t0, t1, nome, faixa=2, descricao=""):
    """Recorta um som da PRÓPRIA gravação do Bruno (faixa 0:a:2 = só jogo). É o caminho limpo para sons do LoL."""
    tmp = PASTA / f"_{nome}_bruto.wav"
    PASTA.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t0:.3f}", "-t", f"{t1 - t0:.3f}", "-i", str(video),
                    "-map", f"0:a:{faixa}", "-ac", "2", "-ar", str(SR), str(tmp)], check=True)
    destino = PASTA / f"{nome}.wav"
    _ffmpeg_norm(tmp, destino)
    tmp.unlink(missing_ok=True)
    ok, info = validar(destino)
    c = catalogo()
    c["sons"][nome] = {"arquivo": destino.name, "origem": f"gravação {Path(video).name} {t0:.2f}-{t1:.2f} ({descricao})",
                       "licenca": "gravacao_propria", "valido": ok, **info}
    salvar_catalogo(c)
    return destino


# ------------------------------------------------------------------ áudio util
def ler_wav(p):
    w = wave.open(str(p))
    x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    x = x.reshape(-1, w.getnchannels())
    if w.getframerate() != SR:
        n = int(len(x) * SR / w.getframerate())
        x = np.stack([np.interp(np.linspace(0, len(x) - 1, n), np.arange(len(x)), x[:, c]) for c in range(x.shape[1])], 1)
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    return x.astype(np.float32)


def _t(d):
    return np.arange(int(SR * d)) / SR


def _bp(x, lo, hi, ordem=2):
    return sosfilt(butter(ordem, [lo, hi], "band", fs=SR, output="sos"), x)


def _lp(x, f, ordem=2):
    return sosfilt(butter(ordem, f, "low", fs=SR, output="sos"), x)


def _hp(x, f, ordem=2):
    return sosfilt(butter(ordem, f, "high", fs=SR, output="sos"), x)


def _sala(x, dur=0.35, mix=0.22, brilho=6000):
    """reverb curto por convolução com ruído decaindo (dá 'corpo' e tira o som 'seco de computador')"""
    t = _t(dur)
    ir = _lp(_rng.standard_normal(len(t)), brilho) * np.exp(-t * 9)
    ir /= np.abs(ir).sum() + 1e-9
    molhado = fftconvolve(x, ir)[: len(x) + len(t)]
    seco = np.pad(x, (0, len(molhado) - len(x)))
    return seco * (1 - mix) + molhado * mix * 6


def _estereo(x, larg=0.0):
    """espalha levemente (atraso de alguns ms num canal)"""
    d = int(SR * 0.0006 * larg * 10)
    e = np.pad(x, (0, d))
    r = np.pad(x, (d, 0))
    return np.stack([e, r], 1)


def _norm(x, pico_db=-1.0):
    m = np.abs(x).max() + 1e-9
    return (x / m * 10 ** (pico_db / 20)).astype(np.float32)


def _fm(f, t, idx=2.0, razao=1.4):
    return np.sin(2 * np.pi * f * t + idx * np.sin(2 * np.pi * f * razao * t))


# ------------------------------------------------------------------ sons sintetizados (substitutos verdes)
def s_ui_pop():
    t = _t(0.16)
    f = 260 + 1400 * (1 - np.exp(-t * 60))
    corpo = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 32)
    clique = _bp(_rng.standard_normal(len(t)), 1500, 7000) * np.exp(-t * 400) * 0.6
    return _estereo(_sala(corpo + clique, 0.12, 0.12), 0.3)


def s_whoosh_fast():
    t = _t(0.34)
    env = np.sin(np.pi * np.clip(t / 0.34, 0, 1)) ** 1.6
    ruido = _rng.standard_normal(len(t))
    centro = 350 + 3200 * np.sin(np.pi * t / 0.34) ** 2
    saida = np.zeros_like(ruido)
    for k in range(0, len(t), 512):                          # filtro passa-faixa que varre (o "vuuum")
        c = centro[k]
        saida[k:k + 512] = _bp(ruido[max(0, k - 2048):k + 512], c * 0.6, min(c * 1.6, 20000))[-len(ruido[k:k + 512]):]
    x = saida * env
    e = x * np.linspace(1.0, 0.35, len(x))                  # passa da esquerda para a direita
    d = x * np.linspace(0.35, 1.0, len(x))
    return np.stack([e, d], 1)


def s_counter_tick():
    t = _t(0.16)
    clique1 = _bp(_rng.standard_normal(len(t)), 2500, 9000) * np.exp(-t * 500)
    clique2 = np.roll(clique1, int(SR * 0.018)) * 0.7
    metal = _fm(2350, t, 1.2, 2.71) * np.exp(-t * 38) * 0.5
    grave = np.sin(2 * np.pi * 120 * t) * np.exp(-t * 30) * 0.8
    return _estereo(_sala(clique1 + clique2 + metal + grave, 0.15, 0.15), 0.2)


def s_alerta_perigo():          # substituto do "danger ping": duas notas descendo, timbre de alerta
    t = _t(0.62)
    nota = np.where(t < 0.15, 880.0, 587.3)
    tom = np.sign(np.sin(2 * np.pi * np.cumsum(nota) / SR)) * 0.35 + _fm(1, t, 0) * 0 + np.sin(2 * np.pi * np.cumsum(nota) / SR) * 0.65
    env = np.where(t < 0.15, np.exp(-t * 9), np.exp(-(t - 0.15) * 6)) * np.minimum(1, t * 600)
    return _estereo(_sala(_lp(tom * env, 4000), 0.4, 0.3), 0.4)


def s_ping_interrogacao():      # substituto do ping "?": duas notas subindo, sino FM com cauda
    t = _t(0.75)
    a = _fm(1046.5, t, 1.6, 2.0) * np.exp(-t * 14) * (t < 0.14)
    t2 = np.clip(t - 0.12, 0, None)
    b = _fm(1568.0, t2, 1.8, 2.0) * np.exp(-t2 * 6) * (t >= 0.12)
    brilho = np.sin(2 * np.pi * 3136 * t2) * np.exp(-t2 * 12) * 0.25 * (t >= 0.12)
    return _estereo(_sala((a + b + brilho) * np.minimum(1, t * 900), 0.5, 0.3), 0.5)


def s_boom_grave():             # substituto de "vine boom": sub que cai + transiente saturado + cauda
    t = _t(1.3)
    f = 70 * np.exp(-t * 2.2) + 32
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.2)
    trans = np.tanh(_lp(_rng.standard_normal(len(t)), 1800) * 3) * np.exp(-t * 45) * 0.6
    x = np.tanh((sub + trans) * 2.2)
    return _estereo(_sala(x, 0.6, 0.18, 2500), 0.2)


def s_level_up_ding():          # "acerto!" irônico: arpejo de sinos C6-E6-G6
    t = _t(1.1)
    x = np.zeros_like(t)
    for i, f in enumerate((1046.5, 1318.5, 1568.0)):
        ti = np.clip(t - i * 0.075, 0, None)
        x += _fm(f, ti, 1.4, 3.5) * np.exp(-ti * 4.5) * (t >= i * 0.075)
    return _estereo(_sala(x * np.minimum(1, t * 900), 0.7, 0.3), 0.6)


def s_record_scratch():         # substituto de "record scratch": ruído ressonante com tom indo e voltando
    t = _t(0.42)
    tom = 900 + 700 * np.sin(2 * np.pi * 7 * t) * np.exp(-t * 2)
    ruido = _rng.standard_normal(len(t))
    x = np.zeros_like(t)
    for k in range(0, len(t), 256):
        c = tom[k]
        x[k:k + 256] = _bp(ruido[max(0, k - 1024):k + 256], c * 0.85, c * 1.15, 2)[-len(ruido[k:k + 256]):]
    x = np.tanh(x * 4) * np.minimum(1, t * 300) * np.exp(-t * 3)
    return _estereo(x, 0.1)


def s_freeze_click():            # 18/12: congela a imagem + círculo no detalhe (replay do detalhe decisivo, ref. Mewse 15/12)
    t = _t(0.22)
    clique = _hp(np.random.default_rng(7).standard_normal(len(t)), 2500) * np.exp(-t * 90)
    tom = np.sin(2 * np.pi * 1800 * t) * np.exp(-t * 28) * 0.5
    return _estereo(_sala(clique * 0.8 + tom, 0.2, 0.15), 0.05)


SINTETIZADOS = {
    "freeze_click": s_freeze_click,
    "ui_pop": s_ui_pop, "whoosh_fast": s_whoosh_fast, "counter_tick": s_counter_tick,
    "lol_ping_danger": s_alerta_perigo, "lol_ping_missing": s_ping_interrogacao, "vine_boom": s_boom_grave,
    "level_up_ding": s_level_up_ding, "record_scratch": s_record_scratch,
}
_cache = {}


def som(nome):
    """devolve (array estéreo normalizado, origem). Arquivo verde do catálogo > sintetizado > None"""
    if nome in _cache:
        return _cache[nome]
    c = catalogo()["sons"].get(nome)
    if c and c.get("licenca") in LICENCAS_VERDES and (PASTA / c["arquivo"]).exists() and c.get("valido", True):
        r = (_norm(ler_wav(PASTA / c["arquivo"])), f"arquivo ({c['licenca']}: {c['origem']})")
    elif nome in SINTETIZADOS:
        x = SINTETIZADOS[nome]()
        x = x if x.ndim == 2 else np.stack([x, x], 1)
        r = (_norm(x), "sintetizado (substituto verde)")
    else:
        r = (None, "indisponível sem fonte verde")
    _cache[nome] = r
    return r


# ------------------------------------------------------------------ gatilhos (eventos da timeline → sons)
REGRAS = {
    "ON_PING_ICON_SHOW": [("lol_ping_missing", 0.0)],
    "ON_WEBCAM_STICKER_ENTER": [("whoosh_fast", -3.0)],
    "ON_CHAT_CARD_ENTER": [("ui_pop", -3.0)],
    "ON_COUNTER_INCREMENT": [("counter_tick", -2.0)],
    "ON_FULLCAM_CUT": [("record_scratch", -3.0)],
    "ON_OPTIMISM_FLASH": [("level_up_ding", -2.0)],
    "ON_DRAMATIC_ZOOM": [("vine_boom", -2.0)],
    "ON_FREEZE_CIRCLE": [("freeze_click", -2.0)],
}


def eventos(timeline):
    """timeline = [(evento, t_s, dados)] → [(nome_som, t_s, ganho_db)]. Regras extras: contador em 8+ soma o alerta de perigo."""
    out = []
    for ev, t, dados in timeline:
        for nome, g in REGRAS.get(ev, []):
            out.append((nome, t, g))
        if ev == "ON_COUNTER_INCREMENT" and dados.get("valor", 0) >= 8:
            out.append(("lol_ping_danger", t + 0.05, -10.0))   # o alerta é longo: mais baixo que os cliques
    return out


def build_sfx_audio_track(evs, total_s, sr=SR, volume_geral_db=0.0):
    """posiciona cada som no milissegundo exato (numpy). Devolve (n, 2) float32 e um relatório de origens."""
    assert sr == SR
    n = int(sr * total_s)
    trilha = np.zeros((n, 2), np.float32)
    rel = []
    for nome, t, g in evs:
        x, origem = som(nome)
        if x is None:
            rel.append((nome, t, "PULADO: " + origem))
            continue
        i = int(sr * t)
        x = x[: max(0, n - i)] * 10 ** ((g + volume_geral_db) / 20)
        trilha[i:i + len(x)] += x
        rel.append((nome, round(t, 3), origem))
    return trilha, rel


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    for nome in SINTETIZADOS:
        x, o = som(nome)
        print(f"{nome:18} {len(x) / SR:5.2f} s  pico {np.abs(x).max():.2f}  {o}")
