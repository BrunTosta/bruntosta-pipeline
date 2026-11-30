"""Produção EXPERIMENTAL (14/11) — Versão 2.0 do longo da partida 1 de 10/11 (Veigar 13/10/14) + 2 Shorts com histórias diferentes.
Volta à GRAVAÇÃO ORIGINAL (entrada\\2026-11-10 23-42-43.mp4) em vez de pôr efeitos no vídeo pronto. Nada existente é alterado: tudo sai em
saida\\v2_partida1_2026-11-10\\ (entregas) e trabalho\\v2_partida1_2026-11-10\\ (temporários). NÃO publica nem agenda nada.

Como decide (motor F5 + falas reais):
- os trechos vêm das cenas de maior valor do motor F5 e das falas que contam a história (todas com tempo da transcrição; nada inventado);
- cada trecho é alinhado às frases (não corta no meio da fala), perde o TAB aberto e os vazios sem fala nem evento (> 3 s);
- recursos F4 só onde há dado real e momento calmo: Manchete (Chama Sombria, Cajado do Vazio), Forja (Rabadon), Curva no fecho;
- áudio: faixa 1 do OBS (jogo + voz) como base, faixa 2 (microfone) só para abaixar a música quando o Bruno fala; -14 LUFS no fim.
Uso: .venv\\Scripts\\python.exe scripts\\producao_v2_partida1.py [longo] [shortA] [shortB]
"""
import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import amostras_f3 as F3  # noqa: E402
import amostras_f4 as F4  # noqa: E402
import kit_hf  # noqa: E402
import sfx_f4  # noqa: E402
import short_v2 as SV  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
PROJ = RAIZ / "trabalho" / "2026-11-10_23-42-43"
REC = RAIZ / "entrada" / "2026-11-10 23-42-43.mp4"
OUT = RAIZ / "saida" / "v2_partida1_2026-11-10"
TMP = RAIZ / "trabalho" / "v2_partida1_2026-11-10"
FONTES = RAIZ / "assets" / "fonts"
MUSICA = RAIZ / "assets" / "music" / "acao_Future_Rennaisance__Godmode.mp3"   # Biblioteca de Áudio do YouTube (assets/music/LICENCAS.md)
SR = 48000
ENC = ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "19", "-b:v", "0", "-maxrate", "30M", "-bufsize", "60M", "-pix_fmt", "yuv420p"]

RIOT = json.loads((PROJ / "riot_j1.json").read_text(encoding="utf-8"))
EXTRA = json.loads((PROJ / "riot_extra_j1.json").read_text(encoding="utf-8"))
OFF = SV.offset_riot(PROJ, RIOT)
TRANS = [s for s in json.loads((PROJ / "transcricao.json").read_text(encoding="utf-8"))["segmentos"] if not s.get("do_jogo")]
F5 = json.loads((PROJ / "motor" / "analise_j1.json").read_text(encoding="utf-8"))
TAB = [(a, b) for a, b, _ in F5["detectores"]["placar_aberto"]]
EVENTOS = sorted([OFF + e["t"] for k in ("kills", "mortes", "assists", "estruturas", "monstros") for e in RIOT[k] if "t" in e] +
                 [OFF + p["t"] for p in EXTRA["placar_kills"]])


# compras dos itens que ganham overlay (Riot): o instante da loja não pode sumir na compressão
PROTEGER = [OFF + c["t"] for c in kit_hf.compras_limpas(RIOT) if str(c["item"]) in ("4645", "3135", "3089")]


def relogio(rec):
    g = max(0, int(rec - OFF))
    return f"{g // 60}:{g % 60:02d}"


