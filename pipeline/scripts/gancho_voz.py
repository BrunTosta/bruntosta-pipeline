"""Abertura dos longos e dos Shorts (regras de 07/11, config\\aprendizados.md "Defeito nº 1"): SOMA ao editar.py.

  1. Voz do Bruno nos 2 primeiros segundos — medida na FAIXA 2 do microfone (o Whisper alucina; não se confia só nele).
  2. O gancho dura o que a jogada prometida precisa: multikill inteiro (1.º kill −1,5 s … último kill + reação).
  3. (texto fora do centro: no editar.py)

  nivel_mic / piso_mic / voz_em     medição do microfone (dB por 0,25 s)
  janela_multikill(pico, pasta)     (ini, fim) do gancho quando o melhor lance é um multikill, senão None
  garantir(...)                     põe voz nos 0–2 s do gancho: reação do Bruno (áudio + webcam) → voice-over → aviso
  janela_flash_short(...)           flash-forward do Short a cobrir o multikill e a 1.ª fala depois do lance
Tudo falha em segurança: se algo der erro, o editar.py segue pelo caminho de antes.
"""
import json
import subprocess
from pathlib import Path

import numpy as np

SR = 16000
PASSO = 0.25            # s por medição
FALA_MAX = 30.0         # segmentos de transcrição maiores que isto são alucinações do Whisper (06/11 23:00: 1200 s)
AVISO = "⚠️ gancho sem voz nos 2 primeiros s"
JANELA_REACAO = 5.0     # s depois do último kill em que uma fala ainda conta como reação à mesma luta


def falas_validas(transcricao):
    return [s for s in transcricao if not s.get("do_jogo") and s["fim"] - s["inicio"] <= FALA_MAX]


