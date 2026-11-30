"""Comando único por gravação (12/11, pedido do Bruno depois das falhas de 11/11).

Roda as etapas em sequência, cada uma com o seu registro em trabalho/<projeto>/logs/, confere o arquivo que cada
etapa tem de deixar e PARA com uma mensagem clara quando algo falha (nada de ficar travado em silêncio).
Uma etapa já feita (arquivo de saída existe) é saltada; --refazer <etapa> força.

Uso:
  .venv/Scripts/python.exe scripts/processar.py "entrada/2026-11-10 23-42-43.mp4"      (prepara + mix + Shorts)
  .venv/Scripts/python.exe scripts/processar.py --checar                               (autorização + agenda)
  .venv/Scripts/python.exe scripts/processar.py --checar-audio "entrada/<gravação>.mp4" (só confere o microfone)
  .venv/Scripts/python.exe scripts/processar.py --publicar saida/lote_2026-11-11.json  (checa e publica)

Etapas: verificar → detetar (momentos/kda) → transcrever → riot (uma riot_jN.json por partida) → mix (montagem.py,
se houver kills) → shorts (short_v2.py, só se o projeto.json já tiver "shorts_v2", que o Claude escreve depois
de escolher as jogadas). Publicar continua a exigir lote com "aprovado": true (regra 1 do CLAUDE.md).
"""
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
sys.path.insert(0, str(Path(__file__).resolve().parent))
import rede_ipv4  # noqa: E402,F401  (21/11: IPv6 pendurado nesta rede)

PASTA = Path(__file__).resolve().parent.parent
PY = str(PASTA / ".venv" / "Scripts" / "python.exe")
LISBOA = ZoneInfo("Europe/Lisbon")
sys.path.insert(0, str(PASTA / "scripts"))


class Parar(Exception):
    pass


def etapa(nome, cmd, logs, saida=None, timeout=3 * 3600, refazer=()):
    if saida is not None and all(Path(s).exists() for s in saida) and nome not in refazer:
        print(f"  [{nome}] já feito — saltado")
        return
    log = logs / f"{nome}.log"
    print(f"  [{nome}] a correr... (registro: {log.relative_to(PASTA)})", flush=True)
    t0 = time.time()
    try:
        with log.open("w", encoding="utf-8") as f:
            r = subprocess.run(cmd, cwd=PASTA, stdout=f, stderr=subprocess.STDOUT, timeout=timeout,
                               env={**os.environ, "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"})
    except subprocess.TimeoutExpired:
        raise Parar(f"[{nome}] passou de {timeout // 60} min sem terminar. Ver {log.relative_to(PASTA)}")
    fim = log.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-8:]
    if r.returncode != 0:
        raise Parar(f"[{nome}] falhou (código {r.returncode}). Últimas linhas:\n    " + "\n    ".join(fim))
    faltam = [str(s) for s in (saida or []) if not Path(s).exists()]
    if faltam:
        raise Parar(f"[{nome}] terminou sem criar {faltam}. Últimas linhas:\n    " + "\n    ".join(fim))
    print(f"  [{nome}] ok em {(time.time() - t0) / 60:.1f} min")


def checar_youtube(mostrar_agenda=True):
    """Autorização sem abrir o navegador + vídeos agendados no canal (para não marcar dois no mesmo horário)."""
    from googleapiclient.discovery import build
    from auth_youtube import obter_credenciais
    yt = build("youtube", "v3", credentials=obter_credenciais(interativo=False))
    print("  YouTube: autorização ok")
    if not mostrar_agenda:
        return []
    up = yt.channels().list(part="contentDetails", mine=True).execute()["items"][0]
    up = up["contentDetails"]["relatedPlaylists"]["uploads"]
    ids = [i["contentDetails"]["videoId"] for i in
           yt.playlistItems().list(part="contentDetails", playlistId=up, maxResults=50).execute()["items"]]
    vids = yt.videos().list(part="snippet,status", id=",".join(ids)).execute()["items"] if ids else []
    agenda = sorted((v["status"]["publishAt"], v["snippet"]["title"]) for v in vids if v["status"].get("publishAt"))
    print(f"  Agendados no canal ({len(agenda)}):")
    for quando, titulo in agenda:
        local = datetime.fromisoformat(quando.replace("Z", "+00:00")).astimezone(LISBOA)
        print(f"    {local:%d/%m %H:%M}  {titulo[:70]}")
    return agenda


