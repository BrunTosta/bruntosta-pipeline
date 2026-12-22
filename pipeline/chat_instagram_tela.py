"""Chat da live do Instagram lido pela TELA (22/12, Bruno: "Rita poderia ler chat do insta pela captura de tela?").

A Meta travou a página (sem API por enquanto). O OBS tem a fonte "Chat Instagram (só leitura)" (captura da janela do
Chrome com a live do Instagram, fora da área visível das cenas). A cada 10 s este leitor pede um print dessa fonte ao
OBS e o Gemini Flash-Lite lê os comentários visíveis e quem entrou. Só manda o que é novo, no mesmo formato do chat do
YouTube/TikTok (origem "instagram"). Na primeira leitura só memoriza o que já estava na tela (não reenvia velho).

Precisa: a janela do Instagram aberta (pode ficar atrás, não minimizada).
"""
import asyncio, base64, hashlib, json, os, re, sys, threading, time, uuid

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "trabalho", "live_2026-12-22"))
FONTE = "Chat Instagram (só leitura)"
CADA_S = 10
MODELOS = os.environ.get("INSTA_TELA_MODELO", "gemini-3.1-flash-lite,gemini-3.5-flash").split(",")
DONO = ("brunotosta", "bruntosta")

PEDIDO = ("Esta é a tela da live do Instagram (ou de outra página). Se NÃO houver comentários de live do Instagram "
          "visíveis, responda {\"instagram\": false}. Se houver, transcreva EXATAMENTE os comentários visíveis, de cima "
          "para baixo, e quem entrou na live. Responda só JSON: {\"instagram\": true, \"comentarios\": "
          "[{\"autor\": \"...\", \"texto\": \"...\"}], \"entraram\": [\"...\"]}")


class ChatInstagramTela:
    def __init__(self, ao_receber, ao_entrar, ao_status, chave):
        self.ao_receber, self.ao_entrar, self.ao_status, self.chave = ao_receber, ao_entrar, ao_status, chave
        self.vistos, self.entrou_visto, self.primeira, self.ultimo_hash, self.avisado = set(), set(), True, "", ""

    def iniciar(self):
        if not self.chave:
            return
        threading.Thread(target=lambda: asyncio.run(self._laco()), daemon=True).start()

    def _status(self, s):
        if s != self.avisado:
            self.avisado = s
            self.ao_status(s)

    async def _print(self):
        import obsws
        r = (await obsws.chamar([["GetSourceScreenshot", {"sourceName": FONTE, "imageFormat": "jpg",
                                                          "imageWidth": 1280, "imageCompressionQuality": 80}]]))[0]
        if not r["requestStatus"]["result"]:
            return None
        return base64.b64decode(r["responseData"]["imageData"].split(",", 1)[1])

    def _ler(self, cliente, img):
        from google.genai import types
        erro = None
        for modelo in MODELOS:   # 503 (modelo cheio) → tenta o próximo
            try:
                return self._ler_um(cliente, img, modelo, types)
            except Exception as e:
                erro = e
        raise erro

    def _ler_um(self, cliente, img, modelo, types):
        resp = cliente.models.generate_content(
            model=modelo, contents=[types.Part.from_bytes(data=img, mime_type="image/jpeg"), PEDIDO],
            config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0,
                                               http_options=types.HttpOptions(timeout=20000)))
        return json.loads(resp.text or "{}")

    async def _laco(self):
        from google import genai
        cliente = genai.Client(api_key=self.chave)
        while True:
            await asyncio.sleep(CADA_S)
            try:
                img = await self._print()
                if not img:
                    self._status("Instagram (tela): OBS sem a captura da janela")
                    continue
                h = hashlib.md5(img).hexdigest()
                if h == self.ultimo_hash:
                    continue
                self.ultimo_hash = h
                dados = await asyncio.to_thread(self._ler, cliente, img)
                if not dados.get("instagram"):
                    self._status("Instagram (tela): a janela capturada não mostra o chat do Instagram")
                    continue
                self._status("Instagram (tela): lendo o chat")
                novos = []
                for c in dados.get("comentarios") or []:
                    autor, texto = (c.get("autor") or "").strip()[:40], (c.get("texto") or "").strip()[:300]
                    k = (autor.lower(), texto.lower())
                    if not texto or k in self.vistos:
                        continue
                    self.vistos.add(k)
                    if not self.primeira and autor.lower().lstrip("@") not in DONO:
                        novos.append({"id": f"ig:{uuid.uuid4().hex[:12]}", "autor": autor or "alguém", "texto": texto,
                                      "t": time.time(), "super": False, "tipo": "comentario", "membro_novo": False,
                                      "moderador": False, "origem": "instagram"})
                nomes = []   # a tela mostra "fulano, ciclana e outras 21 pessoas entraram" / "fulano entrou"
                for linha in dados.get("entraram") or []:
                    linha = re.sub(r"\s*(e outras? \d+ pessoas?)?\s*entr(ou|aram)\s*$", "", (linha or "").strip(), flags=re.I)
                    nomes += [x.strip() for x in re.split(r",|\se\s", linha) if x.strip()]
                for nome in nomes:
                    nome = nome[:40]
                    if nome and nome not in self.entrou_visto:
                        self.entrou_visto.add(nome)
                        if not self.primeira:
                            self.ao_entrar(nome)
                self.primeira = False
                if novos:
                    self.ao_receber(novos)
            except Exception as e:
                self._status(f"Instagram (tela): erro {type(e).__name__}: {str(e)[:80]}")
                await asyncio.sleep(20)


if __name__ == "__main__":   # teste: imprime o que leria
    sys.path.insert(0, AQUI)
    from coach_live import GEMINI_KEY
    l = ChatInstagramTela(lambda m: print("NOVAS:", m), lambda n: print("ENTROU:", n), print, GEMINI_KEY)
    l.primeira = False
    async def um():
        from google import genai
        img = await l._print()
        print("print:", bool(img))
        if img:
            print(l._ler(genai.Client(api_key=GEMINI_KEY), img))
    asyncio.run(um())
