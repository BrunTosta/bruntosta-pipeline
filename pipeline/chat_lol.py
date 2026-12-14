"""chat_lol.py — lê o chat ESCRITA da partida de LoL na tela e traduz/explica em português (pedido do Bruno, 16/11).

Como funciona (só leitura, nada de mexer no jogo):
- A API oficial da partida (porta 2999) NÃO tem o chat. Então este módulo tira um "print" só do cantinho do chat
  (o mesmo tipo de captura de tela que o OBS faz), lê o texto com o OCR que já vem no Windows e separa as falas
  dos jogadores ("10:15 [Team] Satisfaction (Nasus): mb"). Linhas do sistema (compras, kills, pings) são ignoradas.
- Não lê a memória do jogo, não digita, não clica. Só olha a tela, como uma pessoa olhando.
- Cada fala nova vai para o Claude Haiku, que devolve uma frase em português para a Rita dizer: quem falou (campeão
  e se é aliado ou inimigo), o que falou e o que isso quer dizer para o Bruno.

Região do chat: calibrada em 16/11 numa gravação 1920x1080 do Bruno (chat no canto esquerdo, x 50–650, y 480–740).
Se mudar o HUD, ajustar em config/chat_lol.json: {"x": 50, "y": 480, "w": 600, "h": 260} (em pixels de 1920x1080).
"""
from __future__ import annotations

import asyncio
import difflib
import json
import re
import threading
import time
from pathlib import Path

import cv2
import numpy as np

AQUI = Path(__file__).resolve().parent
CFG = AQUI / "config" / "chat_lol.json"
REGIAO_PADRAO = {"x": 50, "y": 480, "w": 600, "h": 260}
EXIGIR_CANAL = True   # 04/12: só mensagem com [Equipe]/[Todos] conta como digitada (ver separar)

# "10:15 [Team] Satisfaction (Nasus): mb" / "12:01 [All] Nick (Darius): ez" / "09:26 Nick (Sylas): texto"
LINHA = re.compile(
    r"^\s*(?P<hora>\d{1,2}\s*[:.,;]\s*\d{2})?\s*"
    r"(?P<canal>[\[\(\{]\s*(?:team|tearn|teaml|tezrn|tezn|tcu-n|all|todos|equipe|time|party)\s*[\]\)\}]?)?\s*"
    r"(?P<nick>[^()\[\]]{1,24}?)\s*[\(\{]\s*(?P<champ>[^()]{2,20}?)\s*[\)\]i]\s*[:;]\s*(?P<msg>.+?)\s*$",
    re.I)
SISTEMA = re.compile(r"\b(purchased|signals?|has slain|has hit|milestone|is on the way|has been slain|comprou|"
                     r"sinaliza|abateu|executed|destroyed|destruiu|joined|left the game|has left|reconnected|"
                     r"surrender|rendição|vote)\b", re.I)


# avisos automáticos de timer (o jogador clica no relógio do objetivo/feitiço e o jogo escreve no chat)
TIMER = re.compile(r"\s-\s*(respawning|spawning|alive|aive|ready|on cooldown)|\bused\s+(flash|exhaust|ignite|heal|"
                   r"barrier|teleport|cleanse|ghost|smite)\b", re.I)
OBJETIVO = re.compile(r"drake|dragon|baron|nashor|herald|grub|atakhan|elder", re.I)
# 16/11 (partida das 02:21): "Jax - Alive", "Sylas used Flash", "Hextech Drake - Spawning in 0:30",
# "Quinn has a 494G bounty", "3696 Gold", "Unleashed Teleport (Top Lane Quest Reward) -" — tudo automático.
# A leitura da tela troca letras ("Aive", "41ive", "Aliye", "usea"), por isso o filtro é largo.
PING = re.compile(
    r"\s[-–—]\s"                       # "Jax - Alive", "Zhonya's Hourglass - 1:20" (ninguém digita " - ")
    r"|[-–—]\s*$"                       # "Quinn -" (aviso cortado)
    r"|\b(alive|aive|al[i1]ve|[a4]l?[i1]ye|spawning|respawning|sp[a4]wning|ready|on cooldown)\b"
    r"|\bus(ed|ea|eo|e d)\b"           # "Sylas used Flash"
    r"|\bbounty\b|\b\d{2,5}\s*g\b|\b\d{3,5}\s*g[o0]ld\b|^\s*\d{3,5}\s*g"   # recompensa / ouro
    r"|\bquest reward\b|\blevel \d+\b|\bon (my|the) way\b"
    r"|(al?[i1l]?[vy]e|41ive|lai?ive)\s*$"         # "axsAlive", "Jaz 41ive", "OutnnLAIive": "Alive" mal lido no fim
    r"|awning|\bin\s*\d\s*[:.]\s*\d\d\b"            # "SÊawning", "in 0:08": timer
    r"|\d{3,5}\s*\S{0,2}[o0][l1]d\b", re.I)          # "3696Ç01d": ouro


