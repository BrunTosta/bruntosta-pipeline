"""Backup técnico e documental do BrunTosta (22/11). SÓ LÊ o projeto: não apaga, não move, não altera nada.

Inclui: código, automações (.bat), Rita/Gomes/diretor/memórias, prompts, configs, diretrizes, histórico de decisões,
artes/fontes/vozes originais, cenas e perfis do OBS (sem chave de transmissão), docs guardados fora do projeto,
memória do Claude, atalhos, dependências congeladas, e versões anteriores (.bak) numa pasta separada.
Não inclui: gameplays, gravações, vídeos renderizados, caches, temporários, pacotes de terceiros baixáveis.
Segredos: arquivos de credencial ficam de fora pelo nome E todo texto é varrido por padrões de chave; o que bater
sai do zip e entra na lista (sem o valor).

  .venv\\Scripts\\python.exe scripts\\backup_projeto.py <saida.zip> --docs <pasta com LEIA_PRIMEIRO.md etc.>
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path

PROJ = Path(__file__).resolve().parent.parent
HOME = Path(os.environ["USERPROFILE"])
APPDATA = Path(os.environ["APPDATA"])

VIDEO = {".mp4", ".mkv", ".mov", ".webm", ".flv", ".avi", ".wmv", ".ts", ".m4v"}
AUDIO = {".wav", ".mp3", ".m4a", ".aac", ".ogg", ".flac", ".opus"}
LIXO_EXT = {".pyc", ".pyo", ".log", ".tmp", ".lock", ".pdb", ".lib", ".exp", ".dll", ".exe", ".dylib", ".so"}
TEXTO = {".py", ".bat", ".ps1", ".cmd", ".md", ".txt", ".json", ".jsonl", ".csv", ".ini", ".cfg", ".toml", ".yaml",
         ".yml", ".html", ".js", ".css", ".svg", ".xml"}
DIR_LIXO = {".venv", "__pycache__", ".pytest_cache", "node_modules", ".git", ".mypy_cache"}

# fora do zip por inteiro (descartáveis ou de terceiros baixáveis; inventariados no LEIA_PRIMEIRO)
FORA = {"assets/memes", "recursos/herk-edit-kit", "recursos/node"}
MUSICA_OK = {"assets/music/LICENCAS.md", "assets/music/BrunTosta - Biblioteca Musical", "assets/music/Breaking the Silence"}

SEGREDO_NOME = re.compile(r"(^|[\\/])(client_secret[^\\/]*\.json|token\.json|riot_key\.txt|\.env|service\.json(\.bak)?|"
                          r"obs-multi-rtmp\.json(\.bak)?|credentials?[^\\/]*\.json)$", re.I)
SEGREDO_TEXTO = [
    ("chave Google/Gemini", re.compile(r"AIza[0-9A-Za-z_\-]{35}")),
    ("chave Anthropic", re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}")),
    ("chave OpenAI", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_\-]{32,}")),
    ("chave Groq", re.compile(r"gsk_[A-Za-z0-9]{30,}")),
    ("chave Riot", re.compile(r"RGAPI-[0-9a-fA-F\-]{30,}")),
    ("token OAuth Google", re.compile(r"ya29\.[0-9A-Za-z_\-]{20,}")),
    ("refresh_token", re.compile(r"\"refresh_token\"\s*:\s*\"[^\"]{10,}\"")),
    ("client_secret", re.compile(r"\"client_secret\"\s*:\s*\"[^\"]{8,}\"")),
    ("chave ElevenLabs", re.compile(r"\bsk_[0-9a-f]{40,}\b")),
    ("chave de transmissão YouTube", re.compile(r"\b[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}-[a-z0-9]{4}\b")),
    ("chave de transmissão (key)", re.compile(r"\"key\"\s*:\s*\"[A-Za-z0-9_\-?=&]{12,}\"")),
    ("senha", re.compile(r"\"(?:password|server_password|senha)\"\s*:\s*\"[^\"]{4,}\"", re.I)),
]


def rel(p, base):
    return p.relative_to(base).as_posix()


SO_OBS = {"chave de transmissão (key)", "chave de transmissão YouTube"}   # no resto dá falso positivo (runas do ddragon)
CAMPOS_OBS = re.compile(r"(\"(?:key|token|password|server_password|stream_key|bearer|refresh_token|access_token)\"\s*:\s*)\"[^\"]*\"|"
                        r"^((?:\w*token\w*|\w*key\w*|\w*password\w*|\w*secret\w*)\s*=\s*).*$", re.I | re.M)


def tem_segredo(caminho, obs=False):
    try:
        if caminho.stat().st_size > 8_000_000:
            return None
        t = caminho.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None
    for nome, rx in SEGREDO_TEXTO:
        if (obs or nome not in SO_OBS) and rx.search(t):
            return nome
    return None


def redigir(texto):
    """Cópia sem segredos de um arquivo do OBS: troca o VALOR de chave/token/senha por <REMOVIDO>, mantém o resto."""
    t = CAMPOS_OBS.sub(lambda m: (m.group(1) + "\"<REMOVIDO>\"") if m.group(1) else (m.group(2) + "<REMOVIDO>"), texto)
    for _, rx in SEGREDO_TEXTO:
        t = rx.sub("<REMOVIDO>", t)
    return t


class Coletor:
    def __init__(self):
        self.itens = []          # (origem Path, nome no zip)
        self.redigidos = []      # (nome no zip, texto sem segredos)
        self.segredos = []       # (caminho, motivo) — sem valor
        self.fora = {}           # categoria -> [bytes, arquivos]

    def pular(self, cat, p):
        try:
            s = p.stat().st_size
        except OSError:
            s = 0
        b = self.fora.setdefault(cat, [0, 0])
        b[0] += s
        b[1] += 1

    def add(self, p, nome):
        obs = nome.startswith("obs/")
        motivo = "arquivo de credencial (pelo nome)" if SEGREDO_NOME.search(str(p)) else None
        if not motivo and (p.suffix.lower() in TEXTO or p.suffix == "" or p.suffix.lower() == ".bak" or ".bak_" in p.name):
            motivo = tem_segredo(p, obs)
        if not motivo:
            self.itens.append((p, nome))
            return
        if obs and not nome.endswith(".bak"):     # OBS: guarda a configuração, sem o valor secreto
            limpo = redigir(p.read_text(encoding="utf-8", errors="ignore"))
            if not any((n in SO_OBS or True) and rx.search(limpo) for n, rx in SEGREDO_TEXTO):
                self.redigidos.append((nome + ".SEM_SEGREDOS", limpo))
                self.segredos.append((nome, f"{motivo} — incluída cópia .SEM_SEGREDOS"))
                return
        self.segredos.append((nome, motivo))


def coletar_projeto(c):
    for dp, dn, fn in os.walk(PROJ):
        d = Path(dp)
        r = rel(d, PROJ) if d != PROJ else ""
        dn[:] = [x for x in dn if x not in DIR_LIXO]
        for x in list(dn):
            rx = f"{r}/{x}".lstrip("/")
            if rx in FORA:
                dn.remove(x)
                for dp2, _, fn2 in os.walk(d / x):
                    for f in fn2:
                        c.pular(f"{rx} (terceiros/descartável)", Path(dp2) / f)
        top = r.split("/")[0] if r else ""
        for f in fn:
            p = d / f
            rp = f"{r}/{f}".lstrip("/")
            e = p.suffix.lower()
            if e in LIXO_EXT:
                c.pular("logs/binários/compilados", p)
                continue
            if e in VIDEO:
                c.pular("vídeos (gameplay, lives, renders, testes)", p)
                continue
            if rp.startswith("assets/music/") and not any(rp == m or rp.startswith(m + "/") for m in MUSICA_OK):
                c.pular("música da Biblioteca de Áudio do YouTube (rebaixável; lista em LICENCAS.md)", p)
                continue
            if e in AUDIO and not (rp.startswith("assets/sfx/") or rp.startswith("assets/music/")
                                   or rp.startswith("assets/vozes") or rp.startswith("recursos/")):
                c.pular("áudio de trabalho (extraído das gravações)", p)
                continue
            if top in ("trabalho", "saida", "entrada"):
                partes = r.split("/")
                if (e not in {".json", ".jsonl", ".md", ".txt", ".csv", ".py", ".html"} or p.stat().st_size > 3_000_000
                        or any(re.fullmatch(r"\d{4}-\d{2}-\d{2}_\d{2}-\d{2}-\d{2}", x) for x in partes)
                        or any(x.startswith(("tx_", "quadros", "trechos", "_rev720")) for x in partes)):
                    c.pular(f"{top}/ (cache, mídia ou processamento de gravação)", p)
                    continue
            nome = (f"_versoes_anteriores/projeto/{rp}" if (e == ".bak" or ".bak_" in f or "_antes_" in f)
                    else f"projeto/{rp}")
            c.add(p, nome)


def coletar_fora(c):
    obs = APPDATA / "obs-studio"
    for sub in ("basic",):
        for p in (obs / sub).rglob("*"):
            if p.is_file():
                c.add(p, f"obs/{rel(p, obs)}")
    for f in ("global.ini", "user.ini"):
        if (obs / f).exists():
            c.add(obs / f, f"obs/{f}")
    for dirs in [(Path(r"D:\bruntosta-backup\fora_do_teste"), "docs_fora_do_teste")]:
        base, nome = dirs
        if base.exists():
            for p in base.rglob("*"):
                if p.is_file() and p.suffix.lower() not in VIDEO:
                    c.add(p, f"{nome}/{rel(p, base)}")
    mem = HOME / ".claude" / "projects" / "C--Users-brunn-Videos" / "memory"
    for p in mem.glob("*.md"):
        c.add(p, f"memoria_claude/{p.name}")
    atalhos = [HOME / "Desktop", APPDATA / "Microsoft/Windows/Start Menu/Programs/Startup"]
    for a in atalhos:
        for p in a.glob("*.lnk"):
            if re.search(r"rita|gomes|coach|telepromp|brun|vigia", p.name, re.I):
                c.add(p, f"atalhos/{p.name}")


def ambiente(saida_txt):
    linhas = [f"Gerado {datetime.now():%d/%m/%Y %H:%M}", f"Python do .venv: "
              + subprocess.run([str(PROJ / ".venv/Scripts/python.exe"), "--version"], capture_output=True, text=True).stdout.strip()]
    try:
        linhas.append("ffmpeg: " + subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0])
    except Exception:
        linhas.append("ffmpeg: não encontrado no PATH")
    try:
        linhas.append("node: " + subprocess.run(["node", "--version"], capture_output=True, text=True).stdout.strip())
    except Exception:
        pass
    obs_plug = APPDATA / "obs-studio" / "plugin_config"
    if obs_plug.exists():
        linhas.append("Plugins do OBS com configuração: " + ", ".join(sorted(x.name for x in obs_plug.iterdir() if x.is_dir())))
    freeze = subprocess.run([str(PROJ / ".venv/Scripts/python.exe"), "-m", "pip", "freeze"], capture_output=True, text=True).stdout
    return "\n".join(linhas) + "\n", freeze


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main(destino, docs):
    c = Coletor()
    coletar_projeto(c)
    coletar_fora(c)
    amb, freeze = ambiente(None)
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    manifesto = []
    sem_comprimir = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp3", ".npz", ".zip", ".ttf", ".otf"}
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p in sorted(Path(docs).glob("*")):
            if p.is_file():
                z.write(p, p.name)
                manifesto.append((p.name, sha256(p), p.stat().st_size))
        for origem, nome in c.itens:
            try:
                tipo = zipfile.ZIP_STORED if origem.suffix.lower() in sem_comprimir else zipfile.ZIP_DEFLATED
                z.write(origem, nome, compress_type=tipo)
                manifesto.append((nome, sha256(origem), origem.stat().st_size))
            except (OSError, PermissionError) as e:
                c.segredos.append((nome, f"não lido ({type(e).__name__})"))
        for nome, texto in c.redigidos:
            z.writestr(nome, texto)
            manifesto.append((nome, hashlib.sha256(texto.encode("utf-8")).hexdigest(), len(texto.encode("utf-8"))))
        z.writestr("ambiente/versoes.txt", amb)
        z.writestr("ambiente/requirements_pip_freeze.txt", freeze)
        fora = "\n".join(f"- {k}: {v[1]} arquivos, {v[0] / 1e9:.2f} GB" for k, v in sorted(c.fora.items()))
        z.writestr("ambiente/FORA_DO_BACKUP.md", "# O que ficou fora (descartável ou rebaixável)\n\n" + fora + "\n")
        z.writestr("ambiente/SEGREDOS_EXCLUIDOS.md", "# Arquivos que ficaram fora por conter credencial (sem o valor)\n\n"
                   + "\n".join(f"- {n}: {m}" for n, m in sorted(c.segredos)) + "\n\nReconfigurar: ver LEIA_PRIMEIRO.md, seção Segredos.\n")
        z.writestr("MANIFESTO_SHA256.txt", "".join(f"{h}  {s:>12}  {n}\n" for n, h, s in manifesto))
    tot = sum(s for _, _, s in manifesto)
    print(json.dumps({"zip": str(destino), "arquivos": len(manifesto), "bytes_originais": tot,
                      "bytes_zip": destino.stat().st_size, "segredos_excluidos": len(c.segredos),
                      "fora": {k: v[1] for k, v in c.fora.items()}}, ensure_ascii=False, indent=1))
    for n, m in sorted(c.segredos):
        print(f"  SEGREDO/FORA: {n} ({m})")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or "--docs" not in a:
        print(__doc__)
        sys.exit(1)
    main(a[0], a[a.index("--docs") + 1])
