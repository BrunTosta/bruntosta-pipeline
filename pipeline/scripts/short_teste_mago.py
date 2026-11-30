"""Teste do sting do mago (experiência F, 07/11): renderiza o 1.º Short de "shorts_3t" do projeto DUAS vezes com o mesmo corte,
com e sem sting, em saida\teste_mago\ (não é lote, não se publica).
Uso: .venv\Scripts\python.exe scripts\short_teste_mago.py <projeto>
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import editar as E  # noqa: E402
import kit_hf  # noqa: E402
import short_3tempos as S  # noqa: E402

projeto = sys.argv[1]
pasta = E.TRABALHO / projeto
info = json.loads((pasta / "momentos.json").read_text(encoding="utf-8"))
transcricao = json.loads((pasta / "transcricao.json").read_text(encoding="utf-8"))["segmentos"]
proj = json.loads((pasta / "projeto.json").read_text(encoding="utf-8"))
riot = json.loads((pasta / "riot.json").read_text(encoding="utf-8"))
video = Path(info["gravacao"])
video = video if video.is_absolute() else E.PASTA / video
layout = E.LAYOUTS[info["formato"]]
cam = video.parent / f"CAM_{video.stem.replace(' ', '_')}.mp4"
cam = cam if cam.exists() else None
E.MOLDURA = kit_hf.tema(proj["campeao"]).get("cor", "#FFD700").replace("#", "0x")
s = proj["shorts_3t"][0]
destino = E.SAIDA / "teste_mago"
res = {}
for nome, sting in (("short_COM_sting_mago", True), ("short_SEM_sting", False)):
    print(nome)
    res[nome] = S.render(projeto, 1, s, proj, info, transcricao, video, layout, cam, pasta, riot,
                         {"sting": sting, "nome": nome, "saida_dir": destino})
    print("  ", res[nome]["duracao_s"], "s")
(destino / "info.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
