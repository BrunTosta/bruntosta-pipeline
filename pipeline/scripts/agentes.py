"""Adaptadores dos agentes de IA do BrunTosta AI Studio (21/11).

O coordenador (Claude Code, na sessão com o Bruno) usa isto para delegar tarefas sem o Bruno ser intermediário.

Agentes:
  gemini  -> API REST do Google (chave GEMINI_API_KEY do Windows; plano GRÁTIS). Analisa vídeo (Files API),
             imagem e texto. Modelos Pro têm cota 0 no grátis, por isso a lista vai do melhor Flash para o mais leve.
  codex   -> Codex CLI (assinatura ChatGPT do Bruno, modelo GPT-5). Roda em modo SÓ LEITURA, numa pasta isolada:
             títulos, descrições, roteiro, revisão crítica e auditoria de código.
  (claude) -> o próprio coordenador; não tem adaptador.

Uso rápido (teste):
  .venv\\Scripts\\python.exe scripts\\agentes.py status
  .venv\\Scripts\\python.exe scripts\\agentes.py gemini "pergunta"
  .venv\\Scripts\\python.exe scripts\\agentes.py codex "pergunta"
  .venv\\Scripts\\python.exe scripts\\agentes.py video caminho.mp4 "pergunta"

Toda chamada fica registrada em relatorios/agentes_log.jsonl (agente, modelo, duração, sucesso, erro), sem chaves.
Segredos: a chave nunca é impressa nem gravada. O Codex nunca recebe config/ (client_secret, token, riot_key).
"""
import json
import mimetypes
import os
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

import socket

import requests
import urllib3.util.connection as _u3

# 21/11: nesta rede o IPv6 até ao Google fica pendurado (curl contorna, o Python não) -> só IPv4.
_u3.allowed_gai_family = lambda: socket.AF_INET

PASTA = Path(__file__).resolve().parent.parent
LOG = PASTA / "relatorios" / "agentes_log.jsonl"
API = "https://generativelanguage.googleapis.com"
# Ordem de preferência no plano grátis (testado em 21/11: 3.5-flash responde, ~50 s; flash-lite ~5 s;
# 3.8-flash travou 90 s; Pro/gemini-4 = cota 0).
GEMINI_MODELOS = ["gemini-3.5-flash", "gemini-3.1-flash-lite"]
GEMINI_RAPIDO = ["gemini-3.1-flash-lite", "gemini-3.5-flash"]
CODEX_BASE = Path.home() / "AppData" / "Local" / "OpenAI" / "Codex" / "bin"


class AgenteIndisponivel(Exception):
    pass


def _log(**kw):
    LOG.parent.mkdir(exist_ok=True)
    kw["quando"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(kw, ensure_ascii=False) + "\n")


# ---------------------------------------------------------------- Gemini
def _chave():
    k = os.environ.get("GEMINI_API_KEY")
    if not k:
        raise AgenteIndisponivel("GEMINI_API_KEY não está definida no Windows")
    return k


def gemini_enviar_arquivo(caminho, espera_max=300):
    """Sobe um vídeo/imagem para a Files API e espera ficar ACTIVE. Devolve (uri, mime)."""
    caminho = Path(caminho)
    mime = mimetypes.guess_type(caminho.name)[0] or "application/octet-stream"
    tam = caminho.stat().st_size
    h = {"x-goog-api-key": _chave()}
    r = requests.post(f"{API}/upload/v1beta/files", headers={**h,
        "X-Goog-Upload-Protocol": "resumable", "X-Goog-Upload-Command": "start",
        "X-Goog-Upload-Header-Content-Length": str(tam), "X-Goog-Upload-Header-Content-Type": mime,
        "Content-Type": "application/json"}, json={"file": {"display_name": caminho.name}}, timeout=60)
    r.raise_for_status()
    url = r.headers["X-Goog-Upload-URL"]
    # bytes inteiros (com o objeto-arquivo o requests travava no Windows; testado 21/11)
    r = requests.post(url, headers={"X-Goog-Upload-Offset": "0", "X-Goog-Upload-Command": "upload, finalize"},
                      data=caminho.read_bytes(), timeout=900)
    r.raise_for_status()
    info = r.json()["file"]
    nome, t0 = info["name"], time.time()
    while info.get("state") == "PROCESSING" and time.time() - t0 < espera_max:
        time.sleep(4)
        info = requests.get(f"{API}/v1beta/{nome}", headers=h, timeout=60).json()
    if info.get("state") != "ACTIVE":
        raise AgenteIndisponivel(f"arquivo não ficou pronto no Gemini: {info.get('state')}")
    return info["uri"], mime


