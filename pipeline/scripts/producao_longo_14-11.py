"""Longo da gravação de 14/11 (v1.2, 15/11): "Joguei com um coach de IA otimista demais" — Miss Fortune bot, derrota 4/7/3.
Edição por vídeo (como o producao_v2_partida1.py, que fez o longo V2.0): roteiro em 4 atos escrito a partir da transcrição,
das falas do Rito (faixa de mistura) e da Riot; nada inventado. NÃO altera o pipeline; não publica.

Recursos (só os que já existiam nos testes do Rito, usados com moderação, no ritmo de um longo):
- cortes alinhados às frases + compressão dos vazios (>2,4 s sem fala nem evento) e do TAB comprido;
- abertura curta (freeze da morte com o Rito seguindo + desabafo) → cards de capítulo (kit_hf, tema Miss Fortune);
- webcam em TELA CHEIA (arquivo CAM separado) só em 2 reações; câmera lenta só na explosão do Nexus;
- legendas só de falas reais (Bruno em branco; Rito em ciano com rótulo "RITO IA");
- placar "TORRES PERDIDAS / OTIMISMO DO RITO 100%" só quando cai uma torre que está no corte, e fixo no fim;
- card de chat REAL (Kayn aliado, sem nick) no Barão, pagando o "o GP escala demais" do começo;
- música (Biblioteca de Áudio do YouTube) só na abertura e nos capítulos, abaixando com a voz; DERROTA sem música;
- SFX pelo sfx_manager (catálogo com licença): tique no placar, pop no card, whoosh nos capítulos, ding no 100% final.
Uso: .venv/Scripts/python.exe -X utf8 scripts/producao_longo_14-11.py [--plano]
Saída: saida/longo_v12_2026-11-14/   Temporários: trabalho/longo_v12_2026-11-14/
"""
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kit_hf  # noqa: E402
import sfx_manager as SM  # noqa: E402
import short_v2 as SV  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
PROJ = RAIZ / "trabalho" / "2026-11-14_16-18-11"
REC = RAIZ / "entrada" / "2026-11-14 16-18-11.mp4"
CAMV = RAIZ / "entrada" / "CAM_2026-11-14_16-18-11.mp4"
CAM_OFF = -0.10                     # a CAM está 0,10 s adiantada (medido em 15/11)
OUT = RAIZ / "saida" / "longo_v12_2026-11-14"
TMP = RAIZ / "trabalho" / "longo_v12_2026-11-14"
MUSICA = RAIZ / "assets" / "music" / "acao_Like_That__Anno_Domini_Beats.mp3"   # Biblioteca de Áudio do YouTube
SR = 48000
ENC = ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "19", "-b:v", "0", "-maxrate", "30M", "-bufsize", "60M", "-pix_fmt", "yuv420p"]

RIOT = json.loads((PROJ / "riot_j1.json").read_text(encoding="utf-8"))
OFF = SV.offset_riot(PROJ, RIOT)
TRANS = json.loads((PROJ / "transcricao_medium.json").read_text(encoding="utf-8"))["segmentos"]
EVENTOS = sorted(OFF + e["t"] for k in ("kills", "mortes", "assists", "estruturas", "monstros") for e in RIOT[k] if "t" in e)
TORRES = sorted(OFF + e["t"] for e in RIOT["estruturas"] if e.get("perdemos") and e["tipo"] == "TOWER_BUILDING")

