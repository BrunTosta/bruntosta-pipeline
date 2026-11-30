"""Prévia para aprovação (30/11), lida do lote: vídeos MASTER/VERTICAL originais, capa, 2 títulos, descrição, horário e TikTok.
Abre no PC (arquivo local) ou pelo celular na rede de casa com scripts/previa_lan.py saida/producao_2026-11-30.
Uso: .venv\\Scripts\\python.exe -X utf8 trabalho\\producao_2026-11-30\\previa.py  → saida/producao_2026-11-30/previa.html"""
import html
import json
from pathlib import Path

AQUI = Path(__file__).parent
RAIZ = AQUI.parents[1]
OUT = RAIZ / "saida" / "producao_2026-11-30"
lote = json.loads((RAIZ / "saida" / "lote_veigar_2026-11-30.json").read_text(encoding="utf-8"))


def e(s):
    return html.escape(s or "")


cards = []
for it in lote["itens"]:
    nome = Path(it["ficheiro"]).name
    vert = it["tipo"] == "short"
    m = it["master"]
    tk = it.get("tiktok")
    capa = f'<img class="capa" src="{Path(it["thumbnail"]).name}" alt="capa">' if it.get("thumbnail") else ""
    est = RAIZ / "trabalho" / "estudio" / Path(nome).stem
    rev = ""
    if (est / "revisao.json").exists() and (est / "tratamento.json").exists():
        r = json.loads((est / "revisao.json").read_text(encoding="utf-8"))
        tr = json.loads((est / "tratamento.json").read_text(encoding="utf-8"))["itens"]
        props = "".join(f"<li><b>{e(t['decisao'])}</b>: {e(t['critica'][:160])}<br><small>{e(t['motivo'])}</small></li>"
                        for t in tr)
        rev = (f'<details class="rev"><summary>Revisão: Gemini nota {r.get("nota_gemini")} · Codex criticou · '
               f'{sum(t["decisao"] == "adiado" for t in tr)} proposta(s) para você decidir</summary><ul>{props}</ul></details>')
    cards.append(f"""
<section class="card {'v' if vert else 'h'}">
  <div class="midia"><video src="{e(nome)}" controls preload="metadata" playsinline></video>{capa}</div>
  <div class="info">
    <div class="tag">{'SHORT' if vert else 'LONGO'} · {m['largura']}x{m['altura']} · {m['fps']:.0f} fps · {m['bitrate_video_kbps'] / 1000:.1f} Mbps · {m['duracao_s'] / 60:.1f} min · {m['classe']}</div>
    <h2>{e(it['titulo'])}</h2>
    <p class="alt">Opção 2: {e(it['titulo_alternativo'])}</p>
    <p class="quando">YouTube: <b>{e(it['publicar'])}</b> (Lisboa){f' · TikTok: <b>{e(tk["horario"])}</b>' if tk else ''}</p>
    <pre>{e(it['descricao'])}</pre>
    {f'<p class="tk">Legenda TikTok: {e(tk["legenda"])}</p>' if tk else ''}
    {rev}
    <p class="sha">sha256 {m['sha256'][:16]}…</p>
  </div>
</section>""")

pag = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Prévia Veigar 30/11</title>
<style>
:root {{ --bg:#0b0a12; --card:#15131f; --tx:#f2f0f7; --mut:#a49fb8; --ouro:#ffd166; }}
body {{ margin:0; background:var(--bg); color:var(--tx); font-family:Segoe UI,system-ui,sans-serif; }}
header {{ padding:24px 16px 8px; max-width:1200px; margin:auto; }}
h1 {{ margin:0 0 6px; font-size:26px; }} header p {{ color:var(--mut); margin:4px 0; }}
.pend {{ border-left:3px solid var(--ouro); padding:8px 12px; background:#1b1828; margin:12px 0; }}
.card {{ display:flex; gap:20px; max-width:1200px; margin:16px auto; padding:16px; background:var(--card); border-radius:12px; flex-wrap:wrap; }}
.card.h .midia {{ flex:1 1 560px; }} .card.v .midia {{ flex:0 1 340px; }}
.info {{ flex:1 1 360px; min-width:0; }}
video, .capa {{ width:100%; border-radius:8px; background:#000; display:block; }} .capa {{ margin-top:10px; }}
.tag {{ color:var(--ouro); font-size:12px; letter-spacing:.12em; }}
h2 {{ margin:8px 0; font-size:21px; }} .alt, .sha {{ color:var(--mut); }} .sha {{ font-size:12px; }}
.rev {{ margin:10px 0; color:var(--mut); }} .rev summary {{ color:var(--ouro); cursor:pointer; }} .rev li {{ margin:6px 0; }}
pre {{ white-space:pre-wrap; font-family:inherit; background:#0f0d18; padding:12px; border-radius:8px; font-size:14px; }}
</style></head><body>
<header><h1>Veigar mid · 30/11 01:49 · vitória por rendição aos 15:50 (22 x 10)</h1>
<p>Longo + 2 Shorts + capa provisória + textos. Nada foi publicado: o lote está com "aprovado": false.</p>
<div class="pend"><b>Para saber antes de aprovar:</b> revisão do Gemini + Codex feita em 30/11 (veja em cada vídeo; os arquivos foram preservados, as propostas ficam para você);
capa provisória (o Codex voltou: dá para gerar a pintura no estilo aprovado se você quiser); sem música (trilha licenciada a baixar de novo);
voz da Rita voltou, mas não entrou neste corte. Dados da partida pelo cliente do LoL (oficiais). Agenda real do canal não conferida (token do YouTube a refazer).</div>
</header>
{''.join(cards)}
</body></html>"""
(OUT / "previa.html").write_text(pag, encoding="utf-8")
print(OUT / "previa.html")
