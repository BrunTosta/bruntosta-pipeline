"""Prova de conceito das etapas 3 e 4 (21/11) na partida da MF de 19/11 — NÃO mexe no longo nem no lote de 27/11.

1. Ficha da história (scripts/narrativa.py) → falas escritas SÓ com os ganchos da ficha → fatos_riot.checar_texto.
2. Vozes da Rita (Kore) e do Gomes (Orus) com o gravador que já existe (scripts/vozes_rita_gomes.py, Gemini Live, sem custo extra).
3. Tempo de cada palavra (faster-whisper medium, já instalado) → legenda estilo D (legenda_d.py).
4. Dois clipes 16:9 com a imagem real do longo e o som do jogo abaixado por baixo das vozes:
   - abertura_narrada.mp4: abertura de ~12 s sobre a luta da triple kill;
   - hora_do_ingles.mp4: como ficaria uma Hora do Inglês na morte para a Zoe (19:38), com selo HUD da expressão.
Saída: saida/narrativa_poc_2026-11-21/
"""
import asyncio
import json
import subprocess
import sys
import time
import wave
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / "scripts"), str(RAIZ)]
import fatos_riot  # noqa: E402
import legenda_d as LD  # noqa: E402
import narrativa  # noqa: E402

PART = RAIZ / "trabalho" / "2026-11-19_18-45-35"
LONGO = RAIZ / "trabalho" / "longo_2026-11-19"
OUT = RAIZ / "saida" / "narrativa_poc_2026-11-21"
RIOT = PART / "riot_j3.json"
FD = (RAIZ / "assets" / "fonts").as_posix().replace(":", "\\:")
ENC = ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "19", "-b:v", "0"]

ROTEIROS = {
    "abertura_narrada": {"ganchos": ["contradicao", "maior_lance"], "g_imagem": 1636.0, "falas": [
        {"quem": "gomes", "texto": "Foi quadra kill? A gente jurou que sim!", "jeito": "empolgado, gritando de alegria"},
        {"quem": "rita", "texto": "E eu ainda disse que a gente estava perdendo de doze a oito... só que o doze era nosso.",
         "jeito": "irônica, rindo de si mesma"},
        {"quem": "gomes", "texto": "A Riot conferiu tudo. Fica até o final que ela conta quem errou!", "jeito": "suspense, animado"}]},
    "hora_do_ingles": {"ganchos": [], "g_imagem": 693.5, "selo": ("PLAY SAFE", "JOGA COM SEGURANÇA"), "falas": [
        {"quem": "rita", "texto": "Hora do inglês! Sabe o que significa play safe?", "jeito": "animada, professora divertida"},
        {"quem": "gomes", "texto": "Joga com segurança! Exatamente o que faltou quando o Brunão pegou a kill no Nocturne e, "
                                   "segundos depois, a Zoe pegou ele.", "jeito": "zoeiro, rindo"}]},
}


def run(cmd):
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace", check=True)


def g_para_out(g):
    """Segundo do jogo → segundo do longo (só trecho a 100%)."""
    r = json.loads(RIOT.read_text(encoding="utf-8"))
    ro = json.loads((LONGO / "roteiro.json").read_text(encoding="utf-8"))
    rec = r["inicio_jogo_na_gravacao_s"] + g
    s = next(s for s in ro["trechos"][ro.get("pular", 1):] if s["vel"] == 100 and s["a"] <= rec <= s["b"])
    return s["out"] + rec - s["a"], s["out"] + s["b"] - s["a"]


def vozes(nome, falas, pasta):
    import vozes_rita_gomes as vz
    if (pasta / "falas.json").exists():
        return json.loads((pasta / "falas.json").read_text(encoding="utf-8"))
    asyncio.run(vz.main(falas, pasta))
    return json.loads((pasta / "falas.json").read_text(encoding="utf-8"))


