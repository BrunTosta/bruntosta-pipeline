"""revisao_lance.py — a Rita comenta COMO uma jogada aconteceu, olhando os quadros da gravação (06/12, teste local).

Sem overlay, sem publicar, sem voz: só gravação local -> quadros -> uma consulta de imagem ao Gemini -> comentário.
Usa a GEMINI_API_KEY do Windows (o Bruno confirmou em 06/12 que é de projeto GRATUITO, sem faturamento).

Como acha o trecho:
  - Evento da Riot: o coach grava cada kill/morte em trabalho/coach_lol/eventos/*.jsonl com a hora do relógio.
    A gravação do OBS tem a hora de início no nome ("2026-12-05 15-54-11.mp4"), então
    segundo no vídeo = hora do evento - hora de início. Kills a menos de 10 s uma da outra viram UM lance.
  - Timestamp manual: --em 02:35 (lance sem kill nem morte, ex.: o Teemo sumiu no mato).

Uso (.venv\\Scripts\\python.exe -X utf8 scripts\\revisao_lance.py ...):
  listar  "entrada\\2026-12-05 15-54-11.mp4"              lista os lances com kill/morte achados nos eventos
  lance   "entrada\\2026-12-05 15-54-11.mp4" 3            revisa o lance nº 3 da lista
  lance   "entrada\\2026-12-05 15-54-11.mp4" --em 02:35   revisa um momento escolhido na mão
  opções: --antes 6 --depois 3 --quadros 16 --so-quadros (só extrai, não chama API)

Saída em trabalho/revisao_lance/<video>_<seg>/: quadros, folha.jpg (todos juntos), resultado.json com os tempos
de extração e de análise separados.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
EVENTOS = AQUI / "trabalho" / "coach_lol" / "eventos"
SAIDA = AQUI / "trabalho" / "revisao_lance"
MODELO = os.environ.get("REVISAO_MODELO", "gemini-flash-latest")
RESERVA = "gemini-3.1-flash-lite"
JUNTAR_S = 10      # kills a menos disso = mesma luta


def chave():
    """Lê do Windows na hora (registro do usuário): um terminal aberto antes da troca guarda a chave velha."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as r:
            return winreg.QueryValueEx(r, "GEMINI_API_KEY")[0]
    except OSError:
        return os.environ.get("GEMINI_API_KEY", "")


def inicio_do_video(video: Path) -> datetime:
    m = re.search(r"(\d{4}-\d{2}-\d{2}) (\d{2})-(\d{2})-(\d{2})", video.name)
    if not m:
        sys.exit(f"Não achei a hora de início no nome do arquivo: {video.name}")
    return datetime.strptime(f"{m[1]} {m[2]}:{m[3]}:{m[4]}", "%Y-%m-%d %H:%M:%S")


def duracao(video: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


FATO = re.compile(r"(você \(o jogador[^)]*\) pegou|VOCÊ morreu|first blood|double kill|triple kill|quadra kill|"
                  r"penta kill|ace|multikill)", re.I)


def fatos_riot(video: Path):
    """Kills e mortes do Bruno durante a gravação, a partir do registro do coach (fatos confirmados pela Riot)."""
    t0, dur = inicio_do_video(video), duracao(video)
    vistos, fatos = set(), []
    for arq in sorted(EVENTOS.glob(f"eventos_{t0:%Y%m%d}_*.jsonl")):
        for linha in arq.read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(linha)
            except ValueError:
                continue
            texto = e.get("texto") or ""
            if not FATO.search(texto) or e.get("tipo") not in ("enviado", "descartado"):
                continue
            if e.get("tipo") == "enviado" and e.get("para") not in ("gomes", "rita"):
                continue
            texto = re.sub(r"^emoção \d+:\s*", "", texto).split(" (Situação")[0].split(" (Lance grande")[0].strip()
            if not re.match(r"(você \(o jogador|VOCÊ |ACE|FIRST|PRIMEIR)", texto):
                continue        # fala da Rita/Gomes, pedido de resposta, papo: não é fato da Riot
            seg = (datetime.fromisoformat(e["hora"]) - t0).total_seconds()
            if 0 <= seg <= dur and (round(seg), texto) not in vistos:
                vistos.add((round(seg), texto))
                fatos.append({"seg": seg, "texto": texto})
    fatos.sort(key=lambda f: f["seg"])
    lances = []
    for f in fatos:            # agrupa a luta: um comentário por lance, não um por kill
        if lances and f["seg"] - lances[-1]["fim"] <= JUNTAR_S:
            lances[-1]["fim"] = f["seg"]
            if f["texto"] not in lances[-1]["fatos"]:
                lances[-1]["fatos"].append(f["texto"])
        else:
            lances.append({"inicio": f["seg"], "fim": f["seg"], "fatos": [f["texto"]]})
    return lances


def mmss(s):
    return f"{int(s // 60):02d}:{s % 60:04.1f}"


def extrair(video: Path, de: float, ate: float, n: int, pasta: Path):
    pasta.mkdir(parents=True, exist_ok=True)
    for f in pasta.glob("q_*.jpg"):
        f.unlink()
    fps = n / max(0.5, ate - de)
    t = time.perf_counter()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{de:.2f}", "-t", f"{ate - de:.2f}", "-i", str(video),
                    "-map", "0:v:0", "-vf", f"fps={fps:.4f},scale=1280:-2", "-q:v", "4",
                    str(pasta / "q_%02d.jpg")], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(pasta / "q_%02d.jpg"),
                    "-vf", "scale=480:-2,tile=4x4", "-frames:v", "1", str(pasta / "folha.jpg")])
    quadros = sorted(pasta.glob("q_*.jpg"))
    return quadros, [de + (i + 0.5) / fps for i in range(len(quadros))], time.perf_counter() - t