def gemini(prompt, arquivos=(), modelos=None, json_saida=False, timeout=240, tarefa="", media_baixa=False):
    """Pergunta ao Gemini. `arquivos` = caminhos locais (vídeo/imagem) que sobem pela Files API.
    Tenta cada modelo da lista; 429/503/timeout passa ao próximo. Devolve (texto, modelo)."""
    partes = []
    for a in arquivos:
        uri, mime = gemini_enviar_arquivo(a)
        partes.append({"file_data": {"file_uri": uri, "mime_type": mime}})
    partes.append({"text": prompt})
    corpo = {"contents": [{"parts": partes}]}
    cfg = {}
    if json_saida:
        cfg["responseMimeType"] = "application/json"
    if media_baixa:  # vídeo longo: ~66 tokens/frame em vez de ~258, para caber na cota grátis
        cfg["mediaResolution"] = "MEDIA_RESOLUTION_LOW"
    if cfg:
        corpo["generationConfig"] = cfg
    erros = []
    # 3 rodadas pela lista de modelos, com pausa de 30 s e 60 s: o plano grátis dá 503 "high demand" às vezes.
    lista = [m for rodada in range(3) for m in (modelos or GEMINI_MODELOS)]
    n = len(modelos or GEMINI_MODELOS)
    for i, m in enumerate(lista):
        if i and i % n == 0:
            time.sleep(30 * (i // n))
        t0 = time.time()
        try:
            r = requests.post(f"{API}/v1beta/models/{m}:generateContent", headers={"x-goog-api-key": _chave()},
                              json=corpo, timeout=timeout)
            if r.status_code != 200:
                msg = r.json().get("error", {}).get("message", r.text)[:160]
                erros.append(f"{m}: HTTP {r.status_code} {msg}")
                _log(agente="gemini", modelo=m, tarefa=tarefa, ok=False, seg=round(time.time() - t0, 1), erro=erros[-1])
                continue
            d = r.json()
            texto = "".join(p.get("text", "") for p in d["candidates"][0]["content"]["parts"])
            _log(agente="gemini", modelo=d.get("modelVersion", m), tarefa=tarefa, ok=True,
                 seg=round(time.time() - t0, 1), tokens=d.get("usageMetadata", {}).get("totalTokenCount"))
            return texto, d.get("modelVersion", m)
        except (requests.Timeout, requests.ConnectionError, KeyError) as e:
            erros.append(f"{m}: {type(e).__name__}")
            _log(agente="gemini", modelo=m, tarefa=tarefa, ok=False, seg=round(time.time() - t0, 1), erro=erros[-1])
    raise AgenteIndisponivel("Gemini sem resposta: " + " | ".join(erros))


# ---------------------------------------------------------------- Codex
def _codex_appx():
    """30/11: o app Codex da Microsoft Store traz o CLI em WindowsApps\\OpenAI.Codex_*\\app\\resources\\codex.exe
    (não copia mais para AppData\\Local\\OpenAI\\Codex\\bin)."""
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-AppxPackage OpenAI.Codex).InstallLocation"],
                           capture_output=True, text=True, timeout=30)
        loc = r.stdout.strip().splitlines()
        return [Path(l) / "app" / "resources" / "codex.exe" for l in loc if l]
    except Exception:
        return []


def codex_exe():
    exes = sorted(CODEX_BASE.glob("*/codex.exe"), key=lambda p: p.stat().st_mtime, reverse=True)
    exes += [p for p in _codex_appx() if p.exists()]
    if not exes:
        raise AgenteIndisponivel("Codex CLI não encontrado (app Codex/ChatGPT instalado?)")
    return exes[0]


def codex(prompt, anexos_texto=None, imagens=(), timeout=600, tarefa=""):
    """Roda o Codex em modo só leitura numa pasta temporária isolada (sem acesso ao pipeline nem a config/).
    `anexos_texto` = {nome: texto} gravados nessa pasta para ele ler. Devolve (texto, 'codex')."""
    with tempfile.TemporaryDirectory(prefix="codex_bt_", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        for nome, txt in (anexos_texto or {}).items():
            (tmp / nome).write_text(txt, encoding="utf-8")
        saida = tmp / "_resposta.txt"
        cmd = [str(codex_exe()), "exec", "--skip-git-repo-check", "--ephemeral", "-s", "read-only",
               "-C", str(tmp), "-o", str(saida)]
        for im in imagens:
            cmd += ["-i", str(im)]
        cmd.append("-")
        t0 = time.time()
        try:
            p = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=timeout)
        except subprocess.TimeoutExpired:
            _log(agente="codex", tarefa=tarefa, ok=False, seg=timeout, erro="timeout")
            raise AgenteIndisponivel(f"Codex passou de {timeout} s")
        texto = saida.read_text(encoding="utf-8").strip() if saida.exists() else ""
        ok = p.returncode == 0 and bool(texto)
        _log(agente="codex", tarefa=tarefa, ok=ok, seg=round(time.time() - t0, 1),
             erro=None if ok else (p.stderr or "")[-300:])
        if not ok:
            raise AgenteIndisponivel("Codex falhou: " + (p.stderr or "")[-300:])
        return texto, "codex"