# ------------------------------------------------------------------ roteiro do longo (tempos em segundos da GRAVAÇÃO)
LONGO = [
    # cold open: identidade + conflito + promessa (sem o double kill, que já está em 4 vídeos)
    {"a": 2912.5, "b": 2921.5, "ato": "abertura"},       # "Isso aqui é que é conteúdo de qualidade, você só encontra aqui"
    {"a": 1611.0, "b": 1623.0, "ato": "abertura"},       # "o cara restaurou 100% da vida dele... vai ganhar o jogo sem ter feito nada"
    {"a": 2923.0, "b": 2933.1, "ato": "abertura", "fixo": True},   # termina antes de "Boa, boa, garoto!"       # "eu tô jogando errado, eu tenho que estar com meu time"
    # ato 1: a rota
    {"a": 293.0, "b": 302.0, "ato": "rota", "capitulo": ("13/10/14\nDE -2,3K À VITÓRIA", "VEIGAR ADC · 45 MIN · EUW")},
    {"a": 513.0, "b": 541.0, "ato": "rota"},             # "Ela não brinca não… De vez em quando eu tento jogar direitinho"
    {"a": 682.0, "b": 722.0, "ato": "rota"},             # "Ui, tomou hein?… jogando de boa, só sem meu suporte aqui"
    {"a": 958.0, "b": 1016.0, "ato": "rota"},            # a luta feia: "Ai, caramba. Deu ruim ali… foi feio isso, hein"
    {"a": 1042.5, "b": 1055.5, "ato": "rota"},           # "…eu, principalmente, não consegui nem apertar meu R"
    {"a": 1194.0, "b": 1212.0, "ato": "rota"},           # primeira kill + "De vez em quando, alguma coisa dá certo pra gente também"
    # ato 2: o jogo desanda
    {"a": 1281.0, "b": 1305.0, "ato": "desanda", "capitulo": ("O JOGO DESANDA", "ATO 2")},
    {"a": 1565.0, "b": 1597.0, "ato": "desanda"},        # "Eu tô jogando direitinho, cara… você fica atrasado"
    {"a": 1690.0, "b": 1712.0, "ato": "desanda"},
    {"a": 1726.0, "b": 1740.0, "ato": "desanda"},        # 24:00 = pior momento do ouro (Riot)
    # ato 3: a virada
    {"a": 1790.0, "b": 1874.0, "ato": "virada", "capitulo": ("A VIRADA", "ATO 3")},   # Barão (cena F5 de score 65) + Chama Sombria
    {"a": 2180.0, "b": 2216.0, "ato": "virada"},         # Ancião (cena F5 45,9): "Esse ancião roubado aqui foi muito roubado pra nós"
    {"a": 2314.0, "b": 2348.0, "ato": "virada"},         # double kill (no lugar dele na história, não no gancho)
    {"a": 2411.0, "b": 2468.0, "ato": "virada"},         # Rabadon (Forja) + "derretido… você tá achando o quê?"
    {"a": 2474.0, "b": 2504.0, "ato": "virada"},         # "Me dá move speed!… Nossa senhora… Morri"
    # ato 4: fechar o jogo
    {"a": 2545.0, "b": 2560.0, "ato": "fechar", "capitulo": ("FECHAR O JOGO", "ATO 4")},   # "E agora pra fechar… 400 de stack"
    {"a": 2632.5, "b": 2650.0, "ato": "fechar"},         # "E aí, o que a gente faz agora? 40 minutos de jogo"
    {"a": 2733.0, "b": 2746.5, "ato": "fechar"},         # "mas o late game é nosso"
    {"a": 2798.0, "b": 2852.0, "ato": "fechar"},         # inibidor (cena F5 59,5) + Cajado do Vazio
    {"a": 2856.5, "b": 2866.0, "ato": "fechar"},         # "2 TP pra dar GG… vai dar ruim"
    {"a": 2895.0, "b": 3027.0, "ato": "fechar"},         # clímax (cena F5 69,8) até o "GG!"
    {"a": 3030.0, "b": 3042.2, "ato": "fim"},           # TP, Nexus, VITÓRIA, "não vou aparecer na fotinha"
    {"a": 3050.55, "b": 3068.0, "ato": "fim", "fixo": True},   # pula a tela preta de saída do jogo (3049,2-3050,5 s)            # "não vou aparecer na fotinha… como eu me refiro à minha comunidade?"
]