def verificar(video, cam):
    livre = shutil.disk_usage(PASTA).free / 1e9
    if livre < 20:
        raise Parar(f"Só {livre:.0f} GB livres no disco (precisa de ~20 GB). Correr storage_manager.py.")
    if not video.exists():
        raise Parar(f"Gravação não encontrada: {video}")
    try:
        with video.open("rb"):
            pass
    except PermissionError:
        raise Parar("A gravação está em uso (o OBS ainda está gravando?).")
    if not (PASTA / "config" / "riot_key.txt").exists():
        raise Parar("Falta config/riot_key.txt (chave da Riot).")
    print(f"  [verificar] ok · {livre:.0f} GB livres · webcam separada: {'sim' if cam.exists() else 'não'}")


MIC_MUDO_DB = -50.0    # pico abaixo disto em todos os trechos = microfone não gravou (silêncio digital fica em -91 dB)
MIC_BAIXO_DB = -30.0   # pico abaixo disto = gravou, mas muito baixo (avisa e segue)


def checar_audio(video, trechos=6, seg=30.0):
    """14/11 (auditoria, etapa 1): confere se a faixa do MICROFONE (OBS a:1) tem som antes de gastar a sessão.
    Mede o volume (ffmpeg volumedetect) em `trechos` janelas de `seg` s espalhadas pela gravação.
    Para (Parar) se não houver faixa a:1 ou se o pico ficar abaixo de MIC_MUDO_DB em todas as janelas.
    Devolve {"picos": [...], "medias": [...], "estado": "ok"|"baixo"}."""
    import re
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                        "-of", "csv=p=0", str(video)], capture_output=True, text=True)
    n_audio = len([x for x in r.stdout.split() if x.strip()])
    if n_audio < 2:
        raise Parar(f"A gravação tem {n_audio} faixa(s) de áudio; falta a faixa do microfone (OBS a:1). "
                    "Confira no OBS: Configurações → Saída → Gravação → Faixas de áudio.")
    dur = duracao(video)
    inicio, fim = min(30.0, dur * 0.05), max(0.0, dur - seg)
    passos = [inicio + (fim - inicio) * k / max(1, trechos - 1) for k in range(trechos)] if fim > inicio else [0.0]
    picos, medias = [], []
    for t in passos:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-ss", f"{t:.1f}", "-t", f"{seg:.1f}", "-i", str(video),
                            "-map", "0:a:1", "-af", "volumedetect", "-vn", "-f", "null", "-"],
                           capture_output=True, text=True)
        mx = re.search(r"max_volume: (-?[\d.]+) dB", r.stderr)
        me = re.search(r"mean_volume: (-?[\d.]+) dB", r.stderr)
        if not mx or not me:  # falha de leitura não pode passar por "microfone mudo"
            raise Parar(f"Não consegui medir o áudio do microfone aos {t:.0f} s (ffmpeg: {r.stderr.strip()[-200:]})")
        picos.append(float(mx.group(1)))
        medias.append(float(me.group(1)))
    pico = max(picos)
    resumo = f"pico {pico:.1f} dB · média {max(medias):.1f} dB ({len(passos)} trechos de {seg:.0f} s)"
    if pico < MIC_MUDO_DB:
        raise Parar(f"O MICROFONE NÃO GRAVOU nesta gravação ({resumo}). Nada foi processado. "
                    "Confira no OBS se o microfone está na faixa 2 e se a barrinha dele mexe antes de gravar.")
    estado = "baixo" if pico < MIC_BAIXO_DB else "ok"
    aviso = " — ATENÇÃO: microfone muito baixo" if estado == "baixo" else ""
    print(f"  [audio] microfone {estado}: {resumo}{aviso}")
    return {"picos": picos, "medias": medias, "estado": estado}


