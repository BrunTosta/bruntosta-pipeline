"""Backup verificado de UMA produção para um disco (HD externo) — 30/11.

Copia a lista fechada de arquivos da produção (gravação bruta, masters, capa, prévia, lote, TikTok, textos) para
<destino>\\bruntosta-backup\\producoes\\<id>\\ mantendo os caminhos relativos ao projeto, sem apagar nem mover nada.
Depois relê cada cópia e compara o sha256 com o original; grava MANIFESTO_BACKUP.json ao lado (sha256, bytes, data).

Uso:
  .venv\\Scripts\\python.exe scripts\\backup_producao.py veigar_2026-11-30 --listar          (só lista e calcula sha256)
  .venv\\Scripts\\python.exe scripts\\backup_producao.py veigar_2026-11-30 --destino E:\\    (copia e confere)
  .venv\\Scripts\\python.exe scripts\\backup_producao.py veigar_2026-11-30 --conferir E:\\   (só reconfere uma cópia)
"""
import argparse
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

PASTA = Path(__file__).resolve().parent.parent

PRODUCOES = {
    "veigar_2026-11-30": [
        "entrada/2026-11-30 01-49-46.mp4",
        "saida/producao_2026-11-30",          # 3 masters, capa provisória, prévia
        "saida/tiktok/2026-11-30_veigar",     # arquivos e legendas do TikTok
        "saida/lote_veigar_2026-11-30.json",
        "trabalho/producoes/veigar_2026-11-30.json",
        "trabalho/producao_2026-11-30",       # scripts, textos, fatos, cartões
        "trabalho/2026-11-30_01-49-46/riot_j1.json",
        "trabalho/2026-11-30_01-49-46/riot_extra_j1.json",
        "trabalho/2026-11-30_01-49-46/kda.json",
        "trabalho/2026-11-30_01-49-46/transcricao_medium.json",
    ],
}
NUNCA = ("config/",)   # segredos não vão para o HD de backup por este script


def arquivos(pid):
    for rel in PRODUCOES[pid]:
        p = PASTA / rel
        if not p.exists():
            sys.exit(f"Falta no projeto: {rel}")
        for f in ([p] if p.is_file() else sorted(x for x in p.rglob("*") if x.is_file())):
            r = f.relative_to(PASTA).as_posix()
            if not r.startswith(NUNCA) and "__pycache__" not in r:
                yield f, r


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for bloco in iter(lambda: f.read(8 << 20), b""):
            h.update(bloco)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("producao", choices=sorted(PRODUCOES))
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--listar", action="store_true")
    g.add_argument("--destino")
    g.add_argument("--conferir")
    a = ap.parse_args()
    lista = list(arquivos(a.producao))
    total = sum(f.stat().st_size for f, _ in lista)

    if a.listar:
        for f, r in lista:
            print(f"{f.stat().st_size / 1e6:10.1f} MB  {sha256(f)[:16]}  {r}")
        print(f"{len(lista)} arquivos, {total / 1e9:.2f} GB")
        return

    raiz = Path(a.destino or a.conferir) / "bruntosta-backup" / "producoes" / a.producao
    man = raiz / "MANIFESTO_BACKUP.json"
    if a.destino:
        livre = shutil.disk_usage(Path(a.destino).anchor).free
        if livre < total * 1.1:
            sys.exit(f"Sem espaço: precisa de {total / 1e9:.1f} GB, livres {livre / 1e9:.1f} GB.")
        itens = []
        for f, r in lista:
            d = raiz / r
            d.parent.mkdir(parents=True, exist_ok=True)
            if not d.exists() or d.stat().st_size != f.stat().st_size:
                shutil.copy2(f, d)
            itens.append({"arquivo": r, "bytes": f.stat().st_size, "sha256": sha256(f)})
            print(f"copiado  {r}")
        man.write_text(json.dumps({"producao": a.producao, "origem": str(PASTA), "destino": str(raiz),
                                   "quando": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                   "itens": itens}, ensure_ascii=False, indent=1), encoding="utf-8")
    if not man.exists():
        sys.exit(f"Não há manifesto em {raiz}")
    itens = json.loads(man.read_text(encoding="utf-8"))["itens"]
    ruins = [i["arquivo"] for i in itens if not (raiz / i["arquivo"]).exists()
             or sha256(raiz / i["arquivo"]) != i["sha256"]]
    if ruins:
        sys.exit("CÓPIA COM PROBLEMA: " + ", ".join(ruins))
    print(f"OK: {len(itens)} arquivos conferidos por sha256 em {raiz}")


if __name__ == "__main__":
    main()
