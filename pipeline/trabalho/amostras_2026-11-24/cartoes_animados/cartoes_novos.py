"""Cartões de RUNAS (base JB, visual nosso) e FIM DE PARTIDA (26/11). Mesmo estilo clean/animado do gerar.py.
Dados: riot_jN.json + API da Riot + Data Dragon. Experimento, não é padrão.
Uso: .venv\\Scripts\\python.exe -X utf8 trabalho\\amostras_2026-11-24\\cartoes_animados\\cartoes_novos.py 2
"""
import json
import shutil
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from gerar import AQUI, DD, ler, pagina, riot  # noqa: E402

CDN = "https://ddragon.leagueoflegends.com/cdn/img/"
FRAG = {5008: ("Força adaptativa", "StatModsAdaptiveForceIcon.png"), 5005: ("Vel. de ataque", "StatModsAttackSpeedIcon.png"),
        5007: ("Aceleração", "StatModsCDRScalingIcon.png"), 5010: ("Vel. de movimento", "StatModsMovementSpeedIcon.png"),
        5001: ("Vida escalável", "StatModsHealthPlusIcon.png"), 5011: ("Vida", "StatModsHealthScalingIcon.png"),
        5013: ("Tenacidade", "StatModsTenacityIcon.png")}
FEIT = {4: ("Flash", "SummonerFlash.png"), 12: ("Teleporte", "SummonerTeleport.png"), 14: ("Incendiar", "SummonerDot.png"),
        7: ("Curar", "SummonerHeal.png"), 21: ("Barreira", "SummonerBarrier.png"), 3: ("Exaustão", "SummonerExhaust.png"),
        6: ("Fantasma", "SummonerHaste.png"), 11: ("Golpear", "SummonerSmite.png"), 1: ("Purificar", "SummonerBoost.png")}


def versao():
    return sorted((p for p in DD.glob("1*")), key=lambda p: [int(x) for x in p.name.split(".")])[-1]


def baixa(url, dest):
    if not dest.exists():
        dest.write_bytes(urllib.request.urlopen(url, timeout=30).read())
    return dest


def runas_info():
    info = {}
    for t in json.loads((versao() / "runesReforged.json").read_text(encoding="utf-8")):
        info[t["id"]] = (t["name"], t["icon"])
        for s in t["slots"]:
            for r in s["runes"]:
                info[r["id"]] = (r["name"], r["icon"])
    return info


CSS_RUNAS = """<style>
.bg { display:none; }
.art { position:absolute; left:0; top:0; width:980px; height:1080px; overflow:hidden; opacity:0; }
.art img { position:absolute; height:1080px; left:-560px; top:0; }
.art .fade { position:absolute; inset:0; background:linear-gradient(90deg, rgba(7,6,13,.1) 35%, #07060d 97%), linear-gradient(0deg, rgba(7,6,13,.9), transparent 45%); }
.nome { transform-origin:0 100%; position:absolute; left:110px; top:810px; font-size:128px; font-weight:600; letter-spacing:.04em; opacity:0; }
.sub { position:absolute; left:116px; top:950px; font-size:26px; letter-spacing:.34em; color:#a99cff; opacity:0; }
.col { position:absolute; left:1010px; top:100px; width:820px; }
.arv { display:flex; align-items:center; gap:18px; font-size:30px; letter-spacing:.24em; color:#ffd166; opacity:0; }
.arv img { width:48px; height:48px; }
.key { position:relative; margin-top:26px; height:190px; opacity:0; }
.key .orb { position:absolute; left:-10px; top:-10px; width:200px; height:200px; border-radius:50%; background:radial-gradient(circle, rgba(120,70,255,.5), rgba(7,6,13,0) 70%); }
.key img { position:absolute; left:20px; top:20px; width:140px; height:140px; }
.key .ring { position:absolute; left:6px; top:6px; width:168px; height:168px; border-radius:50%; border:2px solid rgba(255,209,102,.85); opacity:0; }
.key .kn { position:absolute; left:220px; top:44px; font-size:62px; font-weight:600; }
.key .kl { position:absolute; left:224px; top:120px; font-size:22px; letter-spacing:.3em; color:rgba(255,255,255,.5); }
.row { display:flex; gap:30px; margin-top:22px; }
.mn { width:250px; text-align:center; opacity:0; }
.mn img { width:84px; height:84px; border-radius:50%; background:rgba(255,255,255,.05); box-shadow:0 0 0 2px rgba(169,156,255,.35); }
.mn span { display:block; margin-top:12px; font-size:24px; line-height:1.15; }
.sep { height:1px; margin:34px 0 26px; background:linear-gradient(90deg, rgba(255,255,255,.2), transparent); transform-origin:0 50%; }
.lbl { font-size:18px; letter-spacing:.3em; color:rgba(255,255,255,.45); margin-top:34px; opacity:0; }
.foot { display:flex; gap:22px; margin-top:16px; }
.fr { width:118px; text-align:center; font-size:18px; color:rgba(255,255,255,.72); opacity:0; }
.fr img { width:56px; height:56px; border-radius:50%; background:rgba(255,255,255,.07); padding:6px; box-sizing:border-box; }
.fr.sp img { border-radius:12px; padding:0; box-shadow:0 0 0 2px rgba(255,209,102,.55); }
.fr span { display:block; margin-top:8px; line-height:1.15; }
</style>"""

