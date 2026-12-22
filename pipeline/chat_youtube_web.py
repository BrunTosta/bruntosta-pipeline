"""Chat da live do YouTube SEM API, sem chave, sem login e sem cota (22/12, pedido do Bruno).

Abre a mesma página pública do chat que qualquer espectador (e o OBS) abre, youtube.com/live_chat, e segue as
atualizações que essa página pede. É interface interna do YouTube, não documentada: pode mudar sem aviso.
  Falhou o formato -> FormatoMudou. Pediram para parar (403/429/captcha) -> Bloqueado: não insiste nem disfarça.
Quem decide a reserva (API oficial com teto) é chat_youtube.py. COACH_YT_VIDEO=id1,id2 força a live (ex.: não listada).

  python chat_youtube_web.py [video_id]    teste: mostra o chat por 40 s"""
import json, os, re, sys, time
import requests

CANAL = os.environ.get("COACH_YT_CANAL", "@BrunTosta")
BASE = "https://www.youtube.com"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"


class FormatoMudou(Exception): pass
class Bloqueado(Exception): pass


def acha(o, chave):
    """Todos os valores de `chave`, em qualquer profundidade: aguenta o YouTube mudar o caminho de lugar."""
    pilha = [o]
    while pilha:
        x = pilha.pop()
        if isinstance(x, dict):
            if chave in x:
                yield x[chave]
            pilha.extend(reversed([v for k, v in x.items() if k != chave]))
        elif isinstance(x, list):
            pilha.extend(reversed(x))


def _texto(t):
    if not t:
        return ""
    if "simpleText" in t:
        return t["simpleText"]
    s = ""
    for r in t.get("runs", []):
        e = r.get("emoji")
        s += r.get("text", "") if not e else (e.get("emojiId", "") if not e.get("isCustomEmoji") else (e.get("shortcuts") or [""])[0])
    return s


TIPOS = {"liveChatTextMessageRenderer": "textMessageEvent", "liveChatPaidMessageRenderer": "superChatEvent",
         "liveChatPaidStickerRenderer": "superStickerEvent", "liveChatMembershipItemRenderer": "newSponsorEvent",
         "liveChatSponsorshipsGiftPurchaseAnnouncementRenderer": "membershipGiftingEvent"}


def mensagem(item):
    """item da página -> mensagem no formato da Rita, ou None (dono do canal, aviso do sistema, item desconhecido)."""
    nome = next(iter(item), None); r = item.get(nome) or {}
    if nome not in TIPOS or not r.get("id"):
        return None
    if nome.startswith("liveChatSponsorships"):
        r = {**r, **(next(acha(r, "liveChatSponsorshipsHeaderRenderer"), {}))}
    selos = set(acha(r.get("authorBadges") or [], "iconType"))
    if "OWNER" in selos:
        return None
    tipo = TIPOS[nome]; texto = _texto(r.get("message")).strip(); valor = _texto(r.get("purchaseAmountText"))
    if tipo in ("superChatEvent", "superStickerEvent"):
        texto = f"mandou {valor} de Super Chat" + (f": {texto}" if texto else "")
    elif tipo == "newSponsorEvent":
        texto = texto or "virou membro do canal"
    elif tipo == "membershipGiftingEvent":
        texto = _texto(r.get("primaryText")) or "deu assinaturas de presente"
    if not texto:
        return None
    return {"id": r["id"], "autor": _texto(r.get("authorName")) or "?", "texto": texto[:300],
            "t": int(r.get("timestampUsec") or time.time() * 1e6) / 1e6, "super": tipo.startswith("super"), "tipo": tipo,
            "membro_novo": tipo == "newSponsorEvent", "moderador": "MODERATOR" in selos}


