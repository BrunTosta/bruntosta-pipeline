"""TESTE B (16/11) — o MESMO Short do "nice try" (mesmos cortes), mas com o TRATAMENTO guiado pela INTENÇÃO de cada trecho,
em vez de regras fixas (música sempre a 9 %, whoosh em todo corte p/ webcam, pop em todo cartão).
Avulso: reaproveita as funções de scripts/producao_shorts_16-11.py (sem alterá-lo). Não publica; não troca o Short agendado.
Saída: saida/teste_b_2026-11-16/short_nice_try_intencao.mp4 (+ celular_)

Tabela de tratamentos (proposta do diagnóstico de 16/11, seção 4):
  humor_setup  : música baixa (5 %), sem SFX
  humor_punch  : música SAI (o silêncio vende a piada), webcam cheia com zoom lento no rosto, sem whoosh
  aula         : música baixa contínua (5 %), pop SÓ no cartão
  contexto     : música normal (9 %)
  desfecho     : música volta e SOBE (14 %) para fechar
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("ps", RAIZ / "scripts" / "producao_shorts_16-11.py")
ps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ps)
SM = ps.SM

OUT = RAIZ / "saida" / "teste_b_2026-11-16"
TMP = RAIZ / "trabalho" / "teste_b_2026-11-16"
VELHO = RAIZ / "trabalho" / "shorts_2026-11-16" / "short_nice_try"   # trechos split já renderizados (mesmos cortes)

TRATAMENTO = {
    "humor_setup": {"musica": 0.05, "zoom": 0.0},
    "humor_punch": {"musica": 0.0, "zoom": 0.12},
    "aula":        {"musica": 0.05, "zoom": 0.0},
    "contexto":    {"musica": 0.09, "zoom": 0.0},
    "desfecho":    {"musica": 0.14, "zoom": 0.0},
}
# mesmos cortes do Short agendado; a única coisa nova é a intenção de cada trecho
SEGS = [(557.1, 564.7, "split", "humor_setup"),   # "não pode falar que é IA… pra mim vocês são gêmeos"
        (567.3, 576.9, "split", "humor_punch"),   # "eu sou o Rito, gêmeo do Gomes" → pedido de aula
        (577.4, 584.7, "split", "contexto"),      # "dupla imbatível" / "foco"
        (595.9, 599.9, "split", "aula"),          # "a dica é nice try = boa tentativa"
        (599.9, 604.7, "cam",   "humor_punch"),   # "ó, nice try… eu falei bem?"
        (605.6, 610.4, "split", "desfecho")]      # "pronúncia perfeita" / "nossa, obrigado"
TOPO = "OS GÊMEOS DE IA"
MUSICA = "acao_Like_That__Anno_Domini_Beats.mp3"


def render_cam_zoom(a, b, zoom, dest):
    """Webcam cheia com zoom lento (1 → 1+zoom) no rosto; renderiza em 2x para o zoom não tremer."""
    if dest.exists():
        return dest
    d = b - a
    n = int(round(d * ps.FPS))
    f = (f"[0:v]crop=608:1080:656:0,scale=2160:3840:flags=lanczos,fps={ps.FPS},"
         f"zoompan=z='1+{zoom}*on/{max(1, n - 1)}':x='iw/2-(iw/zoom/2)':y='ih*0.42-(ih/zoom*0.42)':d=1:s=1080x1920:fps={ps.FPS},"
         f"format=yuv420p[v]")
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{a + ps.CAM_OFF:.3f}", "-t", f"{d:.3f}", "-i", ps.CAMV,
            "-filter_complex", f, "-map", "[v]", "-an", *ps.ENC, "-t", f"{d:.3f}", dest])
    return dest


def produzir():
    TMP.mkdir(parents=True, exist_ok=True)
    ps.TMP = TMP
    g, selos = ps.artes()
    segs, t = [], 0.0
    for a, b, modo, intencao in SEGS:
        segs.append({"a": a, "b": b, "modo": modo, "int": intencao, "out": t})
        t += b - a
    total = t

    def mapa(rec):
        return next((s["out"] + rec - s["a"] for s in segs if s["a"] <= rec <= s["b"]), None)

    arquivos = []
    for i, s in enumerate(segs):
        z = TRATAMENTO[s["int"]]["zoom"]
        if s["modo"] == "cam" and z:
            arquivos.append(render_cam_zoom(s["a"], s["b"], z, TMP / f"s{i:02d}_{s['a']:.1f}_camzoom.mp4"))
        else:
            velho = VELHO / f"s{i:02d}_{s['a']:.1f}_{s['modo']}.mp4"
            arquivos.append(velho if velho.exists() else ps.render_seg(s["a"], s["b"], s["modo"], TMP / velho.name))
    lista = TMP / "lista.txt"
    lista.write_text("".join(f"file '{p.as_posix()}'\n" for p in arquivos), encoding="utf-8")
    bruto = TMP / "video.mp4"
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", bruto])

    # legendas, selos e cartões: exatamente como no Short agendado (o teste mede só o tratamento)
    ps.SHORTS[99] = {"nome": "x", "topo": TOPO, "musica": MUSICA, "segs": [(a, b, m) for a, b, m, _ in SEGS]}
    falas = []
    for ini, fim, quem, texto in ps.LEGENDAS:
        for s in segs:
            x0, x1 = max(ini, s["a"]), min(fim, s["b"])
            if x1 - x0 < 0.4:
                continue
            palavras = texto.replace("\"", "").split()
            p0, p1 = (x0 - ini) / (fim - ini), (x1 - ini) / (fim - ini)
            sub = palavras[int(round(p0 * len(palavras))):max(int(round(p0 * len(palavras))) + 1, int(round(p1 * len(palavras))))]
            blocos, atual = [], []
            for w in sub:
                if atual and len(" ".join(atual + [w])) > 16:
                    blocos.append(atual)
                    atual = []
                atual.append(w)
            if atual:
                blocos.append(atual)
            n = sum(len(" ".join(bl)) for bl in blocos)
            t0, dur = s["out"] + x0 - s["a"], x1 - x0
            for bl in blocos:
                dd = dur * len(" ".join(bl)) / max(1, n)
                falas.append((t0, t0 + dd, quem, " ".join(bl).upper(), s["modo"]))
                t0 += dd
    falas.sort()
    fonte = ps.ImageFont.truetype(str(ps.FONTE_LEG), 150)
    L = ["[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 2\nScaledBorderAndShadow: yes\n",
         "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
         "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
         "Style: L,Impact,150,&H00FFFFFF,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,8,0,5,30,30,0,1",
         "Style: S,Impact,150,&H00000000,&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,1,0,1,9,0,5,30,30,0,1",
         "Style: Topo,Anton,84,&H00FFFFFF,&H000000FF,&H00000000,&H96000000,0,0,0,0,100,100,2,0,3,16,0,8,0,0,46,1",
         "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    Y = 1460
    for a, b, quem, txt, modo in falas:
        larg = fonte.getlength(txt) + 16
        tam = 150 if larg <= 900 else int(150 * 900 / larg)
        an = r"{\fscx86\fscy86\t(0,80,\fscx100\fscy100)}"
        L.append(f"Dialogue: 0,{ps.ts(a)},{ps.ts(b)},S,,0,0,0,,{{\\pos(545,{Y + 12})\\fs{tam}\\blur9\\alpha&H1E&}}{an}{txt}")
        L.append(f"Dialogue: 1,{ps.ts(a)},{ps.ts(b)},L,,0,0,0,,{{\\pos(540,{Y})\\fs{tam}\\c{ps.COR[quem]}}}{an}{txt}")
    L.append(f"Dialogue: 2,{ps.ts(0)},{ps.ts(3.2)},Topo,,0,0,0,,{{\\pos(540,60)\\an8\\fad(0,250)\\c&H3DE0FF&}}{TOPO}")
    (TMP / "textos.ass").write_text("\n".join(L) + "\n", encoding="utf-8")
    janelas = {"R": [], "G": []}
    for a, b, quem, _t, _m in falas:
        if quem in janelas:
            j = janelas[quem]
            if j and a - j[-1][1] < 0.35:
                j[-1][1] = b
            else:
                j.append([a, b])
    cards = []
    for ini, fim, en, pt, nota in ps.AULAS:
        o = mapa(ini)
        if o is None:
            continue
        seg = next(s for s in segs if s["a"] <= ini <= s["b"])
        o1 = min(o + fim - ini + 0.6, seg["out"] + seg["b"] - seg["a"]) if not any(s["a"] <= fim + 0.6 <= s["b"] for s in segs) else mapa(fim) + 0.6
        p, w = ps.card_aula(en, pt, nota, TMP / f"aula_{len(cards)}.png")
        cards.append((o, o1, p, w))

    # ÁUDIO guiado pela intenção: o volume-base da música muda por trecho (com rampas de 0,25 s); SFX só onde a intenção pede
    n = int(total * ps.SR)
    dial = np.zeros((n, 2), np.float32)
    for s in segs:
        x = ps.ler(ps.REC, "0:a:0", s["a"], s["b"] - s["a"])
        f = min(len(x), 600)
        x[:f] *= np.linspace(0, 1, f)[:, None]
        x[-f:] *= np.linspace(1, 0, f)[:, None]
        i = int(s["out"] * ps.SR)
        x = x[: n - i]
        dial[i:i + len(x)] += x
    mus = ps.ler(RAIZ / "assets" / "music" / MUSICA, "0:a:0", 20.0, total + 1)[:n]
    mus = np.pad(mus, ((0, n - len(mus)), (0, 0)))
    base = np.zeros(n, np.float64)
    for s in segs:
        i0, i1 = int(s["out"] * ps.SR), int((s["out"] + s["b"] - s["a"]) * ps.SR)
        base[i0:i1] = TRATAMENTO[s["int"]]["musica"]
    base = ps.media_movel(base, int(0.25 * ps.SR))
    voz = np.sqrt(ps.media_movel((dial.mean(axis=1) ** 2).astype(np.float64), int(0.05 * ps.SR)) + 1e-12)
    db = 20 * np.log10(voz + 1e-9)
    duck = ps.media_movel(1 - 0.6 * np.clip((db + 42) / 14, 0, 1), int(0.3 * ps.SR))
    fade = np.minimum(1, np.minimum(np.arange(n) / (0.8 * ps.SR), (n - np.arange(n)) / (1.2 * ps.SR)))
    mus = mus * (base * duck * fade)[:, None]
    linha = [("ON_CHAT_CARD_ENTER", o, {}) for o, *_ in cards]          # pop só no cartão de aula; nada de whoosh no corte p/ webcam
    sfx, rel = SM.build_sfx_audio_track(SM.eventos(linha), total, ps.SR, volume_geral_db=-6.0)
    (TMP / "sfx_relatorio.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1), encoding="utf-8")
    bruto_a = TMP / "mix_bruto.wav"
    ps.gravar(bruto_a, (dial + mus + sfx[:n]) * 0.85)
    r = ps.run(["ffmpeg", "-hide_banner", "-i", bruto_a, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    js = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    final_a = TMP / "mix_final.wav"
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", bruto_a, "-af",
            f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
            f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true", "-ar", str(ps.SR), final_a])

    pf_ = TMP / "fontes"
    pf_.mkdir(exist_ok=True)
    for src in (ps.FONTE, ps.FONTE_LEG):
        (pf_ / src.name).write_bytes(src.read_bytes())
    ins = ["-i", bruto, "-i", final_a, "-loop", "1", "-t", f"{total:.3f}", "-i", g]
    fv = "[0:v][2:v]overlay=0:1400[v0];"
    ult, idx = "v0", 3
    for k_ in ("R", "G"):
        if janelas[k_]:
            ins += ["-loop", "1", "-t", f"{total:.3f}", "-i", selos[k_]]
            en = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in janelas[k_])
            fv += f"[{ult}][{idx}:v]overlay=330:1300:enable='{en}'[v{idx}];"
            ult, idx = f"v{idx}", idx + 1
    cams = [(s["out"], s["out"] + s["b"] - s["a"]) for s in segs if s["modo"] == "cam"]
    na_cam = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in cams) or "0"
    for o, o1, p, w in cards:
        ins += ["-loop", "1", "-t", f"{total:.3f}", "-i", p]
        x = f"if(lt(t-{o:.2f},0.18),-{w}+({w}+{(1080 - w) // 2})*(t-{o:.2f})/0.18,{(1080 - w) // 2})"
        fv += f"[{ult}][{idx}:v]overlay=x='{x}':y='if({na_cam},190,800)':eval=frame:enable='between(t,{o:.2f},{o1:.2f})'[v{idx}];"
        ult, idx = f"v{idx}", idx + 1
    ass = (TMP / "textos.ass").as_posix().replace(":", "\\:")
    fd = pf_.as_posix().replace(":", "\\:")
    fv += f"[{ult}]subtitles='{ass}':fontsdir='{fd}'[v]"
    OUT.mkdir(parents=True, exist_ok=True)
    dest = OUT / "short_nice_try_intencao.mp4"
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *ins, "-filter_complex", fv, "-map", "[v]", "-map", "1:a", *ps.ENC,
            "-r", str(ps.FPS), "-c:a", "aac", "-b:a", "256k", "-t", f"{total:.3f}", "-movflags", "+faststart", dest])
    leve = OUT / "celular_short_nice_try_intencao.mp4"
    ps.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", dest, "-vf", "scale=720:1280", "-c:v", "libx264", "-crf", "26",
            "-preset", "medium", "-c:a", "aac", "-b:a", "128k", leve])
    print(f"{dest.name}: {total:.1f} s, {len(falas)} legendas, {len(cards)} cartões, SFX: {len(linha)}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    produzir()