# ------------------------------------------------------------------ roteiro (tempos da GRAVAÇÃO). fixo = não alinha/comprime
LONGO = [
    # abertura: a morte no meio do "fica tranquilo" (freeze, o Rito continua) + o desabafo
    {"a": 1213.90, "b": 1219.30, "ato": "abertura", "fixo": True, "congelar": 1215.40},
    {"a": 1305.00, "b": 1309.80, "ato": "abertura", "fixo": True},
    # ato 1 — jogando com o Rito
    {"a": 308.5, "b": 320.0, "ato": "a1", "capitulo": ("JOGUEI COM UM\nCOACH DE IA", "MISS FORTUNE · BOT · EUW")},
    {"a": 326.0, "b": 348.8, "ato": "a1"},           # "qual é a melhor estratégia?" / "A gente começa focado no farm…"
    {"a": 385.5, "b": 412.5, "ato": "a1"},           # "não tô conseguindo jogar… tenho que limitar… já fica fluido"
    {"a": 445.5, "b": 477.8, "ato": "a1"},           # "vantagem de farm de 6" / Rito: "Fica tranquilo…" / "tô acertando os Q, Rito?"
    {"a": 489.5, "b": 500.5, "ato": "a1"},           # "Miss Fortune é tão boa quanto Veigar"
    {"a": 573.0, "b": 596.5, "ato": "a1"},           # GP x Yorick / Rito: "o nosso GP escala demais"
    {"a": 607.0, "b": 644.5, "ato": "a1"},           # punhal / "240 de FPS, não deu" / Rito: "tô sempre aqui com você"
    {"a": 700.0, "b": 764.0, "ato": "a1"},           # kill no Jhin, a esquiva ("dancinha perfeita"), "Miss Fortune funcionando"
    # ato 2 — o jogo desanda
    {"a": 810.5, "b": 849.0, "ato": "a2", "capitulo": ("O JOGO DESANDA", "ATO 2")},
    {"a": 908.5, "b": 931.0, "ato": "a2"},           # "não vou poder errar" / Rito: "respira fundo" / MF: "Eu sei muito bem o que estou fazendo"
    {"a": 951.5, "b": 990.0, "ato": "a2"},           # "Se eu conseguir dar B… senão morri" + a morte
    {"a": 994.5, "b": 1003.5, "ato": "a2"},          # "tá azedando pro nosso lado" / Rito: "ainda dá pra virar"
    {"a": 1048.0, "b": 1094.0, "ato": "a2"},         # kill no Jhin, "recuperamos, hein", "essa dama é muito roubada"
    # ato 3 — otimismo inabalável
    {"a": 1179.5, "b": 1193.5, "ato": "a3", "capitulo": ("OTIMISMO\nINABALÁVEL", "ATO 3")},   # "torre do top" / "não, do bot"
    {"a": 1213.90, "b": 1219.40, "ato": "a3", "fixo": True},       # o "fica tranquilo" ao vivo (a abertura era o freeze)
    {"a": 1224.0, "b": 1237.5, "ato": "a3"},         # "Katarina 2 barra 8" / Rito: "ainda dá pra virar esse jogo"
    {"a": 1281.8, "b": 1293.6, "ato": "a3", "fixo": True},          # MF: "bom pressentimento" → torre cai
    {"a": 1305.0, "b": 1317.45, "ato": "a3", "fixo": True},         # "é muito difícil" / Rito: "a união do nosso time…"
    {"a": 1317.45, "b": 1319.75, "ato": "a3", "fixo": True, "cam": True},   # "Mas o time não tem união, Rito." (webcam cheia)
    {"a": 1319.75, "b": 1327.0, "ato": "a3", "fixo": True},         # o Rito segue: "Mesmo com desafios…"
    {"a": 1330.0, "b": 1340.5, "ato": "a3"},         # kill no Jhin (17:08)
    {"a": 1346.0, "b": 1365.6, "ato": "a3"},         # morte + "eles jogaram com 2 a menos e ainda ganharam"
    {"a": 1380.5, "b": 1386.5, "ato": "a3"},         # Rito: "burst monstruoso"
    # ato 4 — o fim
    {"a": 1452.0, "b": 1470.3, "ato": "a4", "capitulo": ("O FIM", "ATO 4")},
    {"a": 1470.3, "b": 1475.4, "ato": "a4", "fixo": True, "cam": True},     # "Nossa senhora, teve que morrer 4 pessoas pra matar 1 cara"
    {"a": 1475.4, "b": 1484.0, "ato": "a4", "fixo": True},          # Rito: "bora manter a energia lá em cima"
    {"a": 1486.0, "b": 1498.6, "ato": "a4"},         # "você consegue ler o chat, Rito?" / "não fico prestando atenção no chat dos inimigos"
    {"a": 1505.0, "b": 1513.0, "ato": "a4"},         # torre do bot
    {"a": 1536.5, "b": 1560.0, "ato": "a4"},         # "me dá uma dica aí, Rito?" / a dica
    {"a": 1570.0, "b": 1602.0, "ato": "a4"},         # inibidor, morte pro Yorick, "pois é, você viu, né"
    {"a": 1653.0, "b": 1670.0, "ato": "a4", "fixo": True},          # Barão + "meio difícil, hein" + "bora manter o otimismo" (+ chat real)
    {"a": 1689.5, "b": 1699.5, "ato": "a4"},         # torre e inibidor do top
    {"a": 1714.5, "b": 1730.2, "ato": "a4", "fixo": True},          # as últimas torres e o Nexus
    {"a": 1730.2, "b": 1731.0, "ato": "fim", "fixo": True, "lento": 0.5},   # explosão do Nexus em câmera lenta
    {"a": 1731.0, "b": 1733.0, "ato": "fim", "fixo": True},          # DERROTA
    {"a": 1733.0, "b": 1749.4, "ato": "fim", "fixo": True, "quadro": 1732.6},   # pós-jogo (depois da derrota): a pergunta e a última resposta do Rito
]

