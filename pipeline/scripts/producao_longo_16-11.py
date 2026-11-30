"""Longo da gravação de 16/11 (02:23): "Meus 2 coaches de IA me ensinaram inglês" — Veigar bot, vitória 11/1/8, 33,5k de dano.
Edição por vídeo, no mesmo molde do producao_longo_14-11.py (que fez o longo publicado em 15/11). Roteiro em 4 atos escrito a
partir da transcrição medium da faixa de mistura (todas as vozes), do microfone (para saber quando é o Bruno), do log das vozes
de IA (entrada/ai_voice_log.json, para saber se é o Rito ou o Gomes) e da Riot. Nada inventado. NÃO altera o pipeline; não publica.

Recursos:
- cortes alinhados às frases + compressão dos vazios e do TAB comprido (iguais aos de 14/11);
- abertura fria: o Gomes solta "what an incredible fight" e o Bruno tenta repetir (confirmado na faixa do microfone);
- webcam em TELA CHEIA só em 3 reações (a tentativa em inglês, "eu falei bem?", a VITÓRIA);
- legendas só de falas reais, com cor por voz: Bruno branco, Rito ciano ("RITO IA"), Gomes laranja ("GOMES IA");
- "cartão de aula" no topo quando uma frase em inglês é ensinada de verdade (EN → PT). O único cartão que não vem de uma fala
  é o "VEIGAR MELTED SYLAS": a pergunta do Bruno é real, mas a resposta do Rito não foi falada, então o cartão diz que é da edição;
- música (Biblioteca de Áudio do YouTube) só na abertura, nos capítulos e na VITÓRIA, abaixando com a voz;
- SFX pelo sfx_manager (catálogo com licença): whoosh nos capítulos, pop nos cartões de aula.
Uso: .venv/Scripts/python.exe -X utf8 scripts/producao_longo_16-11.py [--plano]
Saída: saida/longo_2026-11-16/   Temporários: trabalho/longo_2026-11-16/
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
PROJ = RAIZ / "trabalho" / "2026-11-16_02-23-53"
REC = RAIZ / "entrada" / "2026-11-16 02-23-53.mp4"
CAMV = RAIZ / "entrada" / "CAM_2026-11-16_02-23-53.mp4"
CAM_OFF = -0.10                     # mesma montagem do OBS de 14/11 (a CAM desta gravação não tem áudio para medir)
OUT = RAIZ / "saida" / "longo_2026-11-16"
TMP = RAIZ / "trabalho" / "longo_2026-11-16"
MUSICA = RAIZ / "assets" / "music" / "acao_Street_Rhapsody__DJ_Freedem.mp3"   # Biblioteca de Áudio do YouTube
CAMPEAO = "Veigar"
SR = 48000
ENC = ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "19", "-b:v", "0", "-maxrate", "30M", "-bufsize", "60M", "-pix_fmt", "yuv420p"]

RIOT = json.loads((PROJ / "riot_j1.json").read_text(encoding="utf-8"))
OFF = SV.offset_riot(PROJ, RIOT)
TRANS = json.loads((PROJ / "transcricao_medium.json").read_text(encoding="utf-8"))["segmentos"]
EVENTOS = sorted(OFF + e["t"] for k in ("kills", "mortes", "assists", "estruturas", "monstros") for e in RIOT[k] if "t" in e)

# ------------------------------------------------------------------ roteiro (tempos da GRAVAÇÃO). fixo = não alinha/comprime
LONGO = [
    # abertura fria: "what an incredible fight" (Gomes) → a tentativa do Bruno (webcam cheia) → "cê viu esse?"
    {"a": 1361.50, "b": 1372.90, "ato": "abertura", "fixo": True, "cam": True},   # na tela do jogo a loja estava aberta
    {"a": 1372.90, "b": 1374.60, "ato": "abertura", "fixo": True},
    # ato 1 — aula de inglês no Rift
    {"a": 0.0, "b": 8.6, "ato": "a1", "fixo": True, "capitulo": ("AULA DE INGLÊS\nNO RIFT", "VEIGAR · BOT · EUW")},
    {"a": 8.6, "b": 56.2, "ato": "a1", "fixo": True, "cam": True},   # pré-jogo: o cliente está parado em "Game is still in progress"   # falas do Veigar EN/PT, "mercy eu consigo falar", "aqui vocês jogam LoL e aprendem inglês"
    {"a": 65.5, "b": 82.6, "ato": "a1"},             # "cê também fala inglês, Gomes?" / "o meu inglês é tinindo"
    {"a": 123.5, "b": 150.8, "ato": "a1"},           # first blood da Yuumi / "é sempre o suporte"
    {"a": 187.0, "b": 200.6, "ato": "a1"},           # "foca no básico" / "até o básico é difícil"
    {"a": 244.5, "b": 271.5, "ato": "a1"},           # Zeri 2/0 / "ela não vai me matar"
    {"a": 327.0, "b": 358.9, "ato": "a1"},           # "como que chama isso em português?" / "capítulo perdido, me ajudou"
    {"a": 406.0, "b": 434.7, "ato": "a1"},           # 1.ª kill no Taric
    # ato 2 — os gêmeos
    {"a": 509.5, "b": 523.3, "ato": "a2", "capitulo": ("OS GÊMEOS", "ATO 2")},   # 2.ª kill no Taric
    {"a": 536.3, "b": 599.8, "ato": "a2"},           # "você fala e anda?" / "vocês são gêmeos" / "eu sou o Rito, gêmeo do Gomes" / a dica "nice try"
    {"a": 599.8, "b": 604.7, "ato": "a2", "fixo": True, "cam": True},   # "Nice try, boa tentativa. Eu falei bem?"
    {"a": 604.7, "b": 614.2, "ato": "a2", "fixo": True},               # "a pronúncia ficou perfeita" / "nossa, obrigado"
    {"a": 617.8, "b": 655.9, "ato": "a2"},           # "você achou que é o quê?" / o Rito acalmando o Gomes
    {"a": 678.0, "b": 700.2, "ato": "a2"},           # kill na Zeri
    # ato 3 — o Veigar escalou
    {"a": 752.8, "b": 781.7, "ato": "a3", "capitulo": ("O VEIGAR\nESCALOU", "ATO 3")},   # kill no Jax / "Gomes, como é que ele tava com vantagem?"
    {"a": 845.0, "b": 869.2, "ato": "a3"},           # Dragão Infernal, kill no Taric, "pulverizei"
    {"a": 878.5, "b": 913.3, "ato": "a3"},           # kill na Zeri, 6 kills, "eu criei duas ferramentas que conversam entre elas"
    {"a": 930.0, "b": 946.2, "ato": "a3"},           # kill no Jax / "eu cobrei o Jax"
    {"a": 1020.5, "b": 1047.0, "ato": "a3"},         # TP pra vazar / "vamos pra cima"
    {"a": 1058.0, "b": 1080.0, "ato": "a3"},         # double kill
    {"a": 1170.8, "b": 1194.4, "ato": "a3"},         # "tô muito forte, galera" / Dragão Hextec
    # ato 4 — what an incredible fight
    {"a": 1318.0, "b": 1347.0, "ato": "a4", "capitulo": ("WHAT AN\nINCREDIBLE FIGHT", "ATO 4")},   # a luta / "fala que luta incrível em inglês"
    {"a": 1349.5, "b": 1389.8, "ato": "a4"},         # inibidor, "what an incredible fight", a tentativa, Barão
    {"a": 1396.0, "b": 1430.2, "ato": "a4"},         # kill no Sylas, "dizimei", "fala em inglês: o Veigar derreteu o Sylas"
    {"a": 1452.0, "b": 1484.0, "ato": "a4"},         # "deu ace, é GG" / "não canta vitória antes do Nexus cair"
    {"a": 1484.0, "b": 1508.6, "ato": "a4", "fixo": True},          # inibidor, torres, Nexus
    {"a": 1508.6, "b": 1513.6, "ato": "fim", "fixo": True, "cam": True},   # VITÓRIA: comemoração na webcam
    {"a": 1513.6, "b": 1529.2, "ato": "fim", "fixo": True},         # "vitória épica" / "já até acabou, Rito? despede do pessoal"
    {"a": 1553.4, "b": 1561.8, "ato": "fim", "fixo": True},         # a despedida do Rito
]

# legendas: SÓ falas reais. (início na gravação, fim, quem, texto). B = Bruno, R = Rito, G = Gomes
LEGENDAS = [   # 1361,8 e 1368,8 (no ato 4) aparecem também na abertura fria: mapear_todos põe a legenda nas duas
    (1372.70, 1374.50, "B", "Vou lá só pra garantir…"),
    (0.50, 6.50, "R", "Ele também diz \"It's not just a hat\", traduzido para \"Não é só um chapéu\"."),
    (8.80, 14.20, "B", "Como é que é? Eu gostaria de ouvir de novo. Como é a dublagem e a tradução?"),
    (25.50, 28.20, "B", "Não, eu queria saber a versão em inglês e português."),
    (29.20, 34.40, "R", "Em inglês: \"Know that if the tables were turned, I would show you no mercy.\""),
    (35.80, 38.70, "B", "Mercy… \"mercy\" eu consigo falar, ó."),
    (39.60, 44.60, "G", "O nosso Veigar de Primeiro Ataque na rota bot vai ser pura pressão esse jogo!"),
    (45.00, 49.90, "R", "É isso aí, capricha na pronúncia. É só emendar no \"I would show you no mercy\"."),
    (50.90, 55.80, "B", "Vocês estão vendo, né? Aqui vocês jogam LoL e aprendem inglês, cara."),
    (65.80, 67.80, "B", "Ô Gomes, cê também fala inglês?"),
    (76.30, 82.30, "G", "Claro que sim, Veigar! O meu inglês é tinindo pra gente dominar a comunicação nesse Rift!"),
    (123.80, 126.00, "B", "Como? Me explica isso."),
    (127.40, 132.60, "R", "Sua aliada Yuumi foi eliminada pela Zeri inimiga, que levou o First Blood."),
    (133.20, 136.40, "R", "Troca ruim no nível 1. Agora é manter a calma e farmar."),
    (136.60, 140.00, "B", "Pô, mas é sempre assim, né? Por que é sempre o suporte, cara?"),
    (141.10, 146.80, "R", "A Yuumi escreveu \"mb\". Ela tá pedindo desculpa por alguma jogada ruim no começo."),
    (187.20, 188.30, "R", "Foca no básico."),
    (189.20, 193.10, "B", "É, mas tem vez que até o básico é difícil, tá ligado?"),
    (194.30, 200.50, "R", "É compreensível, mas contra a Zeri e o Taric você não pode perder gold se quiser escalar como Veigar."),
    (244.80, 249.90, "R", "A Zeri tá 2/0 e muito forte. Muito cuidado nas trocas agora."),
    (253.60, 258.10, "R", "Não dá pra vacilar. Qualquer erro contra ela pode custar caro pra gente na rota."),
    (262.90, 263.90, "B", "Ela não vai me matar."),
    (265.30, 271.30, "R", "Se ela estiver no seu nível e com duas kills, ela ganha a troca. Fica embaixo da torre e espera um gank."),
    (327.40, 335.30, "R", "Entendido. Você tem um objetivo de ouro específico em mente antes de dar B?"),
    (338.10, 342.40, "B", "Como que chama isso aqui… em português?"),
    (343.00, 346.80, "R", "Exato, o Capítulo Perdido é essencial."),
    (347.20, 353.30, "B", "Aí, ó: Capítulo Perdido. Tá bom, me ajudou, tá vendo? É isso que eu tô querendo."),
    (353.60, 358.70, "R", "Segura o farm mais um pouco pra garantir esse gold e fechar o item logo."),
    (419.40, 423.40, "G", "O nosso Veigar eliminou o Taric inimigo com precisão!"),
    (429.90, 434.50, "R", "O Taric inimigo foi abatido, o nosso Veigar garantiu a kill."),
    (512.40, 513.70, "B", "Morreu, meu amigão."),
    (515.60, 519.10, "R", "O Taric inimigo foi abatido, mandou bem nessa."),
    (519.70, 523.10, "G", "Nosso Veigar eliminou o Taric inimigo!"),
    (536.50, 538.60, "B", "Aí, deu certinho, cara."),
    (539.60, 542.40, "R", "Deu certo, mas toma cuidado com essa vida baixa."),
    (543.40, 546.40, "B", "É, já tô indo base. Olha, você dá instrução também."),
    (546.40, 550.20, "B", "Você fala e anda? Rapaz, você é o bichão mesmo, hein?"),
    (551.60, 557.00, "R", "Sou seu duo IA, parceiro. Tô aqui pra te atualizar de tudo e te ajudar a tomar as melhores decisões."),
    (557.20, 561.10, "B", "Não, você não pode falar que você é IA. Você tem que falar que você é o Gomes ou o Rito."),
    (561.20, 564.50, "B", "Eu não sei com quem eu tô falando. Pra mim vocês são gêmeos."),
    (567.40, 571.00, "R", "Entendido, parceiro. Eu sou o Rito, gêmeo do Gomes…"),
    (571.00, 576.70, "B", "O que vocês acham de dar mais uma paletinha de português e inglês pra galera que me assiste aí?"),
    (577.50, 580.60, "G", "É isso aí, Rito, somos uma dupla imbatível nesse Rift!"),
    (581.00, 584.50, "R", "Bora manter o foco, Gomes, porque o jogo ainda tá longe de acabar."),
    (588.30, 591.40, "G", "Pode deixar, Rito, foco total na vitória!"),
    (596.00, 599.60, "R", "A dica é \"Nice try\", que traduz para \"Boa tentativa\"."),
    (600.10, 602.80, "B", "Ó: \"Nice try\". Boa tentativa."),
    (603.00, 604.50, "B", "Eu falei bem?"),
    (605.70, 608.30, "R", "Mandou muito bem, a pronúncia ficou perfeita."),
    (608.80, 610.20, "B", "Nossa, obrigado."),
    (611.60, 614.00, "R", "De nada. Agora bora focar no objetivo principal."),
    (618.10, 620.00, "B", "Nossa, você achou que você é o quê?"),
    (621.20, 626.60, "R", "Eu sou seu parceiro de time, Rito, aqui pra te ajudar a vencer essa partida junto com o Gomes."),
    (635.20, 640.70, "G", "Isso mesmo, Rito! Tamo junto pra fechar essa vitória com chave de ouro!"),
    (641.00, 643.70, "R", "Vamos com calma, Gomes, o jogo ainda não acabou."),
    (648.90, 652.70, "G", "Certo, Rito, mas não dá pra não vibrar com essa partida incrível!"),
    (652.70, 655.70, "R", "Dá pra vibrar e focar no objetivo ao mesmo tempo."),
    (682.70, 687.30, "G", "O nosso Veigar brilhou e eliminou a Zeri em grande estilo!"),
    (695.50, 700.00, "R", "Belo posicionamento: esperou a hora certa pra explodir a Zeri com tudo."),
    (753.00, 755.40, "B", "Quem que é esse Jax aqui? É o mid?"),
    (758.10, 760.40, "B", "Nosso time tá jogando bem, cara."),
    (762.10, 764.70, "R", "Estamos com boa vantagem e fazendo os objetivos."),
    (765.10, 767.20, "B", "Olha só, eu derreti esse Jax agora."),
    (769.00, 773.10, "G", "Belo abate! Derreteu o Jax mesmo com a vantagem dele na rota."),
    (773.40, 775.60, "B", "Não, ele não tinha vantagem, ele tá trolando esse cara."),
    (776.50, 781.50, "B", "O cara tá 1/5. Ô Gomes, como é que você fala que ele tava com vantagem?"),
    (848.80, 851.00, "G", "Pegamos o Dragão Infernal, Rito!"),
    (858.60, 866.90, "G", "O nosso Veigar pulverizou o Taric e garantiu sua quinta kill seguida!"),
    (864.40, 869.00, "B", "Vocês estão vendo, pessoal? Pulverizei. Não é nem matei: pulverizei."),
    (889.80, 895.60, "G", "O nosso Veigar dizimou a Zeri e emplacou uma sequência absurda de 6 kills!"),
    (899.00, 904.50, "B", "Ai, ai, pessoal, se isso não vale um joinha, eu não sei o que isso vale."),
    (904.50, 913.10, "B", "Olha só o que eu criei: duas ferramentas que conversam entre elas, narram o jogo comigo, interagem com a galera."),
    (931.60, 934.70, "B", "Nossa Senhora, o Jax sumiu."),
    (935.70, 939.00, "G", "O time inimigo derrubou nossa torre externa do topo."),
    (939.20, 941.00, "B", "Mas eu cobrei o Jax, você viu, né?"),
    (942.90, 946.00, "G", "Nosso Veigar eliminou o Jax inimigo!"),
    (1024.30, 1029.90, "B", "Usei o TP, vocês viram o que eu fiz, né? A gente usa o TP pra vazar e pronto."),
    (1032.00, 1037.50, "R", "Usou o TP pra resetar a pressão e voltar pro farm. Decisão bem inteligente."),
    (1038.10, 1040.60, "B", "Tá, vamos lá, agora eu vou defender esse…"),
    (1042.90, 1046.80, "B", "Vamos lá, vamos pra cima, vamos pra cima!"),
    (1171.20, 1175.30, "B", "Eu tô muito forte, galera. Muito forte mesmo."),
    (1183.20, 1185.20, "G", "Pegamos o Dragão Hextec!"),
    (1189.80, 1194.20, "B", "Tá, vamos pegar isso aqui. Oh, caramba, eu precisava disso, mano."),
    (1326.20, 1327.10, "B", "Caramba!"),
    (1328.50, 1337.30, "B", "Que fight bonita, meu Deus! Quantas luzes, quantos brilhos, quantas mortes!"),
    (1339.20, 1342.70, "R", "Que luta incrível! O nosso Veigar tá impossível!"),
    (1343.20, 1346.70, "B", "Agora fala \"que luta incrível\" em inglês!"),
    (1350.00, 1353.70, "G", "Derrubamos a torre do inibidor do mid do time inimigo!"),
    (1356.70, 1361.20, "B", "Fala em inglês aí, que jogo lindo que tá sendo esse!"),
    (1361.80, 1367.40, "G", "O nosso Veigar destruiu o inibidor do mid… what an incredible fight!"),
    (1368.80, 1372.60, "B", "What is incredible no fight… dominate!"),
    (1375.00, 1380.70, "B", "Vou lá só pra garantir, só o status, né? O status."),
    (1382.30, 1385.80, "B", "Você viu esse… não, você viu esse…"),
    (1385.90, 1389.50, "G", "Pegamos o Barão, Rito! Que jogadaça, não acha?"),
    (1402.10, 1407.60, "G", "O nosso Veigar eliminou o Sylas inimigo com muita maestria!"),
    (1409.90, 1414.60, "B", "Rapaz, eu dizimei o cara. Dizimei ele."),
    (1422.40, 1429.70, "B", "Fala em inglês: \"o Veigar derreteu o Sylas\". Como ficaria essa versão, Rito?"),
    (1458.70, 1463.80, "R", "Com Jax, Quinn e Sylas mortos, bora pro Dragão que tá nascendo em 20 segundos."),
    (1463.80, 1473.20, "B", "Não, quando é assim, nesse ponto do jogo, a gente deu um ace, é GG. Ô Rito, ô Gomes, não sei quem tá falando isso."),
    (1474.60, 1483.70, "R", "Eu sou o Rito. O ideal é ir direto pra base inimiga e finalizar, mas não canta vitória antes do Nexus cair."),
    (1484.20, 1487.00, "G", "Derrubamos a torre do inibidor do topo do time inimigo!"),
    (1490.00, 1493.50, "G", "O nosso Veigar destruiu o inibidor do topo!"),
    (1497.50, 1501.80, "R", "Inibidor e torre do topo destruídos, agora a pressão na base inimiga está total."),
    (1502.40, 1507.30, "G", "Derrubamos a primeira torre do Nexus inimigo com firmeza!"),
    (1507.30, 1512.60, "B", "Isso sim é que é League of Legends, galera!"),
    (1513.80, 1519.00, "G", "Vitória épica! Destruímos o Nexus do time inimigo e conquistamos o triunfo final!"),
    (1519.40, 1524.00, "R", "A vantagem é clara. Agora é manter o foco e finalizar pra garantir a vitória."),
    (1524.60, 1528.90, "B", "Já até acabou, Rito! Ô Gomes, despede do pessoal aí."),
    (1553.80, 1560.40, "R", "Valeu demais pela parceria hoje, galera! Deixem o like e se inscrevam pra acompanhar as próximas ranqueadas."),
]

# cartões de aula (início, fim, EN, PT, nota). Todos de falas reais, menos o último (marcado como da edição).
AULAS = [
    (3.2, 6.4, "IT'S NOT JUST A HAT", "NÃO É SÓ UM CHAPÉU", ""),
    (29.3, 37.0, "I WOULD SHOW YOU NO MERCY", "EU NÃO TERIA PIEDADE", ""),
    (343.0, 353.0, "LOST CHAPTER", "CAPÍTULO PERDIDO", ""),
    (596.2, 604.5, "NICE TRY", "BOA TENTATIVA", ""),
    (1365.7, 1372.6, "WHAT AN INCREDIBLE FIGHT", "QUE LUTA INCRÍVEL", ""),
    (1426.0, 1431.5, "VEIGAR MELTED SYLAS", "O VEIGAR DERRETEU O SYLAS", "TRADUÇÃO DA EDIÇÃO"),
]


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


def mapear_todos(rec, trechos):
    """todas as vezes que um instante da gravação aparece no vídeo (a abertura fria repete um trecho do ato 4)"""
    return [(tr["out"] + rec - tr["a"], tr) for tr in trechos if tr["a"] <= rec <= tr["b"] and not tr.get("lento")]


def legendas_para(trechos):
    out = []
    for ini, fim, quem, texto in LEGENDAS:
        for o, tr in mapear_todos(ini, trechos):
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
    # cards de capítulo (kit existente, tema do campeão)
    sobre, linha_sfx, caps = [], [], []
    for tr in trechos:
        if tr["capitulo"]:
            texto, kicker = tr["capitulo"]
            pasta, _ = kit_hf.titulo(TMP / "kit", f"cap_{int(tr['out'])}", texto, CAMPEAO, y=70, kicker=kicker, dur=2.8)
            caps.append((kit_hf._render_um(pasta), tr["out"] + 0.3))
            linha_sfx.append(("ON_CHAPTER", tr["out"] + 0.25))
    sobre += caps
    est = ["Style: B,Anton,62,&H00FFFFFF,&H000000FF,&H00100518,&H96000000,0,0,0,0,100,100,1,0,1,5,2,2,80,80,190,1\n",
           "Style: R,Anton,62,&H00FFE500,&H000000FF,&H00301800,&H96000000,0,0,0,0,100,100,1,0,1,5,2,2,80,80,190,1\n",
           "Style: G,Anton,62,&H0040A8FF,&H000000FF,&H00001830,&H96000000,0,0,0,0,100,100,1,0,1,5,2,2,80,80,190,1\n",
           "Style: Rot,Anton,34,&H00FFE500,&H000000FF,&H00301800,&H96000000,0,0,0,0,100,100,2,0,1,3,0,2,80,80,280,1\n",
           "Style: RotG,Anton,34,&H0040A8FF,&H000000FF,&H00001830,&H96000000,0,0,0,0,100,100,2,0,1,3,0,2,80,80,280,1\n",
           "Style: Au,Anton,40,&H00FFFFFF,&H000000FF,&H00000000,&HB4100818,0,0,0,0,100,100,1,0,3,14,0,7,44,0,170,1\n"]
    L = ["[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 0\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
         "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
         "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n" + "".join(est)
         + "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"]
    legs = legendas_para(trechos)
    for a, b, quem, texto in legs:
        L.append(f"Dialogue: 0,{ts(a)},{ts(b)},{quem},,0,0,0,,{{\\fad(60,60)}}{texto}\n")
        if quem in ("R", "G"):
            L.append(f"Dialogue: 0,{ts(a)},{ts(b)},Rot{'G' if quem == 'G' else ''},,0,0,0,,{{\\fad(60,60)}}{'GOMES IA' if quem == 'G' else 'RITO IA'}\n")
    # cartões de aula (EN → PT): entram deslizando da esquerda
    aulas = []
    for ini, fim, en, pt, nota in AULAS:
        for o, tr in mapear_todos(ini, trechos):
            b = min(o + (fim - ini), tr["out"] + tr["dur"] - 0.05)
            aulas.append((round(o, 2), round(b, 2), en, pt))
            linha_sfx.append(("ON_CHAT_CARD_ENTER", o))
            extra = f"\\N{{\\fs32\\c&H9AA0A8&}}{nota}" if nota else ""
            L.append(f"Dialogue: 3,{ts(o)},{ts(b)},Au,,0,0,0,,{{\\fad(120,180)\\move(-900,150,44,150,0,180)\\an7}}"
                     f"{{\\fs36\\c&H6FD7FF&}}AULA DE INGLÊS NO RIFT\\N{{\\fs78\\c&H3DE0FF&}}EN  {en}\\N{{\\fs64\\c&HFFFFFF&}}PT  {pt}{extra}\n")
    ass = TMP / "longo.ass"
    ass.write_text("".join(L), encoding="utf-8")
    # áudio: música na abertura, nos capítulos e na VITÓRIA (abaixa com a voz)
    voz = ler_audio(base, "0:a:0", total)
    regioes = [(0, caps[0][1] + 3.0)] + [(c[1] - 1.0, c[1] + 3.2) for c in caps[1:]] if caps else []
    vit = [tr for tr in trechos if tr["ato"] == "fim"]
    if vit:
        regioes.append((vit[0]["out"] - 0.4, vit[0]["out"] + 9.0))
    mus = trilha_musica(total, regioes, voz, TMP / "musica.wav")
    regras = {"ON_CHAPTER": [("whoosh_fast", -6.0)], "ON_CHAT_CARD_ENTER": [("ui_pop", -8.0)]}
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
    fv += f"[{ult}]subtitles='{ass.name}':fontsdir='../../assets/fonts'[v]"
    destino = OUT / "longo_veigar_coaches_ia_16-11.mp4"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *entrada, "-filter_complex", fv + ";" + fa + "," + ln + "[a]",
                    "-map", "[v]", "-map", "[a]", *ENC, "-r", "60", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-movflags", "+faststart",
                    "-t", f"{total:.3f}", str(destino)], check=True, cwd=TMP)
    capitulos = [(0.0, "Abertura")] + [(tr["out"], tr["capitulo"][0].replace("\n", " ").title()) for tr in trechos if tr["capitulo"]]
    info = {"arquivo": str(destino.relative_to(RAIZ)), "duracao_s": round(total, 1), "trechos": len(trechos), "legendas": legs,
            "capitulos": [(round(t, 1), n) for t, n in capitulos], "mapa": [{k: tr.get(k) for k in ("a", "b", "out", "ato")} for tr in trechos],
            "aulas": aulas, "sfx": rel}
    (OUT / "longo_mapa.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    return destino, info


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    d, i = produzir()
    if d:
        print(d, f"{i['duracao_s'] / 60:.2f} min", i["capitulos"])
