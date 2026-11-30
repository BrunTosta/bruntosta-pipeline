"""Teste do gancho do longo (07/11): renderiza SÓ o gancho (janela, título do kit, voz nos 0–2 s) em trabalho\<projeto>\longo_teste\.
Uso: .venv\Scripts\python.exe scripts\gancho_teste.py <projeto>
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import editar as E  # noqa: E402
import gancho_voz  # noqa: E402
import kit_hf  # noqa: E402

projeto = sys.argv[1]
pasta = E.TRABALHO / projeto
info = json.loads((pasta / "momentos.json").read_text(encoding="utf-8"))
proj = json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))
video = Path(info["gravacao"]); video = video if video.is_absolute() else E.PASTA / video
layout = E.LAYOUTS[info["formato"]]
cam = video.parent / f"CAM_{video.stem.replace(' ', '_')}.mp4"
cam = cam if cam.exists() else None
E.MOLDURA = kit_hf.tema(proj["campeao"]).get("cor", "#FFD700").replace("#", "0x")
melhor = dict(E.jogadas_manuais(proj, "shorts_manuais")[0])
melhor["g_ini"], melhor["g_fim"] = E.janela_gancho(melhor["pico_s"], pasta)
pasta_l = pasta / "longo_teste"; pasta_l.mkdir(exist_ok=True)
w = kit_hf.renderizar([kit_hf.titulo(pasta / "kit", "gancho", proj["gancho"], proj["campeao"],
                                     kicker=f"{proj['campeao']} {proj['funcao']}", y=20,
                                     dur=min(3.5, melhor["g_fim"] - melhor["g_ini"]), fonte_max=92)[0]])
g, aviso, det = E.fazer_gancho(video, layout, proj, pasta, pasta_l, melhor, {"gancho": str(w[0])}, cam)
mks = gancho_voz._multikills(pasta)
print(json.dumps({"ficheiro": str(g), "ini": melhor["g_ini"], "fim": melhor["g_fim"], "dur": round(melhor["g_fim"] - melhor["g_ini"], 1),
                  "multikills_hud": mks, "aviso": aviso, "detalhes": det}, ensure_ascii=False, indent=1))