# legendas: SÓ falas reais. (início na gravação, fim, quem, texto)
LEGENDAS = [
    (1214.70, 1215.95, "R", "Fica tranquilo,"), (1216.30, 1219.30, "R", "a gente consegue recuperar o espaço e virar a partida."),
    (1306.80, 1309.80, "B", "É muito difícil jogar LoL, meu Deus."),
    (308.90, 316.70, "R", "Fala, galera! Hoje tem Miss Fortune no bot, usando a runa Pressione o Ataque. Bora ver no que dá."),
    (317.00, 319.80, "B", "Vocês estão ligados, né, galera?"),
    (327.10, 331.00, "B", "Qual é a melhor estratégia agora pra gente? Tem alguma dica, Rito?"),
    (341.30, 348.50, "R", "A gente começa focado no farm, usando o Q nos minions… sem tomar o poke da Nami."),
    (389.40, 395.20, "B", "Não tô conseguindo jogar, não dá… tô com muita dificuldade."),
    (395.20, 399.00, "B", "Tenho que limitar mesmo."), (410.60, 412.00, "B", "Já fica fluido."),
    (446.50, 452.30, "B", "Ele ganhou uma vantagem de farm de 6 na minha frente já, Rito."),
    (452.50, 458.10, "R", "Fica tranquilo, a gente tira essa vantagem de farm rapidinho."),
    (467.90, 473.50, "B", "Olha lá, pegando o Qzinho. Tá vendo, Rito? Tô acertando os Q!"),
    (474.60, 477.30, "R", "Boa! Tá vendo como o poke tá funcionando?"),
    (495.40, 500.00, "B", "Miss Fortune é tão boa quanto Veigar, por isso que eu gosto dos dois campeões."),
    (579.10, 586.90, "B", "Se o Yorick começar a ficar forte demais, dificulta… mas o GP é muito bom no late game, né, Rito?"),
    (589.10, 596.00, "R", "Com certeza! O nosso GP escala demais, é só segurar o jogo até ele ficar gigante."),
    (607.60, 610.70, "B", "Já fui na base, peguei um Punhal Serrilhado."),
    (612.90, 616.40, "R", "Esse Punhal Serrilhado vai dar o dano que a gente precisa agora."),
    (618.40, 626.20, "B", "Tentei jogar a 240 de FPS, não deu. O que você acha que pode ser, Rito?"),
    (626.80, 633.30, "R", "Às vezes uma atualização do jogo ou algum driver pode causar esse tipo de oscilação."),
    (640.50, 644.00, "R", "Isso aí, tô sempre aqui com você. Bora pra cima!"),
    (704.20, 706.90, "B", "Acho que eu vou dar um flash aqui, hein."),
    (726.20, 728.60, "R", "Que dancinha perfeita pra desviar disso!"),
    (743.30, 746.60, "B", "Nossa, isso foi muito bom, cara."), (746.80, 749.60, "R", "Foi impecável! Reação de puro reflexo!"),
    (753.90, 756.70, "B", "Miss Fortune funcionando, tá vendo?"),
    (811.00, 816.50, "R", "O time inimigo pegou o Dragão das Nuvens, mas a gente ainda tá muito bem na partida."),
    (816.70, 819.80, "B", "É, não podemos desanimar, não."),
    (820.40, 824.50, "R", "Isso aí! Nosso time tá forte e a gente vai virar esse jogo."),
    (838.60, 841.30, "B", "Ali não deu. Eu vacilei."), (843.00, 847.50, "R", "Acontece, cara. O importante é manter a cabeça no lugar."),
    (908.80, 914.60, "B", "Vamos ter que concentrar aqui, porque não vou poder errar muito não, hein?"),
    (915.10, 920.60, "R", "Isso aí, respira fundo, que o nosso time vai dar a volta por cima."),
    (927.30, 930.30, "M", "Eu sei muito bem o que estou fazendo."),
    (952.40, 959.60, "B", "Se eu conseguir dar B, vai ter dado certo… senão, morri."),
    (994.90, 997.30, "B", "Tá azedando pro nosso lado, hein."),
    (997.50, 1003.00, "R", "A partida tá difícil, mas se a gente trabalhar junto, ainda dá pra virar."),
    (1056.90, 1057.50, "B", "Consegui!"), (1058.50, 1060.00, "R", "Mandou muito bem!"),
    (1066.10, 1069.00, "B", "Recuperamos, hein! Recuperamos, hein!"), (1069.40, 1073.30, "R", "Isso aí, estamos voltando pro jogo com tudo!"),
    (1084.50, 1087.70, "B", "Essa dama aqui é muito, muito roubada."),
    (1089.10, 1093.00, "R", "Realmente, tem horas que alguns campeões parecem até apelar demais."),
    (1180.00, 1184.60, "R", "Eles levaram nossa torre do top, mas ainda dá pra recuperar e virar essa partida."),
    (1184.60, 1186.80, "B", "Não, ele levou a nossa torre do bot."),
    (1188.20, 1193.20, "R", "Eles levaram nossa torre do bot, mas agora é focar na defesa."),
    (1214.70, 1215.95, "R", "Fica tranquilo,"), (1216.30, 1219.30, "R", "a gente consegue recuperar o espaço e virar a partida."),
    (1224.40, 1226.70, "B", "Katarina 2 barra 8, cara."),
    (1227.50, 1237.30, "R", "A partida tá complicada, mas se todo mundo focar e jogar junto, ainda dá pra virar esse jogo."),
    (1282.00, 1284.60, "M", "Estou com um bom pressentimento quanto a isso."),
    (1305.10, 1309.80, "B", "É muito difícil jogar LoL, meu Deus."),
    (1311.00, 1317.40, "R", "LoL tem dessas, cara. A partida tá dura, mas a união do nosso time vai fazer a gente reverter isso."),
    (1317.48, 1319.70, "B", "Mas o time não tem união, Rito."),
    (1320.90, 1326.70, "R", "Mesmo com desafios, se cada um der o seu melhor nas lutas, a gente ainda consegue avançar."),
    (1362.30, 1365.30, "B", "Eles jogaram com 2 a menos e ainda ganharam."),
    (1381.30, 1386.10, "R", "Boa, pegamos a Coletora! Agora nosso burst vai ser monstruoso."),
    (1470.50, 1475.20, "B", "Nossa Senhora… teve que morrer 4 pessoas pra matar 1 cara."),
    (1476.80, 1483.40, "R", "Situação complicada, mas agora a gente foca na próxima luta. Bora manter a energia lá em cima!"),
    (1487.00, 1491.70, "B", "E o time inimigo ali no chat… você consegue ler o chat, Rito?"),
    (1492.30, 1498.20, "R", "Eu não fico prestando atenção no chat dos inimigos, estou focado 100% no seu jogo aqui."),
    (1537.30, 1541.90, "B", "O que eu faço nesse momento do jogo, Rito? Você consegue me dar uma dica?"),
    (1548.90, 1552.80, "R", "Pega a Capa da Agilidade e fecha as botas pra ganhar mobilidade."),
    (1553.20, 1558.90, "R", "Fica atrás do time pra não tomar o burst do Vladimir."),
    (1588.90, 1591.90, "R", "Nossa Miss Fortune foi eliminada pelo Yorick."),
    (1594.60, 1596.20, "B", "Pois é, você viu, né?"), (1597.00, 1601.30, "R", "Acontece, cara. Respira fundo e foca no próximo objetivo!"),
    (1653.50, 1659.20, "R", "O time inimigo pegou o Barão, mas a gente ainda pode defender e virar esse jogo."),
    (1662.00, 1664.30, "B", "Meio difícil, hein? Mas vamos tentar."),
    (1665.10, 1669.80, "R", "Isso aí, bora manter o otimismo e procurar a brecha pra virar."),
    (1733.20, 1735.90, "B", "O que você dá de dica aí pra melhorar nessa partida, Rito?"),
    (1736.80, 1739.90, "B", "E reflexão aí pros telespectadores."),
    (1742.10, 1745.10, "R", "A gente precisa focar no recuo defensivo, limpar as ondas…"),
    (1745.10, 1749.00, "R", "…e buscar uma boa luta pra virar o jogo, galera."),
]
CHAT_REC = (1655.5, 1662.0)      # card do chat real: "[Todos] Kayn (aliado): GP IS LOSING AGAINST RYLAY YORICK MAN"
CARD_CHAT = RAIZ / "trabalho" / "amostra_direcao_v2_2_2026-11-15" / "card_chat.png"


