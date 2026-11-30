"""organizar_videos_2026-11-17.py — arrumação da pasta Vídeos pedida pelo Bruno (17/11: "organize todos os arquivos
em seus devidos lugares, o que não está sendo utilizado delete, tem minha aprovação").

Regras seguidas:
- Apagar = Lixeira do Windows (scripts/reciclar.py), nunca de vez. Dá para recuperar até ele esvaziar a Lixeira.
- Nada que ainda vai virar vídeo é apagado: gravação com vídeo agendado fica; versões novas não enviadas e arquivos do
  TikTok que talvez não tenham ido vão para saida/_pendentes_decisao/.
- Projeto cujos vídeos já foram enviados ao YouTube: some só a mídia temporária (mp4/wav/npz); ficam os .json/.srt/.md
  (legendas CC e dados da Riot ainda servem).
- Gravação antiga e coisas de setembro vão para o arquivo no Google Drive (G:), não para a Lixeira.
- Código antigo do coach vai para _arquivo/ (não apaga).

Uso: python scripts/organizar_videos_2026-11-17.py            (simula e mostra o plano)
     python scripts/organizar_videos_2026-11-17.py --executar
"""
import shutil, sys
from pathlib import Path

PIPE = Path(__file__).resolve().parent.parent
VID = PIPE.parent
DRIVE = Path(r"G:\Meu Drive\bruntosta-arquivo")
sys.path.insert(0, str(PIPE / "scripts"))

LIXEIRA, MOVER, MIDIA_DE = [], [], []   # caminhos | (origem, destino) | pastas de projeto (só a mídia sai)
MIDIA = {".mp4", ".wav", ".npz", ".mkv", ".mov", ".m4a", ".aac", ".mp3"}

# ---------------- Vídeos (raiz) ----------------
LIXEIRA += [VID / "herk-teste", VID / "coach_lol.py", VID / "__pycache__"]
for vazio in ("Conteudo_LoL", "entrada_bruntosta", "intro", "channel-branding"):
    LIXEIRA.append(VID / vazio)
MOVER += [(VID / "youtube_video3", DRIVE / "antigos" / "youtube_video3")]
for s in ("edit_video3.py", "finish_video3.py", "polish_video3.py", "render_video3.py"):
    MOVER.append((VID / s, DRIVE / "antigos" / "youtube_video3_scripts" / s))
MOVER += [(VID / "OBS_backup_2026-09-30", DRIVE / "backups" / "OBS_backup_2026-09-30"),
          (VID / "limpar_plugins_obs.ps1", DRIVE / "backups" / "OBS_backup_2026-09-30" / "limpar_plugins_obs.ps1"),
          (VID / "AUDITORIA_pipeline_2026-11-14.md", PIPE / "referencias" / "AUDITORIA_pipeline_2026-11-14.md"),
          (VID / "RELATORIO_etapa1_2026-11-14.md", PIPE / "referencias" / "RELATORIO_etapa1_2026-11-14.md"),
          (VID / "prompts", PIPE / "referencias" / "prompts")]

# ---------------- pipeline: raiz ----------------
ARQ = PIPE / "_arquivo" / "coach_antigo"
for f in ("coach_lol.py", "coach_lol_versao_paralela.py", "voz_elevenlabs.py", "voz_gemini.py",
          "Iniciar coach.bat", "Iniciar coach live.bat", "Iniciar Rito so conversa.bat",
          "Testar audio Rito quente.bat", "Testar audio Rito inteligente.bat", "Iniciar Narrador + Rito.bat"):
    MOVER.append((PIPE / f, ARQ / f))
for f in ("teste_vozes_gemini.py", "teste_vozes_eleven.py", "teste_naturalidade_eleven.py"):
    MOVER.append((PIPE / "recursos" / f, ARQ / f))
MOVER.append((PIPE / "Iniciar Rito inteligente.bat", PIPE / "Iniciar Rita sozinha.bat"))   # nome atual da personagem
LIXEIRA += [PIPE / "__pycache__", PIPE / "scripts" / "__pycache__", PIPE / "tests" / "__pycache__",
            PIPE / "recursos" / "musica", PIPE / "recursos" / "sfx",          # vazias (as músicas estão em assets/)
            PIPE / "work_desafio_editorial"]                                  # desafio de 15/11, não usado