def nivel_mic(video, ini, dur):
    """dB (RMS por 0,25 s) da faixa do microfone (2.ª faixa de áudio) em [ini, ini+dur]. Devolve (array, fonte)."""
    for mapa, fonte in (("0:a:1", "faixa 2 (microfone)"), ("0:a:0", "faixa 1 (mistura, sem faixa do microfone)")):
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0.0, ini):.3f}", "-i", str(video), "-t", f"{dur:.3f}",
                            "-map", mapa, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True)
        x = np.frombuffer(r.stdout, dtype="<f4")
        if r.returncode == 0 and len(x) >= SR * PASSO:
            n = int(SR * PASSO)
            x = x[: len(x) // n * n].reshape(-1, n)
            return 20 * np.log10(np.sqrt((x ** 2).mean(axis=1)) + 1e-9), fonte
    return np.array([]), "sem áudio"


def piso_mic(video, centro, raio=120.0):
    """Ruído de fundo do microfone nesta gravação (percentil 10 de ±2 min à volta do gancho)."""
    db, _ = nivel_mic(video, centro - raio, 2 * raio)
    return float(np.percentile(db, 10)) if len(db) else -60.0


def voz_frames(db, piso):
    return db > max(piso + 10.0, -52.0)


def voz_em(video, ini, dur, piso):
    """(segundos com voz em [ini, ini+dur], dB médio dos frames com voz)."""
    db, _ = nivel_mic(video, ini, dur)
    if not len(db):
        return 0.0, None
    v = voz_frames(db, piso)
    return float(v.sum() * PASSO), (float(db[v].mean()) if v.any() else None)


def _gravacao(pasta):
    info = json.loads((pasta / "momentos.json").read_text(encoding="utf-8"))
    return Path(info["gravacao"]) if Path(info["gravacao"]).is_absolute() else pasta.parent.parent / info["gravacao"]


def _multikills(pasta):
    """[(ini, fim, kills)] na hora da gravação — o HUD (kda.json) manda; é a hora que se vê no vídeo."""
    k = pasta / "kda.json"
    if k.exists():
        mk = json.loads(k.read_text(encoding="utf-8")).get("multikills", [])
        return [(m["inicio_s"], m["fim_s"], m["kills"]) for m in mk]
    return []


def janela_multikill(pico, pasta, alcance=25.0):
    """Gancho de um multikill: 1.º kill − 1,5 s até ao último + reação (voz do microfone ou 2 s), nunca cortar antes do
    último kill + 1,5 s; teto ~10 s só aplicado à reação. None se o melhor lance não é um multikill."""
    perto = [m for m in _multikills(pasta) if abs(pico - (m[0] + m[1]) / 2) <= alcance]
    if not perto:
        return None
    ini_k, fim_k, _ = max(perto, key=lambda m: (m[2], -abs(pico - (m[0] + m[1]) / 2)))
    ini = max(0.0, ini_k - 1.5)
    reacao = fim_k + 2.0
    try:
        video = _gravacao(pasta)
        piso = piso_mic(video, fim_k)
        db, _ = nivel_mic(video, fim_k, 6.0)
        v = voz_frames(db, piso) if len(db) else []
        if len(v) and v.any():
            reacao = max(reacao, fim_k + (np.nonzero(v)[0].max() + 1) * PASSO + 0.3)
    except Exception:
        pass
    fim = max(fim_k + 1.5, min(reacao, ini + 10.0))
    return ini, fim


def procurar_reacao(video, depois_de, piso, ate=25.0, minimo=0.75):
    """Primeira fala do Bruno (≥ 0,75 s seguidos de voz na faixa 2) entre depois_de e depois_de+ate."""
    db, _ = nivel_mic(video, depois_de, ate)
    if not len(db):
        return None
    v = voz_frames(db, piso)
    k, n = 0, len(v)
    while k < n:
        if v[k]:
            j = k
            while j < n and (v[j] or (j + 1 < n and v[j + 1])):  # perdoa 1 frame de pausa
                j += 1
            if (j - k) * PASSO >= minimo:
                dur = min(3.0, (j - k) * PASSO + 0.3)
                return depois_de + k * PASSO - 0.2, dur, float(db[k:j][v[k:j]].mean())
            k = j
        k += 1
    return None


def garantir(video, cam, layout, proj, pasta, gancho_mp4, g_ini, g_fim, moldura, nvenc, audio, ffmpeg):
    """Voz nos 2 primeiros s do gancho. Devolve (ficheiro final, aviso|None, detalhes)."""
    detalhes = {}
    piso = piso_mic(video, (g_ini + g_fim) / 2)
    seg, _ = voz_em(video, g_ini, 2.0, piso)
    db_s, fonte = nivel_mic(video, g_ini, 3.0)
    detalhes.update(piso_db=round(piso, 1), fonte=fonte, voz_0_2s=round(seg, 2),
                    db_por_0_25s=[round(float(x), 1) for x in db_s[:12]])
    if seg >= 0.5:
        detalhes["acao"] = "já tem voz nos 2 primeiros s"
        return gancho_mp4, None, detalhes
    destino = gancho_mp4.with_name("00_gancho_voz.mp4")
    wav = proj.get("voz_gancho")
    horizontal = layout["jogo"][1] == 0 and layout.get("webcam")
    if wav and (pasta / wav).exists():  # (2) voice-over gravado pelo Bruno
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                    str(pasta / wav)], capture_output=True, text=True).stdout.strip())
        ffmpeg(["-i", str(gancho_mp4), "-i", str(pasta / wav), "-filter_complex",
                f"[0:a]volume=0.4:enable='lt(t,{dur:.2f})'[g];[1:a]afade=t=out:st={max(0, dur - 0.2):.2f}:d=0.2[v];"
                "[g][v]amix=inputs=2:duration=first:normalize=0[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy"]
               + audio + [str(destino)], cwd=pasta)
        detalhes["acao"] = f"voice-over {wav} ({dur:.1f} s)"
        return destino, None, detalhes
    # (1) reação do Bruno à MESMA luta: no máximo ~5 s depois do último kill do lance (07/11, Coach: uma fala de outra luta
    # pode contradizer a imagem, ex. "morri" por cima de um kill). Fora disso → voice-over (2) ou aviso (3).
    perto = [m for m in _multikills(pasta) if g_ini <= m[1] <= g_fim + 1.0]
    ultimo = max((m[1] for m in perto), default=g_fim - 1.5)
    r = procurar_reacao(video, ultimo, piso, ate=JANELA_REACAO)
    if r:
        t_r, dur, db_voz = r
        ganho = max(0.0, min(18.0, -20.0 - db_voz))
        from_cam = []
        fv = ""
        if cam and horizontal:
            x, y, w, h = layout["webcam"]
            grosso = max(0.0, t_r - 8.0)
            from_cam = ["-ss", f"{grosso:.3f}", "-i", str(cam)]
            fv = (f"[2:v]trim=start={t_r - grosso:.3f}:duration={dur:.3f},setpts=PTS-STARTPTS,scale={w}:{h},"
                  f"pad=iw+6:ih+6:3:3:{moldura}[cm];[0:v][cm]overlay={x - 3}:{y - 3}:enable='lt(t,{dur:.2f})'[v]")
        grosso_v = max(0.0, t_r - 8.0)
        f = (f"[0:a]volume=0.45:enable='lt(t,{dur:.2f})'[g];"
             f"[1:a:1]atrim=start={t_r - grosso_v:.3f}:duration={dur:.3f},asetpts=PTS-STARTPTS,"
             f"afade=t=in:d=0.05,afade=t=out:st={max(0, dur - 0.25):.2f}:d=0.25,volume={ganho:.1f}dB[m];"
             "[g][m]amix=inputs=2:duration=first:normalize=0[a]")
        if fv:
            f += ";" + fv
        ffmpeg(["-i", str(gancho_mp4), "-ss", f"{grosso_v:.3f}", "-i", str(video)] + from_cam +
               ["-filter_complex", f, "-map", "[v]" if fv else "0:v", "-map", "[a]"]
               + (nvenc if fv else ["-c:v", "copy"]) + audio + [str(destino)], cwd=pasta)
        detalhes["acao"] = (f"reação do Bruno de {t_r:.1f} s da gravação ({dur:.1f} s, {db_voz:.0f} dB, ganho +{ganho:.0f} dB) "
                            f"posta nos 0–{dur:.1f} s do gancho" + (" com a webcam" if fv else " (só áudio)"))
        return destino, None, detalhes
    detalhes["acao"] = "sem voz e sem reação por perto: AVISO"  # (3)
    print(f"    {AVISO}")
    return gancho_mp4, AVISO, detalhes


def janela_flash_short(pico, pasta, transcricao, base=1.5, teto=4.0):
    """Flash-forward do Short: cobre o multikill (se ≤ 2,5 s de kills; senão os últimos 2,5 s) e, se o Bruno reage
    nos 3 s a seguir, inclui o início da fala (voz nos 2 primeiros s). Devolve (ini, dur)."""
    ini, fim = pico - base / 2, pico + base / 2
    perto = [m for m in _multikills(pasta) if m[0] - 1.0 <= pico <= m[1] + 1.0]
    if perto:
        i_k, f_k, _ = max(perto, key=lambda m: m[2])
        ini = max(i_k - 0.5, f_k - 2.5 - 0.5)
        fim = f_k + 1.0
    for s in falas_validas(transcricao):
        if fim - 0.3 <= s["inicio"] <= fim + 3.0 or (s["inicio"] <= fim <= s["fim"]):
            fim = max(fim, min(max(s["inicio"], fim) + 1.2, fim + 4.0))
            break
    dur = min(teto, fim - ini)
    return ini, max(base, dur)