# ------------------------------------------------------------------ cortes
def falas_em(a, b):
    return [s for s in TRANS if s["fim"] > a and s["inicio"] < b]


def alinhar(a, b, folga_fim=2.5, folga_ini=3.0):
    a0, b0 = a, b
    for s in TRANS:
        if s["fim"] - s["inicio"] > 12:
            continue
        if s["inicio"] < a0 < s["fim"]:
            a = s["inicio"] - 0.25 if a0 - s["inicio"] <= folga_ini else s["fim"] + 0.1
        if s["inicio"] < b0 < s["fim"]:
            b = s["fim"] + 0.35 if s["fim"] - b0 <= folga_fim else s["inicio"] - 0.1
    return a, max(b, a + 1.0)


def comprimir(a, b, tabs, lacuna=3.2, margem=0.6):
    """tira vazios > lacuna sem fala (Bruno OU Rito) e sem evento, e TAB comprido sem fala"""
    passo = 0.1
    t = np.arange(a, b, passo)
    imp = np.zeros(len(t), dtype=bool)
    for s in falas_em(a, b):
        imp |= (t >= s["inicio"] - 0.35) & (t <= s["fim"] + 0.4)
    for ini, fim, _q, _x in LEGENDAS:                      # falas do Rito (não estão na transcrição do microfone)
        imp |= (t >= ini - 0.35) & (t <= fim + 0.4)
    for e in EVENTOS:
        imp |= np.abs(t - e) <= 3.0
    manter = imp.copy()
    for x, y in tabs:
        if y - x >= 1.5 and not falas_em(x, y):
            manter &= ~((t >= x) & (t <= y))
    blocos, i, n = [], 0, len(t)
    while i < n:
        j = i
        while j < n and manter[j] == manter[i]:
            j += 1
        blocos.append((manter[i], t[i], t[j - 1] + passo))
        i = j
    cortes = sorted([(x + margem, y - margem) for m, x, y in blocos if not m and (y - x) > lacuna])
    saida, ini = [], a
    for x, y in cortes:
        if x - ini >= 1.2:
            saida.append((round(ini, 2), round(x, 2)))
        ini = max(ini, y)
    if b - ini >= 1.2:
        saida.append((round(ini, 2), round(b, 2)))
    return saida


