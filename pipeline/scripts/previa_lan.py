"""Prévia do MASTER pelo Wi-Fi de casa (Bruno, 22/11 — regra 10). Somente leitura, sem recompressão.

- Escuta só no IP da rede local (não em 0.0.0.0) e recusa qualquer cliente fora da mesma rede /24.
- Só GET/HEAD. Só os arquivos listados (MASTER, VERTICAL, miniaturas) da pasta de saída autorizada; nada fora dela.
- Endereço com código aleatório (outra pessoa na rede não adivinha), suporte a Range (o celular pula no vídeo).
- Desliga sozinho depois de --horas (padrão 3) ou com Ctrl+C / TaskStop.

  .venv\\Scripts\\python.exe scripts\\previa_lan.py saida/live_2026-11-22 [--lote saida/lote_X.json] [--porta 8765] [--horas 3]
"""
import html
import ipaddress
import os
import secrets
import socket
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import integridade  # noqa: E402

TIPOS = {".mp4": "video/mp4", ".jpg": "image/jpeg", ".png": "image/png", ".txt": "text/plain; charset=utf-8"}


def ip_local():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.168.1.1", 9))   # não envia nada: só escolhe a interface da rede local
        return s.getsockname()[0]
    finally:
        s.close()


def catalogo(pasta, lote=None):
    """Só finais (MASTER/VERTICAL) + miniaturas + capítulos. PREVIEW (celular_ etc.) fica de fora.
    Com --lote: só os vídeos e miniaturas daquele lote (o que vai ao canal)."""
    arqs = {}
    if lote:
        import json
        d = json.loads(integridade.caminho(lote).read_text(encoding="utf-8"))
        lista = []
        for it in d["itens"]:
            lista += [it["ficheiro"]] + [it[k] for k in ("thumbnail", "thumbnail_alternativa") if it.get(k)]
        for x in lista:
            c = integridade.caminho(x).resolve()
            if pasta in c.parents and c.exists() and (c.suffix != ".mp4" or integridade.classe(c) != "PREVIEW"):
                arqs[secrets.token_urlsafe(6) + c.suffix.lower()] = c
        return arqs
    for p in sorted(pasta.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in TIPOS:
            continue
        if p.suffix.lower() == ".mp4":
            if integridade.classe(p) == "PREVIEW" or "descartad" in p.name or "kill_depois_de_morrer" in p.name:
                continue
        elif p.name.lower().startswith(("celular", "_")):
            continue
        arqs[secrets.token_urlsafe(6) + p.suffix.lower()] = p
    return arqs


def servir(pasta, porta=8765, horas=3.0, lote=None):
    pasta = integridade.caminho(pasta).resolve()
    saida = (integridade.PASTA / "saida").resolve()
    if saida not in pasta.parents:
        raise SystemExit("Só pastas dentro de saida/ são autorizadas.")
    ip = ip_local()
    rede = ipaddress.ip_network(f"{ip}/24", strict=False)
    if not ipaddress.ip_address(ip).is_private:
        raise SystemExit(f"IP {ip} não é de rede privada; não vou abrir.")
    codigo = secrets.token_urlsafe(9)
    arqs = catalogo(pasta, lote)

    class H(BaseHTTPRequestHandler):
        def _cliente_ok(self):
            c = ipaddress.ip_address(self.client_address[0])
            return c in rede or c.is_loopback

        def _negar(self, cod=403):
            self.send_response(cod)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_HEAD(self):
            self.do_GET(corpo=False)

        def do_GET(self, corpo=True):
            if not self._cliente_ok():
                return self._negar()
            partes = self.path.split("?")[0].strip("/").split("/")
            if not partes or partes[0] != codigo:
                return self._negar(404)
            if len(partes) == 1:
                return self._indice(corpo)
            p = arqs.get(partes[1]) if len(partes) == 2 else None
            if not p:
                return self._negar(404)
            return self._arquivo(p, corpo)

        def _indice(self, corpo):
            linhas = []
            for k, p in arqs.items():
                rel = html.escape(str(p.relative_to(pasta)))
                if p.suffix == ".mp4":
                    f = integridade.ficha(p, com_hash=False)
                    linhas.append(f"<h3>{rel}</h3><p>{f['classe']} · {f['largura']}x{f['altura']} · {f['fps']:g} fps · "
                                  f"{f['bitrate_video_kbps'] / 1000:.1f} Mbps · {p.stat().st_size / 1e6:.0f} MB · arquivo original</p>"
                                  f"<video controls preload=metadata playsinline src='{k}' style='width:100%;max-height:80vh'></video>")
                elif p.suffix in (".jpg", ".png"):
                    linhas.append(f"<h3>{rel}</h3><img src='{k}' style='width:100%'>")
                else:
                    linhas.append(f"<h3><a href='{k}'>{rel}</a></h3>")
            b = ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
                 "<title>Prévia MASTER</title><body style='font-family:sans-serif;background:#111;color:#eee;margin:16px'>"
                 f"<h1>Prévia — {html.escape(pasta.name)}</h1><p>Arquivos MASTER/VERTICAL originais, sem recompressão. "
                 "Somente leitura. Nada aqui publica no canal.</p>" + "".join(linhas)).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if corpo:
                self.wfile.write(b)

        def _arquivo(self, p, corpo):
            tam = p.stat().st_size
            ini, fim = 0, tam - 1
            rng = self.headers.get("Range", "")
            if rng.startswith("bytes="):
                a, _, b = rng[6:].split(",")[0].partition("-")
                if a:
                    ini, fim = int(a), (int(b) if b else tam - 1)
                elif b:
                    ini = max(0, tam - int(b))
                fim = min(fim, tam - 1)
                if ini > fim:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{tam}")
                    self.end_headers()
                    return
                self.send_response(206)
                self.send_header("Content-Range", f"bytes {ini}-{fim}/{tam}")
            else:
                self.send_response(200)
            self.send_header("Content-Type", TIPOS[p.suffix.lower()])
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(fim - ini + 1))
            self.end_headers()
            if not corpo:
                return
            with open(p, "rb") as f:          # leitura apenas
                f.seek(ini)
                falta = fim - ini + 1
                try:
                    while falta > 0:
                        b = f.read(min(1 << 20, falta))
                        if not b:
                            break
                        self.wfile.write(b)
                        falta -= len(b)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass

        def do_POST(self):
            self._negar(405)
        do_PUT = do_DELETE = do_PATCH = do_POST

        def log_message(self, fmt, *a):
            sys.stdout.write(f"{self.client_address[0]} {fmt % a}\n")
            sys.stdout.flush()

    srv = ThreadingHTTPServer((ip, porta), H)
    t = threading.Timer(horas * 3600, srv.shutdown)
    t.daemon = True
    t.start()
    print(f"PRONTO http://{ip}:{porta}/{codigo}/  (rede {rede}, {len(arqs)} arquivos, desliga em {horas:g} h)", flush=True)
    for k, p in arqs.items():
        print(f"  {k} -> {p.relative_to(pasta)}", flush=True)
    srv.serve_forever()
    print("Servidor encerrado.", flush=True)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        sys.exit(1)
    porta = int(a[a.index("--porta") + 1]) if "--porta" in a else 8765
    horas = float(a[a.index("--horas") + 1]) if "--horas" in a else 3.0
    os.chdir(integridade.PASTA)
    servir(a[0], porta, horas, a[a.index("--lote") + 1] if "--lote" in a else None)