# legendas: SÓ falas reais (trecho literal ou parcial da transcrição); onde o Whisper é duvidoso, a legenda não entra
LEGENDAS = [
    (2913.0, "Isso aqui é que é conteúdo de qualidade."), (2916.5, "Você só encontra aqui."),
    (1615.6, "…vai ganhar o jogo sem ter feito nada."),
    (2923.4, "Eu tô jogando errado, eu tenho que estar com meu time!"),
    (514.1, "Ela não brinca não, mano."), (534.4, "De vez em quando eu tento jogar direitinho, tá ligado?"),
    (702.6, "Eu estou jogando de boa, só sem meu suporte aqui."),
    (968.5, "Olha isso."), (979.5, "Ai, caramba."), (980.6, "Deu ruim ali."), (1004.3, "Ai, mas eu não acredito."),
    (1011.0, "Não tinha muito o que fazer ali, mas foi feio isso, hein?"),
    (1045.1, "Todo mundo jogou muito mal ali…"), (1049.5, "…e eu, principalmente, não consegui nem apertar meu R."),
    (1209.0, "De vez em quando, alguma coisa dá certo pra gente também."),
    (1303.4, "Meu Deus, esses caras jogando, mano."),
    (1568.3, "Eu tô jogando direitinho, cara."), (1571.0, "Direitinho mesmo."),
    (2156.9, "Como é que a GG está boa?"), (2193.0, "Esse ancião roubado aqui foi muito roubado pra nós."),
    (2457.6, "Você tá achando o quê?"), (2478.4, "Me dá move speed!"), (2500.6, "Nossa senhora."), (2502.8, "Morri."),
    (2546.8, "E agora pra fechar…"), (2633.9, "E aí, o que a gente faz agora?"), (2636.4, "40 minutos de jogo."),
    (2741.3, "Mas o late game é nosso."), (2744.7, "Eu só não posso ser pego."),
    (2752.3, "Oh, caramba!"), (2858.0, "Que tristeza, mano… 2 TP pra dar GG."),
    (2896.4, "400 de AP, cara. 12 barra 10."), (2933.3, "Boa, boa, garoto!"), (3019.8, "GG!"),
    (3023.8, "Vou voltar de TP pra finalizar!"), (3037.1, "Não vou aparecer na fotinha…"),
    (3049.8, "Como eu me refiro à minha comunidade? Tropa? Galera?"), (3056.5, "Vamos discutir nos comentários."),
]


# ------------------------------------------------------------------ alinhamento e compressão
def falas_em(a, b):
    return [s for s in TRANS if s["fim"] > a and s["inicio"] < b]


def alinhar(a, b, folga_fim=2.5, folga_ini=3.0):
    """Não começa nem termina no meio de uma frase. Usa a fronteira MAIS PRÓXIMA da frase que contém o corte, uma vez só
    (sem encadear frases): termina depois da frase se faltam <= 2,5 s para ela acabar, senão corta antes dela; idem no começo."""
    a0, b0 = a, b
    for s in TRANS:
        if s["fim"] - s["inicio"] > 12:
            continue
        if s["inicio"] < a0 < s["fim"]:
            a = s["inicio"] - 0.25 if a0 - s["inicio"] <= folga_ini else s["fim"] + 0.1
        if s["inicio"] < b0 < s["fim"]:
            b = s["fim"] + 0.35 if s["fim"] - b0 <= folga_fim else s["inicio"] - 0.1
    return a, max(b, a + 1.0)


def comprimir(a, b, lacuna=2.4, margem=0.5):
    """Tira do trecho: TAB aberto (>= 1,5 s, sem fala por cima) e vazios > 'lacuna' s sem fala e sem evento (±4 s). Devolve sub-trechos."""
    passo = 0.1
    t = np.arange(a, b, passo)
    imp = np.zeros(len(t), dtype=bool)
    for s in falas_em(a, b):
        imp |= (t >= s["inicio"] - 0.35) & (t <= s["fim"] + 0.4)
    for e in EVENTOS:
        imp |= np.abs(t - e) <= 3.0
    for e in PROTEGER:                                   # compras com overlay planejado: a ida à loja fica
        imp |= (t >= e - 1.0) & (t <= e + 5.0)
    tab = np.zeros(len(t), dtype=bool)
    loja = lambda x, y: any(x < e + 5.0 and y > e - 1.0 for e in PROTEGER)   # a loja aberta engana o detector de TAB (achado de 14/11)
    for x, y in TAB:
        if y - x >= 1.5 and not falas_em(x, y) and not loja(x, y):
            tab |= (t >= x) & (t <= y)
    manter = imp & ~tab
    # um vazio curto (<= lacuna) fica (respiro natural); só os longos saem, com margem de cada lado
    saida, i, n = [], 0, len(t)
    blocos = []
    while i < n:
        j = i
        while j < n and manter[j] == manter[i]:
            j += 1
        blocos.append((manter[i], t[i], t[j - 1] + passo))
        i = j
    cortes = [(x + margem, y - margem) for m, x, y in blocos if not m and (y - x) > lacuna]
    cortes += [(x, y) for x, y in TAB if y - x >= 1.5 and not falas_em(x, y) and not loja(x, y) and a < x < b]
    cortes = sorted(cortes)
    ini = a
    for x, y in cortes:
        if x - ini >= 1.2:
            saida.append((round(ini, 2), round(x, 2)))
        ini = max(ini, y)
    if b - ini >= 1.2:
        saida.append((round(ini, 2), round(b, 2)))
    return saida