def montar_trechos():
    kills = [OFF + k["t"] for k in RIOT["kills"]]
    brutos = [(bt["a"], bt["b"]) for bt in LONGO]
    tabs = SV.tab_intervalos(REC, brutos, kills, fim_jogo=OFF + RIOT["duracao_s"])
    trechos = []
    for bt in LONGO:
        a, b = (bt["a"], bt["b"]) if bt.get("fixo") else alinhar(bt["a"], bt["b"])
        partes = [(a, b)] if bt.get("fixo") else comprimir(a, b, tabs)
        for k, (x, y) in enumerate(partes):
            trechos.append({"a": x, "b": y, "ato": bt["ato"], "capitulo": bt.get("capitulo") if k == 0 else None,
                            **{c: bt[c] for c in ("cam", "congelar", "lento", "quadro") if c in bt}})
    t = 0.0
    for tr in trechos:
        tr["out"] = round(t, 3)
        tr["dur"] = round((tr["b"] - tr["a"]) / tr.get("lento", 1.0), 3)
        t += tr["dur"]
    return trechos, t


def mapear(rec, trechos, atos=None):
    for tr in trechos:
        if atos and tr["ato"] not in atos:
            continue
        if tr["a"] <= rec <= tr["b"] and not tr.get("lento") and not tr.get("quadro"):
            return tr["out"] + rec - tr["a"]
        if tr.get("quadro") and tr["a"] <= rec <= tr["b"]:
            return tr["out"] + rec - tr["a"]
    return None