def carregar_regiao() -> dict:
    try:
        return {**REGIAO_PADRAO, **json.loads(CFG.read_text(encoding="utf-8"))}
    except Exception:
        return dict(REGIAO_PADRAO)


def _norm(t: str) -> str:
    return re.sub(r"[^a-z0-9]", "", (t or "").lower())


def separar(linha: str) -> dict | None:
    """Uma linha do OCR → {canal, nick, champ, msg} se for fala de jogador; None se for sistema/lixo."""
    m = LINHA.match(linha or "")
    if not m:
        return None
    msg = m.group("msg").strip()
    if not re.search(r"[A-Za-zÀ-ÿ0-9?!]", msg):
        return None
    antes = linha[: m.start("msg")]
    if SISTEMA.search(antes) or SISTEMA.search(msg[:40]) and ":" not in antes:
        return None
    canal_txt = (m.group("canal") or "").lower()
    # 04/12 (Bruno: lia "campeão abatido" e ping como se alguém tivesse digitado): mensagem DIGITADA sempre tem o
    # prefixo [Equipe]/[Todos] ([Team]/[All]); ping, kill, timer e compra nunca têm. Sem prefixo = sistema.
    if EXIGIR_CANAL and not canal_txt:
        return None
    canal = "time" if any(k in canal_txt for k in ("te", "tc", "equipe", "time", "party")) else (
        "todos" if canal_txt else "?")
    return {"canal": canal, "nick": m.group("nick").strip(), "champ": m.group("champ").strip(), "msg": msg,
            "hora": (m.group("hora") or "").replace(" ", "")}


def corrigir_campeao(lido: str, campeoes: dict[str, str]) -> tuple[str, str]:
    """'Sydas' → ('Sylas', 'ORDER') usando os 10 campeões reais da partida (API oficial)."""
    if not campeoes:
        return lido, ""
    nomes = list(campeoes)
    achado = difflib.get_close_matches(lido, nomes, n=1, cutoff=0.45)
    if not achado:
        por_norm = {_norm(n): n for n in nomes}
        achado = difflib.get_close_matches(_norm(lido), list(por_norm), n=1, cutoff=0.45)
        achado = [por_norm[achado[0]]] if achado else []
    return (achado[0], campeoes[achado[0]]) if achado else (lido, "")


