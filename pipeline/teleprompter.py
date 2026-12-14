"""teleprompter.py — sugestões na tela do que falar durante a gravação ou a live (pedido do Bruno, 11/11).

Ideia: o Bruno não fica muito tempo calado nem "falando nada com nada". Uma janela pequena, sempre por cima,
mostra UMA frase curta que ele pode dizer agora. A IA não fala nada em voz: só escreve.

De onde vem a sugestão:
- da PAUTA do vídeo (config\\pauta_video.txt: o tema e os pontos que combinamos falar);
- do que ele já disse (microfone → Whisper, na placa de vídeo), para não repetir e marcar o que já foi falado;
- da partida, se estiver rodando (API oficial do LoL: campeões, itens, ouro, KDA — só a "foto", nada de narrar).

Quando aparece: quando ele fica calado alguns segundos (TELEPROMPTER_SILENCIO, padrão 10 s). Enquanto ele fala,
a frase fica apagada. Clique na janela (ou Espaço) = outra sugestão agora. Esc = fechar.

Abrir: "Iniciar teleprompter.bat". Chave: ANTHROPIC_API_KEY (definida pelo Bruno com setx, nunca no código).
A janela não aparece na gravação se o OBS usa "Captura de jogo" (só a "Captura de tela" pegaria ela).
"""
import json, os, queue, socket, sys, threading, time, winreg
from datetime import datetime
from pathlib import Path
import tkinter as tk

import numpy as np
import sounddevice as sd

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

LIVRE = len(sys.argv) > 1 and sys.argv[1].lower() == "livre"   # sem pauta: os assuntos saem só da conversa
# 21/11: sem argumento = AUTOMÁTICO (o tema sai da partida real: campeão + posição; sem partida, assuntos gerais e chat).
# Pauta fixa só se passar o arquivo:  teleprompter.py config\pauta_video.txt
AUTO = len(sys.argv) == 1 or sys.argv[1].lower() == "auto"
PAUTA = Path(sys.argv[1]) if len(sys.argv) > 1 and not LIVRE and not AUTO else AQUI / "config" / "pauta_video.txt"
TEMA_GERAL = "Live de League of Legends: conversa com o chat, opinião sobre o jogo e histórias do dia"
PONTOS_GERAIS = ["Perguntar pro chat de onde estão assistindo", "Perguntar qual campeão o chat quer ver na próxima",
                 "Opinião sobre a atualização atual do LoL", "Perguntar o elo e a rota da galera",
                 "Contar algo engraçado que aconteceu hoje", "Explicar o que a Rita e o Gomes fazem na live"]
POSICAO = {"TOP": "top", "JUNGLE": "caçador", "MIDDLE": "mid", "BOTTOM": "bot (atirador)", "UTILITY": "suporte"}
LOGS = AQUI / "trabalho" / "teleprompter"
JANELA_CFG = LOGS / "janela.json"
# 12/11: Haiku a pedido do Bruno (Opus ~US$ 1,70/h de live; Haiku ~US$ 0,05/h, frases parecidas no teste)
MODELO = os.environ.get("TELEPROMPTER_MODELO", "claude-haiku-5-5")
# 18/11 (Bruno: "não está tão inteligente"): eram 209 frases em 80 min. Agora menos e melhores.
SILENCIO = float(os.environ.get("TELEPROMPTER_SILENCIO", "18"))   # segundos calado até mostrar uma frase nova
RENOVAR = float(os.environ.get("TELEPROMPTER_RENOVAR", "60"))     # continua calado → outra frase a cada N s
CHECAR = float(os.environ.get("TELEPROMPTER_CHECAR", "45"))       # falando sem parar → confere repetição a cada N s
CHAT_INTERVALO = float(os.environ.get("TELEPROMPTER_CHAT_INTERVALO", "10"))  # lê o chat da live a cada N s (cota!)
CHAT_PROCURA = 60          # sem live no ar: procura de novo a cada 60 s
CHAT_VALIDADE = 300        # pendência do chat some sozinha depois de 5 min
LIMITE_US = float(os.environ.get("TELEPROMPTER_LIMITE_US", "0.50"))   # trava de gasto por sessão (US$)
# "plim" quando entra pergunta do chat. 18/11: desligado por padrão: os dois tons subindo pareciam o som do Windows de
# "dispositivo conectado/desconectado". Para religar: TELEPROMPTER_SOM=1
SOM = os.environ.get("TELEPROMPTER_SOM", "0") == "1"
WHISPER_MODELO = os.environ.get("TELEPROMPTER_WHISPER", "medium")
MIC_NOME = os.environ.get("COACH_MIC", "BlackShark")
SR = 16000
LIMIAR = 0.012          # volume que conta como "talvez fala" (o Whisper decide se é fala de verdade)

PAUTA_MODELO = """TEMA: Como buildar Veigar ADC (por que cada item, e quando trocar)
CAMPEAO: Veigar
- Apresentar o vídeo: o que eu vou ensinar hoje e por que Veigar ADC funciona
- Primeiro item e por quê
- Como o stack do Q muda a build
- Quando fechar Zhonya em vez de Rabadon
- Erro que eu mais vejo quem joga de Veigar cometer
- Chamar a tropa para comentar a build deles
"""


# ---------------- básico ----------------
def _chave(nome):
    if os.environ.get(nome):
        return os.environ[nome]
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            return winreg.QueryValueEx(k, nome)[0]
    except Exception:
        return ""


def ler_pauta():
    if LIVRE:
        return "", "", []
    if AUTO:
        return TEMA_GERAL, "", list(PONTOS_GERAIS)
    if not PAUTA.exists():
        PAUTA.parent.mkdir(parents=True, exist_ok=True)
        PAUTA.write_text(PAUTA_MODELO, encoding="utf-8")
        print(f">>> Criei uma pauta de exemplo em {PAUTA} (edite antes de gravar).", flush=True)
    tema, campeao, pontos = "", "", []
    for linha in PAUTA.read_text(encoding="utf-8-sig").splitlines():
        l = linha.strip()
        if not l or l.startswith("#"):
            continue
        if l.upper().startswith("TEMA:"):
            tema = l.split(":", 1)[1].strip()
        elif l.upper().startswith("CAMPEAO:") or l.upper().startswith("CAMPEÃO:"):
            campeao = l.split(":", 1)[1].strip()
        else:
            pontos.append(l.lstrip("-•* ").strip())
    return tema, campeao, pontos