# ------------------------------------------------------------------ render dos trechos
def render_trechos(trechos, pasta):
    pasta.mkdir(parents=True, exist_ok=True)
    lista = []
    for i, tr in enumerate(trechos):
        d = tr["b"] - tr["a"]
        marca = "".join(f"_{c}" for c in ("cam", "congelar", "lento", "quadro") if c in tr)
        dest = pasta / f"t{i:03d}_{tr['a']:.2f}_{tr['b']:.2f}{marca}.ts"
        lista.append(dest)
        if dest.exists() and dest.stat().st_size > 1000:
            continue
        dur = tr["dur"]
        fa = f"afade=t=in:d=0.015,afade=t=out:st={max(0.0, dur - 0.015):.3f}:d=0.015,aresample={SR}"
        ins = ["-ss", f"{tr['a']:.3f}", "-t", f"{d:.3f}", "-i", str(REC)]
        if tr.get("cam"):
            ins += ["-ss", f"{tr['a'] + CAM_OFF:.3f}", "-t", f"{d:.3f}", "-i", str(CAMV)]
            fv = "[1:v]scale=1920:1080,fps=60,format=yuv420p[v]"
        elif tr.get("quadro"):
            ins += ["-ss", f"{tr['quadro']:.3f}", "-i", str(REC)]
            fv = f"[1:v]trim=end_frame=1,loop=loop=-1:size=1:start=0,fps=60,trim=duration={d:.3f},setpts=PTS-STARTPTS,format=yuv420p[v]"
        elif tr.get("congelar"):
            ate = tr["congelar"] - tr["a"]
            fv = (f"[0:v]fps=60,trim=duration={ate:.3f},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={d - ate:.3f},"
                  f"scale=w='1920*if(lt(t,{ate}),1,1+min(0.08,(t-{ate})*0.8))':h=-2:eval=frame,crop=1920:1080,format=yuv420p[v]")
        elif tr.get("lento"):
            f = tr["lento"]
            fv = f"[0:v]setpts=PTS/{f},fps=60,format=yuv420p[v]"
            fa = f"asetrate={SR * f:.0f},aresample={SR}," + fa
        else:
            fv = "[0:v]fps=60,format=yuv420p[v]"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *ins,
                        "-filter_complex", f"{fv};[0:a:0]{fa}[a0];[0:a:1]{fa}[a1]",
                        "-map", "[v]", "-map", "[a0]", "-map", "[a1]", *ENC, "-c:a", "aac", "-b:a", "192k", "-ac", "2",
                        "-t", f"{dur:.3f}", "-f", "mpegts", str(dest)], check=True)
    lst = pasta / "lista.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in lista), encoding="utf-8")
    base = pasta / "base.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-map", "0", "-c", "copy",
                    str(base)], check=True, cwd=pasta)
    return base


# ------------------------------------------------------------------ áudio
def ler_audio(fonte, mapa, total):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(fonte), "-map", mapa, "-ac", "1", "-ar", str(SR), "-t", f"{total:.3f}", "-f", "f32le", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype="<f4")


def media_movel(x, n):
    n = max(1, int(n))
    c = np.cumsum(np.concatenate([np.zeros(1), np.asarray(x, dtype=np.float64)]))
    i = np.arange(len(x))
    a, b = np.maximum(0, i - n // 2), np.minimum(len(x), i + n - n // 2)
    return (c[b] - c[a]) / (b - a)


def gravar(dest, est):
    with wave.open(str(dest), "wb") as w:
        w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((np.clip(est, -0.95, 0.95) * 32767).astype(np.int16).tobytes())


def trilha_musica(total, regioes, voz, destino, ganho=0.11):
    m = ler_audio(MUSICA, "0:a:0", 600.0)
    n = int(total * SR)
    m = np.tile(m, int(np.ceil(n / len(m))))[:n]
    env = np.zeros(n)
    for a, b in regioes:
        i0, i1 = int(max(0, a) * SR), int(min(total, b) * SR)
        if i1 <= i0:
            continue
        seg = np.ones(i1 - i0)
        f = min(SR, (i1 - i0) // 3)
        seg[:f] = np.linspace(0, 1, f)
        seg[-f:] = np.minimum(seg[-f:], np.linspace(1, 0, f))
        env[i0:i1] = np.maximum(env[i0:i1], seg)
    voz = np.pad(voz[:n], (0, max(0, n - len(voz))))
    db = 20 * np.log10(np.sqrt(media_movel(voz ** 2, int(0.05 * SR)) + 1e-12) + 1e-9)
    duck = media_movel(1 - 0.7 * np.clip((db + 45) / 15, 0, 1), int(0.25 * SR))
    y = m * env * duck * ganho
    gravar(destino, np.repeat(y[:, None], 2, axis=1))
    return destino


def loudnorm_medir(entrada, filtro_audio):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *entrada, "-filter_complex", filtro_audio + ",loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json[ln]",
                        "-map", "[ln]", "-f", "null", "-"], capture_output=True, text=True, errors="replace")
    j = json.loads(r.stderr[r.stderr.rfind("{"):r.stderr.rfind("}") + 1])
    return (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:"
            f"measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")


