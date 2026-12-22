"""olho_lance.py — a Rita VÊ os lances: quadros da fonte "Jogo lol" do OBS + leitura do HUD (06/12).

Bruno (06/12): "quando capturar a tela de um lance... um flash seria legal quando eu utilizar um flash. Por que eu
usei aquele flash... Um TP é um lance... coisas que demoram a voltar. Uma morte, o uso de uma ultimate também...
E aproveitar sim a captura de tela para ler o chat".

Como funciona (nada de API aqui: só olha a tela; quem fala é a sessão de voz da Rita):
- Pede ao OBS ~4 quadros por segundo da fonte "Jogo lol" (jpg 960 px, sem a webcam) e guarda os últimos 8 s na RAM.
- Lê os ícones R, D e F no HUD: quando o relógio azul de recarga aparece de repente, é porque você USOU
  (ult, Flash, TP...). Calibrado na gravação de 05/12.
- Kill e morte chegam pela API da Riot (o coach chama marcar()).
- Junta o que acontece em 1 s num lance só, espera o desfecho e entrega 2 quadros pequenos (antes e depois) + o recorte do chat do jogo ao coach,
  que manda para a Rita junto com os fatos da Riot. A própria imagem traz o chat do jogo: ela lê a reação.
Ícones medidos em 1920x1080 (HUD padrão; detecção pela cor da recarga, não pelo brilho, escala do HUD de 05/12). Se mudar a escala do HUD, recalibrar ICONES.
"""
import base64
import collections
import json
import threading
import time

import cv2
import numpy as np

FONTE = "Jogo lol"
LARGURA = 1280           # o chat do jogo ainda dá para ler; para a Rita vai reduzido (ENVIO)
ENVIO = 768              # 768x432 = 1 bloco de imagem do Gemini (~258 tokens) por quadro
CHAT = (40, 400, 660, 360)   # x, y, l, a do chat do jogo em 1920x1080 (o mesmo do chat_obs.py)
FPS = 4
GUARDA_S = 8
# x0, x1, y0, y1 em 1920x1080 (miolo do ícone, sem a borda)
ICONES = {"R": (943, 974, 996, 1024), "D": (992, 1014, 996, 1024), "F": (1026, 1048, 996, 1024)}
SALTO = 0.25             # a fração de azul de recarga subiu isso em ~1 s = usou
JUNTAR_S = 0.5           # o que acontece nesse intervalo vira UM lance
DESFECHO_S = 0.5         # espera isso depois do gatilho para pegar o quadro de "depois"


def _jpg(img):
    return cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 75])[1].tobytes()


