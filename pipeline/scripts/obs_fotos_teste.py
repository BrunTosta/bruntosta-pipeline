"""20/12: tira uma foto do que o OBS mostra (horizontal) a cada 45 s por até 50 min, para conferir a partida de teste."""
import base64, time
from pathlib import Path
from obs_cmd import Cmd
D = Path(__file__).resolve().parent.parent / "_backups/obs_real/teste_partida"
fim = time.time() + 50 * 60
while time.time() < fim:
    try:
        o = Cmd(); c = o.req("GetCurrentProgramScene")["currentProgramSceneName"]
        r = o.req("GetSourceScreenshot", {"sourceName": c, "imageFormat": "jpg", "imageWidth": 1280})
        (D / f"{time.strftime('%H%M%S')}_{c}.jpg").write_bytes(base64.b64decode(r["imageData"].split(",")[1]))
    except Exception:
        pass
    time.sleep(45)
