"""09/12 (Bruno): a Rita avisa quando a partida começa e o OBS NÃO está gravando.
Motivo: em 08/12 as duas melhores partidas (20/2/8 com o gringo e 17/2/7) se perderam sem REC.
Usa o mesmo cliente do obs-websocket do chat_obs.py (senha lida do config do OBS, nunca mostrada)."""
from __future__ import annotations

import json


def estado(porta: int = 4455) -> dict | None:
    """{'gravando': bool, 'live': bool, 'cena': str} ou None se não deu para falar com o OBS."""
    try:
        from chat_obs import OBS
        o = OBS(porta)
        o.conectar()
        out = {}
        for n, (req, chave) in enumerate((("GetRecordStatus", "gravando"), ("GetStreamStatus", "live"),
                                          ("GetCurrentProgramScene", "cena")), 1):
            o.ws.send(json.dumps({"op": 6, "d": {"requestType": req, "requestId": f"rec{n}"}}))
            while True:
                m = json.loads(o.ws.recv())
                if m.get("op") == 7 and m["d"].get("requestId") == f"rec{n}":
                    break
            dados = m["d"].get("responseData") or {}
            out[chave] = dados.get("currentProgramSceneName", "") if chave == "cena" else bool(dados.get("outputActive"))
        o.ws.close()
        return out
    except Exception:
        return None


def ir_cena(cena: str, porta: int = 4455) -> bool:
    """Tenta trocar a cena atual do OBS e confirma se trocou."""
    try:
        from chat_obs import OBS
        o = OBS(porta)
        o.conectar()
        o.ws.send(json.dumps({"op": 6, "d": {"requestType": "SetCurrentProgramScene", "requestId": "ir1",
                                             "requestData": {"sceneName": cena}}}))
        while True:
            m = json.loads(o.ws.recv())
            if m.get("op") == 7 and m["d"].get("requestId") == "ir1":
                break
        o.ws.close()
        st = estado(porta)
        return bool(st and st.get("cena") == cena)
    except Exception:
        return False


if __name__ == "__main__":
    print(estado())
