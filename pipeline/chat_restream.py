"""Chat unificado do Restream para a Rita (18/12). Lê o WebSocket oficial (wss://chat.api.restream.io/ws?accessToken=...)
e entrega as mensagens no mesmo formato do chat do YouTube/TikTok, com "origem" = kick/twitch/facebook/...
YouTube e TikTok NÃO passam por aqui por padrão (a Rita já lê os dois direto; evita resposta duplicada).
Variável COACH_LIVE_RESTREAM: "0" desliga; "todas" inclui YouTube também.
Os primeiros quadros crus vão para trabalho/coach_lol/restream_quadros.jsonl (a doc não mostra o envelope do evento)."""
import asyncio, json, os, threading, time, uuid
from pathlib import Path

PASTA = Path(__file__).resolve().parent
MODO = os.environ.get("COACH_LIVE_RESTREAM", "1")
QUADROS = PASTA / "trabalho" / "coach_lol" / "restream_quadros.jsonl"
# eventSourceId (doc /chat/event-sources) e eventTypeId (doc /chat/events)
FONTE = {2: "twitch", 13: "youtube", 19: "facebook", 20: "facebook", 28: "x", 29: "kick", 33: "rumble"}
TIPO = {4: "twitch", 5: "youtube", 7: "youtube", 25: "kick", 26: "kick", 32: "rumble"}


def _acha(d, *chaves):
    for k in chaves:
        if isinstance(d, dict) and d.get(k) is not None:
            return d[k]
    return None


def _payload(q):
    """procura o dict que tem 'text' (o envelope exato não está documentado)"""
    pilha = [q]
    while pilha:
        d = pilha.pop()
        if isinstance(d, dict):
            if isinstance(d.get("text"), str) and d.get("author") is not None:
                return d
            pilha.extend(v for v in d.values() if isinstance(v, (dict, list)))
        elif isinstance(d, list):
            pilha.extend(d)
    return None


def _origem(q):
    ci = str(_acha(q.get("payload") or {}, "connectionIdentifier") or "")
    for nome in ("youtube", "twitch", "kick", "tiktok", "facebook", "trovo", "rumble", "x"):
        if f"-{nome}-" in ci:
            return nome
    for k in ("eventSourceId", "sourceId"):
        v = _acha(q, k) or _acha(q.get("payload") or {}, k)
        if v in FONTE:
            return FONTE[v]
    v = _acha(q, "eventTypeId") or _acha(q.get("payload") or {}, "eventTypeId")
    return TIPO.get(v, "restream")


class ChatRestream:
    def __init__(self, ao_receber, ao_status):
        self.ao_receber, self.ao_status, self.gravados = ao_receber, ao_status, 0

    def iniciar(self):
        if MODO == "0":
            return
        threading.Thread(target=lambda: asyncio.run(self._laco()), daemon=True).start()

    async def _laco(self):
        import websockets
        import sys
        sys.path.insert(0, str(PASTA / "scripts"))
        from restream_auth import token_valido
        while True:
            try:
                url = f"wss://chat.api.restream.io/ws?accessToken={token_valido()}"
                async with websockets.connect(url, ping_interval=20) as ws:
                    self.ao_status("Restream: chat conectado")
                    async for bruto in ws:
                        self._quadro(bruto)
            except Exception as e:
                self.ao_status(f"Restream: caiu ({type(e).__name__}), tentando de novo")
                await asyncio.sleep(15)

    def _quadro(self, bruto):
        try:
            q = json.loads(bruto)
        except Exception:
            return
        if self.gravados < 200:
            self.gravados += 1
            QUADROS.parent.mkdir(parents=True, exist_ok=True)
            with QUADROS.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"t": time.time(), "q": q}, ensure_ascii=False) + "\n")
        if q.get("action") != "event":
            return
        p = _payload(q)
        if not p:
            return
        origem = _origem(q)
        if origem in ("youtube", "tiktok") and MODO != "todas":
            return
        a = p.get("author") or {}
        autor = (_acha(a, "displayName", "name", "username") if isinstance(a, dict) else str(a)) or "alguém"
        if p.get("bot"):
            return
        self.ao_receber([{"id": f"rs:{uuid.uuid4().hex[:12]}", "autor": str(autor)[:40], "texto": p["text"][:300],
                          "t": time.time(), "super": False, "tipo": "comentario", "membro_novo": False,
                          "moderador": False, "origem": origem}])


if __name__ == "__main__":   # teste: imprime o que chegar
    ChatRestream(lambda ms: [print("MSG", m["origem"], m["autor"], "|", m["texto"]) for m in ms], print).iniciar()
    while True:
        time.sleep(1)