def codex_imagem(prompt, destino, referencias=(), timeout=600, tarefa=""):
    """Gera uma imagem com a ferramenta de imagem do Codex (testado 21/11: 1280x720 em ~1 min).
    Roda numa pasta temporária isolada com escrita só lá; `referencias` = imagens anexadas (ex.: frame da webcam
    para o rosto ficar parecido). Copia o resultado para `destino` e devolve o caminho."""
    destino = Path(destino)
    with tempfile.TemporaryDirectory(prefix="codex_img_", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        cmd = [str(codex_exe()), "exec", "--skip-git-repo-check", "--ephemeral", "-s", "workspace-write",
               "-C", str(tmp)]
        for im in referencias:
            cmd += ["-i", str(im)]
        cmd.append("-")
        pedido = (prompt + "\n\nUse a sua ferramenta de geração de imagem. Salve o resultado como saida.png nesta "
                  "pasta. Não escreva nenhum outro arquivo.")
        t0 = time.time()
        try:
            p = subprocess.run(cmd, input=pedido, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=timeout)
        except subprocess.TimeoutExpired:
            _log(agente="codex-imagem", tarefa=tarefa, ok=False, seg=timeout, erro="timeout")
            raise AgenteIndisponivel(f"Codex (imagem) passou de {timeout} s")
        pngs = sorted(tmp.glob("*.png"), key=lambda q: q.stat().st_mtime)
        ok = bool(pngs)
        _log(agente="codex-imagem", tarefa=tarefa, ok=ok, seg=round(time.time() - t0, 1),
             erro=None if ok else (p.stderr or p.stdout or "")[-300:])
        if not ok:
            raise AgenteIndisponivel("Codex não gerou imagem: " + (p.stderr or p.stdout or "")[-300:])
        destino.parent.mkdir(parents=True, exist_ok=True)
        # O arquivo escrito pelo sandbox do Codex às vezes fica sem permissão de leitura para o Bruno (21/11).
        # O original da imagem fica em ~/.codex/generated_images/<sessão>/: pega o mais novo criado nesta chamada.
        gerada = sorted((p_ for p_ in (Path.home() / ".codex" / "generated_images").rglob("*.png")
                         if p_.stat().st_mtime >= t0 - 5), key=lambda q: q.stat().st_mtime)
        candidatos = [pngs[-1]] + gerada[::-1]
        for tentativa in range(10):
            for c in candidatos:
                try:
                    destino.write_bytes(c.read_bytes())
                    return destino
                except (PermissionError, FileNotFoundError):
                    pass
            time.sleep(2)
        raise AgenteIndisponivel(f"imagem gerada mas bloqueada: {pngs[-1]}")


# ---------------------------------------------------------------- regras de texto
PROIBIDOS = {"abate": "kill", "abates": "kills", "abatido": "morto", "abater": "matar", "eliminação": "kill",
             "eliminações": "kills"}


def checar_texto(t):
    """Devolve a lista de problemas de linguagem (regra 4 do AGENTS.md e CLAUDE.md > Textos)."""
    import re
    probs = []
    for w, certo in PROIBIDOS.items():
        if re.search(rf"\b{w}\b", t, re.I):
            probs.append(f"'{w}' -> usar '{certo}'")
    if re.search(r"\(\s*\d+\s*/\s*\d+\s*/\s*\d+\s*\)", t):
        probs.append("KDA entre parênteses")
    return probs


def corrigir_texto(t):
    import re
    for w, certo in PROIBIDOS.items():
        t = re.sub(rf"\b{w}\b", certo, t, flags=re.I)
    return t


# ---------------------------------------------------------------- status
def status():
    res = {}
    try:
        t, m = gemini("Responda só: OK", modelos=GEMINI_RAPIDO, timeout=60, tarefa="status")
        res["gemini"] = f"OK ({m})"
    except Exception as e:
        res["gemini"] = f"FALHA: {e}"
    try:
        t, _ = codex("Responda só: OK", timeout=180, tarefa="status")
        res["codex"] = "OK" if "OK" in t else f"resposta estranha: {t[:60]}"
    except Exception as e:
        res["codex"] = f"FALHA: {e}"
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "status":
        for k, v in status().items():
            print(f"{k:<7} {v}")
    elif a[0] == "gemini":
        print(gemini(a[1], tarefa="cli")[0])
    elif a[0] == "codex":
        print(codex(a[1], tarefa="cli")[0])
    elif a[0] == "video":
        print(gemini(a[2], arquivos=[a[1]], tarefa="cli-video")[0])