_log_arq = None


def registrar(tipo, texto, **extra):
    global _log_arq
    if _log_arq is None:
        LOGS.mkdir(parents=True, exist_ok=True)
        _log_arq = open(LOGS / f"sessao_{datetime.now():%Y%m%d_%H%M}.jsonl", "a", encoding="utf-8")
    _log_arq.write(json.dumps({"hora": datetime.now().isoformat(timespec="seconds"), "tipo": tipo,
                               "texto": texto, **extra}, ensure_ascii=False) + "\n")
    _log_arq.flush()


def plim():
    """Som curtinho e baixo (dois tons) quando entra uma pendência do chat."""
    if not SOM:
        return
    def tocar():
        try:
            t = np.linspace(0, 0.09, int(24000 * 0.09), endpoint=False)
            env = np.exp(-t * 30)
            som = np.concatenate([np.sin(2 * np.pi * 880 * t) * env, np.sin(2 * np.pi * 1320 * t) * env]) * 0.12
            sd.play(som.astype(np.float32), 24000)
        except Exception:
            pass
    threading.Thread(target=tocar, daemon=True).start()


# ---------------- ouvido (microfone → Whisper) ----------------
_whisper = None


def carregar_whisper():
    global _whisper
    for sub in ("cublas", "cudnn", "cuda_nvrtc"):   # DLLs da NVIDIA instaladas por pip dentro do .venv
        for raiz in sys.path:
            pasta = Path(raiz) / "nvidia" / sub / "bin"
            if pasta.is_dir():
                try:
                    os.add_dll_directory(str(pasta))
                    os.environ["PATH"] = str(pasta) + os.pathsep + os.environ.get("PATH", "")
                except Exception:
                    pass
                break
    from faster_whisper import WhisperModel
    for dev, tipo, modelo in (("cuda", "float16", WHISPER_MODELO), ("cpu", "int8", "small")):
        try:
            _whisper = WhisperModel(modelo, device=dev, compute_type=tipo, cpu_threads=4)
            list(_whisper.transcribe((np.random.randn(16000) * 0.1).astype(np.float32), language="pt")[0])
            print(f">>> Ouvido: Whisper {modelo} no {'placa de vídeo' if dev == 'cuda' else 'processador'}", flush=True)
            return
        except Exception as e:
            print(f"⚠️ Whisper {modelo}/{dev} não deu ({str(e)[:80]}); tentando o próximo.", flush=True)
            _whisper = None


def transcrever(audio, dica):
    global _whisper
    try:
        segs, _ = _whisper.transcribe(audio, language="pt", beam_size=1, vad_filter=True,
                                      initial_prompt=dica, condition_on_previous_text=False)
        return " ".join(s.text.strip() for s in segs if s.no_speech_prob < 0.6).strip()
    except Exception as e:
        print(f"⚠️ Ouvido na placa falhou ({str(e)[:70]}); trocando para o processador.", flush=True)
        from faster_whisper import WhisperModel
        _whisper = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=4)
        return transcrever(audio, dica)


def coach_aberto() -> bool:
    """A Rita + Gomes está aberta? (trava do coach na porta 47998)"""
    s = socket.socket()
    try:
        s.bind(("127.0.0.1", 47998))
        return False
    except OSError:
        return True
    finally:
        s.close()


def escolher_mic():
    apis = sd.query_hostapis()
    achados = [(i, d) for i, d in enumerate(sd.query_devices())
               if d["max_input_channels"] > 0 and MIC_NOME.lower() in d["name"].lower()]
    achados.sort(key=lambda x: apis[x[1]["hostapi"]]["name"] != "MME")
    return (achados[0][0], achados[0][1]["name"]) if achados else (None, sd.query_devices(kind="input")["name"])


# ---------------- o teleprompter ----------------

def _geo_visivel(geo):
    """23/11: True se a barra de título da janela salva cai dentro de algum monitor ligado agora."""
    import re
    import ctypes
    from ctypes import wintypes
    m = re.match(r"(\d+)x(\d+)([+-]-?\d+)([+-]-?\d+)", geo)
    if not m:
        return False
    w, h, x, y = (int(v) for v in m.groups())
    r = wintypes.RECT(x + 40, y + 5, x + min(w, 300), y + min(h, 60))   # um pedaço do topo da janela
    if not ctypes.windll.user32.MonitorFromRect(ctypes.byref(r), 0):    # 0 = MONITOR_DEFAULTTONULL
        return False
    inf = ctypes.windll.user32.MonitorFromRect(ctypes.byref(r), 0)
    mi = (ctypes.c_long * 10)(); mi[0] = 40                          # MONITORINFO: cbSize, rcMonitor, rcWork, flags
    ctypes.windll.user32.GetMonitorInfoW(inf, ctypes.byref(mi))
    mx1, my1, mx2, my2 = mi[5], mi[6], mi[7], mi[8]                  # área útil (sem barra de tarefas)
    return x >= mx1 - 20 and y >= my1 - 20 and x + w <= mx2 + 20 and y + h <= my2 + 20


