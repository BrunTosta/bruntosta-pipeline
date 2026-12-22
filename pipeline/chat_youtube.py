"""chat_youtube.py — lê o chat da live do YouTube e entrega as mensagens novas (18/11).

22/12 (Bruno: "eliminar o consumo de cota"): a leitura normal é pela página pública do chat (chat_youtube_web.py), sem
API, sem login e sem cota. A API oficial virou RESERVA: só entra se a página falhar, por 10 min de cada vez (30 se o
YouTube bloquear), e depois tenta a página de novo. COACH_YT_RESERVA=0 desliga a reserva (cota zero sempre).
O que está escrito abaixo sobre cota vale só para a reserva.

Usado pela Rita + Gomes (coach_live.py) e pelo teleprompter. Para não gastar a cota do YouTube em dobro, só UM
programa consulta a API de cada vez (o "dono", trava na porta 47996): ele grava cada mensagem em
trabalho/youtube_chat/feed.jsonl e o outro programa só acompanha esse arquivo. Se o dono fechar, o outro assume.

Custo de cota: 5 unidades por consulta do chat e 1 unidade por minuto procurando live quando não tem nenhuma no ar.
A cota diária (10.000) é dividida com a publicação de vídeos. 22/12: a 10 s fixos dava ~1800/hora e uma live de 6h30
zerava o dia; agora o ritmo e o teto vêm de barramento_chat.CotaYouTube.
Nunca abre o navegador: se o login expirou, só avisa (rodar scripts\\auth_youtube.py fora da live).
"""
import json, os, socket, threading, time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PASTA_CHAT = Path(os.environ.get("COACH_CHAT_PASTA") or AQUI / "trabalho" / "youtube_chat")   # a variável é para teste
FEED = PASTA_CHAT / "feed.jsonl"
PORTA_DONO = 47996   # 47997 é a trava do teleprompter (não usar a mesma)
PROCURA = 60         # sem live no ar: procura de novo a cada 60 s
RESERVA = os.environ.get("COACH_YT_RESERVA", "1") != "0"
# 05/12 (Bruno: "1, 2 ou 5 pessoas assistindo e a Rita e o Gomes não sabem"): quantos assistem agora, a cada 60 s
# (videos.list = 1 unidade). O dono grava aqui; a Rita lê o arquivo (vale também para quem só acompanha o feed).
ESPECTADORES = PASTA_CHAT / "espectadores.json"
ESPECTADORES_CADA = 30   # 08/12: era 60; quem chega é visto 2x mais rápido (~120 unidades/hora)


def ler_espectadores():
    """{"n": int, "t": epoch} ou None se velho (> 3 min) ou sem live."""
    try:
        d = json.loads(ESPECTADORES.read_text(encoding="utf-8"))
        return d if time.time() - float(d.get("t", 0)) < 180 else None
    except Exception:
        return None


