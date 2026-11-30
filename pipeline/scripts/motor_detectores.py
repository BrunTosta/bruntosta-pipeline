"""Detectores do motor editorial (F5, 14/11) — FUNÇÕES PURAS sobre séries de números (testáveis sem vídeo). Só ANALISAM e RECOMENDAM:
nenhum detector corta, renderiza ou altera nada. Cada um devolve intervalos [(ini_s, fim_s, info)] na MESMA escala de tempo de t0.
  tela_preta   luminância média muito baixa por >= 0,5 s
  placar_aberto  centro escuro (TAB) por >= 1,5 s, sem confundir com tela preta
  monotonia    sem evento da Riot, sem voz e com pouco movimento por >= N s
  silencios    sem voz do Bruno por >= N s (informativo: silêncio não é defeito por si só)
  problemas_audio  mic mudo (global, por causa do noise gate), estouro (clipping), saltos bruscos de volume com o gate aberto
Limiares são HIPÓTESES iniciais (medidas de 09 a 11/11 no pipeline atual); a calibração é com a marcação do Bruno.
"""
import numpy as np

LIM_PRETO = 14.0          # luminância média 0-255 (o mapa do LoL nunca fica abaixo disto em jogo)
LIM_TAB = 0.50            # fração de pixels escuros no centro. Medido em 14/11 na prévia B (320x180): TAB 0,64-0,70; tela de morte 0,30-0,37; jogo normal 0,04-0,28.
                          # (o limiar 0,25 do short_v2 confundia a tela cinza/vermelha de morte com placar = o "falso TAB" da passagem de 14/11)
MIN_PRETO, MIN_TAB = 0.5, 1.5


def intervalos(mascara, passo, minimo, t0=0.0):
    """Trechos contíguos de True com duração >= minimo -> [(ini, fim)] em segundos (t0 = tempo da amostra 0)."""
    saida, ini = [], None
    m = np.asarray(mascara, dtype=bool)
    for i, v in enumerate(list(m) + [False]):
        if v and ini is None:
            ini = i
        elif not v and ini is not None:
            if (i - ini) * passo >= minimo:
                saida.append((round(t0 + ini * passo, 2), round(t0 + i * passo, 2)))
            ini = None
    return saida


def tela_preta(luma, passo, t0=0.0):
    luma = np.asarray(luma, dtype=float)
    return [(a, b, {"tipo": "tela_preta", "luma_media": round(float(luma[int((a - t0) / passo):int((b - t0) / passo)].mean()), 1)})
            for a, b in intervalos(luma < LIM_PRETO, passo, MIN_PRETO, t0)]


def unir(lista, lacuna):
    """Funde intervalos (a, b, info) separados por <= lacuna s (um quadro de transição não quebra o placar em dois)."""
    saida = []
    for a, b, info in lista:
        if saida and a - saida[-1][1] <= lacuna:
            saida[-1] = (saida[-1][0], b, info)
        else:
            saida.append((a, b, info))
    return saida


def placar_aberto(escuro_centro, luma, passo, t0=0.0, fim_jogo=None):
    """TAB = centro escuro SEM tela preta; ignora o que vem depois do fim do jogo (a tela de vitória/derrota também escurece o centro)."""
    e, l = np.asarray(escuro_centro, dtype=float), np.asarray(luma, dtype=float)
    m = (e > LIM_TAB) & (l >= LIM_PRETO)
    if fim_jogo is not None:
        m &= (t0 + np.arange(len(m)) * passo) < fim_jogo
    bruto = [(a, b, {}) for a, b in intervalos(m, passo, 0.2, t0)]            # pedaços curtos primeiro, para poder fundir
    return [(a, b, {"tipo": "placar_aberto", "duracao": round(b - a, 1), "confianca": "alta" if b - a <= 30 else "media"})
            for a, b, _ in unir(bruto, 0.6) if b - a >= MIN_TAB]


def monotonia(movimento, voz, eventos_s, passo, t0=0.0, minimo=25.0, folga_evento=8.0, percentil=75, suavizar_s=5.0):
    """Janela monótona = sem evento da Riot a menos de 'folga_evento' s, sem voz e com movimento (mediana de 'suavizar_s' s, porque o movimento
    quadro a quadro oscila demais no LoL) abaixo do percentil. Calibrado em 14/11 na partida 1 de 10/11: 5 trechos, 157 s."""
    from scipy.ndimage import median_filter
    mov, voz = np.asarray(movimento, dtype=float), np.asarray(voz, dtype=bool)
    n = min(len(mov), len(voz))
    mov, voz = mov[:n], voz[:n]
    if suavizar_s and n:
        mov = median_filter(mov, size=max(1, int(suavizar_s / passo) | 1))
    t = t0 + np.arange(n) * passo
    perto = np.zeros(n, dtype=bool)
    for e in eventos_s:
        perto |= np.abs(t - e) <= folga_evento
    lim = np.percentile(mov, percentil) if n else 0.0
    m = (mov <= lim) & ~voz & ~perto
    return [(a, b, {"tipo": "monotonia", "duracao": round(b - a, 1)}) for a, b in intervalos(m, passo, minimo, t0)]


def silencios(voz, passo, t0=0.0, minimo=20.0):
    return [(a, b, {"tipo": "silencio", "duracao": round(b - a, 1)}) for a, b in intervalos(~np.asarray(voz, dtype=bool), passo, minimo, t0)]


def problemas_audio(mic_db, mic_pico, mix_db, passo, t0=0.0, piso_mic=None):
    """O microfone do OBS tem NOISE GATE: fora da fala a faixa fica em silêncio digital (-180 dB; medido 82% da partida 1 de 10/11). Logo:
    - mic_mudo_global: o microfone quase nunca passa de -70 dB (< 0,5% do tempo) enquanto o jogo toca = mic mudo ou faixa errada (como processar.checar_audio)
    - estouro: pico >= 0,98 por >= 3 passos
    - salto_de_volume: variação >= 25 dB entre dois passos com o gate ABERTO (os dois > -100 dB); transição gate fechado/aberto NÃO conta."""
    mic, mix, pico = np.asarray(mic_db, dtype=float), np.asarray(mix_db, dtype=float), np.asarray(mic_pico, dtype=float)
    n = min(len(mic), len(mix), len(pico))
    mic, mix, pico = mic[:n], mix[:n], pico[:n]
    saida = []
    if n and float((mic > -70).mean()) < 0.005 and float((mix > -50).mean()) > 0.5:
        saida.append((round(t0, 2), round(t0 + n * passo, 2), {"tipo": "mic_mudo_global", "duracao": round(n * passo, 1)}))
    for a_, b_ in intervalos(pico >= 0.98, passo, 3 * passo, t0):
        saida.append((a_, b_, {"tipo": "estouro", "duracao": round(b_ - a_, 2)}))
    dif = np.abs(np.diff(mic))
    for i in np.where((dif >= 25) & (mic[:-1] > -100) & (mic[1:] > -100))[0]:
        saida.append((round(t0 + (i + 1) * passo, 2), round(t0 + (i + 2) * passo, 2), {"tipo": "salto_de_volume", "db": round(float(dif[i]), 1)}))
    return sorted(saida, key=lambda x: x[0])


def sobrepoe(a, b):
    return a[0] < b[1] and a[1] > b[0]


def fracao_coberta(ini, fim, lista):
    """Fração de [ini, fim] coberta pelos intervalos de 'lista' (cada um (a, b, ...))."""
    if fim <= ini:
        return 0.0
    cob = sum(max(0.0, min(fim, b) - max(ini, a)) for a, b, *_ in lista)
    return min(1.0, cob / (fim - ini))
