"""escuta_time.py: a Rita ouve o voice do time no LoL e só passa o que importa (12/12).

Bruno (12/12): "um filtro para ela ver quem está falando são pessoas, para ela não ficar o tempo todo captando uma
coisa que não tem nada a ver... distinguir o que deveria me passar ou não".

Tudo roda no PC; só o texto que passou no filtro vai para a Rita (Gemini):
  1. Som de UM programa só: recursos/captura_processo/captura_processo.exe (process loopback do Windows). Escuta o
     jogo e o Riot Client ao mesmo tempo, porque ainda não se sabe qual dos dois toca o voice; o log diz (fonte=...).
  2. Só voz de gente: detector de voz Silero (vem no faster-whisper). Explosão, skill e música ficam de fora.
  3. Texto no PC: o mesmo Whisper do "Rita" pelo nome (placa de vídeo). Ruído, alucinação ("Obrigado.", "Thanks for
     watching") e o NARRADOR do jogo ("Double kill", "An ally has been slain") são descartados.
  4. Decide: urgente (call de objetivo, gank, ajuda, flash...) / xingamento / papo.
O coach decide o que falar (coach_live.py, ESCUTA_TIME).
"""
import re
import subprocess
import threading
import time
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
EXE = AQUI / "recursos" / "captura_processo" / "captura_processo.exe"
ALVOS = ("League of Legends", "RiotClientServices")
SR = 16000

LOCUTOR = re.compile(
    r"first blood|double kill|triple kill|quadra kill|penta ?kill|\bace\b|an? (ally|enemy) has been slain|"
    r"you have (slain|been slain)|has been slain|shut ?down|killing spree|rampage|unstoppable|dominating|godlike|"
    r"legendary|welcome to summoner|minions have spawned|until minions spawn|turret has been destroyed|"
    r"destroyed a turret|inhibitor|victory|defeat|has (slain|taken) the|executed|"
    r"primeiro abate|abate (duplo|triplo|qu[aá]druplo)|aliado foi abatido|inimigo foi abatido|voc[eê] (foi abatido|abateu)|"
    r"bem[- ]vindo (a|ao) summoner|tropas (surgiram|nascer)|torre (foi )?destru[ií]da|inibidor|vit[oó]ria|derrota|"
    r"primera sangre|asesinato doble|un aliado ha sido|bienvenidos? a la grieta", re.I)
ALUCINA = re.compile(
    r"^\W*(obrigad[oa]|thank(s| you)|gracias|tchau|bye|you|ok|hmm+|uh+|ah+|oh+)\W*$|thanks for watching|"
    r"legendas? (pela|por)|amara\.org|inscreva|subscribe|music|m[uú]sica|aplausos|applause|\[.*\]|\(.*\)", re.I)
URGENTE = re.compile(
    r"bar[aã]o|baron|nash|drag(on|[aã]o)?\b|drake|arauto|herald|heraldo|grubs|larvas|vastilarvas|atakhan|"
    r"gank|help|ajuda|socorro|ayuda|flash|ignite|incendiar|\btp\b|teleport|\bult\b|ultimate|"
    r"\bback\b|recua|volta|retreat|retira|\bgo\b|\bvai\b|vamos|vem|come|ven\b|push|engage|fight|luta|pelea|"
    r"\bwait\b|espera|cuidado|careful|care\b|watch out|missing|\bmia\b|sumiu|\bss\b|ward|vis[aã]o|vision|"
    r"inhib|inib|torre|tower|turret|focus|foca|kill|mata|now\b|agora|ahora|stop|para\b|reset|group|agrupa|junta|"
    r"\bbot\b|\btop\b|\bmid\b|jungle|\bjg\b|\bjungla|veigar", re.I)
FLAME = re.compile(
    r"idiot|noob|trash|retard|stupid|report|uninstall|\bff\b|surrender|kys|fuck|shit|"
    r"lixo|burro|in[uú]til|merda|caralho|porra|filho da|desgra[cç]a|vai se f|"
    r"basura|manco|puta|mierda|idiota|reporta", re.I)


def classificar(texto: str) -> str:
    """'' (descartar) | 'urgente' | 'flame' | 'papo'."""
    t = (texto or "").strip()
    palavras = re.findall(r"[\wÀ-ÿ']+", t)
    if not palavras or ALUCINA.search(t):
        return ""
    if LOCUTOR.search(t) and len(palavras) <= 8:
        return ""                     # narrador do jogo (frase curta com a fala dele)
    if FLAME.search(t):
        return "flame"
    if URGENTE.search(t):
        return "urgente"
    if len(palavras) < 3:
        return ""                     # "yeah", "lol", "nice": não vale a Rita
    return "papo"


