"""Chat da live do TikTok para a Rita + Gomes (19/11).

Lê a live pelo nome de usuário, como um espectador qualquer (biblioteca TikTokLive, não oficial, sem login e sem
chave). Entrega:
- comentários, presentes e quem começou a seguir -> ao_receber([msg]) no mesmo formato do chat do YouTube
  (com "origem": "tiktok");
- quem entrou na live -> ao_entrar(nome);
- status ("TikTok: live no ar", "TikTok: fora do ar", ...) -> ao_status(texto).

Se a live não estiver no ar, tenta de novo a cada 60 s. Não abre navegador e não guarda nada do Bruno.
Usuário: variável COACH_LIVE_TIKTOK (padrão "bruntosta"; "0" desliga).
"""
import asyncio
import os
import threading
import time
import uuid

USUARIO = os.environ.get("COACH_LIVE_TIKTOK", "bruntosta").lstrip("@").strip()
TENTAR_DE_NOVO = 60


def _nome(user):
    try:
        return (user.nickname or user.display_id or "alguém").strip()[:40]
    except Exception:
        return "alguém"


class ChatTikTok:
    def __init__(self, ao_receber, ao_entrar, ao_status, usuario=USUARIO):
        self.ao_receber, self.ao_entrar, self.ao_status = ao_receber, ao_entrar, ao_status
        self.usuario = usuario
        self.espectadores = 0

    def iniciar(self):
        if not self.usuario or self.usuario == "0":
            return
        threading.Thread(target=lambda: asyncio.run(self._laco()), daemon=True).start()

    def _msg(self, autor, texto, tipo, presente=False, seguiu=False, ev=None):
        # 22/12: id do próprio TikTok; ao reconectar, a mensagem reenviada tem o mesmo id e o barramento descarta
        mid = getattr(getattr(ev, "common", None), "msg_id", None)
        return {"id": f"tt:{mid or uuid.uuid4().hex[:12]}", "autor": autor, "texto": texto[:300], "t": time.time(),
                "super": presente, "tipo": tipo, "membro_novo": seguiu, "moderador": False, "origem": "tiktok"}

    async def _laco(self):
        try:
            from TikTokLive import TikTokLiveClient
            from TikTokLive.events import CommentEvent, ConnectEvent, DisconnectEvent, FollowEvent, GiftEvent, \
                JoinEvent, LiveEndEvent, RoomUserSeqEvent
        except Exception as e:
            self.ao_status(f"TikTok: biblioteca faltando ({type(e).__name__})")
            return
        avisou_fora = False
        while True:
            cliente = TikTokLiveClient(unique_id="@" + self.usuario)

            @cliente.on(ConnectEvent)
            async def _conectou(_ev):
                self.ao_status("TikTok: live no ar, lendo o chat")
                print(f">>> TikTok: conectado na live de @{self.usuario}.", flush=True)

            @cliente.on(CommentEvent)
            async def _comentario(ev):
                texto = (ev.comment or "").strip()
                if texto:
                    self.ao_receber([self._msg(_nome(ev.user), texto, "comentario", ev=ev)])

            @cliente.on(GiftEvent)
            async def _presente(ev):
                if ev.streaking:              # presente em sequência: só conta quando a sequência acaba
                    return
                nome_presente = getattr(ev.gift, "name", "") or "um presente"
                qtd = ev.repeat_count or 1
                self.ao_receber([self._msg(_nome(ev.user), f"mandou {qtd}x {nome_presente} de presente",
                                           "presente", presente=True, ev=ev)])

            @cliente.on(FollowEvent)
            async def _seguiu(ev):
                self.ao_receber([self._msg(_nome(ev.user), "começou a seguir o canal", "seguiu", seguiu=True, ev=ev)])

            @cliente.on(JoinEvent)
            async def _entrou(ev):
                self.ao_entrar(_nome(ev.user))

            @cliente.on(RoomUserSeqEvent)
            async def _contagem(ev):
                self.espectadores = ev.total or self.espectadores

            @cliente.on(LiveEndEvent)
            async def _acabou(_ev):
                self.ao_status("TikTok: live acabou")

            try:
                await cliente.connect()
                avisou_fora = False
            except Exception as e:
                nome = type(e).__name__
                if nome == "UserOfflineError":
                    if not avisou_fora:
                        self.ao_status("TikTok: live fora do ar (tento de novo a cada minuto)")
                        avisou_fora = True
                elif nome == "UserNotFoundError":
                    self.ao_status(f"TikTok: usuário @{self.usuario} não encontrado (COACH_LIVE_TIKTOK)")
                    return
                else:
                    print(f"⚠️ TikTok: {nome}: {str(e)[:120]}", flush=True)
            try:
                await cliente.disconnect()
            except Exception:
                pass
            await asyncio.sleep(TENTAR_DE_NOVO)


if __name__ == "__main__":       # teste: python chat_tiktok.py [usuario]
    import sys
    u = sys.argv[1] if len(sys.argv) > 1 else USUARIO
    ChatTikTok(lambda ms: [print("MSG", m["autor"], "|", m["texto"]) for m in ms],
               lambda n: print("ENTROU", n), lambda s: print("STATUS", s), u).iniciar()
    time.sleep(float(os.environ.get("TESTE_SEGUNDOS", "40")))