def _epoch(iso):
    try:
        from datetime import datetime
        return datetime.fromisoformat((iso or "").replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


class ChatYouTube:
    def __init__(self, ao_receber, ao_status=None, cota=None):
        self.cota = cota
        self.ao_receber = ao_receber              # recebe lista de {"id","autor","texto","t","super"}
        self.ao_status = ao_status or (lambda s: None)
        self._trava = None
        self.ultima_t = time.time() - 120         # hora da última mensagem entregue (na troca de leitor nada se perde)

    def iniciar(self):
        threading.Thread(target=self._rodar, daemon=True).start()
        return self

    # --- quem consulta a API ---
    def _virar_dono(self):
        s = socket.socket()
        try:
            s.bind(("127.0.0.1", PORTA_DONO))
            self._trava = s
            return True
        except OSError:
            s.close()
            return False

    def _rodar(self):
        while True:
            if self._virar_dono():
                self._novo_feed()
                while True:                       # página pública; a API só cobre os minutos em que ela falhar
                    pausa = self._ler_pagina()
                    if RESERVA:
                        self._consultar_api(ate=time.time() + pausa, desde=self.ultima_t)
                    else:
                        time.sleep(pausa)
            self._acompanhar_feed()               # volta quando o dono some

    def _acompanhar_feed(self):
        self.ao_status("💬 chat (lido pelo outro programa)")
        FEED.parent.mkdir(parents=True, exist_ok=True)
        FEED.touch(exist_ok=True)
        with open(FEED, encoding="utf-8") as f:
            # 18/11: ao abrir, entrega também o que chegou nos últimos 2 min (um "!mensagem" mandado 5 s antes de a
            # Rita abrir se perdia); depois, só o que chegar daqui pra frente
            recentes = []
            for linha in f:
                try:
                    msg = json.loads(linha)
                    if msg.get("texto") and time.time() - float(msg.get("t", 0)) < 120:
                        recentes.append(msg)
                except Exception:
                    pass
            if recentes:
                self.ao_receber(recentes)
            while True:
                linha = f.readline()
                if linha:
                    try:
                        msg = json.loads(linha)
                        if msg.get("texto"):
                            self.ao_receber([msg])
                    except Exception:
                        pass
                    continue
                time.sleep(1)
                t = socket.socket()               # o dono ainda está vivo?
                try:
                    t.bind(("127.0.0.1", PORTA_DONO))
                    t.close()
                    return                        # porta livre: o dono fechou, eu assumo
                except OSError:
                    t.close()

    @staticmethod
    def _escolhe(chats, vez):
        """Duas lives (horizontal + vertical): 3 de cada 4 leituras vão para o chat que falou por último."""
        if len(chats) > 1 and vez % 4:
            vivo = max(chats, key=lambda c: c.get("msg_t", 0))
            if time.time() - vivo.get("msg_t", 0) < 300:
                return vivo
            return chats[vez % len(chats)]
        return chats[(vez // 4 if len(chats) > 1 and any(c.get("msg_t") for c in chats) else vez) % len(chats)]

    def _espera_cota(self, cota, motivo, ate=float("inf")):
        self.ao_status(f"chat: {motivo}; volto sozinha quando renovar")
        print(f"⚠️ YouTube: {motivo}. Volta quando a cota renovar (08:00 de Lisboa).", flush=True)
        fim = min(ate, time.time() + cota.renova_em())
        while time.time() < fim:                  # em pedaços: aguenta o PC dormir no meio
            time.sleep(min(60, max(1, fim - time.time())))

    def _gravar(self, msgs):
        try:
            FEED.parent.mkdir(parents=True, exist_ok=True)
            with open(FEED, "a", encoding="utf-8") as f:
                for m in msgs:
                    f.write(json.dumps(m, ensure_ascii=False) + "\n")
        except Exception:
            pass

    @staticmethod
    def _novo_feed():
        try:                                      # feed novo a cada vez que alguém vira dono
            FEED.parent.mkdir(parents=True, exist_ok=True)
            FEED.write_text("", encoding="utf-8")
        except Exception:
            pass

    def _entregar(self, novas):
        if novas:
            self.ultima_t = max(self.ultima_t, max(m["t"] for m in novas))
            self._gravar(novas)
            self.ao_receber(novas)

    def _ler_pagina(self, web=None, dormir=time.sleep):
        """Lê o chat sem API. Só volta se falhar de vez; devolve por quantos segundos a reserva deve cobrir."""
        from chat_youtube_web import Bloqueado, ChatWeb
        lives, vistos, busca_t, espect_t, falhas, disse = {}, {}, 0.0, 0.0, 0, None

        def status(s):
            nonlocal disse
            if s != disse:
                disse = s; self.ao_status(s)
        while True:
            try:
                web = web or ChatWeb()
                if time.time() - busca_t > (300 if lives else PROCURA):
                    busca_t = time.time()
                    for v in web.lives():
                        if v not in lives:
                            cont, ms = web.abrir(v)
                            if cont:
                                lives[v] = cont
                                print(f">>> Live encontrada: chat do YouTube sem API ({len(lives)}).", flush=True)
                                self._novas_da_pagina(ms, vistos, self.ultima_t)
                if not lives:
                    falhas = 0; status("sem live no ar"); dormir(10); continue
                espera = 5.0
                for v in list(lives):
                    prox, e, ms = web.ler(lives[v])
                    self._novas_da_pagina(ms, vistos)
                    espera = min(espera, max(2.0, e))
                    if prox:
                        lives[v] = prox
                    else:
                        del lives[v]; busca_t = 0.0        # acabou ou a página expirou: procura de novo já
                if lives and time.time() - espect_t >= ESPECTADORES_CADA:
                    espect_t = time.time(); ns = [web.assistindo(v) for v in lives]
                    ESPECTADORES.write_text(json.dumps({"n": sum(n or 0 for n in ns), "t": time.time(), "video": next(iter(lives))}), encoding="utf-8")
                falhas = 0
                status("💬 chat ligado (sem API)" + (f" ({len(lives)} lives)" if len(lives) > 1 else "")) if lives else None
                dormir(espera)
            except Bloqueado as e:
                print(f"⚠️ YouTube pediu para parar ({e}). Não insisto: reserva por 30 min.", flush=True)
                status("chat: a página do YouTube bloqueou; usando a reserva"); return 1800
            except Exception as e:                         # rede caiu ou o YouTube mudou a página
                falhas += 1; web = None; lives.clear(); busca_t = 0.0
                print(f"⚠️ Chat do YouTube sem API, falha {falhas}/4: {type(e).__name__}: {str(e)[:100]}", flush=True)
                if falhas >= 4:
                    status("chat: a leitura sem API falhou; usando a reserva"); return 600
                dormir(5 * falhas)

    def _novas_da_pagina(self, ms, vistos, desde=0.0):
        novas = [m for m in ms if m["id"] not in vistos and m["t"] > desde]
        for m in ms:
            vistos[m["id"]] = 1
        while len(vistos) > 3000:
            vistos.pop(next(iter(vistos)))
        self._entregar(novas)

    def _consultar_api(self, ate=None, desde=None):
        """Reserva. ate = quando devolver a vez à página; desde = entrega também o que chegou depois dessa hora."""
        ate = ate or float("inf")
        try:
            from google.oauth2.credentials import Credentials
            from google.auth.transport.requests import Request
            from googleapiclient.discovery import build
            from googleapiclient.errors import HttpError
            token = AQUI / "config" / "token.json"
            creds = Credentials.from_authorized_user_file(str(token))
            if not creds.valid and creds.refresh_token:
                creds.refresh(Request())
                token.write_text(creds.to_json(), encoding="utf-8")
            if not creds.valid:
                raise RuntimeError("login expirado")
            yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
        except Exception as e:
            self.ao_status("chat: precisa autorizar (scripts\\auth_youtube.py)")
            print(f"⚠️ Chat do YouTube desligado: {str(e)[:120]}", flush=True)
            time.sleep(60)                # 19/11: tenta de novo; depois de autorizar, volta sem reiniciar a Rita
            return self._consultar_api(ate, desde) if time.time() < ate else None
        # 22/12 (Bruno: "chat dos verticais do youtube nao aparece"): a live tem DUAS transmissões no YouTube
        # (horizontal e vertical), cada uma com seu chat. Antes só a primeira era lida. Agora lê todas, uma por vez
        # (rodízio): a cota continua a mesma (1 consulta a cada INTERVALO), cada chat é visto a cada 2 × INTERVALO.
        if self.cota is None:
            from barramento_chat import CotaYouTube
            self.cota = CotaYouTube()
        cota, ultima_msg = self.cota, time.time()
        chats, vez, busca_t = [], 0, 0
        video_id, espect_t = None, 0
        while time.time() < ate:
            try:
                if cota.acabou():                 # teto do chat: o resto da cota é de publicar vídeo
                    self._espera_cota(cota, "o chat chegou no teto de cota de hoje", ate)
                    chats, video_id = [], None
                    continue
                if not chats or time.time() - busca_t > 300:      # procura lives novas a cada 5 min (1 unidade)
                    busca_t = time.time()
                    cota.gastar(1)
                    r = yt.liveBroadcasts().list(part="snippet", broadcastStatus="active",
                                                 broadcastType="all", maxResults=5).execute()
                    ja = {c["chat"] for c in chats}
                    for it in r.get("items", []):
                        cid = it.get("snippet", {}).get("liveChatId")
                        if cid and cid not in ja:
                            chats.append({"chat": cid, "video": it["id"], "pagina": None, "primeira": True})
                            print(f">>> Live encontrada: lendo o chat do YouTube ({len(chats)}).", flush=True)
                    if not chats:
                        self.ao_status("sem live no ar")
                        time.sleep(PROCURA)
                        continue
                    if video_id is None:
                        video_id, espect_t = chats[0]["video"], 0
                    self.ao_status("💬 chat ligado" + (f" ({len(chats)} lives)" if len(chats) > 1 else ""))
                c = self._escolhe(chats, vez)
                vez += 1
                chat_id = c["chat"]
                cota.gastar(cota.LEITURA, chat=True)
                r = yt.liveChatMessages().list(liveChatId=chat_id, part="snippet,authorDetails",
                                               pageToken=c["pagina"], maxResults=200).execute()
                c["pagina"] = r.get("nextPageToken")
                primeira = c["primeira"]
                novas = []
                for it in r.get("items", []):
                    sn, au = it.get("snippet", {}), it.get("authorDetails", {})
                    if au.get("isChatOwner"):
                        continue                  # mensagens do próprio Bruno
                    texto = (sn.get("displayMessage") or "").strip()
                    tipo = sn.get("type", "textMessageEvent")
                    if tipo == "newSponsorEvent" and not texto:
                        texto = "virou membro do canal"
                    if texto and (not primeira or (desde and _epoch(sn.get("publishedAt")) > desde)):   # histórico não conta
                        novas.append({"id": it["id"], "autor": au.get("displayName", "?"), "texto": texto[:300],
                                      "t": time.time(), "super": tipo == "superChatEvent", "tipo": tipo,
                                      "membro_novo": tipo == "newSponsorEvent",
                                      "moderador": bool(au.get("isChatModerator"))})
                c["primeira"] = False
                if video_id and time.time() - espect_t >= ESPECTADORES_CADA:
                    espect_t = time.time()
                    try:
                        cota.gastar(1)            # 22/12: horizontal + vertical numa consulta só (1 unidade)
                        ds = yt.videos().list(part="liveStreamingDetails", id=",".join(cc["video"] for cc in chats)).execute()["items"]
                        n = sum(int(d.get("liveStreamingDetails", {}).get("concurrentViewers", 0) or 0) for d in ds)
                        ESPECTADORES.write_text(json.dumps({"n": n, "t": time.time(), "video": video_id}),
                                                encoding="utf-8")
                    except Exception:
                        pass
                if novas:
                    ultima_msg = c["msg_t"] = time.time()
                    self._entregar(novas)
                time.sleep(max(r.get("pollingIntervalMillis", 5000) / 1000, cota.espera(time.time() - ultima_msg)))
            except HttpError as e:
                motivo = str(e)
                if "rateLimitExceeded" in motivo:             # rápido demais, não é o fim da cota
                    time.sleep(60)
                    continue
                if "quotaExceeded" in motivo:
                    # 22/12 (Bruno): antes desligava de vez e só voltava reabrindo a Rita. Agora espera a cota
                    # renovar (meia-noite do Pacífico = 08:00 em Lisboa no inverno).
                    self._espera_cota(cota, "a cota do YouTube acabou", ate)
                    chats, video_id = [], None
                    continue
                self.ao_status("chat: live acabou ou não encontrada")
                chats, video_id = [], None
                time.sleep(30)
            except Exception as e:
                if "invalid_grant" in str(e) or "RefreshError" in type(e).__name__:
                    # 19/11: o login expirou no meio da live (23:57) e o chat ficou cego 1h30 sem ninguém saber.
                    # Avisa UMA vez e fica relendo o token.json: quando o Bruno autorizar de novo, volta sozinho.
                    self.ao_status("chat: o login do YouTube expirou (rodar scripts\\auth_youtube.py)")
                    print("⚠️ Login do YouTube expirou: chat parado até autorizar de novo (scripts\\auth_youtube.py).",
                          flush=True)
                    while time.time() < ate:
                        time.sleep(60)
                        try:
                            creds = Credentials.from_authorized_user_file(str(token))
                            if not creds.valid and creds.refresh_token:
                                creds.refresh(Request())
                                token.write_text(creds.to_json(), encoding="utf-8")
                            if creds.valid:
                                yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
                                chats, video_id = [], None
                                print(">>> Login do YouTube renovado: chat de volta.", flush=True)
                                break
                        except Exception:
                            pass
                    continue
                print(f"⚠️ Chat do YouTube: {str(e)[:120]}", flush=True)
                time.sleep(15)
