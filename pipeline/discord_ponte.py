"""discord_ponte.py — boca da Rita e do Gomes num canal de voz PRIVADO do Discord (05/12, teste isolado, caminho A).

Boca: o bot toca no canal o que o coach manda. Ouvido (05/12, Bruno: "quero que ela me ouça de dentro do Discord"):
modo "ponte" recebe o áudio de quem fala na call (canal privado, só quem o Bruno chamar), tira a criptografia DAVE,
mistura as vozes e manda ao coach (COACH_MIC_DISCORD=1) por UDP 127.0.0.1:47999, 16 kHz mono. O bot não recebe a
própria voz (o Discord não devolve), então a Rita não se ouve. Não recebe dados da partida.

- Roda no ambiente separado recursos/discord-venv (discord.py 2.7.1 + davey 0.1.7 = DAVE protocolo 1, exigido pelo
  Discord desde 01/03/2026). NÃO subir o davey para 0.2.0: ele exige prepare_transition depois do commit e o
  discord.py 2.7.1 não chama, então a criptografia nunca fica pronta e ninguém ouve o bot (testado 05/12).
- Token e canal ficam SÓ no PC, fora do projeto e do Git: %USERPROFILE%\\.bruntosta\\discord.json
  {"token": "...", "canal_id": 123}
- O coach (COACH_SAIDA_DISCORD=1) manda o áudio por UDP local 127.0.0.1:47998: PCM 16 bits, 24 kHz, mono, no ritmo
  real; o pacote b"C" = "cala agora" (o Bruno interrompeu).

Uso (com recursos\\discord-venv\\Scripts\\python.exe):
  discord_ponte.py teste    entra, toca 3 bipes curtos (~2 s) e sai
  discord_ponte.py ponte    entra, toca o que o coach mandar e manda ao coach o que ouvir na call
  discord_ponte.py ouvir    só o ouvido, 15 s: grava trabalho/coach_lol/discord_ouvido.wav para conferir
"""
import asyncio
import json
import os
import socket
import sys
import threading
import time
from pathlib import Path

import numpy as np
import discord
import davey
from discord.ext import voice_recv

# 05/12: o Gomes é outro bot (DISCORD_VOZ=gomes): token em discord_gomes.json, boca na porta 47997, sem ouvido
VOZ = os.environ.get("DISCORD_VOZ", "rita")
CONFIG = Path.home() / ".bruntosta" / ("discord_gomes.json" if VOZ == "gomes" else "discord.json")
CONFIG_CANAL = Path.home() / ".bruntosta" / "discord.json"
PORTA = 47997 if VOZ == "gomes" else 47998
QUADRO = 960            # 20 ms de 24 kHz mono, 16 bits = 480 amostras = 960 bytes
PORTA_OUVIDO = 47999    # o que a call fala -> coach (16 kHz mono, 20 ms = 640 bytes)
BOTS = {1578764333024809054, 1578770072007344269}   # Rita e Gomes: o ouvido nunca manda a voz deles ao coach
LOG = Path(__file__).resolve().parent / "trabalho" / "coach_lol" / "discord_ponte.log"
PORTA_QUEM = 47996      # 06/12: quem está falando na call (nome) -> coach, para a Rita saber quem a chamou
SEGUIR = os.environ.get("DISCORD_SEGUIR", "0") == "1"   # 06/12: a Rita entra na call em que o Bruno estiver


def log(txt):
    linha = f"{time.strftime('%Y-%m-%d %H:%M:%S')} [{VOZ}] {txt}"
    print(linha, flush=True)
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(linha + "\n")
    except Exception:
        pass


def para_discord(pcm24_mono: bytes) -> bytes:
    """24 kHz mono -> 48 kHz estéreo (o que o discord.py espera: 20 ms = 3840 bytes)."""
    x = np.frombuffer(pcm24_mono, dtype="<i2")
    x = np.repeat(x, 2)                       # 24k -> 48k
    return np.repeat(x, 2).astype("<i2").tobytes()   # mono -> estéreo (L,R intercalados)