EXP = PIPE / "scripts" / "experimentos"
for f in ("amostra_rito_2026-11-15.py", "amostra_rito_v2_2026-11-15.py", "amostra_rito_v2_1_2026-11-15.py",
          "amostra_rito_v2_2_2026-11-15.py", "teste_curto_rito_2026-11-15.py", "teste_curto_rito_v2_2026-11-15.py",
          "teste_curto_rito_v3_2026-11-15.py", "teste_curto_rito_v4_2026-11-15.py", "teste_curto_rito_v5_2026-11-15.py",
          "amostras_vozes.py"):
    MOVER.append((PIPE / "scripts" / f, EXP / f))

# ---------------- entrada ----------------
MOVER.append((PIPE / "entrada" / "arquivo" / "2026-09-28 11-00-50.mp4", DRIVE / "pipeline" / "2026-09-28 11-00-50.mp4"))
LIXEIRA += [PIPE / "entrada" / ".freebuff", PIPE / "entrada" / "sfx_youtube"]

# ---------------- saida ----------------
S = PIPE / "saida"
PEND = S / "_pendentes_decisao"
for f in ("2026-11-10_23-42-43_longo_j2.mp4", "2026-11-10_23-42-43_longo_j3.mp4",     # refeitos 14/11; agendados 18 e 20/11
          "2026-11-10_23-42-43_3_partidas_FINAL.mp4",                                 # 28 min, sem decisão
          "2026-11-10_23-42-43_ref_1.mp4", "2026-11-10_23-42-43_ref_2.mp4", "2026-11-10_23-42-43_ref_3.mp4",
          "2026-11-16_02-23-53_mix.mp4", "2026-11-16_02-23-53_ref_1.mp4", "2026-11-16_02-23-53_ref_2.mp4",
          "teste_b_2026-11-16"):
    MOVER.append((S / f, PEND / f))
for f in ("2026-11-10_23-42-43_ref_1", "2026-11-10_23-42-43_ref_2", "2026-11-10_23-42-43_ref_3",
          "2026-11-14_16-18-11_ref_1", "2026-11-14_16-18-11_ref_2", "2026-11-16_02-23-53_ref_1", "2026-11-16_02-23-53_ref_2"):
    for ext in (".mp4", "_capa.jpg"):
        MOVER.append((S / "tiktok" / f"{f}{ext}", PEND / "tiktok" / f"{f}{ext}"))
LIXEIRA += [S / "2026-11-10_23-42-43_3_partidas_edicao_completa.mp4",               # cópia igual à FINAL
            S / "2026-11-10_23-42-43_mix.mp4", S / "2026-11-10_23-42-43_longo_j1.mp4",  # enviados / j1 já público
            S / "2026-11-14_16-18-11_mix.mp4", S / "2026-11-14_16-18-11_longo_j1.mp4",
            S / "2026-11-14_16-18-11_ref_1.mp4", S / "2026-11-14_16-18-11_ref_2.mp4",
            S / "short_rita_gomes_novidade.mp4", S / "tiktok" / "rita_gomes_novidade.mp4",
            S / "tiktok" / "rita_gomes_novidade.txt",
            S / "shorts_2026-11-16", S / "longo_2026-11-16", S / "longo_v12_2026-11-14",
            S / "amostras", S / "experimentos", S / "amostras_f3", S / "amostras_f4", S / "motor_f5",
            S / "inspecao_14nov.jpg", S / "previa_mf_defesa_14nov.mp4", S / "v2_partida1_2026-11-10",
            S / "amostra_direcao_2026-11-15", S / "amostra_direcao_v2_2026-11-15", S / "amostra_direcao_v2_1_2026-11-15",
            S / "amostra_direcao_v2_2_2026-11-15", S / "teste_curto_rito_2026-11-15",
            S / "publicar_2026-11-15", S / "publicar_2026-11-16", S / "publicar_2026-11-16_coaches"]
