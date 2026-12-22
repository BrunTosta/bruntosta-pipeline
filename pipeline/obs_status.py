"""09/12 (Bruno): a Rita avisa quando a partida começa e o OBS NÃO está gravando.
18/12: inclui a cena atual ('cena' via GetCurrentProgramScene) e ir_cena(cena) para destravar cena presa em 'Seleção'.
Usa o mesmo cliente do obs-websocket do chat_obs.py (senha lida do config do OBS, nunca mostrada)."""
from __future__ import annotations

import json


def _req(o, rid: str, tipo: str, dados: dict | None = None) -> dict:
    payload = {"requestType": tipo, "requestId": rid}
    if dados:
        payload["requestData"] = dados
    o.ws.send(json.dumps({"op": 6, "d": payload}))
    while True:
        m = json.loads(o.ws.recv())
        if m.get("op") == 7 and m["d"].get("requestId") == rid:
            return m["d"]


def estado(porta: int = 4455) -> dict | None:
    """{'gravando': bool, 'live': bool, 'cena': str} ou None se não deu para falar com o OBS."""
    try:
        from chat_obs import OBS
        o = OBS(porta)
        o.conectar()
        out = {}
        for n, (req, chave) in enumerate((("GetRecordStatus", "gravando"), ("GetStreamStatus", "live")), 1):
            resp = _req(o, f"rec{n}", req)
            out[chave] = bool((resp.get("responseData") or {}).get("outputActive"))
        cena_resp = _req(o, "rec3", "GetCurrentProgramScene")
        out["cena"] = (cena_resp.get("responseData") or {}).get("currentProgramSceneName") or ""
        o.ws.close()
        return out
    except Exception:
        return None


def ir_cena(cena: str, porta: int = 4455) -> bool:
    """Força a cena de programa no OBS (ex.: destravar 'Seleção' -> 'BrunTosta'). Devolve True se o OBS aceitou."""
    try:
        from chat_obs import OBS
        o = OBS(porta)
        o.conectar()
        resp = _req(o, "set_cena", "SetCurrentProgramScene", {"sceneName": cena})
        o.ws.close()
        return bool((resp.get("requestStatus") or {}).get("result"))
    except Exception:
        return False


if __name__ == "__main__":
    print(estado())
