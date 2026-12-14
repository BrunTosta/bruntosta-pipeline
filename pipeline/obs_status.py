"""09/12 (Bruno): a Rita avisa quando a partida começa e o OBS NÃO está gravando.
Motivo: em 08/12 as duas melhores partidas (20/2/8 com o gringo e 17/2/7) se perderam sem REC.
Usa o mesmo cliente do obs-websocket do chat_obs.py (senha lida do config do OBS, nunca mostrada)."""
from __future__ import annotations

import json


def estado(porta: int = 4455) -> dict | None:
    """{'gravando': bool, 'live': bool} ou None se não deu para falar com o OBS."""
    try:
        from chat_obs import OBS
        o = OBS(porta)
        o.conectar()
        out = {}
        for n, (req, chave) in enumerate((("GetRecordStatus", "gravando"), ("GetStreamStatus", "live")), 1):
            o.ws.send(json.dumps({"op": 6, "d": {"requestType": req, "requestId": f"rec{n}"}}))
            while True:
                m = json.loads(o.ws.recv())
                if m.get("op") == 7 and m["d"].get("requestId") == f"rec{n}":
                    break
            out[chave] = bool((m["d"].get("responseData") or {}).get("outputActive"))
        o.ws.close()
        return out
    except Exception:
        return None


if __name__ == "__main__":
    print(estado())