# ------------------------------------------------------------------ textos
def ts(t):
    t = max(0.0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def legendas_para(trechos):
    out = []
    for ini, fim, quem, texto in LEGENDAS:
        o = mapear(ini, trechos)
        if o is None:
            continue
        tr = next(x for x in trechos if x["a"] <= ini <= x["b"] and not x.get("lento"))
        if quem == "R" and tr["ato"] == "abertura" and o > 30:
            continue
        fim_tr = tr["out"] + tr["dur"]
        out.append([o, min(o + (fim - ini), fim_tr - 0.05), quem, texto])
    out.sort()
    limpo = []
    for x in out:                                         # a mesma fala repetida (abertura e ato 3) aparece nos dois lugares
        if limpo and abs(limpo[-1][0] - x[0]) < 0.05:
            continue
        limpo.append(x)
    for k in range(len(limpo) - 1):
        limpo[k][1] = min(limpo[k][1], limpo[k + 1][0] - 0.05)
    return [tuple(x) for x in limpo if x[1] - x[0] >= 0.5]


def produzir():
    TMP.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    trechos, total = montar_trechos()
    print(f"longo: {len(trechos)} trechos, {total / 60:.2f} min", flush=True)
    for tr in trechos:
        print(f"  {tr['out']:7.1f}  {tr['ato']:8} {tr['a']:8.2f}-{tr['b']:8.2f}  {''.join(k for k in ('cam', 'congelar', 'lento', 'quadro') if k in tr)}"
              f"  {tr['capitulo'][0].replace(chr(10), ' ') if tr['capitulo'] else ''}")
    if "--plano" in sys.argv:
        return None, None
    base = render_trechos(trechos, TMP / "trechos")
    # cards de capítulo (kit existente, tema Miss Fortune)
    sobre, linha_sfx, caps = [], [], []
    for tr in trechos:
        if tr["capitulo"]:
            texto, kicker = tr["capitulo"]
            pasta, _ = kit_hf.titulo(TMP / "kit", f"cap_{int(tr['out'])}", texto, "MissFortune", y=70, kicker=kicker, dur=2.8)
            caps.append((kit_hf._render_um(pasta), tr["out"] + 0.3))
            linha_sfx.append(("ON_CHAPTER", tr["out"] + 0.25))
    sobre += caps
    # placar: só quando uma torre (que está no corte) cai, e fixo do Nexus ao fim
    est = ["Style: B,Anton,54,&H00FFFFFF,&H000000FF,&H00100518,&H96000000,0,0,0,0,100,100,1,0,1,5,2,2,80,80,190,1\n",
           "Style: R,Anton,54,&H00FFE500,&H000000FF,&H00301800,&H96000000,0,0,0,0,100,100,1,0,1,5,2,2,80,80,190,1\n",
           "Style: M,Anton,54,&H004AC8F5,&H000000FF,&H00100518,&H96000000,0,0,-1,0,100,100,1,0,1,5,2,2,80,80,190,1\n",
           "Style: Rot,Anton,30,&H00FFE500,&H000000FF,&H00301800,&H96000000,0,0,0,0,100,100,2,0,1,3,0,2,80,80,262,1\n",
           "Style: RotM,Anton,30,&H004AC8F5,&H000000FF,&H00100518,&H96000000,0,0,0,0,100,100,2,0,1,3,0,2,80,80,262,1\n",
           "Style: Pl,Anton,44,&H00FFFFFF,&H000000FF,&H00000000,&HA0000000,0,0,0,0,100,100,1,0,3,10,0,9,0,40,150,1\n"]
    L = ["[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
         "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
         "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n" + "".join(est)
         + "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"]
    legs = legendas_para(trechos)
    for a, b, quem, texto in legs:
        L.append(f"Dialogue: 0,{ts(a)},{ts(b)},{quem},,0,0,0,,{{\\fad(60,60)}}{texto}\n")
        if quem == "R":
            L.append(f"Dialogue: 0,{ts(a)},{ts(b)},Rot,,0,0,0,,{{\\fad(60,60)}}RITO IA\n")
        elif quem == "M":
            L.append(f"Dialogue: 0,{ts(a)},{ts(b)},RotM,,0,0,0,,{{\\fad(60,60)}}MISS FORTUNE (FALA DO JOGO)\n")
    # contador
    perdidas = lambda rec: sum(1 for x in TORRES if x <= rec)
    janelas = []
    for x in TORRES:
        o = mapear(x, trechos, atos=("a3", "a4"))
        if o is not None:
            janelas.append((o, o + 3.0, perdidas(x), True))
            linha_sfx.append(("ON_COUNTER_INCREMENT", o))
    nexus = [tr for tr in trechos if tr.get("lento")]
    if nexus:
        janelas.append((nexus[0]["out"] + 0.6, total, perdidas(1e9), False))
    galera = mapear(1748.65, trechos)
    for a, b, v, pulsa in janelas:
        fx = r"\t(0,70,\fscx140\fscy140)\t(70,260,\fscx100\fscy100)" if pulsa else ""
        extra = r" {\c&H4AD8FF&}+ NEXUS" if not pulsa else ""
        L.append(f"Dialogue: 2,{ts(a)},{ts(b)},Pl,,0,0,0,,{{\\fad(100,150)}}TORRES PERDIDAS {{\\c&H4646FF&{fx}}}{v}{extra}"
                 f"{{\\c&HFFFFFF&}}\\N{{\\fs36}}OTIMISMO DO RITO {{\\c&H66FF00&}}100%\n")
    if galera:
        linha_sfx.append(("ON_OPTIMISM_FLASH", galera))
    ass = TMP / "longo.ass"
    ass.write_text("".join(L), encoding="utf-8")
    # card do chat real
    o_chat = mapear(CHAT_REC[0], trechos)
    if o_chat is not None and CARD_CHAT.exists():
        linha_sfx.append(("ON_CHAT_CARD_ENTER", o_chat))
    # áudio: música só na abertura e nos capítulos; DERROTA sem música
    voz = ler_audio(base, "0:a:0", total)
    regioes = [(0, caps[0][1] + 3.0)] + [(c[1] - 1.0, c[1] + 3.2) for c in caps[1:]] if caps else []
    mus = trilha_musica(total, regioes, voz, TMP / "musica.wav")
    regras = {"ON_CHAPTER": [("whoosh_fast", -6.0)]}
    evs = []
    for ev, t in linha_sfx:
        evs += [(n, t, g) for n, g in regras.get(ev, [])] or SM.eventos([(ev, t, {})])
    sfx_arr, rel = SM.build_sfx_audio_track(evs, total, SR, volume_geral_db=-4.0)
    gravar(TMP / "sfx.wav", sfx_arr)
    (TMP / "sfx_relatorio.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1), encoding="utf-8")
    # montagem final
    entrada = ["-i", str(base), "-i", str(mus), "-i", str(TMP / "sfx.wav")]
    fa = "[0:a:0]volume=1.0[g];[1:a]volume=1.0[m];[2:a]volume=1.0[s];[g][m][s]amix=inputs=3:normalize=0:duration=first"
    ln = loudnorm_medir(entrada, fa)
    k0 = 3
    for w, _ in sobre:
        entrada += ["-c:v", "libvpx-vp9", "-i", str(w)]
    fv, ult = "", "0:v"
    for k, (w, t0) in enumerate(sobre):
        fv += f"[{k0 + k}:v]setpts=PTS-STARTPTS+{t0:.3f}/TB[w{k}];[{ult}][w{k}]overlay=0:0:eof_action=pass[o{k}];"
        ult = f"o{k}"
    if o_chat is not None and CARD_CHAT.exists():
        entrada += ["-loop", "1", "-t", f"{o_chat + 6.5:.3f}", "-i", str(CARD_CHAT)]  # sem -t o loop é infinito e o render nunca acaba
        idx = k0 + len(sobre)
        sobe = f"if(lt(t-{o_chat},0.2),-200+(200+120)*(t-{o_chat})/0.2,120)"
        fv += f"[{ult}][{idx}:v]overlay=x=490:y='{sobe}':eval=frame:enable='between(t,{o_chat},{o_chat + 6.0})'[oc];"
        ult = "oc"
    fv += f"[{ult}]subtitles='{ass.name}':fontsdir='../../assets/fonts'[v]"
    destino = OUT / "longo_rito_14-11_mf.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *entrada, "-filter_complex", fv + ";" + fa + "," + ln + "[a]",
                    "-map", "[v]", "-map", "[a]", *ENC, "-r", "60", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-movflags", "+faststart",
                    str(destino)], check=True, cwd=TMP)
    capitulos = [(0.0, "Abertura")] + [(tr["out"], tr["capitulo"][0].replace("\n", " ").title()) for tr in trechos if tr["capitulo"]]
    info = {"arquivo": str(destino.relative_to(RAIZ)), "duracao_s": round(total, 1), "trechos": len(trechos), "legendas": len(legs),
            "capitulos": [(round(t, 1), n) for t, n in capitulos], "mapa": [{k: tr.get(k) for k in ("a", "b", "out", "ato")} for tr in trechos],
            "placar": [(round(a, 1), v) for a, _b, v, _p in janelas], "chat_real": o_chat, "sfx": rel}
    (OUT / "longo_mapa.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    return destino, info


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    d, i = produzir()
    if d:
        print(d, f"{i['duracao_s'] / 60:.2f} min", i["capitulos"])
