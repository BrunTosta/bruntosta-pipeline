"""Cartões animados v2 (26/11, pedido do Bruno: "mais leve, mais sofisticado, clean, animações sonoras").
DANO EM CAMPEÕES: linhas entram em cascata, barras "carregam", números contam até o valor real, o Bruno ganha destaque.
BUILD FINAL: itens finais (inventário final da Riot, sem o sentinela) na ordem de compra, cada um com o minuto real.
Dados: API da Riot (match-v5) + riot_jN.json + Data Dragon (cache recursos/ddragon). Nada inventado (regra 9).
Uso: .venv\\Scripts\\python.exe -X utf8 trabalho\\amostras_2026-11-24\\cartoes_animados\\gerar.py 2
Experimento: não é padrão.
"""
import json
import shutil
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ / "scripts"))
import rede_ipv4  # noqa: E402,F401
import riot  # noqa: E402

AQUI = Path(__file__).parent
DD = RAIZ / "recursos" / "ddragon"
GSAP = RAIZ / "trabalho" / "apresentacao_2026-11-23" / "demo_k2" / "gsap.min.js"
FONTE = Path("C:/Windows/Fonts/bahnschrift.ttf")
NOME_DD = {"FiddleSticks": "Fiddlesticks"}

CSS = """
@font-face { font-family: B; src: url(assets/bahnschrift.ttf); }
#root { position:absolute; inset:0; overflow:hidden; background:#07060d; font-family:B, sans-serif; color:#fff; }
.bg { position:absolute; inset:0; background:
  radial-gradient(1100px 600px at 18% 0%, rgba(120,70,255,.22), transparent 60%),
  radial-gradient(900px 500px at 100% 100%, rgba(255,196,64,.10), transparent 60%); }
.grain { position:absolute; inset:0; opacity:.06; background-image:repeating-linear-gradient(0deg,#fff 0 1px,transparent 1px 3px); }
.kick { position:absolute; left:120px; top:92px; font-size:22px; letter-spacing:.42em; color:#a99cff; font-stretch:condensed; opacity:0; }
.title { position:absolute; left:116px; top:124px; font-size:76px; font-weight:600; letter-spacing:.01em; opacity:0; }
.title b { color:#ffd166; font-weight:600; }
.rule { position:absolute; left:120px; top:228px; height:2px; width:1680px; background:linear-gradient(90deg,#ffd166,rgba(255,209,102,0)); transform-origin:0 50%; }
.src { position:absolute; left:120px; bottom:48px; font-size:18px; letter-spacing:.24em; color:rgba(255,255,255,.38); opacity:0; }
"""


def ler(j):
    r = json.loads((RAIZ / "trabalho" / "2026-11-24_23-47-36" / f"riot_j{j}.json").read_text(encoding="utf-8"))
    m = riot.pedir(f"/lol/match/v5/matches/{r['match_id']}")["info"]
    return r, m


