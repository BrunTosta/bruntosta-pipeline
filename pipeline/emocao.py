"""emocao.py — termômetro de emoção da Rita e do Gomes (24/11).

Por que existe: o Bruno achou a voz deles "muito sem emoção, sem entonação". Antes só os lances narrados levavam
um nível de emoção (1 a 5); as conversas e respostas iam sem direção nenhuma e saíam no tom neutro do modelo.

Como funciona:
- ENERGIA (1 a 5) sobe com o que acontece de verdade: kill/multikill/objetivo nosso, lance grande do inimigo,
  o Bruno falando animado ("que isso", "caraca", "vai vai"), jogo ficando tarde e apertado. Volta devagar para a
  base quando nada acontece (meia-vida de 90 s): emoção sobe rápido e esfria devagar, como gente.
- HUMOR (eufórico, indignado, tenso, zoeira, contagiado, de boa) vem do último acontecimento forte.
- A BASE vai subindo ao longo da live (cada partida jogada +0,15, até +0,6): no começo eles são mais contidos e
  vão se soltando, como amigos que esquentam na resenha.
- direcao(quem) devolve a instrução de VOZ que vai junto de cada pedido; mudou() diz quando avisar os dois.

Nada aqui fala nem toca som: só calcula. Teste: .venv\\Scripts\\python.exe emocao.py
"""
import re
import time

MEIA_VIDA = 90.0

EMPOLGADO = re.compile(r"\b(que isso|caraca|caramba|nossa|meu deus|vai vai|vamo+|bora+|toma+|isso+ ?a[ií]|"
                       r"q?ue jogada|absurdo|insano|olha isso|uhu+|a+h+|e+ita|rapaz|mds)\b", re.I)
FRUSTRADO = re.compile(r"\b(troll|ferrou|me ferrou|que [oó]dio|aff|putz|n[ãa]o acredito|lixo|horr[ií]vel|"
                       r"entregou|de novo n[ãa]o|pqp|velho\b)", re.I)

VOZ = {
    1: "voz baixa e próxima, quase no ouvido, pausada",
    2: "conversa animada, sorriso na voz, entonação que sobe e desce",
    # 02/12 (Bruno: "não gosto deles muito dramáticos nem histéricos, não combina com LoL"): teto é conversa animada
    3: "um pouco mais rápido e interessado, interjeição natural se vier (\"opa\", \"boa\")",
    4: "animado de verdade, risada fácil, sem gritar",
    5: "comemorando com vontade, frase curta e risada, ainda sem grito nem vogal alongada",
}
HUMOR = {
    "eufórico": "comemorando de verdade",
    "indignado": "incomodado com o lance, ironia leve, sem drama",
    "tenso": "tensão de jogo apertado, atenção total",
    "zoeira": "rindo da desgraça, leve, sem enterrar o jogo",
    "contagiado": "contagiado pela empolgação do Bruno: suba junto com ele",
    "chateado": "chateado junto com ele, solidário, sem sermão",
    "de boa": "relaxado, papo de amigo",
}


