"""Prévia remota pelo Google Drive (Bruno, 22/11): ver a prévia no celular FORA de casa, sem depender do Wi-Fi.

Por que o Drive: o Google Drive para computador já está instalado e sincroniza G:\\Meu Drive. A pasta fica PRIVADA
na conta Google do Bruno (nenhum link público é criado); ele abre no app do Drive no celular, com o login dele.
Nada novo para instalar, nada exposto na internet. Não publica nada no canal.

Regra 10: por padrão vai o MASTER/VERTICAL original (mesmo SHA do lote, conferido antes de copiar).
Com --leve-longo, o LONGO vai também numa cópia PREVIEW 1080p30 (~8 Mbps) para assistir com dados móveis;
ela é rotulada PREVIEW e serve só para conferir conteúdo. A avaliação visual final continua no MASTER.

  .venv\\Scripts\\python.exe scripts\\previa_remota.py enviar saida/lote_X.json [--leve-longo] [--dias 3]
  .venv\\Scripts\\python.exe scripts\\previa_remota.py limpar saida/lote_X.json   (pasta vai para a Lixeira do Windows;
                                                                                  o Drive a coloca na lixeira dele, 30 dias)
"""
import json
import shutil
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import integridade  # noqa: E402

DRIVE = Path(r"G:\Meu Drive\bruntosta-previas")


def pasta_do(lote_p):
    return DRIVE / Path(lote_p).stem


def enviar(lote, leve_longo=False, dias=3):
    lote_p = integridade.caminho(lote)
    d = json.loads(lote_p.read_text(encoding="utf-8"))
    probs = integridade.conferir_lote(d)
    if probs:
        raise SystemExit("Integridade: " + "; ".join(probs) + " — prévia NÃO enviada.")
    if not DRIVE.parent.exists():
        raise SystemExit("G:\\Meu Drive não encontrado (Google Drive para computador fechado?).")
    destino = pasta_do(lote_p)
    destino.mkdir(parents=True, exist_ok=True)
    linhas = [f"Prévia do lote {lote_p.stem} — enviada {datetime.now():%d/%m %H:%M}, apagar até "
              f"{datetime.now() + timedelta(days=dias):%d/%m} (privada na sua conta Google; nada aqui publica no canal).", ""]
    for n, it in enumerate(d["itens"], 1):
        src = integridade.caminho(it["ficheiro"])
        nome = f"{n}_{src.name}"
        shutil.copy2(src, destino / nome)                     # cópia byte a byte: o MASTER não é recomprimido
        sha = integridade.sha256(destino / nome)
        esperado = (it.get("master") or {}).get("sha256")
        if esperado and sha != esperado:
            raise SystemExit(f"Cópia de {src.name} saiu diferente do MASTER selado — parei.")
        f = integridade.ficha(src, com_hash=False)
        linhas.append(f"{nome}: {f['classe']} {f['largura']}x{f['altura']} {f['fps']:g} fps, SHA {sha[:12]}… (= lote) "
                      f"— {it.get('titulo', '')}")
        for k in ("thumbnail", "thumbnail_alternativa"):
            if it.get(k) and integridade.caminho(it[k]).exists():
                shutil.copy2(integridade.caminho(it[k]), destino / f"{n}_{Path(it[k]).name}")
        if leve_longo and it.get("tipo") == "longo":
            leve = destino / f"{n}_PREVIEW_1080p30_{src.stem}.mp4"
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-vf",
                            "scale=1920:1080:flags=lanczos,fps=30", "-c:v", "libx264", "-preset", "medium", "-b:v", "8M",
                            "-maxrate", "10M", "-bufsize", "16M", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
                            str(leve)], check=True)
            linhas.append(f"{leve.name}: PREVIEW (só conteúdo, dados móveis) feita do MASTER acima")
    (destino / "LEIA.txt").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print(f"Copiado para {destino} — o Drive sincroniza sozinho. No celular: app Google Drive > Meu Drive > "
          f"bruntosta-previas > {lote_p.stem}.")
    print("\n".join(linhas))
    return destino


def limpar(lote):
    from reciclar import para_reciclagem
    destino = pasta_do(integridade.caminho(lote))
    if not destino.exists():
        print("Nada para limpar.")
        return
    ok, info = para_reciclagem(str(destino))
    print(("Lixeira: " if ok else "NÃO apagada: ") + f"{destino} ({info})")


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("enviar", "limpar"):
        print(__doc__)
        sys.exit(1)
    if a[0] == "enviar":
        enviar(a[1], "--leve-longo" in a, float(a[a.index("--dias") + 1]) if "--dias" in a else 3)
    else:
        limpar(a[1])