def montar_trechos(roteiro):
    trechos = []
    for beat in roteiro:
        a, b = (beat["a"], beat["b"]) if beat.get("fixo") else alinhar(beat["a"], beat["b"])
        partes = comprimir(a, b) if beat["ato"] != "abertura" else [(a, b)]
        for k, (x, y) in enumerate(partes):
            trechos.append({"a": x, "b": y, "ato": beat["ato"], "capitulo": beat.get("capitulo") if k == 0 else None})
    t = 0.0
    for tr in trechos:
        tr["out"] = round(t, 3)
        t += tr["b"] - tr["a"]
    return trechos, t


def mapear(rec, trechos):
    for tr in trechos:
        if tr["a"] <= rec <= tr["b"]:
            return tr["out"] + rec - tr["a"]
    return None


# ------------------------------------------------------------------ render de trechos (gravação -> .ts) e concatenação
def render_trechos(trechos, pasta):
    pasta.mkdir(parents=True, exist_ok=True)
    lista = []
    for i, tr in enumerate(trechos):
        d = tr["b"] - tr["a"]
        dest = pasta / f"t{i:03d}_{tr['a']:.2f}_{tr['b']:.2f}.ts"      # cache pelos TEMPOS, não só pelo índice
        lista.append(dest)
        if dest.exists() and dest.stat().st_size > 1000:
            continue
        fa = f"afade=t=in:d=0.015,afade=t=out:st={max(0.0, d - 0.015):.3f}:d=0.015,aresample={SR}"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{tr['a']:.3f}", "-i", str(REC), "-t", f"{d:.3f}",
                        "-filter_complex", f"[0:v]fps=60,format=yuv420p[v];[0:a:0]{fa}[a0];[0:a:1]{fa}[a1]",
                        "-map", "[v]", "-map", "[a0]", "-map", "[a1]", *ENC, "-c:a", "aac", "-b:a", "192k", "-ac", "2", "-f", "mpegts", str(dest)], check=True)
    lst = pasta / "lista.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in lista), encoding="utf-8")
    base = pasta / "base.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-map", "0", "-c", "copy", str(base)],
                   check=True, cwd=pasta)
    return base


# ------------------------------------------------------------------ áudio: música licenciada com ducking pela voz + efeitos
def ler_audio(fonte, mapa_stream, total):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(fonte), "-map", mapa_stream, "-ac", "1", "-ar", str(SR), "-t", f"{total:.3f}", "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype="<f4")


