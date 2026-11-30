"""Transcreve as partidas de um projeto (voz do Bruno + anunciador) e marca eventos do jogo.

Uso: .venv\\Scripts\\python.exe scripts\\transcrever.py <projeto>
Lê trabalho\\<projeto>\\audio.wav e momentos.json; grava trabalho\\<projeto>\\transcricao.json.
"""
import json
import re
import sys
import unicodedata
from pathlib import Path

import librosa

from whisper_gpu import carregar_modelo

PASTA = Path(__file__).resolve().parent.parent
TRABALHO = PASTA / "trabalho"

# Frases do anunciador / jogo (cliente em PT-BR). A chave é o evento; os padrões apanham variações do Whisper.
EVENTOS = {
    "penta": r"\bpenta",
    "quadra": r"abate qu[aá]druplo|\bquadra",
    "triplo": r"abate triplo|\btriple",
    "duplo": r"abate duplo|\bdouble",
    "ace": r"\bace\b|massacre",
    "primeiro_abate": r"primeiro abate|primeiro sangue",
    "abateu": r"voc[eê] abateu|inimigo (foi )?abatido|abateu um inimigo",
    "morreu": r"voc[eê] foi abatid|foste abatid",
    "aliado_abatido": r"aliado (foi )?abatido",
    "torre": r"torre .*destru[ií]da|destru[ií]mos uma torre",
    "inibidor": r"inibidor",
    "barao": r"bar[aã]o",
    "dragao": r"drag[aã]o",
    "vitoria": r"\bvit[oó]ria\b",
    "derrota": r"\bderrota\b",
}
# Falas que são do jogo (anunciador/campeões) e não do Bruno — não entram nas legendas
FALAS_DO_JOGO = r"invocador|bem[- ]vindo|summoner|abate|abatid|torre|inibidor|tropas|minions|" \
                r"rift|vit[oó]ria|derrota|primeiro sangue|fila de abates|dominando|impar[aá]vel|lend[aá]ri"


def sem_acentos(t):
    return "".join(c for c in unicodedata.normalize("NFD", t.lower()) if unicodedata.category(c) != "Mn")


def eventos_do_texto(texto):
    t = texto.lower()
    return [ev for ev, padrao in EVENTOS.items() if re.search(padrao, t)]


def transcrever(projeto, tamanho="small"):
    pasta = TRABALHO / projeto
    info = json.loads((pasta / "momentos.json").read_text(encoding="utf-8"))
    y, sr = librosa.load(str(pasta / "audio.wav"), sr=16000)
    modelo = carregar_modelo(tamanho)
    segmentos = []
    # partida completa + 40 s depois (ecrã de vitória/derrota); a 1.ª janela começa no 0 porque no
    # carregamento o Bruno fala com o público (pede inscritos, agradece) — material para o início do longo
    janelas = [(p["inicio_s"], min(info["duracao_s"], p["fim_s"] + 40)) for p in info["partidas"]]
    if janelas:
        janelas[0] = (0.0, janelas[0][1])
    for ini, fim in janelas:
        print(f"  a transcrever {ini:.0f}s–{fim:.0f}s...")
        segs, _ = modelo.transcribe(y[int(ini * sr):int(fim * sr)], language="pt", vad_filter=True,
                                    word_timestamps=True, condition_on_previous_text=False)
        for s in segs:
            texto = s.text.strip()
            segmentos.append({
                "inicio": round(ini + s.start, 2), "fim": round(ini + s.end, 2), "texto": texto,
                "eventos": eventos_do_texto(texto),
                "do_jogo": bool(re.search(FALAS_DO_JOGO, texto.lower())),
                "palavras": [{"i": round(ini + w.start, 2), "f": round(ini + w.end, 2), "p": w.word.strip()}
                             for w in (s.words or [])],
            })
    (pasta / "transcricao.json").write_text(json.dumps({"segmentos": segmentos}, ensure_ascii=False, indent=1),
                                            encoding="utf-8")
    return segmentos


if __name__ == "__main__":
    segs = transcrever(sys.argv[1])
    print(f"{len(segs)} falas. Eventos encontrados:")
    for s in segs:
        if s["eventos"]:
            m = int(s["inicio"])
            print(f"  {m // 60}:{m % 60:02d}  {s['eventos']}  «{s['texto']}»")