class Olho:
    def __init__(self, ao_lance, morto_fn=lambda: False, porta=4455):
        """ao_lance(lista_de_fatos, [jpg_antes, jpg_depois, jpg_chat], instante) é chamado numa thread."""
        self.ao_lance, self.morto_fn = ao_lance, morto_fn
        self.porta, self.ws, self.n = porta, None, 0
        self.quadros = collections.deque()          # (instante, jpg_bytes)
        self.ref = {k: None for k in ICONES}        # brilho de "pronto" de cada ícone
        self.hist = {k: collections.deque(maxlen=6) for k in ICONES}
        self.pronto = {k: False for k in ICONES}
        self.pendente, self.trava = [], threading.Lock()
        self.vivo = True
        self.erros = 0

    # --- OBS ---------------------------------------------------------------------------------------------
    def _conectar(self):
        from chat_obs import OBS
        o = OBS(self.porta)
        o.conectar()
        self.ws = o.ws

    def _quadro(self):
        if self.ws is None:
            self._conectar()
        self.n += 1
        self.ws.send(json.dumps({"op": 6, "d": {"requestType": "GetSourceScreenshot", "requestId": f"o{self.n}",
                                                "requestData": {"sourceName": FONTE, "imageFormat": "jpg",
                                                                "imageWidth": LARGURA,
                                                                "imageCompressionQuality": 70}}}))
        while True:
            m = json.loads(self.ws.recv(timeout=3))
            if m.get("op") == 7 and m["d"].get("requestId") == f"o{self.n}":
                break
        dados = (m["d"].get("responseData") or {}).get("imageData", "")
        if not dados:
            raise RuntimeError(f"OBS não deu o quadro: {m['d'].get('requestStatus')}")
        return base64.b64decode(dados.split(",", 1)[1])

    # --- HUD ---------------------------------------------------------------------------------------------
    def ler_hud(self, img):
        """Devolve os ícones que ACABARAM de entrar em recarga (R, D, F).
        06/12, calibrado na gravação de 05/12: a recarga do LoL é um "relógio" azul chapado (B alto, R quase zero)
        por cima do ícone. Ao usar, a fração desse azul SALTA (R 0,19->0,51; F 0,00->0,58; D 0,00->0,55) e depois
        vai encolhendo até o ícone voltar. Brilho não servia: os ícones do Veigar já são azuis e o cursor mexe nele.
        Morto, o HUD fica cinza (sem azul): não dispara."""
        h, w = img.shape[:2]
        ex, ey = w / 1920, h / 1080
        usados = []
        for k, (x0, x1, y0, y1) in ICONES.items():
            reg = img[int(y0 * ey):int(y1 * ey), int(x0 * ex):int(x1 * ex)].reshape(-1, 3).astype(np.int16)
            b, g, r = reg[:, 0], reg[:, 1], reg[:, 2]
            v = float(((b > 80) & (r < 35) & (b - g > 25) & (g > 30)).mean())
            hist = self.hist[k]
            hist.append(v)
            if len(hist) < 3:
                continue
            agora = float(np.median(list(hist)[-3:]))
            base = min(list(hist)[:-2]) if len(hist) > 3 else agora
            if self.pronto[k] and agora >= 0.4 and agora - base >= SALTO:
                self.pronto[k] = False
                self.ref[k] = agora
                usados.append(k)
            elif not self.pronto[k] and (self.ref[k] is None or agora <= self.ref[k] - SALTO):
                self.pronto[k] = True                # o relógio encolheu: voltou (ou primeira leitura)
        return usados

    # --- lances ------------------------------------------------------------------------------------------
    def marcar(self, fato, instante=None):
        """Fato vindo de fora (kill/morte da Riot) ou do HUD. Junta com o que vier em 1,5 s."""
        with self.trava:
            self.pendente.append((instante or time.time(), fato))

    def _pegar(self, t):
        melhor = min(self.quadros, key=lambda q: abs(q[0] - t), default=None)
        return melhor[1] if melhor else None

    def _despachar(self):
        with self.trava:
            if not self.pendente:
                return
            t0 = self.pendente[0][0]
            if time.time() - t0 < JUNTAR_S + DESFECHO_S:
                return
            fatos = [f for t, f in self.pendente if t - t0 <= JUNTAR_S + DESFECHO_S]
            self.pendente = [(t, f) for t, f in self.pendente if t - t0 > JUNTAR_S + DESFECHO_S]
        antes, depois = self._pegar(t0 - 1.5), self._pegar(t0 + DESFECHO_S)
        # 08/12 (memória leve): cada imagem fica no histórico da Rita (~258 tokens). Flash/ult/TP sozinhos vão só com a
        # tela de depois; kill/morte com antes e depois; o chat do jogo só em kill/morte.
        so_hud = all(f[0] == "HUD" for f in fatos)
        dec = lambda jpg: cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR) if jpg else None
        img_a, img_d = dec(antes), dec(depois)
        imgs = []
        for rotulo, img in ((("antes", img_a),) if not so_hud else ()) + (("depois", img_d),):
            if img is None:
                continue
            imgs.append((rotulo, _jpg(cv2.resize(img, (ENVIO, ENVIO * img.shape[0] // img.shape[1]),
                                               interpolation=cv2.INTER_AREA))))
        if img_d is not None and not so_hud:      # o chat do jogo (reação à kill/morte), recortado do quadro de depois
            e = img_d.shape[1] / 1920
            x, y, w, h = (int(v * e) for v in CHAT)
            imgs.append(("chat", _jpg(img_d[y:y + h, x:x + w])))
        if imgs:
            try:
                self.ao_lance(list(dict.fromkeys(fatos)), imgs, t0)
            except Exception as e:
                print(f"(olho: falha ao entregar lance: {str(e)[:60]})", flush=True)

    def rodar(self):
        passo = 1 / FPS
        while self.vivo:
            t = time.time()
            try:
                jpg = self._quadro()
                self.erros = 0
                self.quadros.append((t, jpg))
                while self.quadros and t - self.quadros[0][0] > GUARDA_S:
                    self.quadros.popleft()
                img = cv2.imdecode(np.frombuffer(jpg, np.uint8), cv2.IMREAD_COLOR)
                if img is not None and not self.morto_fn():
                    for k in self.ler_hud(img):
                        self.marcar(("HUD", k), t)
                self._despachar()
            except Exception as e:
                self.ws = None
                self.erros += 1
                if self.erros in (1, 30):
                    print(f"(olho: sem quadro do OBS: {str(e)[:70]})", flush=True)
                time.sleep(min(10, self.erros))
                continue
            time.sleep(max(0.0, passo - (time.time() - t)))

    def iniciar(self):
        threading.Thread(target=self.rodar, daemon=True, name="olho_lance").start()
        return self


def testar_gravacao(video, de, dur):
    """Teste offline: roda o leitor de HUD numa gravação e imprime os usos achados (sem OBS, sem API)."""
    import subprocess
    w, h = 1920, 1080
    cmd = ["ffmpeg", "-v", "error", "-ss", str(de), "-t", str(dur), "-i", video, "-vf",
           f"fps={FPS},scale={LARGURA}:-2", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    raw = subprocess.run(cmd, capture_output=True).stdout
    hh = LARGURA * h // w
    n = len(raw) // (LARGURA * hh * 3)
    o = Olho(lambda *a: None)
    for i in range(n):
        q = LARGURA * hh * 3
        img = np.frombuffer(raw[i * q:(i + 1) * q], np.uint8).reshape(hh, LARGURA, 3)
        for k in o.ler_hud(img):
            t = de + i / FPS
            print(f"{int(t // 60):02d}:{t % 60:04.1f}  usou {k}")


if __name__ == "__main__":
    import sys
    testar_gravacao(sys.argv[1], float(sys.argv[2]), float(sys.argv[3]))
