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
import hashlib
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


def _ident(user):
    try:
        return (user.display_id or user.nickname or "").strip().lower()
    except Exception:
        return ""


class ChatTikTok:
    def __init__(self, ao_receber, ao_entrar, ao_status, usuario=USUARIO):
        self.ao_receber, self.ao_entrar, self.ao_status = ao_receber, ao_entrar, ao_status
        self.usuario = usuario
        self.espectadores = 0
        self._vistos = {}      # 20/12: id -> quando chegou (o TikTok reenvia o histórico ao conectar)

    def iniciar(self):
        if not self.usuario or self.usuario == "0":
            return
        threading.Thread(target=lambda: asyncio.run(self._laco()), daemon=True).start()

    def _repetida(self, chave):
        agora = time.time()
        for k in [k for k, t in self._vistos.items() if agora - t > 1800]:
            del self._vistos[k]
        if chave in self._vistos:
            return True
        self._vistos[chave] = agora
        return False

    def _msg(self, autor, texto, tipo, presente=False, seguiu=False, ident=""):
        # 20/12: id fixo por (quem, o quê): a mesma mensagem reenviada não vira duas, e ao reabrir a Rita o
        # _yt_ja_respondidas reconhece o que já foi respondido (antes era uuid aleatório).
        base = f"{tipo}|{ident or autor}|{texto.strip().lower()}"
        mid = "tt:" + hashlib.sha1(base.encode("utf-8")).hexdigest()[:14] if tipo == "comentario" \
            else f"tt:{uuid.uuid4().hex[:12]}"
        return {"id": mid, "autor": autor, "texto": texto[:300], "t": time.time(),
                "super": presente, "tipo": tipo, "membro_novo": seguiu, "moderador": False, "origem": "tiktok"}

    async def _laco(self):
        try:
            from TikTokLive import TikTokLiveClient
            from TikTokLive.events import CommentEvent, ConnectEvent, DisconnectEvent, FollowEvent, GiftEvent, \
                JoinEvent, LiveEndEvent, RoomUserSeqEvent
        except Exception as e:
            self.ao_status(f"TikTok: biblioteca faltando ou antiga ({type(e).__name__}) -> rodar: "
                           ".venv\\Scripts\\python.exe -m pip install -U TikTokLive")
            print(f"⚠️ TikTok desligado: {type(e).__name__}: {str(e)[:160]}", flush=True)
            return
        falhas = 0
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
                    m = self._msg(_nome(ev.user), texto, "comentario", ident=_ident(ev.user))
                    if not self._repetida(m["id"]):
                        self.ao_receber([m])

            @cliente.on(GiftEvent)
            async def _presente(ev):
                if ev.streaking:              # presente em sequência: só conta quando a sequência acaba
                    return
                nome_presente = getattr(ev.gift, "name", "") or "um presente"
                qtd = ev.repeat_count or 1
                self.ao_receber([self._msg(_nome(ev.user), f"mandou {qtd}x {nome_presente} de presente",
                                           "presente", presente=True)])

            @cliente.on(FollowEvent)
            async def _seguiu(ev):
                self.ao_receber([self._msg(_nome(ev.user), "começou a seguir o canal", "seguiu", seguiu=True)])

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
                avisou_fora, falhas = False, 0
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
                    # 20/12: antes o erro só ia pro console e a Rita ficava cega sem ninguém saber. Agora vira status
                    # (aparece no painel e a Rita fica sabendo). 3 falhas seguidas = provável biblioteca desatualizada.
                    falhas += 1
                    print(f"⚠️ TikTok: {nome}: {str(e)[:160]}", flush=True)
                    dica = " -> atualizar: .venv\\Scripts\\python.exe -m pip install -U TikTokLive" if falhas >= 3 else ""
                    self.ao_status(f"TikTok: não consegui ler o chat ({nome}){dica}")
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
