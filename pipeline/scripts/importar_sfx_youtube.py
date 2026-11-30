"""Importa efeitos sonoros baixados pelo Bruno da Biblioteca de Áudio do YouTube (15/11).

Como usar:
  1. Baixe os efeitos no YouTube Studio → Biblioteca de áudio → Efeitos sonoros.
  2. Coloque os arquivos em  entrada/sfx_youtube/  com o PAPEL na frente do nome original, separado por dois sublinhados:
        ui_pop__Pop Sound.mp3        whoosh_fast__Whoosh.mp3        counter_tick__Click.mp3
        level_up_ding__Bell Ding.mp3 record_scratch__Record Scratch.mp3   vine_boom__Boom.mp3   lol_ping_danger__Alarm.mp3
     (o nome original fica guardado no catálogo como prova de origem)
  3. Rode:  .venv/Scripts/python scripts/importar_sfx_youtube.py            (só importa)
            .venv/Scripts/python scripts/importar_sfx_youtube.py --teste    (importa e renderiza de novo o teste curto v5)

Cada arquivo é normalizado (corte de silêncio inicial + loudnorm), validado (não pode vir vazio/silencioso/longo demais)
e registrado em assets/sfx/catalogo_sfx.json com licenca="youtube_audio_library". Os gatilhos do sfx_manager passam a usar
o arquivo real no lugar do sintetizado automaticamente. Nada é baixado por este script.
"""
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import sfx_manager as SM  # noqa: E402

PASTA = RAIZ / "entrada" / "sfx_youtube"
PAPEIS = {"ui_pop", "whoosh_fast", "counter_tick", "level_up_ding", "record_scratch", "vine_boom", "lol_ping_danger", "lol_ping_missing"}
EXT = {".mp3", ".wav", ".m4a", ".ogg", ".flac"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    PASTA.mkdir(parents=True, exist_ok=True)
    arquivos = sorted(p for p in PASTA.iterdir() if p.suffix.lower() in EXT)
    if not arquivos:
        print(f"Nenhum arquivo em {PASTA}. Papéis aceitos: {', '.join(sorted(PAPEIS))}")
        return
    for p in arquivos:
        if "__" not in p.stem:
            print(f"PULADO {p.name}: falta o papel na frente (ex.: ui_pop__{p.name})")
            continue
        papel, original = p.stem.split("__", 1)
        if papel not in PAPEIS:
            print(f"PULADO {p.name}: papel '{papel}' desconhecido")
            continue
        try:
            dest = SM.importar_manual(p, papel, f"YouTube Studio · Biblioteca de áudio · efeito \"{original}\" ({p.name})",
                                      "youtube_audio_library")
            ok, info = SM.validar(dest)
            print(f"OK     {papel:16} <- {original}  {info}")
        except Exception as e:  # arquivo inválido ou silencioso: não entra
            print(f"ERRO   {p.name}: {e}")
    print("\nCatálogo:")
    for nome, c in SM.catalogo()["sons"].items():
        print(f"  {nome:16} {c['licenca']:22} {c['origem']}")
    if "--teste" in sys.argv:
        r = subprocess.run([sys.executable, "-X", "utf8", str(RAIZ / "scripts" / "teste_curto_rito_v5_2026-11-15.py")],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        print(r.stdout[-600:] or r.stderr[-1500:])


if __name__ == "__main__":
    main()
