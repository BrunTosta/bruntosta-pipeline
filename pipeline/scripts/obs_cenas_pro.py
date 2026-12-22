"""20/12: cria a coleção de cenas "Lives Pro" a partir da "Lives" (que fica intacta como reserva). OBS FECHADO.
Mantém os nomes Seleção / BrunTosta / Pós-jogo (a troca automática do cenas_auto.py usa esses nomes).
Soma: Começando, Pausa, Encerramento (telas do painel_live) e, nas cenas de jogo, views + @ das redes + chat."""
import json, copy, uuid, os, re
from pathlib import Path
A = Path(os.environ["APPDATA"]) / "obs-studio"; S = A / "basic/scenes"
d = json.load(open(S / "Lives.json", encoding="utf-8"))
d["name"] = "Lives Pro"
src = {s["name"]: s for s in d["sources"]}
modelo_browser = src["LivePix Meta"]; modelo_cena = src["Camera"]
U = "http://localhost:8790"

def browser(nome, url, w, h):
    s = copy.deepcopy(modelo_browser); s["name"] = nome; s["uuid"] = str(uuid.uuid4())
    s["settings"] = {"url": url, "width": w, "height": h, "fps_custom": False, "reroute_audio": False,
                     "restart_when_active": False, "shutdown": False,
                     "css": "body { background-color: rgba(0,0,0,0); margin: 0px auto; overflow: hidden; }"}
    d["sources"].append(s); src[nome] = s; return s

def item(cena, nome, x, y, sc=1.0, visivel=True, canvas=(2560, 1440)):
    st = cena["settings"]; st["id_counter"] = st.get("id_counter", 0) + 1
    base = copy.deepcopy(next(i for i in src["BrunTosta"]["settings"]["items"] if i["name"] == "LivePix Meta"))
    base.update({"name": nome, "source_uuid": src[nome]["uuid"], "id": st["id_counter"], "visible": visivel, "locked": True,
                 "pos": {"x": float(x), "y": float(y)}, "scale": {"x": sc, "y": sc}, "scale_ref": {"x": float(canvas[0]), "y": float(canvas[1])}})
    for k in ("pos_rel", "scale_rel", "bounds_rel"): base.pop(k, None)
    st["items"].append(base); return base

def cena(nome, canvas_de="Camera"):
    c = copy.deepcopy(src[canvas_de]); c["name"] = nome; c["uuid"] = str(uuid.uuid4())
    c["settings"]["items"] = []; c["settings"]["id_counter"] = 0; c["hotkeys"] = {"OBSBasic.SelectScene": []}
    d["sources"].append(c); src[nome] = c; d["scene_order"].append({"name": nome}); return c

def audio_de(cena_dest, nomes):
    for n in nomes:
        i = copy.deepcopy(next(x for x in src["Seleção"]["settings"]["items"] if x["name"] == n))
        cena_dest["settings"]["id_counter"] += 1; i["id"] = cena_dest["settings"]["id_counter"]; cena_dest["settings"]["items"].append(i)

# overlays
browser("Views (painel)", U + "/overlay/views", 520, 60)
browser("Redes @ (painel)", U + "/overlay/redes", 620, 60)
browser("Chat (painel)", U + "/overlay/chat", 500, 440)
browser("Views vertical (painel)", U + "/overlay/views", 520, 60)
browser("Redes vertical (painel)", U + "/overlay/redes", 620, 60)
for k in ("comecando", "pausa", "fim"):
    browser(f"Tela {k} (painel)", f"{U}/overlay/tela?t={k}", 2560, 1440)

# jogo: lado direito acima do minimapa (área vazia do HUD)
j = src["BrunTosta"]
item(j, "Views (painel)", 2040, 400); item(j, "Redes @ (painel)", 2040, 470, 0.82); item(j, "Chat (painel)", 2040, 540)
# seleção e pós-jogo: faixa embaixo
for n in ("Seleção", "Pós-jogo"):
    item(src[n], "Views (painel)", 40, 20); item(src[n], "Redes @ (painel)", 1900, 20)
# telas novas
c = cena("Começando"); item(c, "Tela comecando (painel)", 0, 0); audio_de(c, ["Mic"])
p = cena("Pausa"); item(p, "Tela pausa (painel)", 0, 0)
f = cena("Encerramento"); item(f, "Tela fim (painel)", 0, 0); audio_de(f, ["Mic", "Rita"])
# ordem: Começando, Seleção, BrunTosta, Pós-jogo, Pausa, Encerramento, Camera
ordem = ["Começando", "Seleção", "BrunTosta", "Pós-jogo", "Pausa", "Encerramento", "Camera"]
resto = [o for o in d["scene_order"] if o["name"] not in ordem]
d["scene_order"] = [{"name": n} for n in ordem] + resto
# vertical: views + @ no meio (entre CAM e jogo)
v = src["Cena Vertical"]
item(v, "Views vertical (painel)", 20, 20, 1.0, True, (1080, 1920)); item(v, "Redes vertical (painel)", 230, 830, 1.0, True, (1080, 1920))
d["current_scene"] = d["current_program_scene"] = "Começando"
d["transition_duration"] = 400
json.dump(d, open(S / "Lives_Pro.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# abrir a nova coleção por padrão (a antiga continua no menu Coleção de cenas)
ui = A / "user.ini"; t = ui.read_text(encoding="utf-8-sig")
t = re.sub(r"SceneCollection=.*", "SceneCollection=Lives Pro", t); t = re.sub(r"SceneCollectionFile=.*", "SceneCollectionFile=Lives_Pro.json", t)
ui.write_text(t, encoding="utf-8")
print("ok: Lives Pro criada;", len(d["sources"]), "fontes; cenas:", [o["name"] for o in d["scene_order"]])
