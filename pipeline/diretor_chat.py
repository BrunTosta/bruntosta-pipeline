"""DIRETOR DE INTERAÇÃO INVISÍVEL (22/11, Bruno): coordena o chat da live entre Rita e Gomes, sem voz própria.

Problema que resolve (auditoria da live de 22/11, 00:07–01:10): 11 de 26 mensagens do chat que pediam resposta
geraram texto que NUNCA tocou — a fala do Bruno no microfone interrompia a Rita (Gemini Live corta a geração), ou
o Gomes desistia porque o Bruno estava falando. A mensagem já tinha sido marcada como "respondida" no envio, não
havia segunda tentativa nem registro, e a outra IA só recebia "só para você saber". Quando o Bruno repetia a
pergunta em voz alta, funcionava porque a voz dele é a entrada principal da Rita.

O que este módulo faz (lógica pura, testável sem áudio nem rede):
  - registro de cada mensagem: recebida → enviada (para quem) → tocou | cortada → nova tentativa | perdida | expirada;
  - nova tentativa quando a resposta não chegou a tocar (até MAX_TENTATIVAS), de preferência pela OUTRA IA quando
    o espectador não escolheu ninguém, e só depois de o Bruno parar de falar (o coach já espera o chão livre);
  - agrupa rajadas do mesmo autor (25 s) e mensagens iguais de pessoas diferentes;
  - percebe quando o Bruno LEU a mensagem em voz alta (a resposta da Rita a ele conta como resposta ao espectador);
  - "respondida" só quando o áudio tocou (antes era no envio);
  - nada some em silêncio: tudo que sai da fila gera evento com motivo; métricas para comparar lives.
Desligar: setx COACH_LIVE_DIRETOR 0 (volta ao comportamento de antes).
"""
import re
import time
import unicodedata

MAX_TENTATIVAS = 1          # 22/12 (Bruno: "entra num loop perguntando sem parar"): fala cortada não volta; o momento passou
MAX_PRESENTE = 3            # 22/12 (Bruno: "agradecer é o principal objetivo dela"): presente cortado volta até ser dito
ESPERA_NOVA = 3.0           # segundos depois do corte antes de poder tentar de novo (o coach ainda exige silêncio)
RAJADA_S = 25               # mensagens seguidas do mesmo autor dentro disto viram uma só
EM_CURSO_MAX = 45           # resposta que não voltou em 45 s = falhou ("pedido velho" no Gomes, turno perdido)
LIDA_JANELA = 30            # o Bruno leu a mensagem em voz alta: a resposta da Rita até 30 s depois vale


def eh_presente(m):
    """Presente do TikTok ou super chat: alguém gastou dinheiro com o canal. Nunca se perde nem vira comentário comum."""
    return bool(m.get("super") or m.get("tipo") == "presente")