class Termometro:
    def __init__(self, agora=None):
        self.t = agora or time.time()
        self.partidas = 0
        self.base = 2.2
        self.nivel = self.base
        self.humor = "de boa"
        self.humor_ate = 0.0
        self.enviado = None          # (nível inteiro, humor) já avisado
        self.enviado_em = 0.0

    # ---------- entrada ----------
    def _decair(self, agora):
        dt = max(0.0, agora - self.t)
        self.t = agora
        self.nivel = self.base + (self.nivel - self.base) * 0.5 ** (dt / MEIA_VIDA)
        if agora > self.humor_ate:
            self.humor = "de boa"

    def _subir(self, alvo, humor, agora, segura=60):
        self._decair(agora)
        self.nivel = min(5.0, max(self.nivel, alvo) if alvo >= self.nivel else self.nivel + 0.2)
        self.humor, self.humor_ate = humor, agora + segura

    def evento_jogo(self, imp, txt, emo, agora=None):
        """txt/emo vêm do partida.py (emo 1 a 5 já é a gravidade oficial do lance)."""
        agora = agora or time.time()
        t = txt or ""
        if not imp or imp < 25:
            return
        # frases do partida.py: "VOCÊ pegou a kill…", "VOCÊ fez um TRIPLE KILL!", "Nosso time pegou o BARÃO.",
        # "Time inimigo pegou o Dragão…", "O time inimigo derrubou … do NOSSO time.", "Seu aliado X morreu…"
        contra = bool(re.search(r"VOCÊ morreu|Time inimigo (pegou|derrubou)|O time inimigo derrubou|Levamos ACE|"
                                r"DERROTA|Seu aliado \S+ morreu", t))
        nosso = not contra and bool(re.search(r"VOCÊ (pegou|derrubou|fez|deu a assist)|Seu aliado \S+ pegou a kill|"
                                              r"Nosso time (pegou|derrubou)|ACE do nosso|VIT[ÓO]RIA", t))
        if nosso:
            self._subir(min(5.0, 2.5 + emo * 0.5), "eufórico", agora)
        elif contra:
            self._subir(min(4.0, 2.0 + emo * 0.6 + (0.8 if imp >= 55 else 0)), "indignado", agora)
        else:
            self._subir(2.5 + emo * 0.3, "tenso", agora, segura=30)

    def fala_bruno(self, texto, agora=None):
        agora = agora or time.time()
        t = texto or ""
        if EMPOLGADO.search(t) or t.count("!") >= 2:
            self._subir(min(5.0, self.nivel + 0.8), "contagiado", agora, segura=45)
        elif FRUSTRADO.search(t):
            self._subir(self.nivel + 0.3, "chateado", agora, segura=45)

    def partida(self, gt, nosso, deles, agora=None):
        """Chamar a cada tick: jogo tardio e apertado aquece a base; levando surra vira zoeira."""
        agora = agora or time.time()
        self._decair(agora)
        extra = min(0.6, (gt or 0) / 1500 * 0.6)                  # até +0,6 aos 25 min
        if nosso + deles >= 10 and abs(nosso - deles) <= 4:
            extra += 0.3                                           # jogo apertado
        self.base = min(3.4, 2.2 + min(0.6, self.partidas * 0.15) + extra)
        if deles - nosso >= 12 and self.humor == "de boa":
            self.humor, self.humor_ate = "zoeira", agora + 120

    def fim_partida(self, venceu, agora=None):
        agora = agora or time.time()
        self.partidas += 1
        self._subir(4.0 if venceu else 2.6, "eufórico" if venceu else "chateado", agora, segura=90)

    # ---------- saída ----------
    def inteiro(self, agora=None):
        self._decair(agora or time.time())
        return max(1, min(5, int(round(self.nivel))))

    def direcao(self, quem="rita", agora=None):
        n = self.inteiro(agora)
        jeito = ("Rita: coach esperta, a emoção aparece na entonação e no ritmo" if quem == "rita" else
                 "Gomes: torcedor, exagera um pouco mais que a Rita")
        return (f"(VOZ AGORA, não leia isto: energia {n}/5, {VOZ[n]}; humor: {HUMOR[self.humor]}. {jeito}. "
                "Varie a entonação dentro da frase; nada de leitura monótona.)")

    def mudou(self, agora=None, intervalo=20.0):
        """True quando o nível inteiro ou o humor mudou desde o último aviso (no máximo 1 aviso a cada 20 s)."""
        agora = agora or time.time()
        atual = (self.inteiro(agora), self.humor)
        if atual != self.enviado and agora - self.enviado_em >= intervalo:
            self.enviado, self.enviado_em = atual, agora
            return True
        return False


if __name__ == "__main__":
    t0 = 1000.0
    T = Termometro(t0)
    print("começo:", T.inteiro(t0), T.humor)
    T.partida(600, 3, 2, t0 + 600)
    T.evento_jogo(40, "VOCÊ pegou a kill no Yasuo.", 3, t0 + 601)
    print("kill:", T.inteiro(t0 + 601), T.humor, "|", T.direcao("gomes", t0 + 601))
    T.fala_bruno("caraca que isso mano", t0 + 610)
    print("Bruno empolgado:", T.inteiro(t0 + 610), T.humor)
    print("3 min depois:", T.inteiro(t0 + 790), T.humor)
    T.evento_jogo(60, "Time inimigo pegou o BARÃO.", 2, t0 + 800)
    print("Barão deles:", T.inteiro(t0 + 800), T.humor)
    T.fim_partida(False, t0 + 1500)
    T.partida(0, 0, 0, t0 + 1800)
    print("próxima partida (base):", round(T.base, 2), T.inteiro(t0 + 1800))