for i in range(1, 8):   # microcortes de 14/11 rejeitados pelo Bruno
    LIXEIRA += [S / f"2026-11-10_23-42-43_v2_{i}.mp4", S / "tiktok" / f"2026-11-10_23-42-43_v2_{i}.mp4",
                S / "tiktok" / f"2026-11-10_23-42-43_v2_{i}_capa.jpg"]
for f in ("AUDITORIA_V12_2026-11-15.md", "RESUMO_PARA_GPT_2026-11-16.md"):
    MOVER.append((S / f, PIPE / "referencias" / f))

# ---------------- trabalho ----------------
T = PIPE / "trabalho"
for p in T.glob("*.jpg"):
    LIXEIRA.append(p)
for p in T.glob("*.log"):
    LIXEIRA.append(p)
LIXEIRA += [T / n for n in ("amostra-review", "amostra-hyperframes-v2", "experimento_abertura_0611", "amostras_f3",
                            "amostras_f4", "checkpoints", "v2_partida1_2026-11-10", "amostra_direcao_2026-11-15",
                            "amostra_direcao_v2_2026-11-15", "amostra_direcao_v2_1_2026-11-15",
                            "amostra_direcao_v2_2_2026-11-15", "teste_curto_rito_2026-11-15", "longo_v12_2026-11-14",
                            "vozes_teste", "backup_2026-11-15", "backup_2026-11-16")]
LIXEIRA += [T / "short_rita_gomes_novidade" / "render"]
MIDIA_DE += [T / "2026-11-10_23-42-43", T / "2026-11-14_16-18-11", T / "shorts_2026-11-16", T / "longo_2026-11-16"]


def tamanho(p: Path) -> int:
    if not p.exists():
        return 0
    if p.is_file():
        return p.stat().st_size
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file())


def main(executar: bool):
    from reciclar import para_reciclagem
    midias = [f for pasta in MIDIA_DE if pasta.exists() for f in pasta.rglob("*") if f.is_file() and f.suffix.lower() in MIDIA]
    lix = [p for p in LIXEIRA if p.exists()] + midias
    # destino que já existe = já foi movido antes (ex.: backup do OBS, cuja sobra no PC precisa de administrador)
    mov = [(a, b) for a, b in MOVER if a.exists() and not b.exists()]
    g_lix = sum(tamanho(p) for p in lix) / 1e9
    g_drive = sum(tamanho(a) for a, b in mov if str(b).startswith("G:")) / 1e9
    print(f"LIXEIRA: {len(lix)} itens, {g_lix:.1f} GB")
    for p in lix:
        if p not in midias:
            print(f"   🗑  {p.relative_to(VID)}  ({tamanho(p) / 1e6:.0f} MB)")
    print(f"   🗑  + {len(midias)} arquivos de mídia temporária de projetos já enviados "
          f"({sum(tamanho(f) for f in midias) / 1e9:.1f} GB; ficam os .json/.srt)")
    print(f"MOVER: {len(mov)} itens ({g_drive:.1f} GB para o Google Drive)")
    for a, b in mov:
        destino = str(b) if str(b).startswith("G:") else str(b.relative_to(VID))
        print(f"   ➜  {a.relative_to(VID)}  →  {destino}")
    if not executar:
        print("\n(simulação: nada foi mexido)")
        return
    for a, b in mov:
        b.parent.mkdir(parents=True, exist_ok=True)
        try:
            shutil.move(str(a), str(b))
        except PermissionError as e:
            print(f"⚠️ não deu para mover {a}: {e}")
    for p in lix:
        if p.exists():
            para_reciclagem(p)
    for pasta in MIDIA_DE:     # pastas que ficaram vazias depois de tirar a mídia
        for d in sorted([d for d in pasta.rglob("*") if d.is_dir()], key=lambda d: -len(d.parts)):
            if not any(d.iterdir()):
                d.rmdir()
    print("\nfeito.")


if __name__ == "__main__":
    main("--executar" in sys.argv)
