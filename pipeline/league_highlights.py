"""Cria uma prévia local dos clipes exportados pelo League Highlights."""

import argparse
import json
import math
from html import escape
from pathlib import Path


def metadados(video):
    try:
        dados = json.loads(video.with_suffix(".json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return dados if isinstance(dados, dict) else {}


def numero(valor):
    if type(valor) in (int, float) and math.isfinite(valor):
        return valor
    return None


def cartao(video, dados):
    titulo = dados.get("label") or dados.get("event_kind") or video.stem
    detalhes = []
    for chave, rotulo in (
        ("champion_name", "Campeão"),
        ("event_kind", "Evento"),
        ("smart_trim_reason", "Motivo do corte"),
    ):
        if isinstance(dados.get(chave), str) and dados[chave]:
            detalhes.append(f"{rotulo}: {dados[chave]}")
    for chave, rotulo in (
        ("highlight_score", "Pontuação"),
        ("duration_seconds", "Duração (s)"),
        ("suggested_trim_start", "Início sugerido (s)"),
        ("suggested_trim_end", "Fim sugerido (s)"),
    ):
        valor = numero(dados.get(chave))
        if valor is not None:
            detalhes.append(f"{rotulo}: {valor:g}")
    itens = "".join(f"<li>{escape(item)}</li>" for item in detalhes)
    return (
        f"<article><h2>{escape(str(titulo))}</h2>"
        f'<video controls preload="none" src="{escape(video.resolve().as_uri())}"></video>'
        f"<ul>{itens}</ul></article>"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clipes", type=Path, help="Pasta de clipes do aplicativo")
    parser.add_argument("saida", type=Path, help="Arquivo HTML da prévia")
    args = parser.parse_args()
    if not args.clipes.is_dir():
        parser.error("A pasta de clipes não existe.")
    if args.saida.suffix.lower() != ".html":
        parser.error("O arquivo de saída deve terminar em .html.")
    if args.saida.exists():
        parser.error("Escolha um arquivo HTML que ainda não exista.")
    clipes = [
        (video, metadados(video))
        for video in sorted(args.clipes.rglob("*"))
        if video.is_file() and video.suffix.lower() == ".mp4"
        and "Shared" not in video.relative_to(args.clipes).parts[:-1]
    ]
    clipes.sort(key=lambda clipe: numero(clipe[1].get("highlight_score")) or 0, reverse=True)
    cards = "".join(cartao(video, dados) for video, dados in clipes)
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    args.saida.write_text(
        '<!doctype html><html lang="pt"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>Clipes do League Highlights</title>"
        "<style>body{font:1rem system-ui;margin:2rem auto;padding:0 1rem;max-width:50rem}"
        "article{padding:1rem 0;border-top:1px solid #ccc}video{width:100%;max-height:65vh}</style>"
        f"<h1>Clipes do League Highlights</h1><p>{len(clipes)} clipe(s) para revisão.</p>"
        f"{cards}</html>",
        encoding="utf-8",
    )
    print(f"{len(clipes)} clipe(s) listados em {args.saida}")


if __name__ == "__main__":
    main()
