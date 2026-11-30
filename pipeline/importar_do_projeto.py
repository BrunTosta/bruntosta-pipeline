"""Importa o código do projeto local do BrunTosta para pipeline/ (layout original preservado) e os scripts de uma
produção para producoes/<pasta>/scripts. Gera pipeline/MANIFESTO_IMPORTACAO.json com origem, tamanho e sha256.

Regras (AGENTS.md do repositório):
  - só código e configuração técnica; nada de mídia, venv, node_modules, .bak, .pyc;
  - nunca config/ com segredo (client_secret, token, riot_key, riot_conta) nem anotações pessoais (diário, metas,
    tarefas, históricos);
  - para se houver qualquer padrão de chave/token no conteúdo (não copia nada nesse caso).

Uso (do clone do repositório):
  python pipeline/importar_do_projeto.py --origem C:/Users/brunn/Videos/bruntosta-pipeline
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
DEST = REPO / "pipeline"

EXT_CODIGO = {".py", ".ps1", ".bat", ".json", ".md", ".txt", ".ass", ".html", ".js", ".mjs", ".css", ".sh", ".toml"}
RAIZ_DOCS = {"AGENTS.md", "DIRETRIZES.md", "ESTUDIO.md"}
CONFIG_OK = {
    "comandos_live.json", "dicionario_lol.json", "etiquetas_itens.json", "hora_ingles.json", "identidade_visual.md",
    "kda_calibracao.json", "kda_modelos_1080x1920.npz", "kda_modelos_1920x1080.npz", "layouts.json",
    "motor_editorial.json", "motor_lexico.json", "overlays_f4.json", "pauta_historia.txt", "pauta_trajetoria.txt",
    "pauta_video.txt", "pronuncia_coach.json", "requirements_congelado.txt", "temas_kit.json", "zonas_seguras.json",
}
# Geradores e modelos que a produção usa e que moravam em trabalho/ no projeto original.
TRABALHO_OK = [
    ("trabalho/amostras_2026-11-24/cartoes_animados", ["*.py"]),
    ("trabalho/amostras_2026-11-24", ["*.py", "cfg_*.json"]),
    ("trabalho/reel_demo_2026-11-26/motor", ["*.js", "*.mjs", "*.json", "*.html", "*.md", "*.sh"]),
    # Data Dragon (dados públicos da Riot) na versão que os testes fixam; sem imagens.
    ("recursos/ddragon/16.23.1", ["*.json"]),
    ("recursos/ddragon/16.23.1/champion", ["*.json"]),
]
PRODUCAO = {  # produção -> (pasta de scripts no projeto original, pasta da ficha no repositório)
    "2026-11-30-veigar": "trabalho/producao_2026-11-30",
}
SEGREDO = re.compile(r"AIza[0-9A-Za-z_\-]{30,}|sk-ant-[0-9A-Za-z_\-]{10,}|RGAPI-[0-9a-f\-]{20,}|gh[pousr]_[0-9A-Za-z]{20,}"
                     r"|GOCSPX-[0-9A-Za-z_\-]{10,}|ya29\.[0-9A-Za-z_\-]{20,}|\"refresh_token\"\s*:\s*\"1//")
IGNORAR = re.compile(r"\.bak$|\.pyc$|_antes_|\\__pycache__\\|/__pycache__/")


def candidatos(org):
    for f in sorted(org.glob("*")):
        if f.is_file() and (f.suffix in {".py", ".bat"} or f.name in RAIZ_DOCS):
            yield f, DEST / f.name
    for pasta in ("scripts", "tests"):
        for f in sorted((org / pasta).rglob("*")):
            if f.is_file() and f.suffix in EXT_CODIGO:
                yield f, DEST / f.relative_to(org)
    for f in sorted((org / "config").glob("*")):
        if f.is_file() and f.name in CONFIG_OK:
            yield f, DEST / "config" / f.name
    for rel, padroes in TRABALHO_OK:
        for p in padroes:
            for f in sorted((org / rel).glob(p)):
                if f.is_file():
                    yield f, DEST / f.relative_to(org)
    for ficha, rel in PRODUCAO.items():
        for f in sorted((org / rel).glob("*")):
            if f.is_file() and f.suffix in {".py", ".json"}:
                yield f, REPO / "producoes" / ficha / "scripts" / f.name


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--origem", required=True)
    org = Path(ap.parse_args().origem).resolve()
    lista = [(o, d) for o, d in candidatos(org) if not IGNORAR.search(str(o))]
    achados = []
    for o, _ in lista:
        if o.suffix != ".npz" and SEGREDO.search(o.read_text(encoding="utf-8", errors="ignore")):
            achados.append(str(o.relative_to(org)))
    if achados:
        sys.exit("PARADO: padrão de chave encontrado em " + ", ".join(achados))
    manifesto = []
    for o, d in lista:
        d.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(o, d)
        manifesto.append({"origem": str(o.relative_to(org)).replace("\\", "/"),
                          "destino": str(d.relative_to(REPO)).replace("\\", "/"), "bytes": o.stat().st_size,
                          "sha256": hashlib.sha256(o.read_bytes()).hexdigest()})
    (DEST / "MANIFESTO_IMPORTACAO.json").write_text(json.dumps({
        "importado_em": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "origem": "projeto local bruntosta-pipeline (C:), restaurado em 29/11 e conferido com o HD antigo (D:) em 30/11",
        "arquivos": manifesto}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(manifesto)} arquivos importados; nenhum padrão de chave encontrado.")


if __name__ == "__main__":
    main()
