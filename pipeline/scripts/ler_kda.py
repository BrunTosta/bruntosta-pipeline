"""Lê o KDA (kills/mortes/assists) do HUD ao longo de uma gravação e encontra kills, mortes e multikills.

Uso:
  .venv\\Scripts\\python.exe scripts\\ler_kda.py --calibrar           (aprende os dígitos a partir de config\\kda_calibracao.json)
  .venv\\Scripts\\python.exe scripts\\ler_kda.py <projeto>             (lê a gravação do projeto → trabalho\\<projeto>\\kda.json)

Como funciona: recorta a zona do KDA (config\\layouts.json → "kda") 2x por segundo, amplia 4x, separa os
caracteres e compara cada um com modelos dos dígitos 0–9 e da barra "/". Um valor só conta quando se mantém
1,5 s e nunca desce (o KDA só sobe). Kills a menos de 10 s umas das outras = multikill (double, triple...).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

PASTA = Path(__file__).resolve().parent.parent
TRABALHO = PASTA / "trabalho"
LAYOUTS = json.loads((PASTA / "config" / "layouts.json").read_text(encoding="utf-8"))
CALIBRACAO = PASTA / "config" / "kda_calibracao.json"
FPS = 2
ESCALA = 4
NORM = (16, 24)          # tamanho normalizado de cada caractere (largura, altura)
MULTI = {2: "double kill", 3: "triple kill", 4: "quadra kill", 5: "penta kill"}
JANELA_MULTI = 10.0


def modelos_ficheiro(formato):
    f = PASTA / "config" / f"kda_modelos_{formato}.npz"
    if formato == "2560x1440" and not f.exists():  # 04/12: gravação 1440p usa os dígitos de 1080p (normalizados)
        f = PASTA / "config" / "kda_modelos_1920x1080.npz"
    return f


def extrair(video, layout, inicio=None, n=None):
    """Recortes do KDA em tons de cinzento, 2 por segundo, ampliados 4x."""
    x, y, w, h = layout["kda"]
    cmd = ["ffmpeg", "-v", "error"]
    if inicio is not None:
        cmd += ["-ss", str(inicio)]
    cmd += ["-hwaccel", "cuda", "-i", str(video)]
    if n is not None:
        cmd += ["-frames:v", str(n)]
    cmd += ["-vf", f"fps={FPS},crop={w}:{h}:{x}:{y},scale={w * ESCALA}:{h * ESCALA}:flags=lanczos,format=gray",
            "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h * ESCALA, w * ESCALA)


def caracteres(img):
    """Separa os caracteres brancos (componentes ligados), da esquerda para a direita."""
    _, bin_ = cv2.threshold(img, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    if img.max() < 120:  # nada claro no recorte (ecrã preto, loja por cima...)
        return []
    n, _, stats, _ = cv2.connectedComponentsWithStats(bin_, connectivity=8)
    altura = img.shape[0]
    caixas = []
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if h < altura * 0.35 or area < 12 * ESCALA:  # ruído ou pedaços de fundo
            continue
        caixas.append([x, y, x + w, y + h])
    caixas.sort()
    juntas = []  # junta pedaços do mesmo caractere (sobreposição horizontal)
    for c in caixas:
        if juntas and c[0] < juntas[-1][2] - 2:
            j = juntas[-1]
            juntas[-1] = [min(j[0], c[0]), min(j[1], c[1]), max(j[2], c[2]), max(j[3], c[3])]
        else:
            juntas.append(c)
    return [cv2.resize(bin_[y0:y1, x0:x1], NORM, interpolation=cv2.INTER_AREA).astype(np.float32) / 255
            for x0, y0, x1, y1 in juntas]


def classificar(c, modelos):
    melhor, pont = None, -1.0
    a = c - c.mean()
    for car, m in modelos.items():
        b = m - m.mean()
        corr = float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-9))
        if corr > pont:
            melhor, pont = car, corr
    return melhor, pont


def ler_frame(img, modelos, minimo=0.55):
    texto = ""
    for c in caracteres(img):
        car, pont = classificar(c, modelos)
        if pont < minimo:
            return None
        texto += car
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{1,2})", texto)
    return tuple(int(g) for g in m.groups()) if m else None


# ---------------------------------------------------------------- calibração

def calibrar():
    cal = json.loads(CALIBRACAO.read_text(encoding="utf-8"))
    for formato, exemplos in cal.items():
        if formato.startswith("_"):
            continue
        layout = LAYOUTS[formato]
        amostras = {}
        usados = 0
        for ex in exemplos:
            video = (PASTA / ex["video"]).resolve()
            if not video.exists():
                print(f"  (falta {video.name}, a saltar)")
                continue
            for img in extrair(video, layout, ex["t"], 4):
                cs = caracteres(img)
                if len(cs) == len(ex["kda"]):
                    usados += 1
                    for c, car in zip(cs, ex["kda"]):
                        amostras.setdefault(car, []).append(c)
        modelos = {car: np.mean(v, axis=0) for car, v in amostras.items()}
        np.savez(modelos_ficheiro(formato), **{f"c{ord(k)}": v for k, v in modelos.items()})
        falta = [d for d in "0123456789/" if d not in modelos]
        print(f"{formato}: {usados} frames usados; caracteres: {''.join(sorted(modelos))}"
              + (f"  FALTAM: {falta}" if falta else ""))
        # verificação: reler os exemplos com os modelos aprendidos
        certos = total = 0
        for ex in exemplos:
            video = (PASTA / ex["video"]).resolve()
            if not video.exists():
                continue
            for img in extrair(video, layout, ex["t"], 4):
                total += 1
                lido = ler_frame(img, modelos)
                certos += lido is not None and "/".join(map(str, lido)) == ex["kda"]
        print(f"   releitura dos exemplos: {certos}/{total} certos")


def carregar_modelos(formato):
    f = modelos_ficheiro(formato)
    if not f.exists():
        raise SystemExit(f"Sem modelos para {formato}: corre primeiro ler_kda.py --calibrar")
    d = np.load(f)
    return {chr(int(k[1:])): d[k] for k in d.files}


# ---------------------------------------------------------------- leitura de uma gravação

def linha_do_tempo(leituras, estavel=3, salto_max=4, nova_partida_s=90):
    """Valores confirmados: iguais em 'estavel' frames seguidos, nunca a descer, sem saltos absurdos.
    Cada ponto: (t, K, D, A, partida, segundos_sem_leitura_antes). Pausa longa + KDA baixo = nova partida."""
    atual, tl, partida, ultima_valida = None, [], 0, None
    for i in range(len(leituras) - estavel + 1):
        v = leituras[i]
        if v is None:
            continue
        sem_leitura = (i - ultima_valida) / FPS if ultima_valida is not None else 0.0
        ultima_valida = i
        if any(leituras[i + k] != v for k in range(1, estavel)):
            continue
        t = i / FPS
        if atual is not None and sum(v) <= 3 and sum(v) < sum(atual) and sem_leitura >= nova_partida_s:
            atual, partida = None, partida + 1  # o KDA voltou ao início depois de uma pausa: partida seguinte
        if atual is None:
            if sum(v) <= 6:  # começo da partida: KDA baixo
                atual = v
                tl.append((t, *v, partida, sem_leitura))
            continue
        if v != atual and all(n >= o for n, o in zip(v, atual)) and sum(v) - sum(atual) <= salto_max:
            atual = v
            tl.append((t, *v, partida, sem_leitura))
    return tl


def eventos(tl, lacuna_max=8.0):
    """Kills/mortes/assists com o tempo em que apareceram. Vários kills que surgem de uma vez depois de
    mais de 'lacuna_max' s sem leitura não contam como multikill (não sabemos quando aconteceram)."""
    kills, mortes, assists, incertos = [], [], [], []
    for p0, p1 in zip(tl, tl[1:]):
        if p1[4] != p0[4]:
            continue  # mudança de partida
        (t1, k1, d1, a1), (k0, d0, a0) = p1[:4], p0[1:4]
        if k1 - k0 >= 2 and p1[5] > lacuna_max:
            incertos += [t1] * (k1 - k0)
        else:
            kills += [t1] * (k1 - k0)
        mortes += [t1] * (d1 - d0)
        assists += [t1] * (a1 - a0)
    multis, grupo = [], []
    for t in kills:
        if grupo and t - grupo[-1] > JANELA_MULTI:
            if len(grupo) >= 2:
                multis.append(grupo)
            grupo = []
        grupo.append(t)
    if len(grupo) >= 2:
        multis.append(grupo)
    multikills = [{"tipo": MULTI.get(len(g), f"{len(g)} kills"), "kills": len(g), "inicio_s": g[0], "fim_s": g[-1],
                   "segundos": round(g[-1] - g[0], 1)} for g in multis]
    return sorted(kills + incertos), mortes, assists, multikills, incertos


def tem_modelos(formato):
    return modelos_ficheiro(formato).exists() and "kda" in LAYOUTS.get(formato, {})


def ler(projeto):
    pasta = TRABALHO / projeto
    info = json.loads((pasta / "momentos.json").read_text(encoding="utf-8"))
    resultado = ler_video(Path(info["gravacao"]), info["formato"])
    (pasta / "kda.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")
    return resultado


def ler_video(video, formato):
    modelos = carregar_modelos(formato)
    print(f"  a ler o KDA de {video.name}...")
    imgs = extrair(video, LAYOUTS[formato])
    leituras = [ler_frame(img, modelos) for img in imgs]
    idx = [i for i, l in enumerate(leituras) if l is not None]
    validas = len(idx)
    # o HUD só existe dentro da partida → primeira/última leitura = início/fim real do jogo
    # (ignora leituras soltas: exige 10 válidas nos 15 s seguintes/anteriores)
    densas = [i for i in idx if sum(1 for j in idx if abs(j - i) <= 15 * FPS) >= 10]
    tl = linha_do_tempo(leituras)
    kills, mortes, assists, multikills, incertos = eventos(tl)
    finais = {}
    for p in tl:
        finais[p[4]] = "/".join(map(str, p[1:4]))  # KDA final de cada partida da gravação
    final = " | ".join(finais.values()) if finais else None
    resultado = {"gravacao": str(video), "frames": len(leituras), "leituras_validas_pct": round(100 * validas / max(1, len(leituras)), 1),
                 "kda_final": final,
                 "hud_inicio_s": densas[0] / FPS if densas else None, "hud_fim_s": densas[-1] / FPS if densas else None,
                 "timeline": tl, "kills": kills, "kills_incertos": incertos, "mortes": mortes, "assists": assists,
                 "multikills": multikills}
    mm = lambda t: f"{int(t) // 60}:{int(t) % 60:02d}"
    print(f"  leituras válidas: {resultado['leituras_validas_pct']} % · KDA final {final} · "
          f"{len(kills)} kills ({len(incertos)} incertos), {len(mortes)} mortes, {len(assists)} assists")
    for m in multikills:
        print(f"   {m['tipo'].upper()}: {m['kills']} kills em {m['segundos']} s ({mm(m['inicio_s'])}–{mm(m['fim_s'])})")
    return resultado


if __name__ == "__main__":
    if "--calibrar" in sys.argv:
        calibrar()
    else:
        for p in sys.argv[1:]:
            ler(p)