class Teleprompter:
    def __init__(self):
        self.tema, self.campeao, self.pontos = ler_pauta()
        self.campeao_pauta = self.campeao
        self.cobertos = set()
        self.dinamicos = set()          # índices de pontos que a IA criou durante a gravação
        self.assunto, self.leitura, self.motivo = "", "", ""
        self.alerta = False
        self.situacao, self.eventos = "", ""
        self.chat_novas = []             # mensagens do chat que ainda não passaram pela triagem
        self.pendentes = []              # perguntas do chat esperando o Bruno responder
        self.chat_status = "chat: ligando..."
        self.gasto = 0.0                 # US$ gastos com o Claude nesta sessão
        self.falas = []                  # (instante, texto) do que o Bruno disse
        self.sugestoes = []              # últimas frases mostradas
        self.atual = "Pode começar a falar. Quando você ficar calado, a sugestão aparece aqui."
        self.atual_t = 0.0
        self.pronta = None               # (texto, tipo, pedido_em) esperando a hora de aparecer
        self.pedindo = False
        self.forcar = False
        self.falando = False
        self.ultima_voz = time.time()
        self.inicio = time.time()
        self.status = "ligando..."
        self.jogo = ""
        self.trava = threading.Lock()
        self.fila_audio = queue.Queue()
        self.mic_id, self.mic_nome = escolher_mic()
        chave = _chave("BRUNTOSTA_CLAUDE_KEY") or _chave("ANTHROPIC_API_KEY")   # 18/11: nome próprio (ver coach_live)
        self.cliente = None
        if chave:
            import anthropic
            self.cliente = anthropic.Anthropic(api_key=chave, max_retries=1, timeout=25)

    PRECOS = {"haiku": (0.10, 0.50), "sonnet": (2.0, 10.0), "opus": (4.0, 20.0)}   # US$ por milhão de tokens

    def criar(self, **kw):
        """Chamada ao Claude, com trava de gasto por sessão (TELEPROMPTER_LIMITE_US, padrão US$ 0,50).
        O fallback de recusa do servidor só existe nos modelos grandes (Opus/Sonnet/Fable)."""
        if self.gasto >= LIMITE_US:
            self.status = f"limite de US$ {LIMITE_US:.2f} da sessão atingido"
            raise RuntimeError("limite de gasto da sessão atingido")
        if "haiku" in kw["model"]:
            r = self.cliente.messages.create(**kw)
        else:
            r = self.cliente.beta.messages.create(betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kw)
        ent, sai = next((v for k, v in self.PRECOS.items() if k in kw["model"]), (4.0, 20.0))
        self.gasto += r.usage.input_tokens / 1e6 * ent + r.usage.output_tokens / 1e6 * sai
        return r

    # --- microfone ---
    def _mic_cb(self, indata, frames, t, status):
        self.fila_audio.put(np.frombuffer(bytes(indata), dtype=np.int16).astype(np.float32) / 32768)

    def ouvir(self):
        """18/11: com a Rita + Gomes aberta, o teleprompter NÃO roda o Whisper (pesava a placa de vídeo e travava o
        jogo): usa o que a Rita já ouviu (trabalho/coach_lol/eventos). Sem a Rita, volta ao Whisper."""
        while True:
            if coach_aberto():
                self.status = "ouvindo pela Rita"
                self._ouvir_pela_rita()
            else:
                self._ouvir_whisper()          # volta quando a Rita abrir

    def _ouvir_pela_rita(self):
        pasta = AQUI / "trabalho" / "coach_lol" / "eventos"
        arq, f, viu_trio = None, None, False
        while coach_aberto():
            recentes = sorted(pasta.glob("eventos_*.jsonl"), key=lambda p: p.stat().st_mtime) if pasta.exists() else []
            if recentes and recentes[-1] != arq:          # a Rita reabriu: segue o arquivo novo
                arq = recentes[-1]
                f = open(arq, encoding="utf-8")
                f.seek(0, 2)
            linha = f.readline() if f else ""
            if not linha:
                time.sleep(0.5)
                continue
            try:
                e = json.loads(linha)
            except Exception:
                continue
            if e.get("tipo") != "microfone":
                continue
            viu_trio = viu_trio or "chamou" in e
            if viu_trio and "chamou" not in e:            # no trio a mesma fala aparece duas vezes
                continue
            texto = (e.get("texto") or "").strip()
            if len(texto) > 2:
                with self.trava:
                    self.falas.append((time.time(), texto))
                    self.ultima_voz = time.time()
                registrar("fala", texto)
                print(f"🗣️ {texto}", flush=True)

    def _ouvir_whisper(self):
        if _whisper is None:
            carregar_whisper()
        conferir_em = time.time() + 3
        dica = f"{self.campeao or 'campeão'}, kill, ult, flash, farm, gank, Barão, Dragão, Rita, Gomes, tropa, chat."
        buf, quieto, gravando = [], 0.0, False
        with sd.RawInputStream(samplerate=SR, channels=1, dtype="int16", blocksize=512,
                               device=self.mic_id, callback=self._mic_cb):
            self.status = "ouvindo"
            while True:
                bloco = self.fila_audio.get()
                if time.time() > conferir_em:        # 18/11: a Rita abriu? então para o Whisper e usa o que ela ouve
                    conferir_em = time.time() + 3
                    if coach_aberto():
                        return
                rms = float(np.sqrt(np.mean(bloco ** 2)))
                dur = len(bloco) / SR
                if rms > LIMIAR:
                    gravando, quieto = True, 0.0
                    self.falando = True
                elif gravando:
                    quieto += dur
                if gravando:
                    buf.append(bloco)
                total = sum(len(b) for b in buf) / SR
                if gravando and (quieto > 0.8 or total > 12):
                    audio = np.concatenate(buf)
                    buf, quieto, gravando = [], 0.0, False
                    self.falando = False
                    if total >= 0.5:
                        texto = transcrever(audio, dica)
                        if len(texto) > 2:
                            with self.trava:
                                self.falas.append((time.time(), texto))
                                self.ultima_voz = time.time()
                            registrar("fala", texto)
                            print(f"🗣️ {texto}", flush=True)

    # --- partida (só a foto: campeões, itens, ouro, KDA) ---
    def acompanhar_jogo(self):
        try:
            from partida import Partida
        except Exception:
            return
        p = Partida()
        p._auditar = lambda registro: None    # aqui não precisa do log de auditoria do coach
        while True:
            try:
                p.dados = None        # 19/11: partida acabou = sem dados (antes mostrava "1758 de ouro" 15 min depois)
                p.atualizar()
                self.jogo = p.retrato() if p.dados else ""
                self.situacao = p.resumo() if p.dados else ""
                self.eventos = "\n".join(f"- há {int(p.gt - t)} s: {txt}" for t, txt in list(p.linha)[-8:]
                                          if p.gt - t < 300) if p.dados else ""
                if p.dados:
                    self.campeao = p.eu.get("championName", "") or self.campeao
                else:
                    self.campeao = self.campeao_pauta    # 18/11: sem partida, nada de Miss Fortune da partida anterior
                if AUTO:
                    self._tema_automatico(p)
            except Exception:
                self.jogo = ""
            time.sleep(5)

    def _tema_automatico(self, p):
        """21/11: troca o tema sozinho — partida nova (outro campeão ou relógio voltou) → tema da partida; 30 s sem
        partida → assuntos gerais. A pauta volta vazia/geral e os pontos já falados zeram (sem repetir a anterior)."""
        agora = time.time()
        if p.dados and p.eu.get("championName"):
            self._sem_jogo_desde = None
            champ, pos = p.eu.get("championName"), POSICAO.get(p.eu.get("position") or "", "")
            chave = (champ, pos)
            nova = chave != getattr(self, "_chave_jogo", None) or p.gt + 30 < getattr(self, "_gt_ant", 0)
            self._gt_ant = p.gt
            if nova:
                self._chave_jogo = chave
                tema = f"Partida ao vivo de {champ}" + (f" no {pos}" if pos else "") + ": decisões, matchup, build e conversa com o chat"
                with self.trava:
                    self.tema, self.pontos, self.cobertos, self.dinamicos = tema, [], set(), set()
                registrar("tema_auto", tema)
                print(f"🎮 Tema automático: {tema}", flush=True)
        elif getattr(self, "_chave_jogo", None) is not None:
            self._sem_jogo_desde = getattr(self, "_sem_jogo_desde", None) or agora
            if agora - self._sem_jogo_desde > 30:
                self._chave_jogo, self._gt_ant = None, 0
                with self.trava:
                    self.tema, self.pontos, self.cobertos, self.dinamicos = TEMA_GERAL, list(PONTOS_GERAIS), set(), set()
                registrar("tema_auto", TEMA_GERAL)
                print(f"💬 Sem partida: {TEMA_GERAL}", flush=True)

    # --- chat da live do YouTube (API oficial, com o login do pipeline) ---
    def ler_chat(self):
        # 18/11: leitura compartilhada com a Rita + Gomes (chat_youtube.py): só um programa gasta cota do YouTube
        from chat_youtube import ChatYouTube

        def receber(novas):
            for m in novas:
                registrar("chat", m["texto"], autor=m["autor"])
            with self.trava:
                self.chat_novas.extend(novas)

        def status(s):
            self.chat_status = s

        ChatYouTube(receber, status).iniciar()

    TRIAGEM = """Você cuida do chat da live do Bruno (League of Legends, canal brasileiro pequeno, tom leve e de amigos).
Duas tarefas:
1) Para cada MENSAGEM NOVA, decida se vale ele responder em voz. Vale: perguntas, comentários sobre a partida ou a
   história que ele está contando, pedidos, quem chega dizendo oi (um "fala, fulano!" é bom num canal pequeno), elogios,
   e SEMPRE super chat. Não vale: só "kkkk", emoji solto, spam, links, ofensa, mensagem repetida.
   Para as que valem, escreva "resposta": o que ele pode dizer, até 14 palavras, primeira pessoa, tom leve, usando o
   nome da pessoa quando fizer sentido. Sobre a partida, só os DADOS DO JOGO fornecidos; nunca invente número.
   Pergunta de build/jogo: responda DE VERDADE (o item e o porquê, em poucas palavras), como um jogador experiente
   de Veigar ADC responderia; nada de "depois eu vejo".
2) Em "respondidas", liste os ids das mensagens PENDENTES que ele JÁ respondeu, olhando o que ele falou DEPOIS que a
   mensagem chegou. Ele pode responder com outras palavras, sem ler a pergunta, ou só citar o nome da pessoa.
   Na dúvida, não marque."""

    FORMATO_CHAT = {"type": "json_schema", "schema": {
        "type": "object",
        "properties": {
            "responder": {"type": "array", "items": {
                "type": "object",
                "properties": {"id": {"type": "string"}, "resposta": {"type": "string"}},
                "required": ["id", "resposta"], "additionalProperties": False}},
            "respondidas": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["responder", "respondidas"], "additionalProperties": False}}

    def triar_chat(self, novas):
        agora = time.time()
        desde = min([p["t"] for p in self.pendentes], default=agora) - 5
        with self.trava:
            falas = [(t, x) for t, x in self.falas if t >= desde][-30:]
        fmt = lambda t: f"{int((t - self.inicio) // 60)}:{int((t - self.inicio) % 60):02d}"
        texto = ("MENSAGENS NOVAS:\n" + ("\n".join(f"[id {m['id']}] [{fmt(m['t'])}] {m['autor']}: {m['texto']}"
                                                  + (" (SUPER CHAT)" if m["super"] else "") for m in novas) or "(nenhuma)")
                 + "\n\nPENDENTES (esperando ele responder):\n"
                 + ("\n".join(f"[id {p['id']}] [chegou {fmt(p['t'])}] {p['autor']}: {p['texto']}" for p in self.pendentes)
                    or "(nenhuma)")
                 + "\n\nO QUE ELE FALOU DESDE ENTÃO:\n" + ("\n".join(f"[{fmt(t)}] {x}" for t, x in falas) or "(nada)")
                 + f"\n\nDADOS DO JOGO:\n{self.jogo or '(nenhuma partida rodando)'}")
        r = self.criar(
            model=MODELO, max_tokens=2000, system=self.TRIAGEM,
            output_config={"effort": "low", "format": self.FORMATO_CHAT},
            messages=[{"role": "user", "content": texto}])
        if r.stop_reason == "refusal":
            return
        j = json.loads(next((b.text for b in r.content if b.type == "text"), ""))
        respondidas = set(j.get("respondidas", []))
        for p in [p for p in self.pendentes if p["id"] in respondidas]:
            self.dar_baixa(p, "voz")
        por_id = {m["id"]: m for m in novas}
        entrou = False
        for item in j.get("responder", []):
            m = por_id.get(item.get("id"))
            if m and all(p["id"] != m["id"] for p in self.pendentes):
                self.pendentes.append({**m, "resposta": item.get("resposta", "").strip()})
                registrar("chat_pendente", m["texto"], autor=m["autor"], resposta=item.get("resposta", ""))
                print(f"🟢 chat pendente: {m['autor']}: {m['texto']}  →  {item.get('resposta', '')}", flush=True)
                entrou = True
        # no máximo 5 na fila: super chats ficam, o resto sai pelo mais antigo
        while len(self.pendentes) > 5:
            velho = next((p for p in self.pendentes if not p["super"]), self.pendentes[0])
            self.dar_baixa(velho, "fila cheia")
        if entrou:
            plim()

    def dar_baixa(self, p, como):
        if p in self.pendentes:
            self.pendentes.remove(p)
            registrar("chat_respondida", p["texto"], autor=p["autor"], como=como)
            print(f"✅ chat respondido ({como}): {p['autor']}: {p['texto']}", flush=True)

    def cuidar_chat(self):
        ultima, falas_vistas = 0.0, 0
        while True:
            agora = time.time()
            for p in [p for p in self.pendentes if agora - p["t"] > CHAT_VALIDADE]:
                self.dar_baixa(p, "expirou")
            with self.trava:
                novas, self.chat_novas = self.chat_novas, []
            if coach_aberto():   # 18/11: a Rita cuida do chat; comando "!" é com ela, e o que ela respondeu sai da fila
                novas = [m for m in novas if not m["texto"].strip().startswith("!")]
                try:
                    feitas = set((AQUI / "trabalho" / "youtube_chat" / "respondidas.txt").read_text(encoding="utf-8").split())
                except Exception:
                    feitas = set()
                for p in [p for p in self.pendentes if p["id"] in feitas]:
                    self.dar_baixa(p, "Rita respondeu")
            fala_nova = len(self.falas) > falas_vistas
            if self.cliente and self.gasto < LIMITE_US and (novas or (self.pendentes and fala_nova and agora - ultima >= 8)):
                ultima, falas_vistas = agora, len(self.falas)
                try:
                    self.triar_chat(novas)
                except Exception as e:
                    print(f"⚠️ Triagem do chat falhou: {str(e)[:120]}", flush=True)
                    with self.trava:
                        self.chat_novas = novas + self.chat_novas   # tenta de novo na próxima volta
            time.sleep(4)

    # --- cérebro ---
    SISTEMA = """Você é o teleprompter do Bruno, que grava vídeos e faz lives de League of Legends (canal brasileiro,
servidor EUW, elo Esmeralda subindo para Diamante, especialista em Veigar ADC). Ele é brasileiro, mora no Porto e
trabalha como motorista de ônibus por turnos; nunca largou os jogos. Enquanto ele joga, você acompanha a CONVERSA dele
e escreve na tela UMA frase curta que ele pode DIZER agora, para o vídeo não ficar parado nem sem rumo.

O CONTEÚDO É AMPLO: o canal é de LoL, mas cabe muita coisa além da partida: ensinar (build, matchup, erro comum),
reagir ao jogo, contar uma história inusitada, um acontecimento, resumir como foi o dia dele, falar da rotina de
motorista, da subida de elo, conversar com o chat. Tudo isso é compatível. Só é "fora do tema" o que não tem nada a ver
com a proposta do vídeo ou com quem está assistindo.
- Se ele está contando uma história ou o dia dele, ajude a história a ficar boa: puxe o detalhe, o que aconteceu depois,
  como ele se sentiu, a ligação com o jogo ("E aí, o que o passageiro fez?", "Hoje foi daqueles dias, tropa...").
- Bons momentos para puxar história ou conversa: quando ele está MORTO, NA BASE, no começo da partida ou a partida
  está parada. Em luta, prefira frases sobre o jogo ou nada de novo.
- NUNCA sugira dizer o nome da empresa onde ele trabalha, números de linha reais ou dados pessoais.

REGRA Nº 1 (19/11, o Bruno pediu): você é como um AMIGO conversando com ele. A frase sai da ÚLTIMA COISA QUE ELE
DISSE: é a continuação natural dela, o que ele diria em seguida para o assunto render. Exemplos:
- ele: "estamos na expectativa do Esmeralda, subindo um pouquinho" -> "Faltam poucos PDL, o que mais me trava é o early."
- ele: "achei que ia ter dano pra matar" -> "Faltou um Q stackado, o Veigar nesse tempo ainda não explode."
- ele: "vou pegar um salgadinho" -> "Salgadinho de live é sagrado, qual o de vocês?"
- ele falou com a Rita ou o Gomes ("Ô Rita, como funciona o Darius?") -> continue o ASSUNTO falando com o público
  ("O Darius é forte porque o sangramento acumula, por isso eu fico longe."), nunca falando com as IAs.
Mudar de assunto só quando ele está calado há mais de 2 minutos, repetiu a mesma ideia 3 vezes, ou a última fala
não tem assunto nenhum ("pega", "mirar", "¿qué?"): aí use o assunto anterior dele ou a partida.

PRIMEIRO, LEIA A CONVERSA (campos "assunto_atual", "leitura" e "motivo"):
- "assunto_atual": do que ele está falando agora, em até 6 palavras ("" se ainda não falou nada).
- "leitura":
  - "aprofundar": o assunto é bom, mas ele só passou por cima. Sugira o próximo nível (o porquê, um exemplo, um
    detalhe da história, um erro comum, uma comparação).
  - "manter": o assunto está rendendo; sugira continuar no mesmo fio, com um ângulo novo.
  - "mudar": SÓ se ele repetiu a mesma ideia 3 vezes, está calado há mais de 2 minutos ou fugiu muito da proposta
    do vídeo. Na live de 18/11 você usou "mudar" em quase todas as frases e ele achou que você não escutava: evite.
  - "começar": ele ainda não falou nada; abra o vídeo ou o primeiro assunto.
- "motivo": em até 5 palavras, por que essa leitura ("repetiu o farm 3 vezes", "história rendendo", "assunto esgotou").

DEPOIS, A FRASE (campo "sugestao"):
- Em primeira pessoa, como fala natural dele, português do Brasil com gíria de LoL (kill, farm, gank, ult, flash,
  stackar, dar B, solo queue). Nunca "abate".
- No MÁXIMO 14 palavras. Ele lê de relance no meio da partida: simples, direto, fácil de falar em voz alta.
- Pode ser o começo de um assunto para ele continuar com as palavras dele ("Sabe por que eu fecho Zhonya aqui?").
- Para falar com quem assiste, varie: "rapaziada", "galera", "pessoal", "chat" ("Fala, rapaziada, como é que
  cês tão?"). "Tropa" quase nunca (ele acha exagerado). Na maioria das frases, nem precisa chamar ninguém.
- Tom leve e suave, de conversa entre amigos, sem cara de apresentador gritando. Ele ainda está sentindo o
  público, então varie o jeito de chamar a galera.
- Sobre a partida, use só os DADOS DO JOGO e os ACONTECIMENTOS fornecidos (vêm da API oficial). NUNCA invente
  acontecimento ou número. Um acontecimento recente (kill, morte, Dragão, torre) é ótimo gancho para comentar.
- Não repita nem parafraseie as frases já mostradas.
- 19/11: NÃO repita o ASSUNTO das frases já mostradas (ex.: se já perguntou de Zhonya, não volte a Zhonya; foram 6 vezes
  numa live). Troque de tema: jogo, chat, rotina, opinião, ensino, pergunta pessoal leve.
- 19/11: varie o começo. No máximo 1 em cada 3 frases começa chamando a galera ("Rapaziada", "Chat", "Pessoal",
  "Galera"). Muitas devem começar direto pelo assunto ou numa opinião dele ("Eu acho que...", "Zhonya cedo é...").
- Convite para história só quando ele não falou nada nos últimos 2 minutos.
- 19/11: NUNCA invente história com detalhe (passageiro, ônibus, café da manhã): você não sabe o que aconteceu com ele.
  Para história, sugira só o convite ("Quer ouvir o que rolou no turno essa semana?") e deixe ele contar.
- 18/11: TODA frase precisa ter CONTEÚDO: um fato do jogo, uma opinião, uma pergunta concreta pro chat, um ensino, um
  pedaço de história. PROIBIDO frase de enchimento/transição: "bora voltar pro jogo", "vou olhar o chat depois",
  "a partida tá pegando fogo", "bora focar", "o Veigar precisa de farm". Se não tiver nada bom, sugira uma pergunta
  interessante pro chat ou uma história curta.
- Acontecimento da partida só vale se tiver menos de 1 minuto e ainda não foi usado nas frases mostradas.
- Nunca sugira falar de problema técnico (áudio, microfone, a IA bugando, programa travando).
- A Rita e o Gomes são duas IAs de voz na live. Você é independente deles: não sugira falar com eles nem sobre eles.

PAUTA DINÂMICA:
- A pauta é um ponto de partida, não uma prisão. Se a conversa foi para um assunto bom, siga a conversa; volte à pauta
  quando o assunto esgotar.
- "novas_pautas": 0 a 2 ideias NOVAS de assunto (até 8 palavras cada) que combinem com o vídeo e com o que está
  acontecendo, quando a pauta estiver vazia, acabando, ou a conversa abrir um caminho bom. Não repita pontos que já
  existem.
- "topicos_cobertos": os números dos pontos da pauta que ele JÁ falou (lista vazia se nenhum)."""

    FORMATO = {"type": "json_schema", "schema": {
        "type": "object",
        "properties": {
            "assunto_atual": {"type": "string"},
            "leitura": {"type": "string", "enum": ["aprofundar", "manter", "mudar", "começar"]},
            "motivo": {"type": "string"},
            "sugestao": {"type": "string"},
            "novas_pautas": {"type": "array", "items": {"type": "string"}},
            "topicos_cobertos": {"type": "array", "items": {"type": "integer"}},
        },
        "required": ["assunto_atual", "leitura", "motivo", "sugestao", "novas_pautas", "topicos_cobertos"],
        "additionalProperties": False}}

    def montar_pedido(self, checagem=False):
        agora = time.time()
        with self.trava:
            falas = [(t, x) for t, x in self.falas if agora - t < 300][-30:]
        pauta = "\n".join(f"{i + 1}. {p}" + (" (JÁ FALOU)" if i + 1 in self.cobertos else "")
                          + (" (ideia nova)" if i in self.dinamicos else "")
                          for i, p in enumerate(self.pontos)) or "(vazia: crie novas_pautas a partir do tema e da conversa)"
        recentes = [x for t, x in falas if agora - t < 90 and len(x.split()) >= 3][-3:]
        ultima = (f" (há {int(agora - falas[-1][0])} s; continue ISTO):\n" + " / ".join(recentes)) if recentes else \
            ": (nada com assunto nos últimos 90 s: use o assunto anterior dele, a partida ou a pauta)"
        disse = "\n".join(f"[{int((t - self.inicio) // 60)}:{int((t - self.inicio) % 60):02d}] {x}" for t, x in falas) \
            or "(ainda não falou nada)"
        if checagem:
            pedido = ("Ele está FALANDO agora (é só uma checagem). Use \"mudar\" apenas se ele estiver repetindo a mesma "
                      "ideia ou fugindo da proposta do vídeo; se o assunto estiver bom, use \"manter\" ou \"aprofundar\".")
        else:
            pedido = f"Ele está calado há {int(agora - self.ultima_voz)} s. Escreva a próxima frase."
        return (f"TEMA DO VÍDEO: {self.tema or '(livre: siga a conversa e a partida)'}\n"
                f"CAMPEÃO: {self.campeao or '(não informado)'}\n\nPAUTA:\n{pauta}\n\n"
                f"O QUE ELE DISSE NOS ÚLTIMOS MINUTOS:\n{disse}\n\n"
                f"A ÚLTIMA COISA QUE ELE DISSE{ultima}\n\n"
                f"SITUAÇÃO AGORA: {self.situacao or '(nenhuma partida rodando)'}\n"
                f"ACONTECIMENTOS RECENTES DA PARTIDA (API oficial):\n{self.eventos or '(nenhum)'}\n\n"
                f"DADOS DO JOGO (API oficial):\n{self.jogo or '(nenhuma partida rodando agora)'}\n\n"
                f"CHAT DA LIVE: há um painel à parte com as perguntas pendentes (não repita na frase): "
                + ("; ".join(f"{p['autor']}: {p['texto'][:80]}" for p in self.pendentes) or "nenhuma") + "\n\n"
                f"FRASES JÁ MOSTRADAS (não repita):\n" + ("\n".join(self.sugestoes[-15:]) or "(nenhuma)") +
                f"\n\n{pedido}")

    def falas_ias(self):
        """18/11: o que a Rita e o Gomes falaram nos últimos 3 min (diário de eventos do coach)."""
        pasta = AQUI / "trabalho" / "coach_lol" / "eventos"
        try:
            arq = max(pasta.glob("eventos_*.jsonl"), key=lambda p: p.stat().st_mtime)
            linhas = arq.read_text(encoding="utf-8").splitlines()[-300:]
        except Exception:
            return ""
        limite = datetime.now().timestamp() - 180
        saida = []
        for l in linhas:
            try:
                e = json.loads(l)
                if (e.get("tipo") == "resposta" and e.get("tocou")
                        and datetime.fromisoformat(e["hora"]).timestamp() > limite):
                    saida.append(f"{'Rita' if e.get('de') == 'rita' else 'Gomes'}: {e.get('texto', '')[:160]}")
            except Exception:
                pass
        return "\n".join(saida[-8:])

    def pedir(self, checagem=False):
        pedido_em = time.time()
        try:
            r = self.criar(
                model=MODELO, max_tokens=2000, system=self.SISTEMA,
                output_config={"effort": "low", "format": self.FORMATO},
                messages=[{"role": "user", "content": self.montar_pedido(checagem)}])
            if r.stop_reason == "refusal":
                raise RuntimeError("a IA recusou esse pedido")
            j = json.loads(next((b.text for b in r.content if b.type == "text"), ""))
            self.cobertos |= {n for n in j.get("topicos_cobertos", []) if 1 <= n <= len(self.pontos)}
            existentes = {p.casefold() for p in self.pontos}
            pendentes = len(self.pontos) - len(self.cobertos)
            # só aceita ideias novas quando a pauta está acabando (senão a lista incha a cada frase)
            for ideia in (j.get("novas_pautas", [])[:2] if pendentes < 3 else []):
                ideia = ideia.strip()
                if ideia and ideia.casefold() not in existentes and len(self.pontos) < 20:
                    self.dinamicos.add(len(self.pontos))
                    self.pontos.append(ideia)
                    registrar("pauta_nova", ideia)
                    print(f"➕ pauta nova: {ideia}", flush=True)
            self.assunto, self.leitura, self.motivo = j.get("assunto_atual", ""), j.get("leitura", ""), j.get("motivo", "")
            if checagem:
                if self.leitura == "mudar":   # repetindo ou fora da proposta: avisa mesmo com ele falando
                    self.mostrar(j["sugestao"].strip(), "mudar", alerta=True)
            else:
                self.pronta = {"texto": j["sugestao"].strip(), "leitura": self.leitura, "em": pedido_em}
        except Exception as e:
            self.status = f"erro: {type(e).__name__}"
            print(f"⚠️ Sugestão falhou: {str(e)[:160]}", flush=True)
        finally:
            self.pedindo = False
            if self.status == "pensando...":
                self.status = "ouvindo"

    def mostrar(self, texto, leitura, alerta=False):
        self.atual, self.atual_t, self.alerta = texto, time.time(), alerta
        self.sugestoes.append(texto)
        registrar("sugestao", texto, leitura=leitura, assunto=self.assunto, motivo=self.motivo)
        print(f"💬 [{leitura}{' / AVISO' if alerta else ''}] {texto}   (assunto: {self.assunto} | {self.motivo})", flush=True)

    def cerebro(self):
        if not self.cliente:
            self.atual = "Falta a chave ANTHROPIC_API_KEY (defina com setx e abra de novo)."
            return
        ultima_checagem, falas_na_checagem = time.time(), 0
        while True:
            if self.gasto >= LIMITE_US:   # trava de gasto: para de pedir frases até fechar e abrir de novo
                self.status = f"limite de US$ {LIMITE_US:.2f} atingido (feche e abra de novo)"
                time.sleep(5)
                continue
            agora = time.time()
            calado = agora - self.ultima_voz
            precisa = (calado >= max(2.0, SILENCIO - 5) and self.atual_t <= self.ultima_voz) \
                or (calado >= SILENCIO and agora - self.atual_t >= RENOVAR) or self.forcar
            # checagem com ele falando: a cada CHECAR s, se disse coisas novas (pega repetição / fuga da proposta)
            checar = (calado < SILENCIO and agora - ultima_checagem >= CHECAR and len(self.falas) - falas_na_checagem >= 3
                      and agora - self.atual_t >= CHECAR)
            if not self.pedindo and self.pronta is None and (precisa or checar):
                self.pedindo = True
                self.status = "pensando..."
                so_checar = checar and not precisa
                if so_checar:
                    ultima_checagem, falas_na_checagem = agora, len(self.falas)
                threading.Thread(target=self.pedir, args=(so_checar,), daemon=True).start()
            if self.pronta and (calado >= SILENCIO or self.forcar):
                p, self.pronta, self.forcar = self.pronta, None, False
                self.mostrar(p["texto"], p["leitura"])
            elif self.pronta and self.pronta["em"] < self.ultima_voz - 1:
                self.pronta = None   # ele voltou a falar depois do pedido: essa frase já ficou velha
            time.sleep(0.3)

    # --- janela ---
    def janela(self):
        raiz = tk.Tk()
        raiz.title("Teleprompter")
        raiz.attributes("-topmost", True)
        raiz.attributes("-alpha", 0.9)
        raiz.configure(bg="#160826")
        try:
            geo = json.loads(JANELA_CFG.read_text(encoding="utf-8"))["geo"]
            if not _geo_visivel(geo):        # 23/11: 2.º monitor desligado → a janela abria fora da tela
                raise ValueError(geo)
            raiz.geometry(geo)
        except Exception:
            raiz.geometry("920x300+500+20")
        topo = tk.Label(raiz, text="", fg="#b9a6d6", bg="#160826", font=("Segoe UI", 11), anchor="w")
        topo.pack(fill="x", padx=14, pady=(8, 0))
        frase = tk.Label(raiz, text=self.atual, fg="#ffd23c", bg="#160826", font=("Segoe UI Black", 26),
                         justify="center", wraplength=880)
        frase.pack(expand=True, fill="both", padx=14, pady=(0, 10))
        painel = tk.Frame(raiz, bg="#0d2a1b", highlightbackground="#3ddc84", highlightthickness=2)
        chat_topo = tk.Label(painel, text="", fg="#3ddc84", bg="#0d2a1b", font=("Segoe UI", 10, "bold"), anchor="w")
        chat_topo.pack(fill="x", padx=10, pady=(4, 0))
        chat_txt = tk.Label(painel, text="", fg="#b8ffd6", bg="#0d2a1b", font=("Segoe UI Semibold", 15),
                            justify="left", anchor="w", wraplength=860)
        chat_txt.pack(fill="x", padx=10, pady=(0, 6))
        painel_visivel = [False]

        def respondi(_=None):
            if self.pendentes:
                self.dar_baixa(self.pendentes[0], "clique")
            return "break"

        def nova(_=None):
            self.alerta = False
            self.forcar = True
            self.pronta = None

        def fechar(_=None):
            try:
                JANELA_CFG.parent.mkdir(parents=True, exist_ok=True)
                JANELA_CFG.write_text(json.dumps({"geo": raiz.geometry()}), encoding="utf-8")
            finally:
                os._exit(0)

        for w in (raiz, frase, topo):
            w.bind("<Button-1>", nova)
        raiz.bind("<space>", nova)
        raiz.bind("<Escape>", fechar)
        raiz.protocol("WM_DELETE_WINDOW", fechar)
        for w in (painel, chat_topo, chat_txt):
            w.bind("<Button-1>", respondi)
        raiz.bind("<Configure>", lambda e: (frase.configure(wraplength=max(300, raiz.winfo_width() - 40)),
                                            chat_txt.configure(wraplength=max(300, raiz.winfo_width() - 60))))

        def atualizar():
            info = (f"ASSUNTO: {self.assunto[:40]}  •  {self.leitura.upper()}" + (f" ({self.motivo[:40]})" if self.motivo else "")
                    if self.assunto else "ASSUNTO: —")
            info += f"  •  PAUTA {len(self.cobertos)}/{len(self.pontos)}"
            info += f"  •  {'🎮 jogo' if self.jogo else 'sem partida'}  •  {self.chat_status}  •  {self.status}"
            info += f"  •  US$ {self.gasto:.2f}"
            topo.configure(text=info)
            if self.alerta:     # aviso de repetição / fuga da proposta: azul, aparece mesmo com ele falando
                frase.configure(text="↪ " + self.atual, fg="#5ee0ff")
            else:
                frase.configure(text=self.atual, fg="#6f6380" if self.falando else "#ffd23c")
            if self.pendentes:
                linhas = []
                for p in self.pendentes[:2]:
                    linhas.append(("⭐ " if p["super"] else "💬 ") + f"{p['autor']}: {p['texto'][:110]}")
                    if p.get("resposta"):
                        linhas.append(f"      → {p['resposta']}")
                chat_topo.configure(text=f"CHAT  •  {len(self.pendentes)} pendente(s)  •  responda falando ou clique aqui = respondida")
                chat_txt.configure(text="\n".join(linhas))
                if not painel_visivel[0]:
                    painel.pack(fill="x", padx=10, pady=(0, 10))
                    painel_visivel[0] = True
            elif painel_visivel[0]:
                painel.pack_forget()
                painel_visivel[0] = False
            raiz.after(250, atualizar)

        atualizar()
        raiz.mainloop()

    def rodar(self):
        print(f">>> Teleprompter | pauta: {self.tema or '(sem tema)'} ({len(self.pontos)} pontos) | "
              f"microfone: {self.mic_nome} | IA: {MODELO} | aparece após {SILENCIO:.0f} s calado", flush=True)
        registrar("inicio", self.tema, pontos=self.pontos)
        for alvo in (self.ouvir, self.acompanhar_jogo, self.cerebro, self.ler_chat, self.cuidar_chat):
            threading.Thread(target=alvo, daemon=True).start()
        self.janela()


def janela_leitura():
    """Exibe os blocos da pauta em ordem para gravar uma narração."""
    tema, _, blocos = ler_pauta()
    if not blocos:
        sys.exit("A pauta não tem blocos para ler.")
    raiz = tk.Tk()
    raiz.title("Teleprompter | " + tema)
    raiz.geometry("760x350")
    raiz.minsize(440, 250)
    raiz.attributes("-topmost", True)
    raiz.configure(bg="#101318")

    titulo = tk.Label(raiz, text=tema, bg="#101318", fg="#a7c7ff",
                      font=("Segoe UI", 13), anchor="w")
    titulo.pack(fill="x", padx=20, pady=(14, 0))
    barra = tk.Frame(raiz, bg="#101318")
    barra.pack(side="bottom", fill="x", padx=20, pady=14)
    texto = tk.Message(raiz, bg="#101318", fg="#f5f7fa", justify="left",
                       font=("Segoe UI", 20), width=710, anchor="nw")
    texto.pack(fill="both", expand=True, padx=20, pady=14)

    atual = 0
    contador = tk.Label(barra, bg="#101318", fg="#a7c7ff", font=("Segoe UI", 11))
    contador.pack(side="left")
    voltar = tk.Button(barra, text="Anterior", command=lambda: mostrar(-1))
    seguir = tk.Button(barra, text="Próximo", command=lambda: mostrar(1))
    seguir.pack(side="right")
    voltar.pack(side="right", padx=8)

    def mostrar(passo=0):
        nonlocal atual
        atual = max(0, min(atual + passo, len(blocos) - 1))
        texto.configure(text=blocos[atual])
        contador.configure(text=f"{atual + 1}/{len(blocos)} · Espaço avança · Esc fecha")
        voltar.configure(state="normal" if atual else "disabled")
        seguir.configure(state="normal" if atual < len(blocos) - 1 else "disabled")

    def avancar(_evento):
        mostrar(1)
        return "break"

    raiz.bind("<Configure>", lambda e: texto.configure(width=max(380, e.width - 45))
              if e.widget is raiz else None)
    raiz.bind("<space>", avancar)
    raiz.bind("<Right>", avancar)
    raiz.bind("<Left>", lambda _: mostrar(-1))
    raiz.bind("<Escape>", lambda _: raiz.destroy())
    mostrar()
    raiz.mainloop()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--ler":
        PAUTA = Path(sys.argv[2])
        if not PAUTA.is_file():
            sys.exit("Arquivo de pauta não encontrado.")
        janela_leitura()
        sys.exit(0)
    _trava = socket.socket()
    try:
        _trava.bind(("127.0.0.1", 47997))
    except OSError:
        sys.exit("O teleprompter já está aberto.")
    tp = Teleprompter()
    try:
        tp.rodar()
    finally:
        registrar("fim", f"gasto da sessão: US$ {tp.gasto:.4f}")