def pagina(pasta, corpo, script, dur):
    (pasta / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copy(GSAP, pasta / "gsap.min.js")
    shutil.copy(FONTE, pasta / "assets" / "bahnschrift.ttf")
    (pasta / "index.html").write_text(f"""<!doctype html>
<!-- gerado por gerar.py (26/11) — experimento, não é padrão -->
<html><head><meta charset="utf-8"><script src="gsap.min.js"></script><style>{CSS}</style></head><body>
<div id="root" data-composition-id="main" data-start="0" data-duration="{dur}" data-width="1920" data-height="1080">
<div class="bg"></div><div class="grain"></div>
{corpo}
</div>
<script>
window.__timelines = window.__timelines || {{}};
const tl = gsap.timeline({{ paused: true }});
tl.fromTo(".kick", {{opacity:0, x:-20}}, {{opacity:1, x:0, duration:.5, ease:"power3.out"}}, .1);
tl.fromTo(".title", {{opacity:0, y:24, filter:"blur(10px)"}}, {{opacity:1, y:0, filter:"blur(0px)", duration:.6, ease:"power3.out"}}, .18);
tl.fromTo(".rule", {{scaleX:0}}, {{scaleX:1, duration:.9, ease:"power3.inOut"}}, .3);
tl.fromTo(".src", {{opacity:0}}, {{opacity:1, duration:.6}}, 1.2);
{script}
tl.to("#root", {{opacity:0, duration:.35, ease:"power2.in"}}, {dur - 0.35});
window.__timelines["main"] = tl;
</script></body></html>""", encoding="utf-8")


def dano(j):
    r, m = ler(j)
    eu = riot.puuid()
    time_eu = next(p["teamId"] for p in m["participants"] if p["puuid"] == eu)
    ps = sorted(m["participants"], key=lambda p: -p["totalDamageDealtToChampions"])
    vmax = ps[0]["totalDamageDealtToChampions"]
    pos = next(i for i, p in enumerate(ps) if p["puuid"] == eu) + 1
    pasta = AQUI / f"dano_j{j}"
    (pasta / "assets").mkdir(parents=True, exist_ok=True)
    linhas, sons = [], []
    for i, p in enumerate(ps):
        nome = NOME_DD.get(p["championName"], p["championName"])
        shutil.copy(DD / "img" / f"campeao_{nome}.png", pasta / "assets" / f"{nome}.png")
        sou = p["puuid"] == eu
        cor = "#ffd166" if sou else ("#7aa2ff" if p["teamId"] == time_eu else "#ff6b7a")
        y = 262 + i * 72
        w = round(1180 * p["totalDamageDealtToChampions"] / vmax)
        linhas.append(f"""<div class="row{' me' if sou else ''}" id="r{i}" style="top:{y}px">
  <div class="hl"></div>
  <img src="assets/{nome}.png"><span class="kda">{'VOCÊ · ' if sou else ''}{p['kills']}/{p['deaths']}/{p['assists']}</span>
  <div class="track"><div class="bar" style="width:{w}px;background:{cor}"></div></div>
  <span class="num" data-v="{p['totalDamageDealtToChampions']}">0</span></div>""")
    css = """<style>
.row { position:absolute; left:120px; width:1680px; height:60px; opacity:0; }
.row img { position:absolute; left:0; top:4px; width:52px; height:52px; border-radius:50%; box-shadow:0 0 0 2px rgba(255,255,255,.14); }
.row .kda { position:absolute; left:72px; top:15px; width:200px; font-size:26px; color:rgba(255,255,255,.72); white-space:nowrap; }
.row .track { position:absolute; left:290px; top:22px; width:1180px; height:16px; border-radius:8px; background:rgba(255,255,255,.06); overflow:hidden; }
.row .bar { height:100%; border-radius:8px; transform-origin:0 50%; transform:scaleX(0); opacity:.92; }
.row .num { position:absolute; left:1496px; top:8px; font-size:38px; font-weight:600; font-variant-numeric:tabular-nums; }
.row.me .kda { color:#ffd166; } .row.me img { box-shadow:0 0 0 3px #ffd166; }
.row .hl { position:absolute; left:-24px; right:-24px; top:-6px; bottom:-6px; border-radius:14px; background:rgba(255,209,102,.08); border:1px solid rgba(255,209,102,.35); opacity:0; }
.chip { position:absolute; right:120px; top:150px; padding:14px 26px; border-radius:40px; border:1px solid rgba(255,209,102,.5); color:#ffd166; font-size:30px; letter-spacing:.06em; opacity:0; }
.leg { position:absolute; right:120px; bottom:44px; font-size:20px; letter-spacing:.18em; color:rgba(255,255,255,.55); opacity:0; }
.leg i { display:inline-block; width:14px; height:14px; border-radius:4px; margin:0 10px 0 28px; vertical-align:-1px; }
</style>"""
    corpo = (css + f'<div class="kick">PARTIDA {"2" if j == 2 else "3"} · VEIGAR {r["kda"]} · {"VITÓRIA" if r["vitoria"] else "DERROTA"}</div>'
             '<div class="title">Dano em <b>campeões</b></div><div class="rule"></div>'
             f'<div class="chip">{pos}º maior dano da partida</div>' + "\n".join(linhas) +
             '<div class="leg"><i style="background:#7aa2ff"></i>SEU TIME<i style="background:#ff6b7a"></i>TIME INIMIGO</div>'
             f'<div class="src">DADOS OFICIAIS DA RIOT · {r["match_id"]}</div>')
    me = next(i for i, p in enumerate(ps) if p["puuid"] == eu)
    js = f"""
const T0 = .55;
document.querySelectorAll(".row").forEach((el, i) => {{
  const t = T0 + i * .07;
  tl.fromTo(el, {{opacity:0, x:-30}}, {{opacity:1, x:0, duration:.45, ease:"power3.out"}}, t);
  tl.to(el.querySelector(".bar"), {{scaleX:1, duration:1.1, ease:"power3.out"}}, t + .12);
  const n = el.querySelector(".num"), alvo = +n.dataset.v, o = {{v:0}};
  tl.to(o, {{v:alvo, duration:1.1, ease:"power3.out", onUpdate:() => n.textContent = Math.round(o.v).toLocaleString("pt-BR")}}, t + .12);
}});
const tMe = T0 + 9 * .07 + 1.35;
tl.fromTo("#r{me} .hl", {{opacity:0, scaleX:.96}}, {{opacity:1, scaleX:1, duration:.45, ease:"power2.out"}}, tMe);
tl.fromTo(".row:not(.me)", {{opacity:1}}, {{opacity:.45, duration:.45}}, tMe);
tl.fromTo(".chip", {{opacity:0, y:-12}}, {{opacity:1, y:0, duration:.45, ease:"back.out(1.6)"}}, tMe + .1);
tl.fromTo(".leg", {{opacity:0}}, {{opacity:1, duration:.5}}, 1.4);
"""
    dur = 5.6
    pagina(pasta, corpo, js, dur)
    t_me = 0.55 + 9 * 0.07 + 1.35
    sons = {"whoosh": [0.12], "riser": [0.6], "ticks": [0.55 + i * 0.07 + 0.12 for i in range(10)], "ding": [t_me], "out": [dur - 0.4]}
    (pasta / "sons.json").write_text(json.dumps({"dur": dur, "sons": sons}), encoding="utf-8")
    return pasta


def itens(j):
    r, m = ler(j)
    nomes = json.loads((DD / sorted((p for p in DD.glob("1*")), key=lambda p: [int(x) for x in p.name.split(".")])[-1].name / "item.json")
                       .read_text(encoding="utf-8"))["data"]
    fin = [i for i in r["itens_finais"] if i and i not in (3340, 3363, 3364)]
    # minuto real: a última compra daquele item que não foi desfeita (eventos da Riot)
    quando = {}
    for c in r["compras"]:
        if c["tipo"] == "ITEM_PURCHASED":
            quando[c["item"]] = c["t"]
        elif c["tipo"] == "ITEM_UNDO" and c["item"] in quando:
            quando.pop(c["item"])
    fin.sort(key=lambda i: quando.get(i, 0))
    pasta = AQUI / f"itens_j{j}"
    (pasta / "assets").mkdir(parents=True, exist_ok=True)
    cards = []
    n = len(fin)
    larg, gap = 280, 60
    x0 = (1920 - (n * larg + (n - 1) * gap)) // 2
    for k, iid in enumerate(fin):
        shutil.copy(DD / "img" / f"item_{iid}.png", pasta / "assets" / f"{iid}.png")
        t = quando.get(iid, 0)
        cards.append(f"""<div class="it" style="left:{x0 + k * (larg + gap)}px">
  <div class="ic"><img src="assets/{iid}.png"><div class="shine"></div></div>
  <div class="min">{int(t // 60)}:{int(t % 60):02d}</div>
  <div class="nm">{nomes[str(iid)]['name']}</div></div>""")
    css = f"""<style>
.line {{ position:absolute; left:{x0 + larg // 2}px; top:590px; width:{(n - 1) * (larg + gap)}px; height:2px; background:rgba(255,255,255,.12); }}
.line i {{ position:absolute; inset:0; background:linear-gradient(90deg,#a99cff,#ffd166); transform-origin:0 50%; transform:scaleX(0); }}
.it {{ position:absolute; top:380px; width:{larg}px; text-align:center; opacity:0; }}
.it .ic {{ position:relative; width:190px; height:190px; margin:0 auto; border-radius:26px; overflow:hidden;
  box-shadow:0 0 0 2px rgba(255,209,102,.55), 0 20px 50px rgba(0,0,0,.6); }}
.it .ic img {{ width:100%; height:100%; }}
.it .shine {{ position:absolute; top:-20%; left:0; width:50%; height:140%; transform:rotate(20deg);
  background:linear-gradient(90deg,transparent,rgba(255,255,255,.55),transparent); }}
.it .min {{ margin-top:38px; display:inline-block; padding:6px 16px; border-radius:20px; background:#07060d; border:1px solid rgba(255,255,255,.22);
  font-size:24px; letter-spacing:.08em; color:#a99cff; }}
.it .nm {{ margin-top:18px; font-size:30px; line-height:1.15; font-weight:600; }}
.tot {{ position:absolute; left:0; right:0; top:880px; text-align:center; font-size:26px; letter-spacing:.3em; color:rgba(255,255,255,.55); opacity:0; }}
.tot b {{ color:#ffd166; font-weight:600; }}
</style>"""
    corpo = (css + f'<div class="kick">PARTIDA {"2" if j == 2 else "3"} · VEIGAR {r["kda"]}</div>'
             '<div class="title">Build <b>final</b></div><div class="rule"></div>'
             '<div class="line"><i></i></div>' + "\n".join(cards) +
             f'<div class="tot">{r["ouro"]:,} DE OURO · <b>{r["farm"]} DE FARM</b></div>'.replace(",", ".") +
             f'<div class="src">INVENTÁRIO FINAL · ORDEM DE COMPRA · DADOS OFICIAIS DA RIOT</div>')
    js = """
tl.to(".line i", {scaleX:1, duration:1.6, ease:"power2.inOut"}, .55);
document.querySelectorAll(".it").forEach((el, i) => {
  const t = .65 + i * .32;
  tl.fromTo(el, {opacity:0, y:30}, {opacity:1, y:0, duration:.5, ease:"power3.out"}, t);
  tl.fromTo(el.querySelector(".ic"), {scale:.7}, {scale:1, duration:.55, ease:"back.out(1.8)"}, t);
  tl.fromTo(el.querySelector(".shine"), {x:-200}, {x:330, duration:.7, ease:"power2.inOut"}, t + .25);
});
tl.fromTo(".tot", {opacity:0, y:10}, {opacity:1, y:0, duration:.5, ease:"power2.out"}, .65 + 5 * .32);
"""
    dur = 4.8
    pagina(pasta, corpo, js, dur)
    sons = {"whoosh": [0.12], "pops": [0.65 + i * 0.32 for i in range(n)], "shimmer": [0.65 + n * 0.32], "out": [dur - 0.4]}
    (pasta / "sons.json").write_text(json.dumps({"dur": dur, "sons": sons}), encoding="utf-8")
    return pasta


if __name__ == "__main__":
    j = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    print(dano(j), itens(j))