JS_RUNAS = """
tl.fromTo(".art", {opacity:0}, {opacity:1, duration:.6, ease:"power2.out"}, 0);
tl.fromTo(".art img", {x:0, scale:1.08}, {x:-40, scale:1.0, duration:6, ease:"none"}, 0);
tl.fromTo(".nome", {opacity:0, y:30, scale:1.12}, {opacity:1, y:0, scale:1, duration:.8, ease:"power3.out"}, .3);
tl.fromTo(".sub", {opacity:0}, {opacity:1, duration:.5}, .7);
tl.fromTo(".a1", {opacity:0, x:30}, {opacity:1, x:0, duration:.45, ease:"power3.out"}, .55);
tl.fromTo(".key", {opacity:0, x:30}, {opacity:1, x:0, duration:.5, ease:"power3.out"}, .8);
tl.fromTo(".key img", {scale:.6}, {scale:1, duration:.6, ease:"back.out(2)"}, .8);
tl.fromTo(".key .ring", {opacity:.9, scale:.8}, {opacity:0, scale:1.5, duration:.9, ease:"power2.out"}, 1.05);
document.querySelectorAll(".m1").forEach((e, i) => tl.fromTo(e, {opacity:0, y:20}, {opacity:1, y:0, duration:.4, ease:"power3.out"}, 1.45 + i*.18));
tl.fromTo(".sep", {scaleX:0}, {scaleX:1, duration:.6, ease:"power2.inOut"}, 2.0);
tl.fromTo(".a2", {opacity:0, x:30}, {opacity:1, x:0, duration:.45, ease:"power3.out"}, 2.2);
document.querySelectorAll(".m2").forEach((e, i) => tl.fromTo(e, {opacity:0, y:20}, {opacity:1, y:0, duration:.4, ease:"power3.out"}, 2.45 + i*.18));
tl.fromTo(".lbl", {opacity:0}, {opacity:1, duration:.4}, 2.9);
document.querySelectorAll(".fr").forEach((e, i) => tl.fromTo(e, {opacity:0, y:12}, {opacity:1, y:0, duration:.35, ease:"power2.out"}, 3.0 + i*.1));
"""