def duracao(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def processar(video, refazer=()):
    video = Path(video) if Path(video).is_absolute() else PASTA / video
    projeto = video.stem.replace(" ", "_")
    pasta = PASTA / "trabalho" / projeto
    logs = pasta / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    cam = video.parent / f"CAM_{projeto}.mp4"
    print(f"== {video.name} → trabalho/{projeto}")
    verificar(video, cam)
    checar_audio(video)
    etapa("detetar", [PY, "scripts/detetar_jogadas.py", str(video)], logs,
          [pasta / "momentos.json", pasta / "kda.json"], refazer=refazer)
    etapa("transcrever", [PY, "scripts/transcrever.py", projeto], logs, [pasta / "transcricao.json"],
          refazer=refazer)
    dur = duracao(video)
    etapa("riot", [PY, "-c", f"import sys; sys.path.insert(0, 'scripts'); import riot; "
                             f"riot.todas_do_projeto({projeto!r}, {dur:.0f})"], logs,
          [pasta / "riot_j1.json"], timeout=600, refazer=refazer)
    resumo = [json.loads(j.read_text(encoding="utf-8")) for j in sorted(pasta.glob("riot_j*.json"))]
    for n, r in enumerate(resumo, 1):
        print(f"    partida {n}: {r['campeao']} {r['kda']} {'vitória' if r['vitoria'] else 'derrota'} · "
              f"{r['dano_campeoes']:,} de dano · multikills {r['multikills']}")
    if sum(int(r["kda"].split("/")[0]) for r in resumo):
        etapa("mix", [PY, "scripts/montagem.py", projeto], logs, [pasta / "montagem.json"],
              refazer=refazer)
    pj = pasta / "projeto.json"
    if pj.exists() and json.loads(pj.read_text(encoding="utf-8")).get("shorts_v2"):
        etapa("shorts", [PY, "scripts/short_v2.py", projeto], logs, [pasta / "edicao_v2.json"], refazer=refazer)
    else:
        print('  [shorts] à espera: falta escolher as jogadas ("shorts_v2" no projeto.json)')
    print("== pronto até aqui. Nada foi publicado.")


def publicar(lote):
    lote_p = Path(lote) if Path(lote).is_absolute() else PASTA / lote
    # 22/11 (regra 10): se algum MASTER mudou depois do selo, a aprovação cai sozinha (gravado no próprio lote)
    import integridade
    dados, probs_int = integridade.invalidar_se_mudou(lote_p)
    if probs_int:
        raise Parar("Integridade dos MASTERs: " + "; ".join(probs_int))
    if not dados.get("aprovado"):
        raise Parar('Lote sem "aprovado": true — o Bruno ainda não aprovou.')
    # 21/11 (regra permanente): lote novo só sai com a produção completa (longo + Shorts + miniatura + textos + prévia)
    from producao import exigir_para_lote
    try:
        exigir_para_lote(dados)
    except RuntimeError as e:
        raise Parar(str(e))
    agenda = checar_youtube()
    ocupados = {datetime.fromisoformat(q.replace("Z", "+00:00")).astimezone(LISBOA).strftime("%Y-%m-%d %H:%M")
                for q, _ in agenda}
    choques = [it["publicar"] for it in dados["itens"] if it.get("modo") == "agendar" and it["publicar"] in ocupados]
    if choques:
        raise Parar(f"Horários já ocupados no canal: {choques}. Mudar no lote antes de publicar.")
    logs = PASTA / "trabalho" / "_publicar_logs"
    logs.mkdir(parents=True, exist_ok=True)
    etapa(f"publicar_{lote_p.stem}", [PY, "scripts/publicar_youtube.py", str(lote_p)], logs, None, timeout=2 * 3600)
    print((logs / f"publicar_{lote_p.stem}.log").read_text(encoding="utf-8", errors="replace")[-2500:])


def main(args):
    if not args:
        print(__doc__)
        return 1
    try:
        if args[0] == "--checar":
            checar_youtube()
        elif args[0] == "--publicar":
            publicar(args[1])
        elif args[0] == "--checar-audio":
            v = Path(args[1]) if Path(args[1]).is_absolute() else PASTA / args[1]
            if not v.exists():
                raise Parar(f"Gravação não encontrada: {v}")
            checar_audio(v)
        else:
            refazer = tuple(args[args.index("--refazer") + 1:]) if "--refazer" in args else ()
            processar(args[0], refazer)
    except Parar as e:
        print(f"\nPAROU: {e}")
        return 1
    except SystemExit as e:  # AutorizacaoVencida e afins trazem a mensagem no código
        if isinstance(e.code, str):
            print(f"\nPAROU: {e.code}")
            return 1
        raise
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
