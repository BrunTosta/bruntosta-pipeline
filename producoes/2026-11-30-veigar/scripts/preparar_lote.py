"""Monta o LOTE (aprovado: false) e preenche o manifesto trabalho/producoes/veigar_2026-11-30.json.
Textos: textos.json desta pasta. Capítulos: roteiro real do longo (longo/roteiro.json). Ficha do MASTER: integridade.ficha.
Nada é publicado: o lote só sai com "aprovado" do Bruno (AGENTS.md, regra 1).
Uso: .venv\\Scripts\\python.exe -X utf8 trabalho\\producao_2026-11-30\\preparar_lote.py"""
import json
import sys
from pathlib import Path

AQUI = Path(__file__).parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import integridade  # noqa: E402

T = json.loads((AQUI / "textos.json").read_text(encoding="utf-8"))
ro = json.loads((AQUI / "longo" / "roteiro.json").read_text(encoding="utf-8"))["trechos"]


def mmss(t):
    return f"{int(t // 60)}:{int(t % 60):02d}"


caps = [(0.0, "Abertura: double kill no dragão")]
for it in ro:
    if it.get("tipo") == "cartao" and it.get("nome") == "runas":
        caps.append((it["out"], "Runas"))
    elif it.get("cap"):
        caps.append((it["out"], it["cap"].replace("\\N", " ").capitalize().replace("syndra", "Syndra")))
    elif it.get("tipo") == "cartao" and it.get("nome") == "fim":
        caps.append((it["out"], "Fim de partida"))
capitulos = "Capítulos:\n" + "\n".join(f"{mmss(t)} {n}" for t, n in caps)

lg = T["longo"]
desc_longo = lg["descricao"].replace("{CAPITULOS}", capitulos) + \
    "\n\n🖼️ Miniatura: ilustração feita com IA a partir de fotos minhas, sobre a rendição real desta partida." + \
    "\n🎵 Música dos time-lapses: Biblioteca de Áudio do YouTube."
itens = [{"projeto": "2026-11-30_01-49-46", "tipo": "longo", "ficheiro": lg["arquivo"], "titulo": lg["titulos"][0],
          "titulo_alternativo": lg["titulos"][1], "descricao": desc_longo,
          "tags": ["League of Legends", "LoL", "Veigar", "Veigar mid", "ranqueada"],
          "thumbnail": "saida/producao_2026-11-30/capa_longo.jpg",  # 30/11: opção A do Codex, escolhida pelo Bruno
          "modo": "agendar", "publicar": lg["publicar"],
          "ia": False, "master": integridade.ficha(RAIZ / lg["arquivo"])}]
for s in T["shorts"]:
    itens.append({"projeto": "2026-11-30_01-49-46", "tipo": "short", "ficheiro": s["arquivo"],
                  "titulo": s["titulos"][0] + " #Shorts", "titulo_alternativo": s["titulos"][1] + " #Shorts",
                  "descricao": s["descricao"], "tags": ["League of Legends", "LoL", "Veigar", "Shorts"], "modo": "agendar",
                  "publicar": s["publicar"], "ia": False, "tiktok": s["tiktok"], "master": integridade.ficha(RAIZ / s["arquivo"])})
lote = {"data": "2026-11-30", "aprovado": False, "producao": "veigar_2026-11-30",
        "aprovacao": "à espera do Bruno. Horários em Lisboa (22:00 = 19:00 BRT; 21:00 = 18:00 BRT), depois da fila já agendada até 05/12; conferir a agenda real do canal antes (token do YouTube a refazer).",
        "observacoes": T["observacoes"], "itens": itens}
lp = RAIZ / "saida" / "lote_veigar_2026-11-30.json"
lp.write_text(json.dumps(lote, ensure_ascii=False, indent=1), encoding="utf-8")

mp = RAIZ / "trabalho" / "producoes" / "veigar_2026-11-30.json"
m = json.loads(mp.read_text(encoding="utf-8"))
m["partida"]["riot"] = "trabalho/2026-11-30_01-49-46/riot_j1.json"
m["longo"] = {"video": lg["arquivo"], "miniatura": itens[0]["thumbnail"], "titulo": itens[0]["titulo"], "descricao": desc_longo}
m["shorts"] = [{"video": i["ficheiro"], "titulo": i["titulo"], "descricao": i["descricao"],
                "gravacao": "entrada/2026-11-30 01-49-46.mp4"} for i in itens[1:]]
m["lote"] = "saida/lote_veigar_2026-11-30.json"
mp.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
print(lp)
print(capitulos)