# 18/12 (Bruno: "a Rita fala bem na hora que o colega está falando"): o ouvido marca quando alguém da call
# (que não é o Bruno nem bot) fala; a Rita não começa por cima e, se o colega falar mais de 0,5 s, ela segura a frase
# e continua quando ele parar. Frase segurada mais de 8 s perdeu o momento: é descartada. DISCORD_ESPERA_COLEGA=0 desliga.
ESPERA_COLEGA = os.environ.get("DISCORD_ESPERA_COLEGA", "1") != "0"
VEZ = {"colega": 0.0, "desde": None}
SILENCIO_COLEGA_S, INTERROMPE_APOS_S, DESCARTA_APOS_S = 0.7, 0.5, 8.0


class Fila(discord.AudioSource):
    """Toca o que chega do coach; sem áudio na fila, manda silêncio (a fonte nunca termina)."""
    PRE = int(24000 * 2 * 0.3)    # 05/12 (Bruno: "Gomes tá engasgando"): junta 0,3 s antes de começar a falar

    def __init__(self):
        self.buf = bytearray()
        self.trava = threading.Lock()
        self.tocando = False
        self.chegou = 0.0
        self.espera_desde = None

    def _segurando(self, agora) -> bool:
        """Chamar com a trava. True = colega falando: não tocar agora (a frase fica guardada)."""
        if not ESPERA_COLEGA or not self.buf:
            self.espera_desde = None
            return False
        colega = agora - VEZ["colega"] < SILENCIO_COLEGA_S
        longo = VEZ["desde"] is not None and agora - VEZ["desde"] > INTERROMPE_APOS_S
        if colega and (not self.tocando or longo):
            if self.espera_desde is None:
                self.espera_desde = agora
                log("colega falando: Rita segura a frase")
            elif agora - self.espera_desde > DESCARTA_APOS_S:
                self.buf.clear()
                self.tocando, self.espera_desde = False, None
                log("frase da Rita descartada (colega falou mais de 8 s)")
                return False
            return True
        self.espera_desde = None
        return False

    def por(self, dados: bytes):
        with self.trava:
            self.chegou = time.time()
            self.buf.extend(dados)
            limite = 24000 * 2 * (12 if self.espera_desde is not None else 3)   # segurando: guarda a frase inteira
            if len(self.buf) > limite:                                          # senão nunca mais de 3 s de atraso
                del self.buf[:len(self.buf) - limite]

    def calar(self):
        with self.trava:
            self.buf.clear()

    def vazia(self):
        with self.trava:
            return not self.buf or self._segurando(time.time())   # segurando = player pausado (sem anel verde)

    def read(self) -> bytes:
        with self.trava:
            if self._segurando(time.time()):
                return para_discord(b"\x00" * QUADRO)
            if not self.tocando:
                # só começa com folga (ou se a fala curta acabou de chegar inteira)
                if self.buf and (len(self.buf) >= self.PRE or time.time() - self.chegou > 0.3):
                    self.tocando = True
                else:
                    return para_discord(b"\x00" * QUADRO)
            pedaco = bytes(self.buf[:QUADRO])
            del self.buf[:QUADRO]
            if not self.buf:
                self.tocando = False
        return para_discord(pedaco + b"\x00" * (QUADRO - len(pedaco)))

    def is_opus(self):
        return False


