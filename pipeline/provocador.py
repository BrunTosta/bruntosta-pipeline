"""provocador.py — a Rita faz perguntas SÓ no fone do Bruno para ele falar em voz alta (04/12, passo 1 do plano
de crescimento, skill canal-crescimento).

Por que um processo separado: o OBS captura o áudio do python.exe da Rita ("Rito Gomes"). Estas perguntas tocam
pelo ffplay.exe, que o OBS NÃO captura, então não entram na gravação nem na live. Para quem assiste, o Bruno está
só conversando com o público.

Quando pergunta (no máximo uma a cada INTERVALO s dentro da partida):
  seleção de campeão (1x no início, 1x depois de travar) · tela de carregamento · ~3 s depois de morrer ·
  na base depois de comprar (se teve kill desde a última pergunta, pergunta da kill) · silêncio longo · fim da partida.
Log: trabalho/coach_lol/provocador/AAAAMMDD.jsonl (o medir_fala.py usa para ver se ele respondeu).

Uso: .venv\\Scripts\\python.exe provocador.py           (roda junto com a Rita)
     .venv\\Scripts\\python.exe provocador.py --testar  (toca uma pergunta de cada momento e sai)
Desligar sem mexer no código: set PROVOCADOR=0 antes de abrir.
"""
import json
import os
import random
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
PERGUNTAS = json.loads((AQUI / "config" / "perguntas_privadas.json").read_text(encoding="utf-8"))
AUDIOS = AQUI / "recursos" / "perguntas_rita"
LOG = AQUI / "trabalho" / "coach_lol" / "provocador"
INTERVALO = float(os.environ.get("PROVOCADOR_INTERVALO", "100"))   # s mínimos entre perguntas na partida
SILENCIO = float(os.environ.get("PROVOCADOR_SILENCIO", "150"))     # s calado na partida → pergunta
VOLUME = os.environ.get("PROVOCADOR_VOLUME", "85")


def audios_por_texto():
    f = AUDIOS / "falas.json"
    if not f.exists():
        return {}
    return {x["texto"]: AUDIOS / x["arquivo"] for x in json.loads(f.read_text(encoding="utf-8"))}


class Fone:
    """Toca a pergunta pelo ffplay (processo que o OBS não grava) e registra."""
    def __init__(self):
        self.audios = audios_por_texto()
        self.usadas = set()
        LOG.mkdir(parents=True, exist_ok=True)

    def perguntar(self, momento, game_time=None):
        opcoes = [t for t in PERGUNTAS.get(momento, []) if t not in self.usadas] or PERGUNTAS.get(momento, [])
        if not opcoes:
            return
        texto = random.choice(opcoes)
        self.usadas.add(texto)
        wav = self.audios.get(texto)
        if wav and wav.exists():
            subprocess.Popen(["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet", "-volume", VOLUME, str(wav)],
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        else:
            print("  (sem áudio gravado para esta pergunta)", flush=True)
        agora = datetime.now()
        print(f"[{agora:%H:%M:%S}] 🎧 {momento}: {texto}", flush=True)
        with open(LOG / f"{agora:%Y%m%d}.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps({"hora": agora.isoformat(timespec="seconds"), "momento": momento, "texto": texto,
                                "game_time": game_time}, ensure_ascii=False) + "\n")


class Ouvido:
    """Sabe há quanto tempo o Bruno não fala (microfone BlackShark, só volume, nada é gravado)."""
    def __init__(self):
        self.ultima_fala = time.time()
        self.chao = None
        try:
            import sounddevice as sd
            dev = next((i for i, d in enumerate(sd.query_devices())
                        if d["max_input_channels"] > 0 and "blackshark" in d["name"].lower()), None)
            self.stream = sd.InputStream(device=dev, channels=1, samplerate=16000, blocksize=1600, callback=self._cb)
            self.stream.start()
        except Exception as e:
            print(f"Microfone indisponível ({e}); pergunta de silêncio desligada.", flush=True)
            self.stream = None

    def _cb(self, dados, frames, t, status):
        rms = float(np.sqrt(np.mean(np.square(dados))))
        self.chao = rms if self.chao is None else min(self.chao * 1.002 + 1e-6, max(self.chao * 0.98, rms))
        if rms > max(self.chao * 4, 0.01):
            self.ultima_fala = time.time()

    @property
    def calado_ha(self):
        return time.time() - self.ultima_fala if self.stream else 0.0