class LeitorChat:
    """Lê o canto do chat a cada ~0,7 s e chama `ao_receber(fala)` para cada fala NOVA de outro jogador."""

    def __init__(self, ao_receber, campeoes_fn, meu_champ_fn, intervalo: float = 0.7):
        self.ao_receber = ao_receber          # fala: {champ, lado (ORDER/CHAOS/""), canal, msg, original}
        self.campeoes_fn = campeoes_fn        # () → {"Darius": "CHAOS", ...} da API oficial
        self.meu_champ_fn = meu_champ_fn      # () → "Veigar"
        self.intervalo = intervalo
        self.vistos: list[tuple[str, str]] = []   # (champ normalizado, msg normalizada) já entregues
        self.candidatas: dict[tuple[str, str], int] = {}   # linha vista na leitura anterior (precisa repetir)
        self.ciclo = 0
        self.ultimo = None
        self.primeira = True
        self.ativo = True
        self.erro = ""

    def _grab(self, sct, regiao):
        mon = sct.monitors[1]
        ex, ey = mon["width"] / 1920, mon["height"] / 1080
        caixa = {"left": mon["left"] + int(regiao["x"] * ex), "top": mon["top"] + int(regiao["y"] * ey),
                 "width": int(regiao["w"] * ex), "height": int(regiao["h"] * ey)}
        return np.array(sct.grab(caixa))[:, :, :3]

    async def _ocr(self, motor, img):
        from winrt.windows.graphics.imaging import SoftwareBitmap, BitmapPixelFormat, BitmapAlphaMode
        from winrt.windows.storage.streams import DataWriter
        big = cv2.resize(img, None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
        bgra = cv2.cvtColor(big, cv2.COLOR_BGR2BGRA)
        h, w = bgra.shape[:2]
        dw = DataWriter()
        dw.write_bytes(bgra.tobytes())
        bmp = SoftwareBitmap.create_copy_from_buffer(dw.detach_buffer(), BitmapPixelFormat.BGRA8, w, h,
                                                     BitmapAlphaMode.PREMULTIPLIED)
        r = await motor.recognize_async(bmp)
        return [l.text for l in r.lines]

    def ja_visto(self, champ: str, msg: str) -> bool:
        c, m = _norm(champ), _norm(msg)
        for vc, vm in self.vistos[-60:]:
            parecida = vm == m or difflib.SequenceMatcher(None, vm, m).ratio() > 0.82
            # mesmo campeão repetindo, OU o mesmo aviso de timer clicado por dois jogadores
            if parecida and (vc == c or TIMER.search(msg)):
                return True
        return False

    def processar_linhas(self, linhas: list[str]) -> list[dict]:
        campeoes = self.campeoes_fn() or {}
        meu = self.meu_champ_fn() or ""
        novas = []
        self.ciclo += 1
        vistas_agora: dict[tuple[str, str], int] = {}
        for linha in linhas:
            f = separar(linha)
            if not f:
                continue
            champ, lado = corrigir_campeao(f["champ"], campeoes)
            if meu and champ == meu:
                continue                       # mensagem do próprio Bruno
            if PING.search(f["msg"]):
                continue                       # aviso automático de timer/ping/ouro: ninguém digitou
            palavras = re.findall(r"[A-Za-zÀ-ÿ']+", f["msg"])
            if len(palavras) == 1 and campeoes and difflib.get_close_matches(
                    palavras[0].lower(), [n.lower() for n in campeoes], n=1, cutoff=0.7):
                continue                       # só o nome de um campeão ("Quinn"): é ping no placar
            if self.ja_visto(champ, f["msg"]):
                continue
            # só aceita a frase quando ela aparece IGUAL em duas leituras seguidas: corta frase pela metade
            # (texto ainda aparecendo na tela) e as variações de leitura do mesmo aviso
            chave = (_norm(champ), _norm(f["msg"]))
            if self.candidatas.get(chave) != self.ciclo - 1 and not self.primeira:
                vistas_agora[chave] = self.ciclo
                continue
            self.vistos.append(chave)
            if f["canal"] == "time" and not lado:
                lado = "ALIADO"
            novas.append({"champ": champ, "lado": lado, "canal": f["canal"], "msg": f["msg"], "original": linha})
        self.candidatas = vistas_agora
        if self.primeira:                       # o que já estava na tela ao ligar não é novidade
            self.primeira = False
            return []
        return novas

    def rodar(self):
        try:
            import mss
            from winrt.windows.media.ocr import OcrEngine
            from winrt.windows.globalization import Language
            motor = OcrEngine.try_create_from_language(Language("en-US")) or \
                OcrEngine.try_create_from_language(Language("pt-BR"))
        except Exception as e:
            self.erro = f"chat do LoL desligado: {e}"
            print(f"⚠️ {self.erro}", flush=True)
            return
        loop = asyncio.new_event_loop()
        regiao = carregar_regiao()
        with mss.mss() as sct:
            while self.ativo:
                time.sleep(self.intervalo)
                try:
                    if not self.campeoes_fn():
                        self.primeira = True     # fora da partida: na próxima, ignora o que já estiver na tela
                        continue
                    img = self._grab(sct, regiao)
                    peq = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (120, 52))
                    if (self.ultimo is not None and float(np.mean(cv2.absdiff(peq, self.ultimo))) < 1.5
                            and not self.candidatas):
                        continue                 # nada mudou no chat: não gasta OCR
                    self.ultimo = peq
                    linhas = loop.run_until_complete(self._ocr(motor, img))
                    for fala in self.processar_linhas(linhas):
                        self.ao_receber(fala)
                except Exception as e:
                    self.erro = str(e)[:120]
                    time.sleep(2)

    def iniciar(self):
        threading.Thread(target=self.rodar, daemon=True).start()
        return self