class Ouvido(voice_recv.AudioSink):
    """Recebe 48 kHz estéreo por pessoa (já sem DAVE), mistura a cada 20 ms e manda 16 kHz mono ao coach."""
    def __init__(self, gravar=None, dono_id=None):
        super().__init__()
        self.filas, self.trava = {}, threading.Lock()
        self.nomes, self.dono_id, self.quem_ultimo = {}, dono_id, (None, 0.0)
        self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.gravar = gravar
        self.quadros = 0
        self.parar = threading.Event()
        threading.Thread(target=self._misturar, daemon=True).start()

    def wants_opus(self):
        return False

    def write(self, user, data):
        if user is None or not data.pcm or getattr(user, "bot", False) or user.id in BOTS:
            return      # 05/12: a voz do Gomes (outro bot) chegava ao coach como se fosse o Bruno e cortava a fala dele
        self.nomes[user.id] = "Bruno" if user.id == self.dono_id else getattr(user, "display_name", None) or user.name
        x = np.frombuffer(data.pcm, dtype="<i2").reshape(-1, 2).mean(axis=1)     # estéreo -> mono
        if user.id != self.dono_id and float(np.abs(x).mean()) > 300:            # 18/12: colega falando
            agora = time.time()
            if agora - VEZ["colega"] > 0.3:
                VEZ["desde"] = agora
            VEZ["colega"] = agora
        x = x[: len(x) // 3 * 3].reshape(-1, 3).mean(axis=1)                     # 48k -> 16k
        with self.trava:
            f = self.filas.setdefault(user.id, [])
            f.append(x)
            if len(f) > 25:                                                      # nunca mais de 0,5 s de atraso
                del f[: len(f) - 25]

    def _misturar(self):
        prox = time.perf_counter()
        while not self.parar.is_set():
            prox += 0.02
            with self.trava:
                pares = [(uid, f.pop(0)) for uid, f in self.filas.items() if f]
            quadros = [q for _, q in pares]
            if pares:                         # 06/12: avisa o coach quem está mais alto agora (no máximo a cada 0,3 s)
                uid, q = max(pares, key=lambda par: float(np.abs(par[1]).mean()))
                nome = self.nomes.get(uid)
                if float(np.abs(q).mean()) > 300 and (nome != self.quem_ultimo[0] or time.time() - self.quem_ultimo[1] > 0.3):
                    self.quem_ultimo = (nome, time.time())
                    try:
                        self.udp.sendto(json.dumps({"quem": nome}).encode("utf-8"), ("127.0.0.1", PORTA_QUEM))
                    except OSError:
                        pass
            if quadros:
                n = min(len(q) for q in quadros)
                mix = np.clip(sum(q[:n] for q in quadros), -32768, 32767).astype("<i2").tobytes()
                self.quadros += 1
                try:
                    self.udp.sendto(mix, ("127.0.0.1", PORTA_OUVIDO))
                except OSError:
                    pass
                if self.gravar is not None:
                    self.gravar.append(mix)
            time.sleep(max(0, prox - time.perf_counter()))

    def cleanup(self):
        self.parar.set()


_decode_original = discord.opus.Decoder.decode


def _decode_seguro(self, data, *a, **k):
    """05/12: um pacote ruim (ex.: quando o Gomes entra e a chave muda) derrubava o leitor inteiro; vira silêncio."""
    try:
        return _decode_original(self, data, *a, **k)
    except discord.opus.OpusError:
        return _decode_original(self, None, fec=False)


discord.opus.Decoder.decode = _decode_seguro


def tirar_dave(vc):
    """O voice-recv tira só a criptografia de transporte; o DAVE (ponta a ponta) a gente tira aqui com o davey."""
    dec = vc._reader.decryptor
    original = dec.decrypt_rtp
    stats = {"ok": 0, "falha": 0, "sem_dave": 0}

    def decrypt_rtp(packet):
        dados = original(packet)
        ds = vc._connection.dave_session
        uid = vc._get_id_from_ssrc(packet.ssrc)
        if not (ds and ds.ready and uid):
            stats["sem_dave"] += 1
            return bytes([0xF8, 0xFF, 0xFE])   # 05/12: ainda cifrado = ilegível; antes isso travava o ouvido

        try:
            out = ds.decrypt(uid, davey.MediaType.audio, dados)
            stats["ok"] += 1
            return out
        except Exception:
            stats["falha"] += 1
            return bytes([0xF8, 0xFF, 0xFE])   # quadro opus de silêncio
    dec.decrypt_rtp = decrypt_rtp
    return stats


async def pausar_no_silencio(vc, fila, parar):
    """05/12 (Bruno: "parece que a Rita e o Gomes estão sempre falando"): mandar silêncio acende o anel verde.
    Sem voz na fila por 0,4 s, pausa o player (o Discord apaga o anel); chegou voz, retoma na hora."""
    vazia_desde = None
    while not parar.is_set() and vc.is_connected():
        await asyncio.sleep(0.03)
        if fila.vazia():
            vazia_desde = vazia_desde or time.time()
            if vc.is_playing() and time.time() - vazia_desde > 0.4:
                vc.pause()
        else:
            vazia_desde = None
            if vc.is_paused():
                vc.resume()


async def sair_limpo(vc, cliente):
    """Sai da call como um participante normal (avisa o Discord) e fecha a conexão."""
    try:
        vc.stop_listening()
    except Exception:
        pass
    try:
        await asyncio.wait_for(vc.disconnect(force=False), 5)
    except Exception as e:
        log(f"saída: {e!r}")
    log("saiu da call")
    await cliente.close()


def bipes() -> bytes:
    t = np.arange(int(24000 * 0.25)) / 24000
    bip = (np.sin(2 * np.pi * 660 * t) * 0.25 * 32767).astype("<i2").tobytes()
    pausa = b"\x00" * int(24000 * 0.4) * 2
    return (bip + pausa) * 3


def escutar_udp(fila: Fila, parar: threading.Event):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(("127.0.0.1", PORTA))
    s.settimeout(0.5)
    while not parar.is_set():
        try:
            dados, _ = s.recvfrom(65536)
        except socket.timeout:
            continue
        if dados == b"Q":        # 05/12: "sai da call" — sair limpo (matar à força quebrou a call do servidor)
            log("pedido de saída: saindo da call")
            parar.set()
        elif dados == b"C":
            fila.calar()
        elif dados:
            fila.por(dados)
    s.close()


def main(modo):
    if not CONFIG.exists():
        sys.exit(f"Falta o arquivo {CONFIG} com o token e o canal (ver PASSO A PASSO).")
    cfg = json.loads(CONFIG.read_text(encoding="utf-8-sig"))   # o PowerShell 5.1 grava com BOM
    if "canal_id" not in cfg:                                   # o Gomes usa o mesmo canal da Rita
        cfg["canal_id"] = json.loads(CONFIG_CANAL.read_text(encoding="utf-8-sig"))["canal_id"]
    intents = discord.Intents.none()
    intents.guilds = True
    intents.voice_states = True
    cliente = discord.Client(intents=intents)
    parar = threading.Event()

    if SEGUIR and modo == "ponte":
        seguir(cliente, cfg, parar)
        _rodar(cliente, cfg, parar)
        return

    @cliente.event
    async def on_ready():
        canal = cliente.get_channel(int(cfg["canal_id"]))
        if not isinstance(canal, discord.VoiceChannel):
            log(f"ERRO: canal {cfg['canal_id']} não é um canal de voz que o bot enxerga.")
            await cliente.close()
            return
        vc = await canal.connect(cls=voice_recv.VoiceRecvClient, self_deaf=(modo == "teste"))
        log(f"entrou em '{canal.name}' ({canal.guild.name}) | DAVE protocolo {vc._connection.dave_protocol_version}")
        # 05/12: no 1.º teste os bipes saíram antes de a criptografia (DAVE) ficar pronta e ninguém ouviu: espera ela
        for _ in range(100):
            if vc._connection.dave_protocol_version == 0 or vc._connection.can_encrypt:
                break
            await asyncio.sleep(0.1)
        ds = vc._connection.dave_session
        log(f"DAVE pronto: {vc._connection.can_encrypt} | sessão: ready={getattr(ds, 'ready', None)} can_encrypt={getattr(ds, 'can_encrypt', None)} status={getattr(ds, 'status', None)} epoch={getattr(ds, 'epoch', None)} | no canal: {[m.display_name for m in canal.members]}")
        fila = Fila()
        vc.play(fila)
        if modo != "teste":
            asyncio.create_task(pausar_no_silencio(vc, fila, parar))
        if modo == "teste":
            for _ in range(3):
                fila.por(bipes())
            await asyncio.sleep(7)
            log("teste: bipes tocados, saindo")
            await vc.disconnect()
            await cliente.close()
            return
        if modo == "boca":           # 05/12: Gomes só fala; quem ouve a call é o bot da Rita (senão o coach ouve 2x)
            threading.Thread(target=escutar_udp, args=(fila, parar), daemon=True).start()
            log(f"boca ligada em 127.0.0.1:{PORTA}")
            while not parar.is_set():
                await asyncio.sleep(0.5)
            await sair_limpo(vc, cliente)
            return
        gravar = [] if modo == "ouvir" else None
        ouvido = Ouvido(gravar)
        vc.listen(ouvido)
        stats = tirar_dave(vc)
        if modo == "ouvir":
            log("ouvir: fale no canal por 40 s")
            await asyncio.sleep(40)
            import wave
            arq = LOG.parent / "discord_ouvido.wav"
            with wave.open(str(arq), "wb") as w:
                w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(b"".join(gravar))
            log(f"ouvir: {ouvido.quadros} quadros, DAVE {stats} -> {arq.name}")
            await vc.disconnect()
            await cliente.close()
            return
        threading.Thread(target=escutar_udp, args=(fila, parar), daemon=True).start()
        log(f"ponte ligada: boca em 127.0.0.1:{PORTA}, ouvido -> 127.0.0.1:{PORTA_OUVIDO}")
        antes, prox_placar = None, time.time() + 15
        while not parar.is_set():      # 05/12: placar a cada 15 s (só quando muda) para achar onde o som some
            await asyncio.sleep(0.5)
            if time.time() < prox_placar:
                continue
            prox_placar = time.time() + 15
            agora_ = (ouvido.quadros, stats["ok"], stats["falha"], stats["sem_dave"], vc.is_connected(),
                      len(canal.members))
            if agora_ != antes:
                log(f"placar: quadros ouvidos={agora_[0]} DAVE ok={agora_[1]} falha={agora_[2]} sem_dave={agora_[3]} "
                    f"conectado={agora_[4]} no canal={[m.display_name for m in canal.members]}")
                antes = agora_
        await sair_limpo(vc, cliente)

    _rodar(cliente, cfg, parar)


def _rodar(cliente, cfg, parar):
    import logging
    _h = logging.FileHandler(LOG, encoding="utf-8")
    _h.setLevel(logging.WARNING)       # erros da biblioteca de voz também vão para o log da ponte
    _h.setFormatter(logging.Formatter("%(asctime)s %(name)s %(levelname)s %(message)s"))
    logging.getLogger("discord").addHandler(_h)
    logging.getLogger("discord").setLevel(logging.INFO)
    try:
        if os.environ.get("DISCORD_DEBUG"):
            import logging
            logging.basicConfig(level=logging.DEBUG, format="%(asctime)s %(name)s %(message)s")
            for n in ("discord.client", "discord.http", "discord.state"):
                logging.getLogger(n).setLevel(logging.WARNING)
        cliente.run(cfg["token"], log_handler=None)
    finally:
        parar.set()


def servidor_liberado(guild, cfg, cliente):
    """06/12 (Bruno: "não queria deixar a Rita disponível para todo mundo"): só segue nos servidores da lista
    "servidores" do discord.json. Sem lista: só o servidor do canal configurado (o BrunTosta)."""
    lista = cfg.get("servidores")
    if not lista:
        canal = cliente.get_channel(int(cfg.get("canal_id", 0) or 0))
        lista = [canal.guild.id] if canal else []
    return guild.id in {int(x) for x in lista}


def eh_o_bruno(membro, cfg):
    if cfg.get("dono_id"):
        return membro.id == int(cfg["dono_id"])
    alvo = cfg.get("dono_nome", "bruntosta").lower()
    nomes = {(getattr(membro, a, None) or "").lower() for a in ("name", "global_name", "display_name")}
    return not membro.bot and alvo in nomes


def seguir(cliente, cfg, parar):
    """06/12 (Bruno: "se eu estiver em outro servidor numa chamada com meus amigos"): a Rita entra na call em que o
    Bruno estiver, em qualquer servidor onde o bot dela foi convidado; troca de sala junto; sai quando ele sai."""
    estado = {"vc": None, "trava": asyncio.Lock()}
    fila = Fila()
    threading.Thread(target=escutar_udp, args=(fila, parar), daemon=True).start()

    def lembrar_dono(membro):
        if not cfg.get("dono_id"):
            cfg["dono_id"] = membro.id
            try:                       # guarda o id (o token continua só no PC, no mesmo arquivo)
                d = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
                d["dono_id"] = membro.id
                CONFIG.write_text(json.dumps(d), encoding="utf-8")
            except Exception as e:
                log(f"não guardei o id do Bruno: {e!r}")
            log(f"Bruno reconhecido no Discord: {membro.display_name}")

    async def sair_da_call():
        vc = estado["vc"]
        estado["vc"] = None
        if vc:
            try:
                vc.stop_listening()
            except Exception:
                pass
            try:
                await asyncio.wait_for(vc.disconnect(force=False), 5)
            except Exception as e:
                log(f"saída: {e!r}")
            log("saiu da call")

    async def ir_para(canal):
        async with estado["trava"]:
            if estado["vc"] and estado["vc"].is_connected() and estado["vc"].channel.id == canal.id:
                return
            await sair_da_call()
            try:
                vc = await canal.connect(cls=voice_recv.VoiceRecvClient)
            except Exception as e:
                log(f"não consegui entrar em '{canal.name}' ({canal.guild.name}): {e!r}")
                return
            for _ in range(100):
                if vc._connection.dave_protocol_version == 0 or vc._connection.can_encrypt:
                    break
                await asyncio.sleep(0.1)
            vc.play(fila)
            ouvido = Ouvido(None, cfg.get("dono_id"))
            vc.listen(ouvido)
            stats = tirar_dave(vc)
            asyncio.create_task(placar(vc, ouvido, stats))
            asyncio.create_task(pausar_no_silencio(vc, fila, parar))
            estado["vc"] = vc
            log(f"seguindo o Bruno: entrou em '{canal.name}' ({canal.guild.name}) | na call: "
                f"{[m.display_name for m in canal.members]}")

    async def placar(vc, ouvido, stats):
        """06/12: o mesmo placar do modo antigo (a cada 15 s, só quando muda) para achar onde o som some."""
        antes = None
        while not parar.is_set() and estado["vc"] in (None, vc):
            await asyncio.sleep(15)
            agora_ = (ouvido.quadros, stats["ok"], stats["falha"], stats["sem_dave"], vc.is_connected())
            if agora_ != antes:
                log(f"placar: quadros ouvidos={agora_[0]} DAVE ok={agora_[1]} falha={agora_[2]} "
                    f"sem_dave={agora_[3]} conectado={agora_[4]} quem={list(ouvido.nomes.values())}")
                antes = agora_

    @cliente.event
    async def on_ready():
        log(f"Rita online em {len(cliente.guilds)} servidor(es): {[g.name for g in cliente.guilds]}")
        for g in cliente.guilds:
            if not servidor_liberado(g, cfg, cliente):
                log(f"servidor '{g.name}' não liberado: a Rita não entra lá")
                continue
            for canal in g.voice_channels:
                for m in canal.members:
                    if eh_o_bruno(m, cfg):
                        lembrar_dono(m)
                        await ir_para(canal)
                        break
        if not estado["vc"]:
            log("esperando o Bruno entrar numa call de um servidor onde a Rita está")
        asyncio.create_task(vigiar_saida())

    @cliente.event
    async def on_voice_state_update(membro, antes, depois):
        if not eh_o_bruno(membro, cfg):
            return
        if depois.channel is not None and not servidor_liberado(depois.channel.guild, cfg, cliente):
            log(f"Bruno entrou em call de '{depois.channel.guild.name}' (servidor não liberado): a Rita não vai")
            depois = type("Sem", (), {"channel": None})()
        lembrar_dono(membro)
        if depois.channel is None:
            async with estado["trava"]:
                await sair_da_call()
        elif antes.channel is None or antes.channel.id != depois.channel.id:
            await ir_para(depois.channel)

    async def vigiar_saida():
        while not parar.is_set():
            await asyncio.sleep(0.5)
        await sair_da_call()
        await cliente.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "teste")
