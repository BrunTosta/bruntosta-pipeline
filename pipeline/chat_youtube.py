"""chat_youtube.py — lê o chat da live do YouTube (API oficial, login do pipeline) e entrega as mensagens novas (18/11).

Usado pela Rita + Gomes (coach_live.py) e pelo teleprompter. Para não gastar a cota do YouTube em dobro, só UM
programa consulta a API de cada vez (o "dono", trava na porta 47996): ele grava cada mensagem em
trabalho/youtube_chat/feed.jsonl e o outro programa só acompanha esse arquivo. Se o dono fechar, o outro assume.

Custo de cota: ~5 unidades por consulta do chat (a cada 10 s = ~1800/hora de live) e 1 unidade por minuto
procurando live quando não tem nenhuma no ar. A cota diária (10.000) é dividida com a publicação de vídeos.
Nunca abre o navegador: se o login expirou, só avisa (rodar scripts\\auth_youtube.py fora da live).
"""
import json, socket, threading, time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
FEED = AQUI / "trabalho" / "youtube_chat" / "feed.jsonl"
PORTA_DONO = 47996   # 47997 é a trava do teleprompter (não usar a mesma)
INTERVALO = 10       # segundos entre consultas do chat (cota!)
PROCURA = 60         # sem live no ar: procura de novo a cada 60 s
# 05/12 (Bruno: "1, 2 ou 5 pessoas assistindo e a Rita e o Gomes não sabem"): quantos assistem agora, a cada 60 s
# (videos.list = 1 unidade). O dono grava aqui; a Rita lê o arquivo (vale também para quem só acompanha o feed).
ESPECTADORES = AQUI / "trabalho" / "youtube_chat" / "espectadores.json"
ESPECTADORES_CADA = 30   # 08/12: era 60; quem chega é visto 2x mais rápido (~120 unidades/hora)


def ler_espectadores():
    """{"n": int, "t": epoch} ou None se velho (> 3 min) ou sem live."""
    try:
        d = json.loads(ESPECTADORES.read_text(encoding="utf-8"))
        return d if time.time() - float(d.get("t", 0)) < 180 else None
    except Exception:
        return None


class ChatYouTube:
    def __init__(self, ao_receber, ao_status=None):
        self.ao_receber = ao_receber              # recebe lista de {"id","autor","texto","t","super"}
        self.ao_status = ao_status or (lambda s: None)
        self._trava = None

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
                self._consultar_api()             # só volta se der erro permanente (cota, login)
                return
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

    def _gravar(self, msgs):
        try:
            FEED.parent.mkdir(parents=True, exist_ok=True)
            with open(FEED, "a", encoding="utf-8") as f:
                for m in msgs:
                    f.write(json.dumps(m, ensure_ascii=False) + "\n")
        except Exception:
            pass

    def _consultar_api(self):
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
            return self._consultar_api()
        try:                                      # feed novo a cada vez que alguém vira dono
            FEED.parent.mkdir(parents=True, exist_ok=True)
            FEED.write_text("", encoding="utf-8")
        except Exception:
            pass
        chat_id, pagina, primeira = None, None, True
        video_id, espect_t = None, 0
        while True:
            try:
                if not chat_id:
                    r = yt.liveBroadcasts().list(part="snippet", broadcastStatus="active",
                                                 broadcastType="all", maxResults=5).execute()
                    ativa = next((i for i in r.get("items", []) if i.get("snippet", {}).get("liveChatId")), None)
                    chat_id = ativa["snippet"]["liveChatId"] if ativa else None
                    video_id, espect_t = (ativa["id"] if ativa else None), 0
                    if not chat_id:
                        self.ao_status("sem live no ar")
                        time.sleep(PROCURA)
                        continue
                    pagina, primeira = None, True
                    self.ao_status("💬 chat ligado")
                    print(">>> Live encontrada: lendo o chat do YouTube.", flush=True)
                r = yt.liveChatMessages().list(liveChatId=chat_id, part="snippet,authorDetails",
                                               pageToken=pagina, maxResults=200).execute()
                pagina = r.get("nextPageToken")
                novas = []
                for it in r.get("items", []):
                    sn, au = it.get("snippet", {}), it.get("authorDetails", {})
                    if au.get("isChatOwner"):
                        continue                  # mensagens do próprio Bruno
                    texto = (sn.get("displayMessage") or "").strip()
                    tipo = sn.get("type", "textMessageEvent")
                    if tipo == "newSponsorEvent" and not texto:
                        texto = "virou membro do canal"
                    if texto and not primeira:    # o que já estava no chat quando abriu não conta
                        novas.append({"id": it["id"], "autor": au.get("displayName", "?"), "texto": texto[:300],
                                      "t": time.time(), "super": tipo == "superChatEvent", "tipo": tipo,
                                      "membro_novo": tipo == "newSponsorEvent",
                                      "moderador": bool(au.get("isChatModerator"))})
                primeira = False
                if video_id and time.time() - espect_t >= ESPECTADORES_CADA:
                    espect_t = time.time()
                    try:
                        d = yt.videos().list(part="liveStreamingDetails", id=video_id).execute()["items"][0]
                        n = int(d.get("liveStreamingDetails", {}).get("concurrentViewers", 0) or 0)
                        ESPECTADORES.write_text(json.dumps({"n": n, "t": time.time(), "video": video_id}),
                                                encoding="utf-8")
                    except Exception:
                        pass
                if novas:
                    self._gravar(novas)
                    self.ao_receber(novas)
                time.sleep(max(r.get("pollingIntervalMillis", 5000) / 1000, INTERVALO))
            except HttpError as e:
                motivo = str(e)
                if "quotaExceeded" in motivo or "rateLimitExceeded" in motivo:
                    self.ao_status("chat: cota do YouTube acabou por hoje")
                    print("⚠️ Cota do YouTube acabou: chat desligado até amanhã.", flush=True)
                    return
                self.ao_status("chat: live acabou ou não encontrada")
                chat_id = None
                time.sleep(30)
            except Exception as e:
                if "invalid_grant" in str(e) or "RefreshError" in type(e).__name__:
                    # 19/11: o login expirou no meio da live (23:57) e o chat ficou cego 1h30 sem ninguém saber.
                    # Avisa UMA vez e fica relendo o token.json: quando o Bruno autorizar de novo, volta sozinho.
                    self.ao_status("chat: o login do YouTube expirou (rodar scripts\\auth_youtube.py)")
                    print("⚠️ Login do YouTube expirou: chat parado até autorizar de novo (scripts\\auth_youtube.py).",
                          flush=True)
                    while True:
                        time.sleep(60)
                        try:
                            creds = Credentials.from_authorized_user_file(str(token))
                            if not creds.valid and creds.refresh_token:
                                creds.refresh(Request())
                                token.write_text(creds.to_json(), encoding="utf-8")
                            if creds.valid:
                                yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
                                chat_id = None
                                print(">>> Login do YouTube renovado: chat de volta.", flush=True)
                                break
                        except Exception:
                            pass
                    continue
                print(f"⚠️ Chat do YouTube: {str(e)[:120]}", flush=True)
                time.sleep(15)