class ChatWeb:
    def __init__(self, sessao=None):
        self.s = sessao or requests.Session()
        self.s.headers.update({"User-Agent": UA, "Accept-Language": "pt-BR,pt;q=0.9"})
        self.s.cookies.set("SOCS", "CAI", domain=".youtube.com")     # aviso de cookies: recusar tudo
        self.versao = None

    def _confere(self, r):
        if r.status_code in (403, 429) or "/sorry/" in r.url or "consent.youtube" in r.url:
            raise Bloqueado(f"HTTP {r.status_code} em {r.url[:60]}")
        r.raise_for_status()
        return r

    def _pagina(self, caminho):
        h = self._confere(self.s.get(BASE + caminho, timeout=20)).text
        m = re.search(r'(?:var ytInitialData|window\["ytInitialData"\]) = (\{)', h)
        v = re.search(r'"INNERTUBE_CLIENT_VERSION":"([^"]+)"', h)
        if not m or not v:
            raise FormatoMudou(f"página {caminho[:30]} sem os dados esperados")
        self.versao = v.group(1)
        return json.JSONDecoder().raw_decode(h[m.start(1):])[0]

    def _post(self, metodo, corpo):
        corpo["context"] = {"client": {"clientName": "WEB", "clientVersion": self.versao, "hl": "pt", "gl": "BR"}}
        return self._confere(self.s.post(f"{BASE}/youtubei/v1/{metodo}?prettyPrint=false", json=corpo, timeout=20)).json()

    def lives(self):
        """ids das lives públicas no ar (horizontal e vertical). Lista vazia = nada no ar."""
        if os.environ.get("COACH_YT_VIDEO"):
            return [x.strip() for x in os.environ["COACH_YT_VIDEO"].split(",") if x.strip()]
        d = self._pagina(f"/{CANAL}/streams"); itens = list(acha(d, "lockupViewModel")) + list(acha(d, "videoRenderer"))
        if not itens:
            raise FormatoMudou("lista de lives do canal vazia")
        ids = [x.get("contentId") or x.get("videoId") for x in itens if re.search(r'_STYLE_LIVE"|"style": "LIVE"', json.dumps(x))]
        return [i for i in dict.fromkeys(ids) if i and self.assistindo(i) is not None][:4]

    def assistindo(self, video):
        """Quantos assistem agora; None = essa live não está no ar."""
        v = next(acha(self._post("updated_metadata", {"videoId": video}), "videoViewCountRenderer"), None)
        return int(re.sub(r"\D", "", str(v.get("originalViewCount") or "")) or 0) if v and v.get("isLive") else None

    def abrir(self, video):
        """(continuação, mensagens que já estavam na tela)"""
        d = self._pagina(f"/live_chat?is_popout=1&v={video}"); lc = next(acha(d, "liveChatRenderer"), None)
        if lc is None:
            return None, []                      # chat desligado ou live encerrada
        opcoes = next(acha(lc.get("header") or {}, "subMenuItems"), None) or []
        # a 1.ª opção é "Principais mensagens" (esconde algumas); a última é o chat inteiro
        cont = next(acha(opcoes[-1:], "continuation"), None)
        cont = cont if isinstance(cont, str) else next((c for c in acha(opcoes[-1:], "continuation") if isinstance(c, str)), None)
        cont = cont or self._continua(lc)[0]
        return cont, self._mensagens(lc.get("actions") or [])

    @staticmethod
    def _continua(lc):
        for c in lc.get("continuations") or []:
            v = next(iter(c.values()))
            if v.get("continuation"):
                return v["continuation"], int(v.get("timeoutMs") or 5000) / 1000
        return None, 5.0

    @staticmethod
    def _mensagens(acoes):
        return [m for m in (mensagem(a["addChatItemAction"].get("item") or {}) for a in acoes if "addChatItemAction" in a) if m]

    def ler(self, cont):
        """(próxima continuação ou None se a live acabou, espera sugerida, mensagens)"""
        d = self._post("live_chat/get_live_chat", {"continuation": cont})
        if "responseContext" not in d:
            raise FormatoMudou("resposta do chat irreconhecível")
        lc = (d.get("continuationContents") or {}).get("liveChatContinuation")
        if not lc:
            return None, 5.0, []
        prox, espera = self._continua(lc)
        return prox, espera, self._mensagens(lc.get("actions") or [])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    c = ChatWeb(); ids = sys.argv[1:2] or c.lives(); print("lives no ar:", ids)
    if ids:
        c.versao or c._pagina(f"/live_chat?is_popout=1&v={ids[0]}")
        print("assistindo:", c.assistindo(ids[0])); cont, ms = c.abrir(ids[0]); fim = time.time() + 40; print("histórico:", len(ms))
        while cont and time.time() < fim:
            cont, esp, ms = c.ler(cont)
            for m in ms: print(f"  {time.strftime('%H:%M:%S', time.localtime(m['t']))} (+{time.time()-m['t']:.1f}s) {m['tipo'][:10]} {len(m['texto'])} letras")
            time.sleep(min(esp, 5))