class EscutaTime:
    def __init__(self, ao_ouvir, modelo_fn, evento=None, alvos=ALVOS, limiar=0.006, linguas=("en", "pt", "es"),
                 evento_jogo_fn=None):
        """ao_ouvir(item: dict) é chamado de outra thread. modelo_fn() devolve um WhisperModel (ou None se ainda
        carregando). evento(tipo, **dados) grava no log do coach."""
        self.ao_ouvir, self.modelo_fn, self.evento = ao_ouvir, modelo_fn, (evento or (lambda *a, **k: None))
        self.alvos, self.limiar = alvos, limiar
        # 12/12 (teste): em frase curta o Whisper achava "pt" num "Baron now" em inglês. Agora a língua é escolhida só
        # entre estas (servidor EUW: inglês primeiro) e o texto sai já na língua certa.
        self.linguas = linguas
        self.evento_jogo_fn = evento_jogo_fn or (lambda: False)   # True = a Riot teve kill/torre nos últimos ~4 s
        self.trava = threading.Lock()
        self.rodando = False
        self.contagem = {}           # fonte -> falas aceitas (para saber quem toca o voice)

    def iniciar(self):
        if not EXE.exists():
            raise FileNotFoundError(f"falta {EXE}")
        self.rodando = True
        for alvo in self.alvos:
            threading.Thread(target=self._vigiar_alvo, args=(alvo,), daemon=True, name=f"escuta {alvo}").start()
        return self

    def parar(self):
        self.rodando = False

    # ---------- 1. captura ----------
    def _vigiar_alvo(self, alvo):
        """Espera o programa abrir, captura até ele fechar, e repete."""
        while self.rodando:
            p = subprocess.Popen([str(EXE), alvo], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            primeiro = p.stdout.read(3200)
            if not primeiro:
                p.wait()
                time.sleep(5)        # programa ainda não abriu
                continue
            self.evento("escuta_time", fonte=alvo, estado="capturando")
            try:
                self._ler(p, alvo, primeiro)
            finally:
                p.kill()
            self.evento("escuta_time", fonte=alvo, estado="parou")
            time.sleep(2)

    # ---------- 2. separar trechos com som ----------
    def _ler(self, p, alvo, primeiro):
        trecho, quieto, dado, desde_check = bytearray(), 0.0, primeiro, 0
        while self.rodando and dado:
            x = np.frombuffer(dado, np.int16).astype(np.float32) / 32768
            rms = float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0
            dur = len(x) / SR
            if rms > self.limiar:
                trecho.extend(dado)
                quieto = 0.0
            elif trecho:
                trecho.extend(dado)
                quieto += dur
            seg = len(trecho) / 2 / SR
            desde_check += len(dado)
            # 12/12: com o ruído do jogo o volume nunca cai; então olha a cada 1 s quais falas já terminaram
            if trecho and (quieto >= 0.7 or (seg >= 1.0 and desde_check >= 2 * SR) or seg >= 15):
                desde_check = 0
                resto = self._trecho(bytes(trecho), alvo, fim=seg >= 15) if seg - quieto >= 0.4 else b""
                trecho, quieto = bytearray(resto), 0.0   # fala ainda em andamento continua no próximo
            dado = p.stdout.read(3200)
        if len(trecho) / 2 / SR >= 0.4:
            self._trecho(bytes(trecho), alvo, fim=True)   # o programa fechou com fala no meio

    # ---------- 3. voz de gente + texto ----------
    def _trecho(self, pcm, alvo, fim=False):
        """Separa as falas pelo detector de voz (12/12: com o ruído do jogo o volume nunca baixava e 3 falas viravam
        uma). Pausa de 0,6 s = outra fala. Devolve o pedaço final se a fala ainda não acabou (vai pro próximo)."""
        from faster_whisper.vad import VadOptions, get_speech_timestamps
        a = np.frombuffer(pcm, np.int16).astype(np.float32) / 32768
        ts = get_speech_timestamps(a, VadOptions(min_silence_duration_ms=300, speech_pad_ms=150))
        grupos = []
        for t in ts:
            if grupos and t["start"] - grupos[-1][-1]["end"] < 0.6 * SR:
                grupos[-1].append(t)
            else:
                grupos.append([t])
        resto = b""
        if not grupos:
            return pcm[-int(0.3 * SR) * 2:] if not fim else b""   # só barulho: guarda 0,3 s (pode ser o começo)
        if not fim and len(a) - grupos[-1][-1]["end"] < 0.6 * SR:
            resto = pcm[grupos[-1][0]["start"] * 2:]        # fala encostada no fim: termina no próximo trecho
            grupos.pop()
        for g in grupos:
            try:
                self._fala(np.concatenate([a[t["start"]:t["end"]] for t in g]), alvo)
            except Exception as e:      # uma fala com erro nunca derruba a escuta
                self.evento("erro", onde="escuta_time", erro=str(e)[:200])
        return resto

    def _fala(self, voz, alvo):
        voz_s = len(voz) / SR
        if voz_s < 0.4:
            return                        # som do jogo, não é gente falando
        modelo = self.modelo_fn()
        if modelo is None:
            return
        t0 = time.time()
        with self.trava:
            _l, _p, todas = modelo.detect_language(voz)
            cand = {l: pr for l, pr in todas if l in self.linguas}
            lingua = max(cand, key=cand.get) if cand else self.linguas[0]
            prob = round(cand.get(lingua, 0) / (sum(cand.values()) or 1), 2)
            segs, info = modelo.transcribe(voz, language=lingua, beam_size=1, vad_filter=False,
                                           condition_on_previous_text=False, without_timestamps=True)
            segs = list(segs)
        bons = [s for s in segs if s.no_speech_prob < 0.6 and s.avg_logprob > -1.1]
        texto = " ".join(s.text for s in bons).strip()
        classe = classificar(texto)
        if classe == "papo" and len(texto.split()) <= 6 and self.evento_jogo_fn():
            classe = ""   # papo curto junto com kill/torre da Riot = narrador do jogo (call urgente nunca cai aqui)
        self.evento("time_ouvido", fonte=alvo, texto=texto[:200], lingua=lingua, prob=prob, classe=classe or "fora",
                    voz_s=round(voz_s, 1), whisper_s=round(time.time() - t0, 2))
        if not classe:
            return
        self.contagem[alvo] = self.contagem.get(alvo, 0) + 1
        self.ao_ouvir({"texto": texto, "lingua": lingua, "prob": prob, "classe": classe, "fonte": alvo,
                       "hora": time.time()})