# ---------------- tradução / explicação (Claude Haiku) ----------------
TRADUTOR = """Você traduz o chat escrito de uma partida de League of Legends para um jogador brasileiro (servidor EUW,
joga de ADC/bot). A Rita (o duo IA dele) vai FALAR sua frase em voz alta, então escreva para ouvir.

Devolva "falar": UMA frase em português do Brasil, no máximo 25 palavras, no formato:
quem falou (campeão + "aliado" ou "inimigo") + o que disse traduzido + o que isso quer dizer para ele, se ajudar.
Ex.: "O Darius, inimigo, escreveu 'ez'. Tá zoando, dizendo que foi fácil."
Ex.: "A Lux, aliada, pediu pra todo mundo agrupar no Dragão em 30 segundos."
Ex.: "O Lee, aliado, tá reclamando que o bot não ajuda. Ignora e joga o teu jogo."
Regras:
- Gíria de chat: ff/ff15 = quer render; gg = fim/boa partida; ez = fácil (provocação); mb = foi mal; gj/wp = boa;
  jg/jungle diff = culpando o caçador; drag/drake = Dragão; baron/nash = Barão; mia/ss = inimigo sumiu; omw = indo;
  b = voltar pra base; tp = teleporte; gank bot pls = pede ganke no bot; lag = internet ruim; afk = parado/saiu;
  int/inting = morrendo de propósito; report = denunciar; ward = sentinela; ult/r = ultimate; ty = valeu; np = de nada.
  "<campeão> flash" / "<campeão> no flash" / "flash down" = ESSE campeão GASTOU o Flash (está sem Flash agora);
  NÃO é pedido para usar Flash. camped/camping = quem escreveu está sendo ganqueado direto NA ROTA DELE;
  diff (jg diff, bot diff) = culpando aquela rota; cs = farm; 2 ahead = bem na frente; tf = luta em equipe.
- Quem escreveu fala da rota DELE: use as rotas da partida informadas abaixo; não assuma que é o bot.
- Xingamento, ofensa ou toxicidade: NÃO repita palavrões; resuma ("o Yasuo, aliado, tá xingando você") e sugira
  ignorar ou mutar se for pesado.
- O texto vem de leitura da tela e pode ter letra trocada: deduza a frase certa pelo contexto do LoL. Se não der para
  entender, "falar" = "" (não fale nada).
- Mensagem sem conteúdo (só "?", "...", emoji) = "" . Mensagem que parece CORTADA no meio (termina em vírgula,
  "veigar, o", frase sem fim) = "" (a leitura da tela pegou só o começo).
- Aviso de timer ("Mountain Drake - Alive", "Taric used Exhaust") = frase curtíssima sem dizer quem clicou:
  "O Dragão da Montanha tá vivo." / "O Taric inimigo gastou a Exaustão." Importância 2.
"importancia": 0 (não precisa ouvir), 1 (zoeira/conversa), 2 (informação útil), 3 (pedido do time ou aviso urgente:
Dragão, Barão, inimigo sumiu, agrupar, render)."""

FORMATO = {"type": "json_schema", "schema": {
    "type": "object",
    "properties": {"falar": {"type": "string"}, "importancia": {"type": "integer"}},
    "required": ["falar", "importancia"], "additionalProperties": False}}


def traduzir(cliente, fala: dict, contexto: str = "", modelo: str = "claude-haiku-5-5") -> dict:
    lado = {"ORDER": "", "CHAOS": ""}.get(fala["lado"], fala["lado"])
    pedido = (f"Canal: {'time (só aliados veem)' if fala['canal'] == 'time' else 'todos' if fala['canal'] == 'todos' else '?'}\n"
              f"Campeão que escreveu: {fala['champ']} ({fala.get('lado_txt') or lado or 'lado desconhecido'})\n"
              f"Mensagem: {fala['msg']}\n" + (f"\nPartida agora: {contexto}" if contexto else ""))
    r = cliente.messages.create(model=modelo, max_tokens=600, system=TRADUTOR,
                                output_config={"effort": "low", "format": FORMATO},
                                messages=[{"role": "user", "content": pedido}])
    j = json.loads(next((b.text for b in r.content if b.type == "text"), "{}"))
    custo = r.usage.input_tokens / 1e6 * 0.10 + r.usage.output_tokens / 1e6 * 0.50
    return {"falar": (j.get("falar") or "").strip(), "importancia": int(j.get("importancia", 1)), "custo": custo}
