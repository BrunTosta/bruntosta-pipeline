"""chat_obs.py — lê o chat ESCRITO do LoL pelo OBS, não pela tela (04/12, pedido do Bruno).

Por que pelo OBS: o OBS já captura o jogo; pedir uma cópia do quadro pelo obs-websocket não toca no LoL (nada de
overlay nem captura de desktop competindo com o jogo).
Por que Gemini (visão) e não o OCR do Windows: no teste de 04/12, em 8 recortes de uma partida real, o OCR achou 2 de
~11 mensagens; o Gemini achou todas e nenhum aviso do sistema. Regra que separa: mensagem DIGITADA tem o prefixo
[Equipe]/[Todos] ([Team]/[All]); ping, kill, timer, compra e objetivo nunca têm.
Cada mensagem nova vem com a tradução explicada e, quando faz sentido, uma resposta curta em inglês para o Bruno digitar.

Precisa: OBS → Ferramentas → Configurações do servidor WebSocket → "Ativar servidor WebSocket" (porta 4455).
A senha é lida do config do próprio OBS na hora (nunca é mostrada nem gravada em outro lugar).
Teste: .venv\\Scripts\\python.exe chat_obs.py --teste   (tira 1 quadro do OBS e mostra o que leu)
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import threading
import time
from pathlib import Path

import cv2
import numpy as np

FONTE = os.environ.get("CHAT_OBS_FONTE", "Jogo lol")          # nome da fonte de captura do jogo no OBS
REGIAO = (40, 400, 660, 360)                                   # x, y, w, h em 1920x1080 (o chat cresce para cima)
MODELO = os.environ.get("CHAT_OBS_MODELO", "gemini-3.1-flash-lite")
INTERVALO = 1.0
MIN_ENTRE_LEITURAS = 2.0

PEDIDO = """Imagem: canto do chat de uma partida de League of Legends (cliente pode estar em português ou inglês).
Extraia SOMENTE mensagens DIGITADAS por jogadores: linhas que começam com [Equipe], [Todos], [Team] ou [All], no
formato "[Canal] Nick (Campeão): texto". IGNORE tudo o que não tem esse prefixo: pings ("está a caminho",
"sinaliza..."), kills, compras, timers ("Dragão - Surgirá em"), objetivos, recompensas, avisos do sistema.
Para cada mensagem digitada devolva também:
- "falar": UMA frase em português do Brasil (até 25 palavras) para a coach dizer em voz alta: quem falou (campeão +
  aliado/inimigo, use o canal: Equipe = aliado) + o que disse traduzido + o que significa, se ajudar.
  Gíria: ff = render; gg = fim; ez = provocação; mb = foi mal; gj/wp = boa; jg diff = culpando o caçador;
  mia/ss = sumiu; omw = indo; camped = sendo ganqueado na rota dele; "<campeão> no flash" = está sem Flash.
  Palavrão ou toxicidade: não repita, resuma ("o Yasuo tá xingando") e sugira ignorar.
- "resposta_en": se valer responder, uma resposta curta e natural em inglês de jogo que o Bruno possa digitar
  (ex.: "np, my bad", "yes, duo", "ty!"); se não precisar responder ou for tóxico, "".
- "importancia": 0 (nada: só pontuação "!", "?", "...", emoji, letras soltas), 1 (conversa/zoeira),
  2 (informação útil), 3 (pedido do time ou urgente).
