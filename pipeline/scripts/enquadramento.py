"""Enquadramento inteligente dos Shorts (21/11, prioridade 2 do Bruno): "mostrar meu campeão E o inimigo/alvo da jogada".

Substitui só a TRILHA da câmera do short_dia.py (render_jogo_aberto continua o mesmo: Rift Pop, faixa aberta + fundo borrado).
PADRÃO desde 21/11 (aprovado pelo Bruno). Voltar para a câmera de 19/11:  setx SHORTS_CAMERA aberta

O que muda em relação à câmera "aberta":
  1. ALVOS RELEVANTES em vez de "todo mundo": inimigo que está levando dano (a barra de vida encolheu), inimigo perto do
     Bruno (< 560 px) e, na janela de uma kill da Riot (−3 s…+2 s), todos os inimigos visíveis por perto.
     Inimigo longe e parado não abre a câmera à toa (menos zoom-out desnecessário).
  2. ANTECIPAÇÃO: o vídeo já está gravado, então a janela olha 1 s À FRENTE e segura 0,6 s depois — o alvo já está no quadro
     quando a skill acerta (a câmera antiga reagia ~1 s atrasada por causa do filtro).
  3. SUAVE: centro e abertura com filtro gaussiano sem atraso (nada de tranco); limite de velocidade do centro.
  4. A abertura é a MÍNIMA que cabe o Bruno + alvos (com folga para o corpo e a animação), não "abre de vez" em toda kill
     do mapa (kills longe da tela não são jogada do Short).

LIMITE (sinalizado, não inventado): os campeões são achados pela BARRA DE VIDA na tela (verde = Bruno, vermelha = inimigo).
Não vê: alvo sem barra (minion, torre, monstro, skillshot no vazio), inimigo invisível (Nocturne com ult, moita, Twitch),
barra escondida por efeito. Aliados (barra azul) e objetivos (dragão/barão) ainda NÃO entram — a cor deles mistura com o mapa.
Quando não há barra nenhuma, a câmera fica no último lugar conhecido do Bruno.
"""
import cv2
import numpy as np

LARG_MAX = 1560
H_APERTADO = 700
JOGO_SRC_H = 860
MARGEM_X, MARGEM_Y = 230, 300          # folga em volta da barra: corpo + animação da skill
PERTO = 560


def barras(fr):
    """Como short_v2._barras, mas devolve (x_centro, y, largura_preenchida) — a largura serve para ver quem leva dano."""
    hsv = cv2.cvtColor(fr, cv2.COLOR_BGR2HSV)
    h, s_, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]
    out = {}
    for nome, m in {"verde": (h > 45) & (h < 70) & (s_ > 110) & (v > 120),
                    "vermelho": ((h < 8) | (h > 172)) & (s_ > 130) & (v > 120)}.items():
        m = m.astype(np.uint8)
        m[JOGO_SRC_H - 80:, :] = 0
        m[:60, :] = 0
        m[:, 1640:] = 0
        _, _, st, _ = cv2.connectedComponentsWithStats(m)
        pecas = sorted((int(a[0]), int(a[1]), int(a[2])) for a in st[1:]
                       if 7 <= a[3] <= 12 and 12 <= a[2] <= 115 and a[4] > 0.7 * a[2] * a[3])
        juntas = []
        for x, y, w in pecas:
            if juntas and abs(juntas[-1][1] - y) <= 3 and x - (juntas[-1][0] + juntas[-1][2]) <= 12:
                juntas[-1][2] = x + w - juntas[-1][0]
            else:
                juntas.append([x, y, w])
        out[nome] = [(x + w / 2, y, w) for x, y, w in juntas]
    return out


def recorte(cx, cy, A):
    """Mesma conta do render_jogo_aberto (sem tremor): retângulo da fonte (x0, y0, w, h)."""
    h = H_APERTADO + (1080 - H_APERTADO) * min(1.0, A * 1.6)
    w = h * 9 / 16 + (LARG_MAX - h * 9 / 16) * A
    x0 = float(np.clip(cx - w / 2, 0, 1920 - w))
    y0 = float(np.clip(cy - h * 0.46, 0, 1080 - h))
    return x0, y0, w, h


_GRADE = np.linspace(0, 1, 201)
_LARG = np.array([recorte(960, 540, a)[2] for a in _GRADE])
_ALT = np.array([recorte(960, 540, a)[3] for a in _GRADE])


def abertura_minima(larg, alt):
    ok = np.nonzero((_LARG >= larg) & (_ALT >= alt))[0]
    return float(_GRADE[ok[0]]) if len(ok) else 1.0


def amostrar(video, a, b, passo=0.2):
    """[(t_rel, bruno(x,y), [inimigos (x,y,w)])] — leitura do vídeo, sem decidir nada."""
    cap = cv2.VideoCapture(str(video))
    res, eu = [], None
    t = a
    while t <= b + 1e-6:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, fr = cap.read()
        br = barras(fr) if ok else {"verde": [], "vermelho": []}
        if br["verde"]:
            ref = eu or (960.0, 480.0)
            eu = min(br["verde"], key=lambda p: abs(p[0] - ref[0]) + abs(p[1] - ref[1]))[:2]
        res.append((t - a, eu, br["vermelho"]))
        t += passo
    cap.release()
    return res


