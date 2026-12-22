"""Aplica no YouTube os novos títulos, descrições, capas e playlists de dezembro.

REGRA OBRIGATÓRIA (AGENTS.md):
  - Só executa na API se "aprovado": true em saida/revisao_2026-12-08/metadados_revisados.json
    (marcado somente depois de o Bruno escrever "aprovado" no chat).
  - Com --simular roda 100% offline mostrando tudo o que será atualizado.
  - Escolha de capa: --estilo sem_rosto (padrão) ou --estilo com_rosto.
"""
import json
import sys
from pathlib import Path
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rede_ipv4  # noqa: E402,F401
from auth_youtube import obter_credenciais  # noqa: E402
from organizar_canal import adicionar  # noqa: E402

PASTA = Path(__file__).resolve().parent.parent
ARQ = PASTA / "saida" / "revisao_2026-12-08" / "metadados_revisados.json"


def main():
    simular = "--simular" in sys.argv
    estilo = "com_rosto" if "--com-rosto" in sys.argv else "sem_rosto"
    dados = json.loads(ARQ.read_text(encoding="utf-8"))

    print(f"=== Revisão 08/12 ({'SIMULAÇÃO' if simular else 'APLICAÇÃO REAL'}) | Estilo de capa: {estilo} ===")
    for it in dados["longos"]:
        capa = PASTA / it[f"capa_{estilo}"]
        ok_capa = capa.exists()
        print(f"  [{it['data_agendada']}] {it['video_id']}")
        print(f"    DE:   {it['titulo_antigo']}")
        print(f"    PARA: {it['titulo_novo']}")
        print(f"    CAPA: {capa.relative_to(PASTA)} ({'OK' if ok_capa else 'FALTANDO!'})")
        print(f"    PLAYLIST: + {it['playlist']}")
        if not ok_capa:
            raise SystemExit(f"Capa não encontrada: {capa}")

    print(f"  + {len(dados['playlists_orfaos_dezembro'])} vídeos anteriores de dezembro para incluir na playlist de Veigar.")

    if simular:
        print("Simulação concluída com sucesso. Nada foi alterado no YouTube.")
        return

    if not dados.get("aprovado"):
        raise SystemExit("BLOQUEADO: falta o Bruno escrever 'aprovado' (campo 'aprovado' está false).")

    yt = build("youtube", "v3", credentials=obter_credenciais(interativo=False))
    for it in dados["longos"]:
        vid = it["video_id"]
        atual = yt.videos().list(part="snippet", id=vid).execute()["items"][0]["snippet"]
        atual["title"] = it["titulo_novo"]
        atual["description"] = it["descricao_nova"]
        yt.videos().update(part="snippet", body={"id": vid, "snippet": atual}).execute()
        capa = PASTA / it[f"capa_{estilo}"]
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(capa))).execute()
        adicionar(yt, it["playlist"], vid)
        print(f"  ATUALIZADO: {vid} -> {it['titulo_novo']}")

    for orfao in dados["playlists_orfaos_dezembro"]:
        adicionar(yt, orfao["playlist"], orfao["video_id"])
        print(f"  + PLAYLIST: {orfao['video_id']} -> {orfao['playlist']}")

    print("CONCLUÍDO!")


if __name__ == "__main__":
    main()
