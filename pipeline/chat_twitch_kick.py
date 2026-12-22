"""20/12 (Bruno: "Sim, por favor"): chat da Twitch e do Kick lido DIRETO, sem Restream e sem chave.
Twitch: IRC anônimo (justinfan), canal #bruntosta. Kick: lista pública de mensagens recentes do canal, lida a cada 3 s.
Entrega as mensagens no mesmo formato do chat_restream: {"id","autor","texto","t","super","tipo","membro_novo","moderador","origem"}.
COACH_LIVE_TWITCH_KICK=0 desliga."""
import asyncio, json, os, threading, time, uuid
import requests

CANAL = "bruntosta"


def _msg(origem, autor, texto, mid=None):
    return {"id": f"{origem[:2]}:{mid or uuid.uuid4().hex[:12]}", "autor": str(autor)[:40], "texto": str(texto)[:300], "t": time.time(),
            "super": False, "tipo": "comentario", "membro_novo": False, "moderador": False, "origem": origem}


def ler_privmsg(linha):
    """'@id=abc;...;mod=0 :nick!nick@... PRIVMSG #canal :texto' -> (autor, texto, id)"""
    tags = {}
    if linha.startswith("@"):
        t, linha = linha[1:].split(" ", 1)
        tags = dict(p.split("=", 1) for p in t.split(";") if "=" in p)
    return linha[1:linha.index("!")], linha.split(" PRIVMSG #", 1)[1].split(" :", 1)[1], tags.get("id")


class ChatTwitchKick:
    def __init__(self, ao_receber, ao_status=print):
        self.ao_receber, self.ao_status = ao_receber, ao_status

    def iniciar(self, so=None):
        """so="twitch" ou "kick": liga só aquela rede (workers_chat.py)."""
        if os.environ.get("COACH_LIVE_TWITCH_KICK", "1") == "0":
            return
        for nome, f in (("twitch", self._twitch), ("kick", self._kick)):
            if so in (None, nome):
                threading.Thread(target=lambda f=f: asyncio.run(f()), daemon=True).start()

    async def _twitch(self):
        import websockets
        while True:
            try:
                async with websockets.connect("wss://irc-ws.chat.twitch.tv:443") as ws:
                    await ws.send("CAP REQ :twitch.tv/tags")      # traz o id de cada mensagem
                    await ws.send(f"NICK justinfan{int(time.time()) % 100000}")
                    await ws.send(f"JOIN #{CANAL}")
                    self.ao_status("chat da Twitch conectado")
                    async for bruto in ws:
                        for linha in str(bruto).split("\r\n"):
                            if linha.startswith("PING"):
                                await ws.send("PONG :tmi.twitch.tv")
                            elif " PRIVMSG #" in linha:
                                self.ao_receber([_msg("twitch", *ler_privmsg(linha))])
            except Exception as e:
                self.ao_status(f"chat da Twitch caiu ({str(e)[:60]}), tentando de novo")
            await asyncio.sleep(10)

    async def _kick(self):
        """Kick mudou o chat para um sistema novo com login (dez/2026); a lista pública de mensagens recentes
        continua aberta, então lemos ela a cada 3 s e entregamos só as novas."""
        H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131", "Accept": "application/json"}
        vistos, avisou, canal_id = set(), False, None
        while True:
            try:
                if canal_id is None:
                    canal_id = requests.get(f"https://kick.com/api/v2/channels/{CANAL}", headers=H, timeout=10).json()["id"]
                ms = requests.get(f"https://kick.com/api/v2/channels/{canal_id}/messages", headers=H, timeout=10
                                  ).json().get("data", {}).get("messages", []) or []
                if not avisou:
                    self.ao_status("chat do Kick conectado"); avisou = True
                primeira = not vistos
                for m in sorted(ms, key=lambda x: x.get("created_at", "")):
                    if m.get("id") in vistos:
                        continue
                    vistos.add(m.get("id"))
                    if not primeira:   # não repete o histórico antigo ao ligar
                        self.ao_receber([_msg("kick", (m.get("sender") or {}).get("username", "?"), m.get("content", ""), m.get("id"))])
                if primeira and not ms:
                    vistos.add("_")
            except Exception as e:
                self.ao_status(f"chat do Kick falhou ({str(e)[:60]}), tentando de novo"); canal_id = None
            await asyncio.sleep(3)


if __name__ == "__main__":   # teste: python chat_twitch_kick.py  (mostra o que chegar por 2 min)
    ChatTwitchKick(lambda ms: [print(m["origem"], m["autor"], m["texto"]) for m in ms]).iniciar()
    time.sleep(120)