def runas(j):
    r, m = ler(j)
    info = runas_info()
    pasta = AQUI / f"runas_j{j}"
    a_ = pasta / "assets"
    a_.mkdir(parents=True, exist_ok=True)
    camp = r["campeao"]
    # 26/11 (Bruno): arte semi-realista própria do campeão (Codex), quando existir; senão a splash oficial
    arte = AQUI.parents[2] / "imagens" / "capa_veigar_2026-11-26" / f"{camp.lower()}_realista_v1.png"
    if arte.exists():
        from PIL import Image
        Image.open(arte).convert("RGB").save(a_ / "splash.jpg", quality=95)
        estilo_arte = ".art img { left:110px; height:1080px; -webkit-mask-image:linear-gradient(90deg,transparent 0%,#000 18%,#000 82%,transparent 100%); }"
    else:
        shutil.copy(baixa(f"{CDN}champion/splash/{camp}_0.jpg", DD / "img" / f"splash_{camp}_0.jpg"), a_ / "splash.jpg")
        estilo_arte = ""
    ru = r["runas"]

    def ic(rid):
        nome, path = info[rid]
        shutil.copy(baixa(CDN + path, DD / "img" / f"runa_{rid}.png"), a_ / f"r{rid}.png")
        return nome
    p_nome, s_nome = ic(ru["primaria"]), ic(ru["secundaria"])
    esc = ru["escolhas"]
    k_nome = ic(esc[0])
    menores = [(rid, ic(rid)) for rid in esc[1:4]]
    secs = [(rid, ic(rid)) for rid in esc[4:6]]
    frs, fts = [], []
    for fid in ru["fragmentos"]:
        nome, f = FRAG.get(fid, (str(fid), ""))
        if f:
            shutil.copy(baixa(CDN + "perk-images/StatMods/" + f, DD / "img" / f), a_ / f)
            frs.append((nome, f))
    for sid in r["feiticos"]:
        nome, f = FEIT.get(sid, (str(sid), ""))
        if f:
            shutil.copy(baixa(f"https://ddragon.leagueoflegends.com/cdn/{versao().name}/img/spell/{f}", DD / "img" / f), a_ / f)
            fts.append((nome, f))
    rot = {"BOTTOM": "BOT", "TOP": "TOP", "MIDDLE": "MID", "JUNGLE": "SELVA", "UTILITY": "SUPORTE"}.get(r.get("rota", ""), "")
    mini = lambda lst, cls: "".join(f'<div class="mn {cls}"><img src="assets/r{rid}.png"><span>{n}</span></div>' for rid, n in lst)
    corpo = (CSS_RUNAS + '<div class="art"><img src="assets/splash.jpg"><div class="fade"></div></div>'
             f'<div class="nome">{camp.upper()}</div><div class="sub">{rot} · PARTIDA {j} · {r["kda"]}</div>'
             f'<div class="col"><div class="arv a1"><img src="assets/r{ru["primaria"]}.png">{p_nome.upper()}</div>'
             f'<div class="key"><div class="orb"></div><img src="assets/r{esc[0]}.png"><div class="ring"></div>'
             f'<div class="kn">{k_nome}</div><div class="kl">RUNA PRINCIPAL</div></div>'
             f'<div class="row">{mini(menores, "m1")}</div><div class="sep"></div>'
             f'<div class="arv a2"><img src="assets/r{ru["secundaria"]}.png">{s_nome.upper()}</div>'
             f'<div class="row">{mini(secs, "m2")}</div>'
             '<div class="lbl">FRAGMENTOS · FEITIÇOS</div><div class="foot">'
             + "".join(f'<div class="fr"><img src="assets/{f}"><span>{n}</span></div>' for n, f in frs)
             + "".join(f'<div class="fr sp"><img src="assets/{f}"><span>{n}</span></div>' for n, f in fts)
             + '</div></div><div class="src" style="left:1010px">RUNAS DA PARTIDA · DADOS OFICIAIS DA RIOT</div>')
    # o cabeçalho padrão (kicker/título/linha) não entra neste cartão
    corpo = corpo.replace("</style>", ".kick,.title,.rule{display:none}" + estilo_arte + "</style>", 1)
    dur = 6.0
    pagina(pasta, corpo, JS_RUNAS, dur)
    sons = {"whoosh": [0.05], "ding": [0.8], "pops": [1.45, 1.63, 1.81, 2.45, 2.63],
            "ticks": [3.0 + i * 0.1 for i in range(len(frs) + len(fts))], "out": [dur - 0.4]}
    (pasta / "sons.json").write_text(json.dumps({"dur": dur, "sons": sons}), encoding="utf-8")
    return pasta


CSS_FIM = """<style>
.kick,.title,.rule{display:none}
.res { position:absolute; left:0; right:0; top:140px; text-align:center; font-size:200px; font-weight:600; letter-spacing:.12em; color:#ffd166; opacity:0;
  text-shadow:0 0 60px rgba(255,209,102,.35); }
.res.der { color:#ff6b7a; text-shadow:0 0 60px rgba(255,107,122,.3); }
.meta { position:absolute; left:0; right:0; top:395px; text-align:center; font-size:30px; letter-spacing:.32em; color:rgba(255,255,255,.62); opacity:0; }
.meta img { width:44px; height:44px; border-radius:50%; vertical-align:-12px; margin-right:16px; box-shadow:0 0 0 2px #ffd166; }
.tiles { position:absolute; left:120px; right:120px; top:500px; display:flex; gap:24px; }
.t { flex:1; height:220px; border-radius:22px; background:rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.1); padding:26px 24px; box-sizing:border-box; opacity:0; }
.t .k { font-size:18px; letter-spacing:.24em; color:#a99cff; }
.t .v { margin-top:22px; font-size:66px; font-weight:600; font-variant-numeric:tabular-nums; }
.t .s { margin-top:12px; font-size:22px; color:rgba(255,255,255,.55); }
.bi { position:absolute; left:0; right:0; top:800px; text-align:center; opacity:0; }
.bi .lb { font-size:18px; letter-spacing:.3em; color:rgba(255,255,255,.45); margin-bottom:18px; }
.bi img { width:84px; height:84px; border-radius:16px; margin:0 8px; box-shadow:0 0 0 2px rgba(255,209,102,.5); }
</style>"""

