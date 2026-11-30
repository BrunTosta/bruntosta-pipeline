"""Gestão de espaço (09/11): relatório por padrão; limpeza só com --aplicar.

Uso:
  .venv\Scripts\python.exe scripts\storage_manager.py              (só mostra o que faria)
  .venv\Scripts\python.exe scripts\storage_manager.py --aplicar    (limpa de verdade)

Regras:
- Temporários de trabalho\<projeto>\ só são candidatos quando TODOS os vídeos finais desse projeto
  estão em config\historico.csv com estado 'publicado' ou 'confirmado'. Projetos em curso nunca entram.
- Apagar = Reciclagem do Windows (reciclar.py), nunca apagar de vez.
- Gravação bruta de entrada\ só é movida para o Google Drive (G:\Meu Drive\bruntosta-arquivo\pipeline)
  depois de: a cópia existir no Drive, ter o mesmo tamanho, e todos os vídeos dessa gravação estarem publicados.
  Se a unidade G: não estiver montada, a parte do Drive é saltada com aviso.
"""
import csv
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reciclar import para_reciclagem  # noqa: E402

PASTA = Path(__file__).resolve().parent.parent
TRABALHO = PASTA / "trabalho"
ENTRADA = PASTA / "entrada"
HISTORICO = PASTA / "config" / "historico.csv"
ARQUIVO = Path("G:/Meu Drive/bruntosta-arquivo/pipeline")
ESTADOS_OK = {"publicado", "confirmado"}


def tamanho(p):
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.is_dir() else p.stat().st_size


def publicados():
    """projeto -> (total de vídeos, quantos publicados). Lê o histórico (utf-8 com BOM)."""
    mapa = {}
    if not HISTORICO.exists():
        return mapa
    with HISTORICO.open(encoding="utf-8-sig", newline="") as f:
        for linha in csv.DictReader(f):
            proj = (linha.get("projeto") or "").strip()
            t, ok = mapa.get(proj, (0, 0))
            mapa[proj] = (t + 1, ok + (linha.get("estado", "").strip() in ESTADOS_OK))
    return mapa


def temporarios_candidatos(mapa):
    """Pastas de trabalho/ de projetos concluídos (todos os vídeos publicados)."""
    saida = []
    for pasta in sorted(TRABALHO.iterdir()) if TRABALHO.exists() else []:
        if not pasta.is_dir():
            continue
        t, ok = mapa.get(pasta.name, (0, 0))
        if t and ok == t:
            # só WAVs e cortes intermediários: o que sai da edição fica (o final está em saida\)
            for f in pasta.rglob("*"):
                if f.is_file() and f.suffix.lower() in {".wav", ".mp4", ".webm", ".png", ".jpg"} and f.name not in {"projeto.json", "riot.json", "momentos.json", "kda.json", "transcricao.json", "legendas_pt.json", "legendas_en.json"}:
                    if f.parent.name not in {"longo", "kit"} and not f.name.endswith("_final.mp4"):
                        saida.append(f)
    return saida


def gravacoes_prontas(mapa):
    """Gravações de entrada/ cujos vídeos estão todos publicados (o nome do projeto é o nome da gravação)."""
    prontas = []
    for v in sorted(ENTRADA.glob("*.mp4")) if ENTRADA.exists() else []:
        if v.name.startswith("CAM_"):
            continue
        nome = v.stem.replace(" ", "_")
        t, ok = mapa.get(nome, (0, 0))
        if t and ok == t:
            prontas.append(v)
    return prontas


def cam_correspondente(v):
    """CAM_ da mesma gravação: começa no mesmo minuto (o OBS às vezes diferencia por 1–2 s)."""
    from datetime import datetime
    def hora(nome):
        try:
            return datetime.strptime(nome.replace("CAM_", "").replace(" ", "_")[:19], "%Y-%m-%d_%H-%M-%S")
        except ValueError:
            return None
    h = hora(v.stem)
    if h is None:
        return None
    for c in ENTRADA.glob("CAM_*.mp4"):
        hc = hora(c.stem)
        if hc and abs((hc - h).total_seconds()) <= 5:
            return c
    return None


def mover_para_drive(v, aplicar):
    if not ARQUIVO.parent.exists():
        return f"  [pula] {v.name}: unidade G: não montada (Google Drive)"
    destino = ARQUIVO / v.name
    if aplicar:
        ARQUIVO.mkdir(parents=True, exist_ok=True)
        shutil.copy2(v, destino)
        if destino.stat().st_size != v.stat().st_size:
            return f"  [erro] {v.name}: cópia com tamanho diferente, original mantido"
        para_reciclagem(v)  # o original vai para a Reciclagem só depois da cópia verificada
        return f"  [movido] {v.name} → Drive"
    return f"  [faria] {v.name} → Drive ({v.stat().st_size / 1024**3:.2f} GB)"


def main():
    aplicar = "--aplicar" in sys.argv
    print("MODO:", "APLICAR" if aplicar else "RELATÓRIO (nada foi apagado)")
    mapa = publicados()
    cands = temporarios_candidatos(mapa)
    total = sum(f.stat().st_size for f in cands) / 1024**3
    print(f"\nTemporários de projetos concluídos: {len(cands)} arquivos, {total:.2f} GB")
    for f in cands[:20]:
        print("  ", f.relative_to(PASTA))
    for f in cands:
        if aplicar:
            ok, info = para_reciclagem(f)
            if not ok:
                print("  [falhou]", f.name, info)
    print("\nGravações brutas com todos os vídeos publicados:")
    for v in gravacoes_prontas(mapa):
        print(mover_para_drive(v, aplicar))
        cam = cam_correspondente(v)
        if cam:
            print(mover_para_drive(cam, aplicar))
    if not gravacoes_prontas(mapa):
        print("  nenhuma")
    print("\nProjetos sem vídeo no histórico (nunca mexidos):", [p.name for p in TRABALHO.iterdir() if p.is_dir() and mapa.get(p.name, (0, 0))[0] == 0] if TRABALHO.exists() else [])


if __name__ == "__main__":
    main()