def relevantes(amostras, a, kills, passo=0.2):
    """Para cada amostra: lista de pontos (x, y) que PRECISAM aparecer (Bruno + alvos)."""
    out, ant = [], []
    for t, eu, inim in amostras:
        eu = eu or (960.0, 480.0)
        perto = [p for p in inim if abs(p[0] - eu[0]) < 900 and abs(p[1] - eu[1]) < 480]
        em_kill = any(k - 3 <= a + t <= k + 2 for k in kills)
        alvo = []
        for p in perto:
            d = abs(p[0] - eu[0]) + abs(p[1] - eu[1]) * 1.3
            prev = min(ant, key=lambda q: abs(q[0] - p[0]) + abs(q[1] - p[1]), default=None)
            dano = prev is not None and abs(prev[0] - p[0]) < 120 and abs(prev[1] - p[1]) < 80 and p[2] < prev[2] - 3
            if em_kill or dano or d < PERTO:
                alvo.append(p[:2])
        out.append([eu] + alvo)
        ant = inim
    return out


def trilha_alvos(video, a, b, kills=(), passo=0.2, amostras=None):
    """(t, cx, cy, abertura) no mesmo formato da trilha_aberta do short_dia."""
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    am = amostras or amostrar(video, a, b, passo)
    rel = relevantes(am, a, kills, passo)
    n = len(rel)
    # antecipação SÓ dos alvos: olha 1 s à frente e segura 0,6 s (janela não-causal, vídeo já gravado).
    # O Bruno entra pela posição do momento; sozinho, a câmera fica apertada como no Rift Pop aprovado.
    fr_, at = int(round(1.0 / passo)), int(round(0.6 / passo))
    X0, X1, Y0, Y1 = (np.zeros(n) for _ in range(4))
    for i in range(n):
        bx, by = rel[i][0]
        alvos = [p for r in rel[max(0, i - at):i + fr_ + 1] for p in r[1:]]
        mb = MARGEM_X if alvos else 150
        xs = [bx - mb, bx + mb] + [p[0] - MARGEM_X for p in alvos] + [p[0] + MARGEM_X for p in alvos]
        ys = [by] + [p[1] for p in alvos]
        X0[i], X1[i] = min(xs), max(xs)
        Y0[i] = min(ys) + 70 - (MARGEM_Y if alvos else 250)
        Y1[i] = max(ys) + 70 + (MARGEM_Y * 0.8 if alvos else 200)
    A = np.array([abertura_minima(X1[i] - X0[i], Y1[i] - Y0[i]) for i in range(n)])
    A = maximum_filter1d(A, int(round(0.8 / passo)) | 1, mode="nearest")   # não fecha e reabre em menos de 0,8 s
    A = np.clip(gaussian_filter1d(A, 0.35 / passo, mode="nearest"), 0, 1)
    cx = gaussian_filter1d((X0 + X1) / 2, 0.45 / passo, mode="nearest")
    cy = gaussian_filter1d((Y0 + Y1) / 2 + 0.0, 0.45 / passo, mode="nearest")
    vmax = 900 * passo                          # centro anda no máximo ~900 px/s (sem tranco)
    for i in range(1, n):
        cx[i] = cx[i - 1] + np.clip(cx[i] - cx[i - 1], -vmax, vmax)
        cy[i] = cy[i - 1] + np.clip(cy[i] - cy[i - 1], -vmax, vmax)
    # o centro vertical do recorte usa 0,46 h acima do centro: compensa para o meio da caixa
    hs = np.array([recorte(960, 540, x)[3] for x in A])
    cy = cy + hs * (0.46 - 0.5)
    t = np.array([r[0] for r in am])
    return np.stack([t, cx, cy, A], axis=1)


def cobertura(amostras, rel, trilha):
    """Mede, em cada amostra, quantos pontos obrigatórios (Bruno + alvos) ficaram dentro do recorte."""
    tot = dentro = bruno_fora = 0
    alvo_tot = alvo_dentro = 0
    for i, (t, _, _) in enumerate(amostras):
        cx, cy, A = (np.interp(t, trilha[:, 0], trilha[:, k]) for k in (1, 2, 3))
        x0, y0, w, h = recorte(cx, cy, A)
        for j, (x, y) in enumerate(rel[i]):
            ok = x0 + 40 <= x <= x0 + w - 40 and y0 <= y + 70 <= y0 + h
            tot += 1
            dentro += ok
            if j == 0:
                bruno_fora += not ok
            else:
                alvo_tot += 1
                alvo_dentro += ok
    return {"pontos": tot, "dentro_%": round(100 * dentro / max(tot, 1), 1),
            "alvos": alvo_tot, "alvos_dentro_%": round(100 * alvo_dentro / max(alvo_tot, 1), 1),
            "bruno_fora_amostras": bruno_fora,
            "abertura_media": round(float(np.mean([np.interp(a[0], trilha[:, 0], trilha[:, 3]) for a in amostras])), 2)}