def media_movel(x, n):
    """Média móvel centrada em O(n) (soma acumulada); np.convolve com janela grande travava em 13 min de áudio (achado de 14/11)."""
    n = max(1, int(n))
    c = np.cumsum(np.concatenate([np.zeros(1), np.asarray(x, dtype=np.float64)]))
    i = np.arange(len(x))
    a, b = np.maximum(0, i - n // 2), np.minimum(len(x), i + n - n // 2)
    return (c[b] - c[a]) / (b - a)


def trilha_musica(total, regioes, mic, destino, ganho=0.11):
    """Música só nas 'regioes' [(ini, fim)], com fade de 1 s e ducking (até -10 dB) quando o microfone tem voz."""
    m = ler_audio(MUSICA, "0:a:0", 600.0)
    n = int(total * SR)
    reps = int(np.ceil(n / len(m)))
    m = np.tile(m, reps)[:n]
    env = np.zeros(n)
    for a, b in regioes:
        i0, i1 = int(max(0, a) * SR), int(min(total, b) * SR)
        if i1 <= i0:
            continue
        seg = np.ones(i1 - i0)
        f = min(SR, (i1 - i0) // 3)
        seg[:f] = np.linspace(0, 1, f)
        seg[-f:] = np.minimum(seg[-f:], np.linspace(1, 0, f))
        env[i0:i1] = np.maximum(env[i0:i1], seg)
    blk = int(0.05 * SR)
    mic = np.pad(mic[:n], (0, max(0, n - len(mic))))
    rms = np.sqrt(media_movel(mic ** 2, blk) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    duck = 1 - 0.68 * np.clip((db + 50) / 15, 0, 1)
    duck = media_movel(duck, int(0.25 * SR))
    y = m * env * duck * ganho
    est = np.repeat((np.clip(y, -0.95, 0.95) * 32767).astype(np.int16)[:, None], 2, axis=1)
    with wave.open(str(destino), "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes(est.tobytes())
    return destino


def loudnorm_medir(entrada, filtro_audio, mapas):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *entrada, "-filter_complex", filtro_audio + ",loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json[ln]",
                        "-map", "[ln]", "-f", "null", "-"], capture_output=True, text=True, errors="replace")
    txt = r.stderr
    j = json.loads(txt[txt.rfind("{"):txt.rfind("}") + 1])
    return (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
            f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")


# ------------------------------------------------------------------ legendas e textos (ASS)
def ass_cabecalho(W, H, estilos):
    return ("[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
            "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n" % (W, H)
            + "".join(estilos) + "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")


def ts(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def legendas_para(trechos, minimo=1.3, maximo=3.6):
    """(ini_out, fim_out, texto) das LEGENDAS cujo começo cai dentro do corte; a duração segue a fala real da transcrição."""
    out = []
    for t_rec, texto in LEGENDAS:
        o = mapear(t_rec, trechos)
        if o is None:
            continue
        seg = min(TRANS, key=lambda s: abs(s["inicio"] - t_rec))
        dur = min(maximo, max(minimo, min(seg["fim"], t_rec + maximo) - t_rec))
        tr = next(x for x in trechos if x["a"] <= t_rec <= x["b"])
        fim_trecho = tr["out"] + (tr["b"] - tr["a"])                       # a legenda nunca atravessa um corte
        out.append([o, min(o + dur, fim_trecho - 0.05), texto])
    out.sort()
    for k in range(len(out) - 1):                       # nunca duas legendas ao mesmo tempo
        out[k][1] = min(out[k][1], out[k + 1][0] - 0.05)
    return [(a, b, t) for a, b, t in out if b - a >= 0.6]


# ------------------------------------------------------------------ overlays F4 e cards de capítulo
def overlay_item(item, desenho, nome):
    """Renderiza Manchete/Forja 16:9 do item com os dados reais (reaproveita amostras_f4 sem alterá-lo). Devolve (webm, eventos_sfx, rec_compra)."""
    F3.ITEM = item
    d = F3.dados()
    F4.BASE = TMP / "kit" / nome
    _, _, icone = kit_hf._ddragon()
    pasta, ev = (F4.d_manchete if desenho == "manchete" else F4.d_forja)(d, icone, "16x9")
    return kit_hf._render_um(pasta), ev, OFF + d["t_compra"]


def overlay_curva():
    F3.ITEM = "4645"
    d = F3.dados()
    F4.BASE = TMP / "kit" / "curva"
    pasta, ev = F4.d_curva(d, None, "16x9")
    return kit_hf._render_um(pasta), ev


# ------------------------------------------------------------------ LONGO 2.0
def produzir_longo():
    TMP.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    trechos, total = montar_trechos(LONGO)
    print(f"longo: {len(trechos)} trechos, {total / 60:.2f} min", flush=True)
    base = render_trechos(trechos, TMP / "longo_trechos")
    # overlays reais (só se o momento estiver no corte)
    sobre, sfx_ev = [], []
    for item, desenho, nome in (("4645", "manchete", "chama"), ("3135", "manchete", "cajado"), ("3089", "forja", "rabadon")):
        webm, ev, rec = overlay_item(item, desenho, nome)
        o = mapear(rec + 0.8, trechos)
        if o is not None:
            sobre.append((webm, o))
            sfx_ev += [(k, o + t) for k, t in ev]
        print(f"  {desenho} {nome}: compra na gravação {rec:.1f} -> saída {o}", flush=True)
    curva_webm, ev_c = overlay_curva()
    fim = [tr for tr in trechos if tr["ato"] == "fim"]                     # a Curva entra DEPOIS da vitória (lobby): momento calmo
    o_curva = (fim[-1]["out"] + 0.4) if fim else None
    if o_curva is not None:
        sobre.append((curva_webm, o_curva))
        sfx_ev += [(k, o_curva + t) for k, t in ev_c]
    caps = []
    for tr in trechos:
        if tr["capitulo"]:
            texto, kicker = tr["capitulo"]
            pasta, _ = kit_hf.titulo(TMP / "kit", f"cap_{int(tr['out'])}", texto, "Veigar", y=70, kicker=kicker, dur=2.8)
            caps.append((kit_hf._render_um(pasta), tr["out"] + 0.3))
            sfx_ev.append(("whoosh", tr["out"] + 0.25))
    sobre += caps
    # textos: legendas reais, salto de tempo, pior momento do ouro
    est = ["Style: Leg,Anton,54,&H00FFFFFF,&H000000FF,&H00100518,&H96000000,0,0,0,0,100,100,1,0,1,5,2,2,80,80,208,1\n",
           "Style: Salto,Anton,40,&H004AD8FF,&H000000FF,&H00100518,&HB4000000,0,0,0,0,100,100,2,0,3,2,0,8,0,0,56,1\n",
           "Style: Pill,Anton,56,&H00FFFFFF,&H000000FF,&H005A5AFF,&HC8100518,0,0,0,0,100,100,1,0,3,3,0,7,40,0,150,1\n",
           "Style: CTA,Anton,60,&H004AD8FF,&H000000FF,&H00100518,&H96000000,0,0,0,0,100,100,1,0,1,6,2,2,80,80,300,1\n"]
    linhas = [ass_cabecalho(1920, 1080, est)]
    for a, b, t in legendas_para(trechos):
        linhas.append(f"Dialogue: 0,{ts(a)},{ts(b)},Leg,,0,0,0,,{t}\n")
    for prev, tr in zip(trechos, trechos[1:]):
        if tr["a"] - prev["b"] > 45 and not tr["capitulo"] and tr["ato"] != "abertura" and prev["ato"] != "abertura":
            linhas.append(f"Dialogue: 1,{ts(tr['out'])},{ts(tr['out'] + 1.6)},Salto,,0,0,0,,» {relogio(tr['a'])}\n")
            sfx_ev.append(("whoosh", tr["out"] - 0.12))
    o_pior = mapear(OFF + EXTRA["pior_momento"]["min"] * 60 + 3, trechos)
    if o_pior is not None:
        linhas.append(f"Dialogue: 1,{ts(o_pior)},{ts(o_pior + 4.0)},Pill,,0,0,0,,{relogio(OFF + EXTRA['pior_momento']['min'] * 60)}  "
                      f"OURO DO TIME {F3.kfmt(EXTRA['pior_momento']['diff'])}\\N{{\\fs38}}o pior momento da partida (Riot)\n")
        sfx_ev.append(("pop", o_pior))
    linhas.append(f"Dialogue: 2,{ts(total - 9.0)},{ts(total - 0.3)},CTA,,0,0,0,,Tropa ou galera? Responde nos comentários\n")
    ass = TMP / "longo.ass"
    ass.write_text("".join(linhas), encoding="utf-8")
    # áudio extra
    mic = ler_audio(base, "0:a:1", total)
    regioes = [(0, (trechos[3]["out"] if len(trechos) > 3 else 25) + 3.0)] + [(c[1] - 1.0, c[1] + 3.2) for c in caps[1:]] + [(total - 40, total)]
    mus = trilha_musica(total, regioes, mic, TMP / "longo_musica.wav")
    sfx = sfx_f4.trilha(sfx_ev, total, TMP / "longo_sfx.wav", 0.5)
    # montagem final: overlays + legendas + mistura de áudio + loudnorm em 2 passagens
    entrada = ["-i", str(base), "-i", str(mus), "-i", str(sfx)]
    for w, _ in sobre:
        entrada += ["-c:v", "libvpx-vp9", "-i", str(w)]
    fa = "[0:a:0]volume=1.0[g];[1:a]volume=1.0[m];[2:a]volume=0.8[s];[g][m][s]amix=inputs=3:normalize=0:duration=first"
    ln = loudnorm_medir(entrada[:6], fa, None)
    fv, ult = "", "0:v"
    for k, (w, t0) in enumerate(sobre):
        fv += f"[{3 + k}:v]setpts=PTS-STARTPTS+{t0:.3f}/TB[w{k}];[{ult}][w{k}]overlay=0:0:eof_action=pass[o{k}];"
        ult = f"o{k}"
    fv += f"[{ult}]subtitles='{ass.name}':fontsdir='../../assets/fonts'[v]"
    destino = OUT / "longo_v2_partida1_veigar_13-10-14.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *entrada, "-filter_complex", fv + ";" + fa + "," + ln + "[a]",
                    "-map", "[v]", "-map", "[a]", *ENC, "-r", "60", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-movflags", "+faststart",
                    str(destino)], check=True, cwd=TMP)
    capitulos = [(0.0, "Abertura")] + [(tr["out"], tr["capitulo"][0].split("\n")[0].title() if tr["ato"] != "rota" else "A rota") for tr in trechos if tr["capitulo"]]
    info = {"arquivo": str(destino.relative_to(RAIZ)), "duracao_s": round(total, 1), "trechos": len(trechos),
            "mapa": [{k: tr[k] for k in ("a", "b", "out", "ato")} for tr in trechos], "capitulos": [(round(t, 1), n) for t, n in capitulos],
            "overlays": [{"webm": str(Path(w).relative_to(RAIZ)), "t": round(t, 2)} for w, t in sobre], "legendas": len(legendas_para(trechos))}
    (OUT / "longo_v2_mapa.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    return destino, info


# ------------------------------------------------------------------ SHORTS (layout aprovado: webcam em cima, jogo com tracking, HUD embaixo)
SHORTS = {
    "A": {"titulo_tela": "A LUTA MAIS FEIA\\NDA PARTIDA", "trechos": [(966.5, 982.0), (994.0, 1015.0), (1044.5, 1055.5)],
          "fim": "PARTIDA COMPLETA NO CANAL", "arquivo": "short_A_nao_apertei_o_R.mp4"},
    "B": {"titulo_tela": "“CONTEÚDO DE QUALIDADE”\\NFECHANDO O JOGO", "trechos": [(2912.5, 2921.5), (2923.0, 2941.0), (3016.5, 3021.5),
                                                                                 (3029.0, 3044.0)],
          "fim": "PARTIDA COMPLETA NO CANAL", "arquivo": "short_B_conteudo_de_qualidade.mp4"},
}
CAM_SRC = (1273, 865, 363, 215)     # webcam do OBS na gravação, no formato 1080x640 (sem arquivo CAM separado nesta gravação)


def produzir_short(chave):
    sp = SHORTS[chave]
    pasta = TMP / f"short_{chave}"
    pasta.mkdir(parents=True, exist_ok=True)
    trechos = []
    t = 0.0
    for a, b in sp["trechos"]:
        a, b = alinhar(a, b)
        trechos.append({"a": a, "b": b, "out": t, "ato": "short", "capitulo": None})
        t += b - a
    total = t
    print(f"short {chave}: {total:.1f} s", flush=True)
    W, H = 1080, 1920
    RC, RJ, RH = SV.R_CAM_H, SV.R_JOGO_H, SV.R_HUD_H
    inp, f, offs = [], "", []
    for tr in trechos:
        e, o = SV.E.entrada(REC, tr["a"])
        inp += e
        offs.append(o)
    hx, hy, hw, hh = SV.HUD
    cx, cy, cw, chh = CAM_SRC
    for j, tr in enumerate(trechos):
        d = tr["b"] - tr["a"]
        sm = SV.seguir_luta(REC, tr["a"], tr["b"], (tr["a"], tr["b"]), passo=0.75)
        zj = SV._expr_pl([(x, SV.QUADRO / lado) for x, lado, _, _ in sm])
        xj = SV._expr_pl([(x, px) for x, _, px, _ in sm])
        yj = SV._expr_pl([(x, py) for x, _, _, py in sm])
        f += (f"[{j}:v]trim=start={offs[j]:.3f}:duration={d:.3f},setpts=PTS-STARTPTS,fps=60,split=3[s{j}][h{j}][c{j}];"
              f"[s{j}]crop=1920:{SV.JOGO_SRC_H}:0:0,split[jf{j}][jb{j}];"
              f"[jb{j}]scale=480:480,boxblur=20:2,scale={SV.QUADRO}:{SV.QUADRO},eq=brightness=-0.12[jd{j}];"
              f"[jd{j}][jf{j}]overlay=0:{SV.Y0_QUADRO}[q{j}];"
              f"[q{j}]zoompan=z='{zj}':x='{xj}':y='{yj}':d=1:s={W}x{RJ}:fps=60[g{j}];"
              f"[h{j}]crop={hw}:{hh}:{hx}:{hy},scale={W}:{RH}:flags=lanczos[u{j}];"
              f"[c{j}]crop={cw}:{chh}:{cx}:{cy},scale={W}:{RC}:flags=lanczos,unsharp=5:5:0.6[k{j}];"
              f"[{j}:a:0]atrim=start={offs[j]:.3f}:duration={d:.3f},asetpts=PTS-STARTPTS,aresample={SR},afade=t=in:d=0.02,afade=t=out:st={d - 0.02:.3f}:d=0.02[a{j}];"
              f"[{j}:a:1]atrim=start={offs[j]:.3f}:duration={d:.3f},asetpts=PTS-STARTPTS,aresample={SR}[m{j}];")
    n = len(trechos)
    f += "".join(f"[g{j}][a{j}]" for j in range(n)) + f"concat=n={n}:v=1:a=1[gv][ga];"
    f += "".join(f"[u{j}]" for j in range(n)) + f"concat=n={n}:v=1:a=0[hud];"
    f += "".join(f"[k{j}]" for j in range(n)) + f"concat=n={n}:v=1:a=0[cam];"
    f += "".join(f"[m{j}]" for j in range(n)) + f"concat=n={n}:v=0:a=1[mic];"
    cor = kit_hf.tema("Veigar")["cor"].replace("#", "0x")
    f += (f"color=c=black:s={W}x{H}:r=60:d={total:.3f}[bg];[bg][cam]overlay=0:0[b1];[b1][gv]overlay=0:{RC}[b2];"
          f"[b2][hud]overlay=0:{RC + RJ}[b3];[b3]drawbox=x=0:y={RC - 3}:w={W}:h=6:color={cor}@0.95:t=fill[b4]")
    # base sem textos (para medir o microfone e renderizar o resto numa 2.ª passagem simples)
    base = pasta / "base.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *inp, "-filter_complex", f, "-map", "[b4]", "-map", "[ga]", "-map", "[mic]",
                    *ENC, "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), str(base)], check=True)
    # textos
    est = ["Style: Topo,Anton,74,&H00FFFFFF,&H000000FF,&H00100518,&H96000000,0,0,0,0,100,100,1,0,1,6,2,8,40,40,%d,1\n" % (RC + 34),
           "Style: Leg,Anton,66,&H00FFFFFF,&H000000FF,&H00100518,&H96000000,0,0,0,0,100,100,1,0,1,6,2,2,50,50,%d,1\n" % (H - (RC + RJ) + 70),
           "Style: Fim,Anton,62,&H004AD8FF,&H000000FF,&H00100518,&H96000000,0,0,0,0,100,100,1,0,1,6,2,5,50,50,0,1\n"]
    linhas = [ass_cabecalho(W, H, est), f"Dialogue: 0,{ts(0)},{ts(total)},Topo,,0,0,0,,{{\\fad(150,0)}}{sp['titulo_tela']}\n"]
    for a, b, t in legendas_para(trechos, minimo=1.0, maximo=3.0):
        linhas.append(f"Dialogue: 1,{ts(a)},{ts(b)},Leg,,0,0,0,,{t}\n")
    linhas.append(f"Dialogue: 2,{ts(total - 2.2)},{ts(total)},Fim,,0,0,0,,{{\\pos(540,{RC + RJ - 260})\\fad(120,0)}}{sp['fim']}\n")
    ass = pasta / "short.ass"
    ass.write_text("".join(linhas), encoding="utf-8")
    mic = ler_audio(base, "0:a:1", total)
    mus = trilha_musica(total, [(0, total)], mic, pasta / "musica.wav", ganho=0.085)
    sfx = sfx_f4.trilha([("pop", 0.05)] + [("whoosh", tr["out"] - 0.12) for tr in trechos[1:]], total, pasta / "sfx.wav", 0.45)
    entrada = ["-i", str(base), "-i", str(mus), "-i", str(sfx)]
    fa = "[0:a:0]volume=1.0[g];[1:a]volume=1.0[m];[2:a]volume=0.8[s];[g][m][s]amix=inputs=3:normalize=0:duration=first"
    ln = loudnorm_medir(entrada, fa, None)
    destino = OUT / sp["arquivo"]
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *entrada,
                    "-filter_complex", f"[0:v]subtitles='{ass.name}':fontsdir='../../../assets/fonts'[v];{fa},{ln}[a]",
                    "-map", "[v]", "-map", "[a]", *ENC, "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-movflags", "+faststart", str(destino)],
                   check=True, cwd=pasta)
    (OUT / f"short_{chave}_mapa.json").write_text(json.dumps({"arquivo": str(destino.relative_to(RAIZ)), "duracao_s": round(total, 1),
                                                               "trechos": [(tr["a"], tr["b"]) for tr in trechos], "jogo": [relogio(tr["a"]) for tr in trechos]},
                                                              ensure_ascii=False, indent=1), encoding="utf-8")
    return destino, total


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    pedidos = sys.argv[1:] or ["longo", "shortA", "shortB"]
    if "longo" in pedidos:
        print(produzir_longo())
    for k in ("A", "B"):
        if f"short{k}" in pedidos:
            print(produzir_short(k))