JS_FIM = """
tl.fromTo(".res", {opacity:0, scale:1.25, filter:"blur(16px)"}, {opacity:1, scale:1, filter:"blur(0px)", duration:.8, ease:"power3.out"}, .15);
tl.fromTo(".meta", {opacity:0, y:12}, {opacity:1, y:0, duration:.5, ease:"power2.out"}, .7);
document.querySelectorAll(".t").forEach((e, i) => {
  const t = 1.0 + i * .14;
  tl.fromTo(e, {opacity:0, y:30}, {opacity:1, y:0, duration:.5, ease:"power3.out"}, t);
  const c = e.querySelector(".cnt");
  if (c) { const o = {v:0}, alvo = +c.dataset.v; tl.to(o, {v:alvo, duration:1.0, ease:"power3.out", onUpdate:() => c.textContent = Math.round(o.v).toLocaleString("pt-BR")}, t + .1); }
});
tl.fromTo(".bi", {opacity:0, y:16}, {opacity:1, y:0, duration:.5, ease:"power2.out"}, 2.4);
"""


def fim(j):
    r, m = ler(j)
    eu = riot.puuid()
    me = next(p for p in m["participants"] if p["puuid"] == eu)
    time_k = sum(p["kills"] for p in m["participants"] if p["teamId"] == me["teamId"])
    ps = sorted(m["participants"], key=lambda p: -p["totalDamageDealtToChampions"])
    pos = next(i for i, p in enumerate(ps) if p["puuid"] == eu) + 1
    dur_s = r["duracao_s"]
    k, d_, a = me["kills"], me["deaths"], me["assists"]
    kp = round(100 * (k + a) / max(1, time_k))
    pasta = AQUI / f"fim_j{j}"
    a_ = pasta / "assets"
    a_.mkdir(parents=True, exist_ok=True)
    fin = [i for i in r["itens_finais"] if i and i not in (3340, 3363, 3364)]
    quando = {}
    for c in r["compras"]:
        if c["tipo"] == "ITEM_PURCHASED":
            quando[c["item"]] = c["t"]
        elif c["tipo"] == "ITEM_UNDO":
            quando.pop(c["item"], None)
    fin.sort(key=lambda i: quando.get(i, 0))      # ordem real de compra
    for iid in fin:
        shutil.copy(DD / "img" / f"item_{iid}.png", a_ / f"{iid}.png")
    shutil.copy(DD / "img" / f"campeao_{r['campeao']}.png", a_ / "camp.png")
    tiles = [("KDA", f"{k}/{d_}/{a}", f"{(k + a) / max(1, d_):.1f} de KDA".replace(".", ",")),
             ("DANO EM CAMPEÕES", r["dano_campeoes"], f"{pos}º da partida"),
             ("OURO", r["ouro"], "ouro total"),
             ("FARM", r["farm"], f"{r['farm'] / (dur_s / 60):.1f} por minuto".replace(".", ",")),
             ("PARTICIPAÇÃO", kp, "das kills do time")]
    th = ""
    for kk, v, s in tiles:
        vv = v if isinstance(v, str) else f'<span class="cnt" data-v="{v}">0</span>{"%" if kk == "PARTICIPAÇÃO" else ""}'
        th += f'<div class="t"><div class="k">{kk}</div><div class="v">{vv}</div><div class="s">{s}</div></div>'
    mm, ss = divmod(int(dur_s), 60)
    corpo = (CSS_FIM + f'<div class="res{"" if r["vitoria"] else " der"}">{"VITÓRIA" if r["vitoria"] else "DERROTA"}</div>'
             f'<div class="meta"><img src="assets/camp.png">{r["campeao"].upper()} · PARTIDA {j} · {mm}:{ss:02d}</div>'
             f'<div class="tiles">{th}</div><div class="bi"><div class="lb">BUILD FINAL</div>'
             + "".join(f'<img src="assets/{i}.png">' for i in fin) + "</div>"
             f'<div class="src">FIM DE PARTIDA · DADOS OFICIAIS DA RIOT · {r["match_id"]}</div>')
    dur = 5.6
    pagina(pasta, corpo, JS_FIM, dur)
    sons = {"whoosh": [0.1], "ding": [0.35], "riser": [1.0], "pops": [1.0 + i * 0.14 for i in range(5)], "shimmer": [2.4], "out": [dur - 0.4]}
    (pasta / "sons.json").write_text(json.dumps({"dur": dur, "sons": sons}), encoding="utf-8")
    return pasta


if __name__ == "__main__":
    j = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    print(runas(j), fim(j))