PEDIDO = """Você é a Rita, coach de League of Legends do Bruno (streamer brasileiro). Ele joga de {campeao}.
Abaixo vêm {n} quadros EM ORDEM de uma gravação da tela dele, de {de} a {ate} no vídeo (um a cada ~{passo:.1f} s).
Fatos confirmados pela API oficial da Riot neste lance: {fatos}

Sua tarefa: olhar a SEQUÊNCIA e explicar COMO o lance aconteceu (posição, vida, torre, parede, mato, quem chegou,
habilidade que acertou ou errou). Regras:
- Só afirme o que dá para VER nos quadros. Se não der para ver, diga que não dá. Nunca invente Flash, habilidade,
  item ou número: Flash/habilidade só se a imagem mostrar (efeito, salto, posição que muda de repente).
- Quem matou quem: use os fatos da Riot; a imagem é para o COMO.
- Gíria real de LoL em português do Brasil ("kill", nunca "abate").

Responda SÓ com JSON:
{{"o_que_se_ve": "2 a 4 frases do que acontece quadro a quadro",
  "detalhe": "UM detalhe concreto da execução que dá para conferir nas imagens",
  "quadros_do_detalhe": [números dos quadros, começando em 1, onde o detalhe aparece],
  "confianca": "alta|media|baixa",
  "comentario_rita": "1 frase falada, até 20 palavras, empolgada, falando com o Bruno"}}"""


def analisar(quadros, tempos, fatos, campeao):
    from google import genai
    from google.genai import types
    cliente = genai.Client(api_key=chave(), http_options={"api_version": "v1beta"})
    partes = [types.Part.from_text(text=PEDIDO.format(
        campeao=campeao, n=len(quadros), de=mmss(tempos[0]), ate=mmss(tempos[-1]),
        passo=(tempos[-1] - tempos[0]) / max(1, len(tempos) - 1),
        fatos="; ".join(fatos) if fatos else "nenhum (momento escolhido na mão, sem kill nem morte confirmada)"))]
    for i, (q, t) in enumerate(zip(quadros, tempos), 1):
        partes.append(types.Part.from_text(text=f"Quadro {i} ({mmss(t)}):"))
        partes.append(types.Part.from_bytes(data=q.read_bytes(), mime_type="image/jpeg"))
    t = time.perf_counter()
    for modelo in (MODELO, RESERVA):       # 06/12: o principal deu 503 (lotado); a reserva é o Flash-Lite
        try:
            r = cliente.models.generate_content(model=modelo, contents=partes,
                                                config=types.GenerateContentConfig(
                                                    response_mime_type="application/json", temperature=0.4))
            break
        except Exception as e:
            if modelo == RESERVA or "503" not in str(e) and "429" not in str(e):
                raise
            print(f"{modelo} indisponível ({str(e)[:40]}), tentando {RESERVA}", file=sys.stderr)
    dt = time.perf_counter() - t
    try:
        res = json.loads(r.text)
    except ValueError:
        res = {"bruto": r.text}
    uso = getattr(r, "usage_metadata", None)
    res["modelo_usado"] = modelo
    return res, dt, {"entrada": getattr(uso, "prompt_token_count", None),
                     "saida": getattr(uso, "candidates_token_count", None)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("acao", choices=["listar", "lance"])
    ap.add_argument("video")
    ap.add_argument("numero", nargs="?", type=int)
    ap.add_argument("--em", help="momento manual no vídeo, mm:ss")
    ap.add_argument("--antes", type=float, default=6)
    ap.add_argument("--depois", type=float, default=3)
    ap.add_argument("--quadros", type=int, default=16)
    ap.add_argument("--campeao", default="Veigar")
    ap.add_argument("--so-quadros", action="store_true")
    a = ap.parse_args()
    video = Path(a.video)
    if not video.is_absolute():
        video = AQUI / video
    lances = fatos_riot(video)
    if a.acao == "listar":
        for i, l in enumerate(lances, 1):
            print(f"{i:3d}  {mmss(l['inicio'])}  {' | '.join(l['fatos'])}")
        print(f"{len(lances)} lances com kill/morte do {a.campeao} nesta gravação")
        return
    if a.em:
        m, s = a.em.split(":")
        seg = int(m) * 60 + float(s)
        de, ate, fatos = seg - a.antes, seg + a.depois, []
    else:
        lance = lances[a.numero - 1]
        de, ate, fatos = lance["inicio"] - a.antes, lance["fim"] + a.depois, lance["fatos"]
    de = max(0.0, de)
    pasta = SAIDA / f"{video.stem.replace(' ', '_')}_{int(de)}"
    quadros, tempos, t_ext = extrair(video, de, ate, a.quadros, pasta)
    res = {"video": video.name, "de": mmss(de), "ate": mmss(ate), "fatos_riot": fatos, "quadros": len(quadros),
           "tempo_extracao_s": round(t_ext, 2), "modelo": MODELO}
    if not a.so_quadros:
        analise, t_an, tokens = analisar(quadros, tempos, fatos, a.campeao)
        res.update({"tempo_analise_s": round(t_an, 2), "tokens": tokens, "analise": analise})
    (pasta / "resultado.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))
    print(f"\nquadros e folha.jpg em: {pasta}")


if __name__ == "__main__":
    main()
