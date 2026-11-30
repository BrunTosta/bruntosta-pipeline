"""Integridade dos vídeos (Bruno, 22/11 — regra 10 do AGENTS.md).

Três classes de arquivo, separadas formalmente:
  MASTER    vídeo horizontal final que vai ao canal (>= 1920x1080). Nunca recomprimido nem trocado.
  VERTICAL  Short final que vai ao canal (>= 1080x1920). Mesmo status do MASTER.
  PREVIEW   cópia comprimida (celular_, celular_leve_, _leve_, _rev720_, preview_ ou < 1080 no lado menor):
            SÓ transporte e conferência de conteúdo. Nunca vai ao canal, nunca é fonte de auditoria visual final.

Ficha de cada arquivo = caminho, classe, sha256, bytes, data de modificação, resolução, fps, codec, bitrate, duração.
Revisões e lotes guardam a ficha; se o sha256 do arquivo mudar, a revisão deixa de valer e a aprovação cai.

Uso:
  .venv\\Scripts\\python.exe scripts\\integridade.py ficha <video.mp4>
  .venv\\Scripts\\python.exe scripts\\integridade.py lote <lote.json>        (confere os itens, não muda nada)
  .venv\\Scripts\\python.exe scripts\\integridade.py selar <lote.json>       (grava a ficha de cada item no lote)
"""
import hashlib
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parents[1]
DATA_REGRA = "2026-11-22"   # lotes com data anterior (ex.: MF 27/11) não são tocados nem exigidos
PREFIXOS_PREVIEW = ("celular_", "celular_leve_", "_leve_", "_rev720_", "preview_", "leve_")


def caminho(p):
    p = Path(p)
    return p if p.is_absolute() else PASTA / p


def sha256(p, bloco=8 * 1024 * 1024):
    h = hashlib.sha256()
    with open(caminho(p), "rb") as f:
        while True:
            b = f.read(bloco)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def sonda(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=codec_name,profile,width,height,r_frame_rate,bit_rate:format=duration,bit_rate",
                        "-of", "json", str(caminho(p))], capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    s, f = d["streams"][0], d["format"]
    n, q = (int(x) for x in s["r_frame_rate"].split("/"))
    return {"largura": s["width"], "altura": s["height"], "fps": round(n / q, 3), "codec": f"{s['codec_name']} {s.get('profile', '')}".strip(),
            "bitrate_video_kbps": round(int(s.get("bit_rate") or f.get("bit_rate") or 0) / 1000),
            "duracao_s": round(float(f["duration"]), 3)}


def classe(p, info=None):
    nome = Path(p).name.lower()
    if nome.startswith(PREFIXOS_PREVIEW):
        return "PREVIEW"
    info = info or sonda(p)
    w, h = info["largura"], info["altura"]
    if min(w, h) < 1080:
        return "PREVIEW"
    return "VERTICAL" if h > w else "MASTER"


def ficha(p, com_hash=True):
    c = caminho(p)
    info = sonda(c)
    st = c.stat()
    try:
        rel = str(c.resolve().relative_to(PASTA)).replace("\\", "/")
    except ValueError:
        rel = str(c)
    f = {"caminho": rel, "classe": classe(c, info), "bytes": st.st_size,
         "modificado": datetime.fromtimestamp(st.st_mtime).isoformat(timespec="seconds"), **info}
    if com_hash:
        f["sha256"] = sha256(c)
    return f


def exigir_final(p):
    """Erro se o arquivo for PREVIEW (não pode ser fonte de revisão final nem ir ao canal)."""
    f = ficha(p, com_hash=False)
    if f["classe"] == "PREVIEW":
        raise ValueError(f"{Path(p).name} é PREVIEW ({f['largura']}x{f['altura']}): só serve para transporte/conferência "
                         "de conteúdo. Use o MASTER/VERTICAL final (regra 10).")
    return f


def revisao_vale(revisao, video):
    """Uma revisão só vale se foi feita a partir DESTE conteúdo (mesmo sha256) e de um arquivo final."""
    m = (revisao or {}).get("master") or {}
    if not m.get("sha256"):
        return False, "revisão sem ficha do MASTER (antiga ou copiada)"
    if m.get("classe") == "PREVIEW":
        return False, "revisão feita sobre PREVIEW"
    atual = sha256(video)
    if m["sha256"] != atual:
        return False, "o MASTER mudou depois da revisão (sha256 diferente)"
    return True, "ok"


def conferir_lote(lote):
    """Lista de problemas de integridade de um lote (vazia = ok). Lotes antes de DATA_REGRA passam."""
    if str(lote.get("data", "")) < DATA_REGRA:
        return []
    probs = []
    for it in lote.get("itens", []):
        nome = Path(it.get("ficheiro", "?")).name
        c = caminho(it.get("ficheiro", ""))
        if not c.exists():
            probs.append(f"{nome}: arquivo não existe")
            continue
        selo = it.get("master") or {}
        cl = classe(c)
        if cl == "PREVIEW":
            probs.append(f"{nome}: é PREVIEW, não pode ir ao canal")
        if not selo.get("sha256"):
            probs.append(f"{nome}: lote sem sha256 do MASTER (use integridade.py selar)")
        elif sha256(c) != selo["sha256"]:
            probs.append(f"{nome}: MASTER mudou depois do selo (sha256 diferente) — aprovação invalidada")
    return probs


def invalidar_se_mudou(lote_p):
    """Se o lote estava aprovado e algum MASTER mudou, grava aprovado=false + motivo no próprio lote."""
    lote_p = caminho(lote_p)
    lote = json.loads(lote_p.read_text(encoding="utf-8"))
    probs = conferir_lote(lote)
    mudou = [p for p in probs if "mudou" in p]
    if mudou and lote.get("aprovado"):
        lote["aprovado"] = False
        lote["aprovacao_invalidada"] = {"quando": datetime.now().isoformat(timespec="seconds"), "motivo": mudou}
        lote_p.write_text(json.dumps(lote, ensure_ascii=False, indent=1), encoding="utf-8")
    return lote, probs


def selar(lote_p):
    lote_p = caminho(lote_p)
    lote = json.loads(lote_p.read_text(encoding="utf-8"))
    for it in lote["itens"]:
        it["master"] = ficha(it["ficheiro"])
    lote_p.write_text(json.dumps(lote, ensure_ascii=False, indent=1), encoding="utf-8")
    return lote


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "ficha":
        print(json.dumps(ficha(a[1]), ensure_ascii=False, indent=1))
    elif a and a[0] == "lote":
        print("\n".join(conferir_lote(json.loads(caminho(a[1]).read_text(encoding="utf-8")))) or "ok")
    elif a and a[0] == "selar":
        print(json.dumps([i["master"] for i in selar(a[1])["itens"]], ensure_ascii=False, indent=1))
    else:
        print(__doc__)