JSON: {"mensagens": [{"canal": "Equipe|Todos", "campeao": "...", "texto": "texto exato", "falar": "...",
"resposta_en": "...", "importancia": 0}]}. Sem mensagem digitada: {"mensagens": []}."""


def _senha_obs() -> str:
    cfg = Path(os.path.expandvars(r"%APPDATA%\obs-studio\plugin_config\obs-websocket\config.json"))
    return json.loads(cfg.read_text(encoding="utf-8")).get("server_password", "")


class OBS:
    """Cliente mínimo do obs-websocket v5 (só GetSourceScreenshot)."""
    def __init__(self, porta=4455):
        self.url, self.ws, self.n = f"ws://127.0.0.1:{porta}", None, 0

    def conectar(self):
        from websockets.sync.client import connect
        self.ws = connect(self.url, max_size=50 * 2**20, open_timeout=3)
        ola = json.loads(self.ws.recv())["d"]
        ident = {"rpcVersion": 1}
        if ola.get("authentication"):
            a = ola["authentication"]
            seg = base64.b64encode(hashlib.sha256((_senha_obs() + a["salt"]).encode()).digest()).decode()
            ident["authentication"] = base64.b64encode(hashlib.sha256((seg + a["challenge"]).encode()).digest()).decode()
        self.ws.send(json.dumps({"op": 1, "d": ident}))
        if json.loads(self.ws.recv()).get("op") != 2:
            raise RuntimeError("OBS recusou a conexão (senha?)")

    def quadro(self) -> np.ndarray:
        if self.ws is None:
            self.conectar()
        self.n += 1
        self.ws.send(json.dumps({"op": 6, "d": {"requestType": "GetSourceScreenshot", "requestId": str(self.n),
                                                "requestData": {"sourceName": FONTE, "imageFormat": "png",
                                                                "imageWidth": 1920}}}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get("op") == 7 and m["d"].get("requestId") == str(self.n):
                break
        dados = (m["d"].get("responseData") or {}).get("imageData", "")
        if not dados:
            raise RuntimeError(f"OBS não deu o quadro: {m['d'].get('requestStatus')}")
        png = base64.b64decode(dados.split(",", 1)[1])
        return cv2.imdecode(np.frombuffer(png, np.uint8), cv2.IMREAD_COLOR)


def recorte(img):
    h, w = img.shape[:2]
    e = w / 1920
    x, y, cw, ch = (int(v * e) for v in REGIAO)
    return img[y:y + ch, x:x + cw]


def ler(cli, img) -> list[dict]:
    from google.genai import types
    ok, png = cv2.imencode(".png", img)
    r = cli.models.generate_content(
        model=MODELO, contents=[types.Part.from_bytes(data=png.tobytes(), mime_type="image/png"), PEDIDO],
        config=types.GenerateContentConfig(response_mime_type="application/json", max_output_tokens=900))
    return json.loads(r.text or "{}").get("mensagens", [])


class LeitorOBS:
    """Mesmo papel do chat_lol.LeitorChat: chama ao_receber(fala) para cada mensagem DIGITADA nova de outro jogador.
    fala = {champ, lado, canal, msg, falar, resposta_en, importancia}."""

    def __init__(self, ao_receber, campeoes_fn, meu_champ_fn, chave_gemini):
        self.ao_receber, self.campeoes_fn, self.meu_champ_fn = ao_receber, campeoes_fn, meu_champ_fn
        self.chave = chave_gemini
        self.vistos: list[tuple[str, str]] = []
        self.ultimo = None
        self.primeira = True
        self.ativo = True
        self.erro = ""

    @staticmethod
    def _n(t):
        return "".join(ch for ch in (t or "").lower() if ch.isalnum())

    def rodar(self):
        from google import genai
        cli, obs, ultima_leitura = genai.Client(api_key=self.chave), OBS(), 0.0
        while self.ativo:
            time.sleep(INTERVALO)
            try:
                if not self.campeoes_fn():
                    self.primeira, self.ultimo = True, None
                    continue
                img = recorte(obs.quadro())
                peq = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (132, 72))
                if self.ultimo is not None and float(np.mean(cv2.absdiff(peq, self.ultimo))) < 1.5:
                    continue                                   # chat igual: não gasta leitura
                if time.time() - ultima_leitura < MIN_ENTRE_LEITURAS:
                    continue
                self.ultimo, ultima_leitura = peq, time.time()
                msgs = ler(cli, img)
                meu = self._n(self.meu_champ_fn() or "")
                campeoes = self.campeoes_fn() or {}
                for m in msgs:
                    chave = (self._n(m.get("campeao")), self._n(m.get("texto")))
                    if not chave[1] or chave in self.vistos:
                        continue
                    self.vistos.append(chave)
                    self.vistos = self.vistos[-80:]
                    if self.primeira or (meu and chave[0] == meu):
                        continue                               # já estava na tela ao começar / mensagem do Bruno
                    canal = "time" if m.get("canal", "").lower().startswith(("e", "t")) and \
                        m.get("canal", "").lower() not in ("todos",) else "todos"
                    lado = "ALIADO" if canal == "time" else next(
                        (v for k, v in campeoes.items() if self._n(k) == chave[0]), "")
                    self.ao_receber({"champ": m.get("campeao", ""), "lado": lado, "canal": canal,
                                     "msg": m.get("texto", ""), "falar": m.get("falar", ""),
                                     "resposta_en": m.get("resposta_en", ""),
                                     "importancia": int(m.get("importancia", 1) or 0)})
                self.primeira = False
            except Exception as e:
                self.erro = str(e)[:160]
                obs.ws = None                                  # reconecta na próxima
                time.sleep(5)

    def iniciar(self):
        threading.Thread(target=self.rodar, daemon=True).start()
        return self


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from google import genai
    from coach_live import GEMINI_KEY
    img = recorte(OBS().quadro())
    print("quadro do OBS ok:", img.shape)
    print(json.dumps(ler(genai.Client(api_key=GEMINI_KEY), img), ensure_ascii=False, indent=1))