def testar():
    f = Fone()
    for m in [k for k in PERGUNTAS if not k.startswith("_")]:
        f.perguntar(m)
        time.sleep(5)


def main():
    if os.environ.get("PROVOCADOR") == "0":
        print("Provocador desligado (PROVOCADOR=0).")
        return
    from partida import Partida
    from selecao import Selecao
    fone, ouvido, partida = Fone(), Ouvido(), Partida()
    try:
        selecao = Selecao()
    except Exception:
        selecao = None
    sel_chave, sel_inicio, sel_feitas = None, 0.0, set()
    em_jogo, carregou, fim_feito = False, False, False
    ultima_pergunta, mortes, kills, kills_desde = 0.0, None, None, 0
    morreu_em, base_vista = None, 0.0
    print("🎧 Provocador ligado: perguntas só no seu fone.", flush=True)
    while True:
        agora = time.time()
        # ---- seleção de campeão ----
        est = None
        if selecao and not em_jogo:
            try:
                est = selecao.estado()
            except Exception:
                est = None
        if est:
            if sel_chave is None:
                sel_inicio, sel_feitas = agora, set()
            sel_chave = est.get("chave")
            travado = bool(sel_chave and sel_chave[1])
            if "inicio" not in sel_feitas and agora - sel_inicio > 8:
                fone.perguntar("selecao"); sel_feitas.add("inicio"); ultima_pergunta = agora
            elif travado and "travado" not in sel_feitas and agora - ultima_pergunta > 30:
                fone.perguntar("selecao"); sel_feitas.add("travado"); ultima_pergunta = agora
        elif sel_chave is not None and not em_jogo:
            sel_chave = None
        # ---- partida ----
        try:
            partida.atualizar()
        except Exception:
            pass
        d = partida.dados
        # 04/12: Partida não zera "terminou" → depois do fim ele re-entrava na partida a cada 1 s e repetia
        # "fim"/"carregamento" (61 perguntas em 1 min). Espera o jogo fechar e começa do zero com outra Partida.
        if partida.terminou:
            if not d or fim_feito:
                if not d:
                    partida, fim_feito = Partida(), False
                em_jogo = False
                time.sleep(1.0)
                continue
        if d and not em_jogo:
            em_jogo, carregou, fim_feito = True, False, False
            mortes = kills = None
            kills_desde, morreu_em = 0, None
            ouvido.ultima_fala = agora
            fone.usadas.clear()
        if em_jogo and not d and not partida.terminou:
            em_jogo = False                                   # partida sumiu (fechou/caiu)
        if em_jogo and d:
            gt = partida.gt
            if not carregou:
                carregou = True
                if gt < 15:
                    fone.perguntar("carregamento", gt); ultima_pergunta = agora
            sc = (partida.eu or {}).get("scores", {})
            k, m = sc.get("kills"), sc.get("deaths")
            if k is not None and kills is not None and k > kills:
                kills_desde += k - kills
            if m is not None and mortes is not None and m > mortes:
                morreu_em = agora
            kills, mortes = k, m
            livre = agora - ultima_pergunta >= INTERVALO
            if morreu_em and agora - morreu_em >= 3:
                if livre:
                    fone.perguntar("morte", round(gt)); ultima_pergunta = agora
                morreu_em = None
            elif partida.base_ate > agora and partida.base_ate != base_vista and livre:
                base_vista = partida.base_ate
                fone.perguntar("kill" if kills_desde else "base", round(gt)); ultima_pergunta = agora; kills_desde = 0
            elif livre and gt > 60 and ouvido.calado_ha >= SILENCIO:
                fone.perguntar("silencio", round(gt)); ultima_pergunta = agora; ouvido.ultima_fala = agora
            if partida.terminou and not fim_feito:
                fim_feito = True
                fone.perguntar("fim", round(gt)); ultima_pergunta = agora
                em_jogo = False
        time.sleep(1.0)


if __name__ == "__main__":
    testar() if "--testar" in sys.argv else main()