def _norm(t):
    t = unicodedata.normalize("NFD", (t or "").lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.findall(r"[a-z0-9]+", t)


def parecido(a, b, minimo=0.6):
    """Fração das palavras (≥3 letras) da mensagem do chat `b` que aparecem na fala `a`."""
    pb = {w for w in _norm(b) if len(w) >= 3}
    if len(pb) < 2:
        return False
    pa = set(_norm(a))
    return len(pb & pa) / len(pb) >= minimo


class DiretorChat:
    def __init__(self, evento=None, marcar=None, agora=time.time):
        self.evento = evento or (lambda *a, **k: None)
        self.marcar = marcar or (lambda _id: None)     # grava "respondida" (o resumo do chat usa isso)
        self.agora = agora
        self.em_curso = {}                             # quem -> {"m": msg, "t": quando}
        self.metricas = {"recebidas": 0, "enviadas": 0, "tocaram": 0, "novas_tentativas": 0, "perdidas": 0,
                         "expiradas": 0, "lidas_pelo_bruno": 0, "agrupadas": 0, "espera_total_s": 0.0}

    # ---------- entrada ----------
    def chegou(self, m):
        self.metricas["recebidas"] += 1
        self.evento("chat_recebido", id=m.get("id"), autor=m.get("autor"), texto=(m.get("texto") or "")[:200],
                    origem=m.get("origem", "youtube"))

    def agrupar(self, fila):
        """Junta rajada do mesmo autor (ex.: 'apoiando os mais MF*' + 'apoiando os') e textos iguais de várias pessoas.
        Comandos (!) e mensagens já em nova tentativa não se misturam."""
        saida = []
        for m in fila:
            if (m.get("texto") or "").startswith("!") or m.get("retry"):
                saida.append(m)
                continue
            alvo = next((x for x in reversed(saida) if not x.get("retry") and not x["texto"].startswith("!")
                         and x["autor"] == m["autor"] and eh_presente(x) == eh_presente(m) and abs(m["t"] - x.get("t_ultimo", x["t"])) <= RAJADA_S), None)
            if alvo:
                if _norm(m["texto"]) and set(_norm(m["texto"])) <= set(_norm(alvo["texto"])):
                    pass                                   # repetição/pedaço do que já veio: só absorve
                else:
                    alvo["texto"] = f"{alvo['texto']} / {m['texto']}"
                alvo.setdefault("ids", [alvo["id"]]).append(m["id"])
                alvo["t_ultimo"] = m["t"]
                self.metricas["agrupadas"] += 1
                self.evento("chat_agrupado", autor=m["autor"], texto=m["texto"][:120], com=alvo["id"])
                continue
            igual = next((x for x in saida if not x.get("retry") and _norm(x["texto"]) == _norm(m["texto"])
                          and x["autor"] != m["autor"]), None)
            if igual and len(_norm(m["texto"])) >= 1:
                igual.setdefault("outros", []).append(m.get("nome") or m["autor"])
                igual.setdefault("ids", [igual["id"]]).append(m["id"])
                self.metricas["agrupadas"] += 1
                self.evento("chat_agrupado", autor=m["autor"], texto=m["texto"][:120], com=igual["id"])
                continue
            saida.append(m)
        return saida

    # ---------- escolha ----------
    @staticmethod
    def pronta(m, agora):
        """Pode ser escolhida agora? (nova tentativa espera um pouco; mensagem que o Bruno acabou de ler espera a Rita)"""
        if m.get("retry") and agora < m.get("t_retry", 0):
            return False
        if m.get("lida_pelo_bruno") and agora - m["lida_pelo_bruno"] < LIDA_JANELA:
            return False
        return True

    @staticmethod
    def quem_responde(m, chamado, proximo):
        """O espectador escolheu → é dele. Nova tentativa sem escolha → a OUTRA IA (a Rita ouve o microfone e é
        cortada pela voz do Bruno; o Gomes não ouve). Senão, o rodízio de sempre."""
        if chamado in ("gomes", "rita"):
            return "gomes" if chamado == "gomes" else "rito"
        if m.get("evitar") in ("rito", "gomes"):
            return "gomes" if m["evitar"] == "rito" else "rito"
        return proximo

    # ---------- ciclo de vida ----------
    def despachado(self, m, quem):
        self.em_curso[quem] = {"m": m, "t": self.agora()}
        self.metricas["enviadas"] += 1
        self.evento("chat_enviado", id=m.get("id"), para=quem, tentativa=m.get("retry", 0) + 1,
                    autor=m.get("autor"))

    def _ids(self, m):
        return m.get("ids") or [m.get("id")]

    def resultado(self, quem, tocou, motivo="", texto=""):
        """Chamado quando a IA terminou o turno. Devolve a mensagem para NOVA TENTATIVA (ou None)."""
        cur = self.em_curso.pop(quem, None)
        if not cur:
            return None
        m, agora = cur["m"], self.agora()
        if tocou:
            self.metricas["tocaram"] += 1
            self.metricas["espera_total_s"] += max(0.0, agora - m["t"])
            for i in self._ids(m):
                self.marcar(i)
            self.evento("chat_respondido", id=m.get("id"), ids=self._ids(m), por=quem, autor=m.get("autor"),
                        pergunta=m.get("texto", "")[:200], resposta=(texto or "")[:300],
                        espera_s=round(agora - m["t"], 1), tentativa=m.get("retry", 0) + 1)
            return None
        n = m.get("retry", 0) + 1
        if n >= (MAX_PRESENTE if eh_presente(m) else MAX_TENTATIVAS):
            self.metricas["perdidas"] += 1
            self.evento("chat_perdido", id=m.get("id"), ids=self._ids(m), autor=m.get("autor"), texto=m.get("texto", "")[:200],
                        motivo=motivo or "sem resposta", tentativas=n)
            return None
        self.metricas["novas_tentativas"] += 1
        novo = {**m, "retry": n, "t_retry": agora + ESPERA_NOVA, "evitar": quem, "cortado_por": motivo or "sem resposta",
                "fala_cortada": (texto or "")[:200]}
        self.evento("chat_nova_tentativa", id=m.get("id"), quem_falhou=quem, motivo=motivo or "sem resposta",
                    tentativa=n + 1)
        return novo

    def vencidos(self):
        """Pedidos que nunca voltaram (turno perdido, 'pedido velho' no Gomes): contam como falha."""
        agora, voltar = self.agora(), []
        for quem, cur in list(self.em_curso.items()):
            if agora - cur["t"] > EM_CURSO_MAX:
                r = self.resultado(quem, False, "sem resposta em 45 s")
                if r:
                    voltar.append(r)
        return voltar

    def expirou(self, m, motivo):
        self.metricas["expiradas"] += 1
        self.evento("chat_expirado", id=m.get("id"), autor=m.get("autor"), texto=(m.get("texto") or "")[:200],
                    motivo=motivo, idade_s=round(self.agora() - m["t"]))

    def bruno_leu(self, fala_bruno, fila):
        """O Bruno leu uma mensagem da fila em voz alta? Marca (a Rita vai responder a ele)."""
        achadas = []
        for m in fila:
            if not m.get("lida_pelo_bruno") and not eh_presente(m) and not m["texto"].startswith("!") and parecido(fala_bruno, m["texto"]):
                m["lida_pelo_bruno"] = self.agora()
                achadas.append(m)
                self.metricas["lidas_pelo_bruno"] += 1
                self.evento("chat_lido_pelo_bruno", id=m.get("id"), autor=m.get("autor"), texto=m["texto"][:200])
        return achadas

    def rita_respondeu_bruno(self, fila, texto):
        """A Rita respondeu (tocou) a uma fala do Bruno: as mensagens que ele leu há pouco contam como respondidas."""
        agora, feitas = self.agora(), []
        for m in fila:
            if m.get("lida_pelo_bruno") and agora - m["lida_pelo_bruno"] < LIDA_JANELA:
                feitas.append(m)
                self.metricas["tocaram"] += 1
                self.metricas["espera_total_s"] += max(0.0, agora - m["t"])
                for i in self._ids(m):
                    self.marcar(i)
                self.evento("chat_respondido", id=m.get("id"), por="rito (o Bruno leu)", autor=m.get("autor"),
                            pergunta=m["texto"][:200], resposta=(texto or "")[:300], espera_s=round(agora - m["t"], 1),
                            tentativa=1)
        return feitas

    def resumo(self):
        mt = dict(self.metricas)
        mt["espera_media_s"] = round(mt["espera_total_s"] / mt["tocaram"], 1) if mt["tocaram"] else None
        mt.pop("espera_total_s")
        return mt


def prompt_nova_tentativa(m):
    """Instrução para a nova tentativa: responder direto, sem desculpa nem 'como eu ia dizendo'."""
    return (" Essa mensagem já tinha começado a ser respondida, mas a fala foi cortada (o Bruno falou por cima) e o "
            "espectador ficou sem resposta. Responda agora, direto ao ponto, citando o nome; não peça desculpa e não "
            "diga 'como eu ia dizendo'.")
