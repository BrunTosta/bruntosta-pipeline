"""Comandos genéricos do obs-websocket v5 em cima do chat_obs.OBS (senha lida da config do OBS, nunca impressa)."""
import json
from chat_obs import OBS


class Cmd(OBS):
    def req(self, tipo, dados=None):
        if self.ws is None:
            self.conectar()
        self.n += 1; rid = f"c{self.n}"
        self.ws.send(json.dumps({"op": 6, "d": {"requestType": tipo, "requestId": rid, "requestData": dados or {}}}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get("op") == 7 and m["d"].get("requestId") == rid:
                st = m["d"]["requestStatus"]
                if not st.get("result"):
                    raise RuntimeError(f"{tipo}: {st.get('code')} {st.get('comment')}")
                return m["d"].get("responseData", {})


if __name__ == "__main__":
    o = Cmd()
    print("cenas:", [s["sceneName"] for s in o.req("GetSceneList")["scenes"]])
    print("entradas:", [(i["inputName"], i["inputKind"]) for i in o.req("GetInputList")["inputs"]])
    print("filtros:", o.req("GetSourceFilterKindList")["sourceFilterKinds"])
    print("video:", o.req("GetVideoSettings"))