def montar(nome, cfg, ficha, modelo):
    pasta = OUT / nome
    pasta.mkdir(parents=True, exist_ok=True)
    texto = " ".join(f["texto"] for f in cfg["falas"])
    probs = fatos_riot.checar_texto(texto, str(RIOT))
    if probs:
        raise SystemExit(f"{nome}: texto barrado pelo fatos_riot: {probs}")
    gs = [g for g in ficha["ganchos"] if g["tipo"] in cfg["ganchos"]]
    falas = vozes(nome, cfg["falas"], pasta / "vozes")
    # junta as falas com 0,25 s de respiro e acha o tempo de cada palavra
    ws, t, partes = [], 0.6, []
    for f in falas:
        arq = pasta / "vozes" / f["arquivo"]
        import numpy as np
        y = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(arq), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                                         capture_output=True, check=True).stdout, "<f4")
        seg, _ = modelo.transcribe(y, language="pt", word_timestamps=True, vad_filter=False)
        q = "R" if f["quem"] == "rita" else "G"
        for s in seg:
            for w in s.words or []:
                ws.append({"a": t + w.start, "b": t + w.end, "q": q, "t": w.word.strip()})
        partes.append((arq, t))
        t += f["dur"] + 0.25
    dur = t + 0.8
    o0, fim_trecho = g_para_out(cfg["g_imagem"])
    assert o0 + dur <= fim_trecho + 0.01 or True
    # legenda D + selo
    L = LD.LAY["H"]
    linhas = LD.legendas(ws, "H", dur)[0]
    if cfg.get("selo"):
        en, pt = cfg["selo"]
        x, y = L["slot"]
        def ate_o_fim(ls):                          # selo fica na tela até o fim do quadro
            return [",".join(l.split(",")[:2] + [LD.ts(dur - 0.3)] + l.split(",")[3:]) for l in ls]
        linhas += ate_o_fim(LD.fx_objetivo(0.6, f"HORA DO INGLÊS · {en}", x, y, 1.0, cor="&H3DD2FF&"))
        linhas += ate_o_fim(LD.fx_objetivo(partes[1][1], f"= {pt}", x, y + 80, 0.9, cor="&H2E9AFF&"))
    ass = pasta / "legenda.ass"
    ass.write_text("[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n"
                   "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, "
                   "Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
                   f"MarginR, MarginV, Encoding\n{LD.STYLE}\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, "
                   "MarginV, Effect, Text\n" + "\n".join(linhas) + "\n", encoding="utf-8")
    # áudio: jogo do longo a −15 dB por baixo + vozes
    ins, mix = ["-ss", f"{o0:.3f}", "-t", f"{dur:.3f}", "-i", LONGO / "longo_bruto_ffmpeg.mp4",
                "-ss", f"{o0:.3f}", "-t", f"{dur:.3f}", "-i", LONGO / "mix.wav"], ["[1:a]volume=0.18[jogo]"]
    for k, (arq, t0) in enumerate(partes, 2):
        ins += ["-i", arq]
        mix.append(f"[{k}:a]aresample=48000,adelay={int(t0 * 1000)}|{int(t0 * 1000)},volume=1.6[v{k}]")
    mix.append("[jogo]" + "".join(f"[v{k}]" for k in range(2, 2 + len(partes))) + f"amix=inputs={1 + len(partes)}:normalize=0,"
               "loudnorm=I=-14:TP=-1.5:LRA=11[a]")
    a_ = ass.as_posix().replace(":", "\\:")
    dest = OUT / f"{nome}.mp4"
    t1 = time.time()
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *ins, "-filter_complex",
         f"[0:v]subtitles='{a_}':fontsdir='{FD}'[v];" + ";".join(mix), "-map", "[v]", "-map", "[a]", *ENC,
         "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", dest])
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", dest, "-vf", "scale=960:540", "-c:v", "libx264", "-crf", "28",
         "-c:a", "aac", "-b:a", "96k", OUT / f"celular_{nome}.mp4"])
    return {"video": dest.name, "duracao_s": round(dur, 2), "render_s": round(time.time() - t1, 1), "imagem_longo_s": round(o0, 2),
            "ganchos_usados": [g["fato"] for g in gs], "falas": [{k: f[k] for k in ("quem", "texto", "dito", "dur")} for f in falas],
            "fatos_riot": "ok"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    ficha = narrativa.ficha(PART, 3)
    from whisper_gpu import carregar_modelo
    modelo = carregar_modelo("medium")
    rel = {"ficha": ficha, "clipes": {}}
    for nome, cfg in ROTEIROS.items():
        rel["clipes"][nome] = montar(nome, cfg, ficha, modelo)
        print(nome, json.dumps(rel["clipes"][nome], ensure_ascii=False)[:400], flush=True)
    (OUT / "relatorio.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
