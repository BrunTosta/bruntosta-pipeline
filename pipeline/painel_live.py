"""Painel da live (19/12, refeito 20/12 para o OBS profissional).
Servidor local em http://localhost:8790 — roda separado da Rita (não mexe nela).
  /                 painel do 2.º monitor: espectadores por rede + chat de todas as redes, com filtro por rede
  /overlay/views    (OBS) contador de espectadores por rede, fundo transparente
  /overlay/chat     (OBS) chat de todas as redes, fundo transparente, mensagens somem depois de 45 s
  /overlay/redes    (OBS) faixa com os @ das redes, trocando
  /overlay/tela?t=comecando|pausa|fim[&v=1]   (OBS) telas cheias de início, pausa e fim (v=1 = vertical)
  /api/estado       JSON usado pelas páginas
Chat: lê o arquivo de eventos que a Rita grava (só aparece com a Rita aberta).
Espectadores: YouTube (API), Kick e Twitch (públicos), TikTok (TikTokLive), a cada 30 s.
Uso: "Painel da live.bat" (o "▶ Iniciar LIVE.bat" já abre junto com a Rita)."""
import glob, json, os, socket, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs
import requests

PASTA = Path(__file__).resolve().parent
EVENTOS = PASTA / "trabalho" / "coach_lol" / "eventos"
UA = {"User-Agent": "Mozilla/5.0", "Accept": "application/json"}
VIEW = {"youtube": None, "tiktok": None, "kick": None, "twitch": None}
REDES = [("youtube", "YouTube", "@BrunTosta"), ("tiktok", "TikTok", "@bruntosta"), ("instagram", "Instagram", "@brunotosta"),
         ("twitch", "Twitch", "twitch.tv/bruntosta"), ("kick", "Kick", "kick.com/bruntosta")]


def _workers():
    """22/12: workers do chat abertos = os números vêm deles e o painel não gasta cota nem abre 2.ª conexão no TikTok."""
    try:
        from barramento_chat import Barramento, workers_vivos
        b = Barramento()
        try:
            return (b.ver_sinal("tiktok") or {}) if workers_vivos(b) else None
        finally:
            b.con.close()
    except Exception:
        return None


def _youtube():
    from chat_youtube import ler_espectadores
    d = ler_espectadores()
    if d:
        return int(d["n"])
    if _workers() is not None or os.environ.get("PAINEL_YT_API") != "1":    # 22/12: o painel não gasta mais cota
        return None
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    y = build("youtube", "v3", credentials=Credentials.from_authorized_user_file(str(PASTA / "config" / "token.json")))
    b = y.liveBroadcasts().list(part="id", broadcastStatus="active", broadcastType="all").execute().get("items", [])
    if not b:
        return None
    ids = ",".join(x["id"] for x in b)     # horizontal + vertical somadas
    tot = 0
    for v in y.videos().list(part="liveStreamingDetails", id=ids).execute().get("items", []):
        tot += int(v.get("liveStreamingDetails", {}).get("concurrentViewers", 0) or 0)
    return tot


def _kick():
    lv = requests.get("https://kick.com/api/v2/channels/bruntosta", headers=UA, timeout=10).json().get("livestream")
    return int(lv.get("viewer_count", 0)) if lv else None


def _twitch():
    t = requests.get("https://decapi.me/twitch/viewercount/bruntosta", timeout=10).text.strip()
    return int(t) if t.isdigit() else None


def _tiktok_thread():
    try:
        from TikTokLive import TikTokLiveClient
        from TikTokLive.events import RoomUserSeqEvent, LiveEndEvent
    except Exception:
        return
    while True:
        w = _workers()
        if w is not None:
            VIEW["tiktok"] = w.get("espectadores") or None
            time.sleep(10)
            continue
        try:
            c = TikTokLiveClient(unique_id="@bruntosta")

            @c.on(RoomUserSeqEvent)
            async def _seq(ev):
                n = getattr(ev, "m_total", None) or getattr(ev, "total", None)
                if n is not None:
                    VIEW["tiktok"] = int(n)

            @c.on(LiveEndEvent)
            async def _fim(_ev):
                VIEW["tiktok"] = None
            c.run()
        except Exception:
            VIEW["tiktok"] = None
        time.sleep(60)


ELO = {"texto": None}
TIER = {"IRON": ("FERRO", "#8a8a8a"), "BRONZE": ("BRONZE", "#c0814f"), "SILVER": ("PRATA", "#b8c4cc"), "GOLD": ("OURO", "#e6be5a"),
        "PLATINUM": ("PLATINA", "#4fc1b0"), "EMERALD": ("ESMERALDA", "#2fbf71"), "DIAMOND": ("DIAMANTE", "#7aa7ff"),
        "MASTER": ("MESTRE", "#c07bff"), "GRANDMASTER": ("GRÃO-MESTRE", "#ff5c5c"), "CHALLENGER": ("DESAFIANTE", "#ffd36b")}


def _elo_thread():
    """20/12 (Bruno): elo e servidor na moldura da webcam. Lê do cliente do LoL (sem chave da Riot), a cada 60 s."""
    while True:
        try:
            from selecao import Selecao
            s = Selecao()
            q = [x for x in (s._get("/lol-ranked/v1/current-ranked-stats") or {}).get("queues", [])
                 if x.get("queueType") == "RANKED_SOLO_5x5"]
            reg = ((s._get("/riotclient/region-locale") or {}).get("region") or "EUW").upper()
            if q and q[0].get("tier") not in (None, "", "NONE"):
                nome, cor = TIER.get(q[0]["tier"], (q[0]["tier"], "#fff"))
                div = "" if q[0]["tier"] in ("MASTER", "GRANDMASTER", "CHALLENGER") else " " + q[0].get("division", "")
                ELO.update(texto=f"{nome}{div}", pdl=q[0].get("leaguePoints", 0), cor=cor, servidor=reg)
        except Exception:
            pass
        time.sleep(60)


def _espectadores():
    while True:
        for nome, f in (("youtube", _youtube), ("kick", _kick), ("twitch", _twitch)):
            try:
                VIEW[nome] = f()
            except Exception:
                pass
        time.sleep(30)


def _chat(n=120):
    # 20/12: cada vez que a Rita reabre nasce um arquivo novo; antes o painel lia só o último e o chat sumia.
    # Agora junta todos os arquivos das últimas 3 h (sem repetir a mesma mensagem).
    corte = time.time() - 3 * 3600
    arqs = sorted((a for a in glob.glob(str(EVENTOS / "eventos_*.jsonl")) if os.path.getmtime(a) >= corte),
                  key=os.path.getmtime)
    msgs, vistos = [], set()
    for arq in arqs:
      with open(arq, encoding="utf-8") as f:
        for linha in f:
            if '"chat_recebido"' in linha:
                try:
                    m = json.loads(linha)
                    chave = m.get("id") or (m.get("autor"), m.get("texto"), (m.get("hora") or "")[:16])
                    # 22/12: ao reabrir a Rita, o leitor do TikTok reenvia as mensagens antigas com id novo e o chat
                    # aparecia duplicado/triplicado. Mesma rede + mesma pessoa + mesmo texto = mesma mensagem.
                    chave2 = ((m.get("origem") or "youtube").lower(), m.get("autor"), m.get("texto"))
                    if chave in vistos or chave2 in vistos:
                        continue
                    vistos.add(chave); vistos.add(chave2)
                    msgs.append({"hora": m.get("hora", ""), "rede": (m.get("origem") or "youtube").lower(),
                                 "autor": m.get("autor") or "?", "texto": m.get("texto") or "",
                                 "presente": "presente" in (m.get("texto") or "")})
                except Exception:
                    pass
    try:   # 22/12: direto do barramento, então o chat aparece mesmo com a Rita fechada
        from barramento_chat import Barramento
        from datetime import datetime
        b = Barramento()
        try:
            for m in b.mensagens(3 * 3600):
                rede = (m.get("origem") or "youtube").lower()
                chave2 = (rede, m.get("autor"), m.get("texto"))
                if m.get("id") in vistos or chave2 in vistos:
                    continue
                vistos.add(m.get("id")); vistos.add(chave2)
                msgs.append({"hora": datetime.fromtimestamp(m["t"]).isoformat(), "rede": rede, "autor": m.get("autor") or "?",
                             "texto": m.get("texto") or "", "presente": m.get("tipo") == "presente"})
        finally:
            b.con.close()
    except Exception:
        pass
    import datetime as _dt
    lim = (_dt.datetime.now() - _dt.timedelta(hours=3)).isoformat()
    spam = ("best viewers", "streamboo", "cheap viewers", "followers and viewers")
    msgs.sort(key=lambda m: m["hora"])
    msgs = [m for m in msgs if m["hora"][:19] >= lim[:19] and not any(s in m["texto"].lower() for s in spam)]
    return msgs[-n:]


def _rita_viva():
    """22/12: o chat do painel vem dos registros da Rita; com ela fechada o chat para. A Rita grava algo pelo menos
    a cada minuto (uso do microfone), então registro parado há mais de 2,5 min = Rita fechada."""
    try:
        ult = max(os.path.getmtime(a) for a in glob.glob(str(EVENTOS / "eventos_*.jsonl")))
        return time.time() - ult < 150
    except Exception:
        return False


def estado():
    nums = [v for v in VIEW.values() if isinstance(v, int)]
    return {"elo": ELO, "views": VIEW, "total": sum(nums), "chat": _chat(), "redes": REDES, "agora": time.time(),
            "rita_viva": _rita_viva() or _workers() is not None, "versao": VERSAO}


BASE_CSS = """
:root{--yt:#ff3b3b;--tiktok:#25f4ee;--kick:#53fc18;--twitch:#a970ff;--instagram:#ff5fa2}
*{box-sizing:border-box}body{margin:0;font-family:'Segoe UI',system-ui,sans-serif;color:#fff;overflow:hidden}
.tag{font-weight:800;font-size:.72em;letter-spacing:.06em;padding:.15em .5em;border-radius:.4em;color:#111;margin-right:.45em}
.youtube{background:var(--yt)}.tiktok{background:var(--tiktok)}.kick{background:var(--kick)}.twitch{background:var(--twitch)}.instagram{background:var(--instagram)}
"""

JS_ESTADO = """
const COR={youtube:'youtube',tiktok:'tiktok',kick:'kick',twitch:'twitch',instagram:'instagram'};
const NOME={youtube:'YOUTUBE',tiktok:'TIKTOK',kick:'KICK',twitch:'TWITCH',instagram:'INSTAGRAM'};
function esc(s){return (s||'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
let VER=null;async function pega(){try{const e=await (await fetch('/api/estado'+(window.PAINEL?'?p=1':''),{cache:'no-store'})).json();
if(VER===null)VER=e.versao;else if(e.versao!==VER)location.reload();return e}catch(e){return null}}
"""

OVERLAY_VIEWS = """<!doctype html><meta charset=utf-8><style>""" + BASE_CSS + """
body{background:transparent;font-size:30px}
.bar{display:inline-flex;gap:.35em;align-items:center;background:rgba(10,12,18,.72);backdrop-filter:blur(6px);
 border:1px solid rgba(255,255,255,.12);border-radius:.6em;padding:.3em .55em}
.p{display:flex;align-items:center;gap:.25em;font-weight:700}.p i{width:.55em;height:.55em;border-radius:50%;display:inline-block}
.tot{font-weight:900;padding-left:.4em;border-left:1px solid rgba(255,255,255,.2)}.bar{transition:opacity .35s}.dot{color:#ff3b3b;animation:b 1.4s infinite}
@keyframes b{50%{opacity:.25}}</style><div class=bar id=b></div><script>""" + JS_ESTADO + """
// 22/12 (Bruno): uma rede por vez, alternando a cada 4 s (como outros criadores), em vez de todas enfileiradas
let E=null,i=0;async function t(){const e=await pega();if(e)E=e}
function mostra(){if(!E)return;const L=['youtube','tiktok','twitch','kick'].filter(k=>E.views[k]!==null&&E.views[k]!==undefined);
const el=document.getElementById('b');const k=L.length?L[i%L.length]:null;i++;el.style.opacity=0;
setTimeout(()=>{el.innerHTML='<span class=dot>●</span>'+(k?`<span class="tag ${k}">${NOME[k]}</span><span class=p>${E.views[k]}</span>`:'')+`<span class=tot>👁 ${E.total}</span>`;el.style.opacity=1},350)}
t().then(mostra);setInterval(t,3000);setInterval(mostra,4000)</script>"""

OVERLAY_CHAT = """<!doctype html><meta charset=utf-8><style>""" + BASE_CSS + """
body{background:transparent;font-size:26px}#c{position:absolute;left:0;right:0;bottom:0;display:flex;flex-direction:column;gap:.3em}
.m{background:rgba(10,12,18,.74);border:1px solid rgba(255,255,255,.1);border-radius:.55em;padding:.35em .6em;line-height:1.25;
 animation:in .35s ease-out;text-shadow:0 1px 2px #000}.m b{margin-right:.3em}.p{border-color:#f5c542;background:rgba(70,55,0,.8)}
@keyframes in{from{transform:translateY(12px);opacity:0}}</style><div id=c></div><script>""" + JS_ESTADO + """
const VIDA=45;let vistos={};
async function t(){const e=await pega();if(!e)return;const agora=Date.now()/1000;
const ms=e.chat.filter(m=>{const ts=Date.parse(m.hora)/1000;return agora-ts<VIDA}).slice(-6);
document.getElementById('c').innerHTML=ms.map(m=>`<div class="m${m.presente?' p':''}"><span class="tag ${COR[m.rede]||'youtube'}">${NOME[m.rede]||m.rede}</span><b>${esc(m.autor)}</b>${esc(m.texto)}</div>`).join('')}
t();setInterval(t,2000)</script>"""

OVERLAY_REDES = """<!doctype html><meta charset=utf-8><style>""" + BASE_CSS + """
body{background:transparent;font-size:28px}.r{display:inline-flex;align-items:center;gap:.4em;background:rgba(10,12,18,.72);
 border:1px solid rgba(255,255,255,.12);border-radius:.6em;padding:.3em .7em;font-weight:700;transition:opacity .4s}
.r small{opacity:.7;font-weight:600}</style><div class=r id=r></div><script>""" + JS_ESTADO + """
let i=0,R=[];async function ini(){const e=await pega();if(e)R=e.redes;mostra()}
function mostra(){if(!R.length)return;const [k,n,h]=R[i%R.length];const el=document.getElementById('r');el.style.opacity=0;
setTimeout(()=>{el.innerHTML=`<span class="tag ${k}">${n.toUpperCase()}</span>${h}<small>· me segue lá</small>`;el.style.opacity=1},400);i++}
ini();setInterval(mostra,6000)</script>"""

OVERLAY_ELO = """<!doctype html><meta charset=utf-8><style>""" + BASE_CSS + """
body{background:transparent;font-size:26px}.e{display:flex;align-items:center;gap:.45em;background:rgba(10,12,18,.78);
 border:1px solid rgba(255,255,255,.14);border-radius:.5em;padding:.22em .6em;font-weight:800;letter-spacing:.03em;width:max-content}
.s{background:#fff;color:#111;border-radius:.3em;padding:0 .35em;font-size:.8em}.p{opacity:.8;font-weight:700}
.d{width:.6em;height:.6em;border-radius:50%}</style><div class=e id=e style="display:none"></div><script>""" + JS_ESTADO + """
async function t(){const e=await pega();if(!e||!e.elo||!e.elo.texto)return;const x=e.elo,el=document.getElementById('e');
el.style.display='flex';el.innerHTML=`<span class=s>${x.servidor}</span><span class=d style="background:${x.cor}"></span><span style="color:${x.cor}">${x.texto}</span><span class=p>${x.pdl} PDL</span>`}
t();setInterval(t,10000)</script>"""

TELAS = {"comecando": ("A LIVE JÁ VAI COMEÇAR", "Pega um café e chuta no chat: quantas vitórias hoje? 🔥"),
         "pausa": ("VOLTO JÁ", "Pausa rapidinha — fica aí que já volto pro LoL"),
         "fim": ("VALEU POR COLAR! 🔥", "Segue nas redes pra não perder a próxima")}

OVERLAY_TELA = """<!doctype html><meta charset=utf-8><style>""" + BASE_CSS + """
body{background:radial-gradient(ellipse at 30% 20%,#2b1a10 0%,#0d0b0a 55%,#050505 100%);width:100vw;height:100vh;font-size:2.2vmin}
.w{position:absolute;inset:0;display:grid;grid-template-columns:1.25fr 1fr;gap:3vmin;padding:6vmin}
.v .w{grid-template-columns:1fr;grid-template-rows:auto 1fr}
h1{font-size:4.6em;margin:0;line-height:1;font-weight:900;letter-spacing:.01em;text-shadow:0 .1em .5em rgba(255,120,40,.35)}
h2{font-size:1.6em;margin:.6em 0 1.2em;font-weight:500;opacity:.85}.relo{font-size:3.2em;font-weight:900;color:#ffb347}
.redes{display:flex;flex-direction:column;gap:.55em;margin-top:2em;font-size:1.35em;font-weight:700}
.box{background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.1);border-radius:1em;padding:1.2em;overflow:hidden;
 display:flex;flex-direction:column}.box h3{margin:0 0 .6em;font-size:1.1em;opacity:.7;letter-spacing:.1em}
#c{display:flex;flex-direction:column;gap:.4em;justify-content:flex-end;flex:1;overflow:hidden;font-size:1.25em}
.m{padding:.3em 0;border-bottom:1px solid rgba(255,255,255,.06)}.m b{margin-right:.3em}
.vw{font-size:1.4em;font-weight:800;margin-top:.8em}.fogo{position:absolute;right:3vmin;bottom:2vmin;font-size:6em;opacity:.15}</style>
<body class="__V__"><div class=w><div><h1>__T__</h1><h2>__S__</h2><div class=relo id=relo></div>
<div class=redes id=redes></div><div class=vw id=vw></div></div>
<div class=box><h3>CHAT AO VIVO</h3><div id=c></div></div></div><div class=fogo>🔥</div><script>""" + JS_ESTADO + """
const ini=Date.now();function relo(){if('__K__'!=='comecando'){return}const s=Math.floor((Date.now()-ini)/1000);
document.getElementById('relo').textContent=`no ar há ${Math.floor(s/60)}:${String(s%60).padStart(2,'0')}`}
async function t(){const e=await pega();if(!e)return;
document.getElementById('redes').innerHTML=e.redes.map(([k,n,h])=>`<div><span class="tag ${k}">${n.toUpperCase()}</span>${h}</div>`).join('');
document.getElementById('vw').textContent=`👁 ${e.total} assistindo agora`;
document.getElementById('c').innerHTML=e.chat.slice(-12).map(m=>`<div class=m><span class="tag ${COR[m.rede]||'youtube'}">${NOME[m.rede]||m.rede}</span><b>${esc(m.autor)}</b>${esc(m.texto)}</div>`).join('')}
t();setInterval(t,2500);relo();setInterval(relo,1000)</script>"""

PAINEL = """<!doctype html><meta charset=utf-8><title>Painel da live</title><style>""" + BASE_CSS + """
body{background:#111;font-size:18px;overflow:auto;margin:0 12px 12px}.vs{display:flex;gap:10px;margin-bottom:10px;flex-wrap:wrap;position:sticky;top:0;z-index:5;background:#111;padding:12px 0 8px;border-bottom:1px solid #333}
.v{background:#222;border-radius:10px;padding:8px 14px;text-align:center;min-width:110px;cursor:pointer;border:2px solid transparent}
.v.on{border-color:#fff}.v span{display:block;font-size:30px;font-weight:800}.m{padding:6px 4px;border-bottom:1px solid #2a2a2a}
.m i{color:#777;font-style:normal;margin-right:8px}.m b{margin-right:4px}.p{background:#3a2f00}
.dica{color:#888;font-size:14px;margin-bottom:8px}</style>
<div class=vs id=vs></div><div id=aviso style="display:none;background:#7a1010;color:#fff;padding:8px 12px;border-radius:8px;margin-bottom:8px;font-weight:700">⚠️ O chat aqui está PARADO: nem a Rita nem os leitores de chat estão ligados. Feche e abra o "Painel da live".</div><div class=dica>Clique numa rede para ver só o chat dela (clique de novo para ver todas). Mais nova embaixo.</div><div id=c></div>
<script>window.PAINEL=1;""" + JS_ESTADO + """
let filtro=null;function f(k){filtro=(filtro===k)?null:k;t()}
async function t(){const e=await pega();if(!e)return;
let h='';for(const k of ['youtube','tiktok','twitch','kick']){const v=e.views[k];
h+=`<div class="v ${filtro===k?'on':''}" onclick="f('${k}')"><b class="tag ${k}">${NOME[k]}</b><span>${v===null||v===undefined?'—':v}</span></div>`}
h+=`<div class=v onclick="f(null)"><b>TOTAL</b><span>${e.total}</span></div>`;document.getElementById('vs').innerHTML=h;
document.getElementById('aviso').style.display=e.rita_viva===false?'block':'none';
// 22/12 (Bruno): mais antiga em cima, mais nova embaixo; desce sozinho se você já estava no fim
const ms=e.chat.filter(m=>!filtro||m.rede===filtro);const fim=(innerHeight+scrollY)>=document.body.scrollHeight-60;
document.getElementById('c').innerHTML=ms.length?ms.map(m=>`<div class="m${m.presente?' p':''}"><i>${m.hora.slice(11,16)}</i><span class="tag ${COR[m.rede]||'youtube'}">${NOME[m.rede]||m.rede}</span><b>${esc(m.autor)}</b>${esc(m.texto)}</div>`).join(''):'<div class=m>Nenhuma mensagem ainda.</div>';if(fim)scrollTo(0,document.body.scrollHeight)}
t();setInterval(t,2000)</script>"""


QR = PASTA / "assets" / "obs" / "molduras" / "pix_painel.png"   # quadro "MANDA UM PIX" + QR
# 20/12 (Bruno): o QR do Pix aparece 15 s, some devagar e volta a cada 5 min
OVERLAY_PIX = """<!doctype html><meta charset=utf-8><style>body{margin:0;background:transparent;overflow:hidden}
img{width:100%;opacity:0;transition:opacity 1.2s}img.on{opacity:1}</style><img id=q src="/asset/qr">
<script>const SHOW=15000,CICLO=300000;function v(){const q=document.getElementById('q');q.classList.add('on');
setTimeout(()=>q.classList.remove('on'),SHOW)}setTimeout(v,8000);setInterval(v,CICLO)</script>"""


# 22/12 (Bruno: "abria outro painel e bugava tudo"): no Windows dois servidores conseguiam ficar na MESMA porta e a
# página lia ora um, ora outro. Agora a porta é exclusiva, e abrir de novo troca o painel velho pelo novo.
PORTA = int(os.environ.get("PAINEL_PORTA", "8790"))
VERSAO = str(int(os.path.getmtime(__file__)))
PAGINA = {"t": 0.0}      # última vez que a página do painel (não os overlays do OBS) pediu dados


class Servidor(ThreadingHTTPServer):
    allow_reuse_address = False
    daemon_threads = True

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def abrir_servidor():
    """O servidor pronto, ou None se já existe um painel igual aberto (ou um que não dá para trocar)."""
    base = f"http://127.0.0.1:{PORTA}"
    try:
        try:
            v = requests.get(base + "/api/versao", timeout=3).json().get("versao")
        except ValueError:
            print("Tem um painel ANTIGO aberto. Feche a janela dele e abra este de novo.", flush=True)
            return None
        if v == VERSAO:
            print("O painel já está aberto. Não abri outro.", flush=True)
            return None
        requests.post(base + "/api/sair", headers={"X-Painel": "1"}, timeout=3)
        print("Painel antigo fechado; este assume no lugar.", flush=True)
    except requests.RequestException:
        pass                                   # ninguém na porta: é o primeiro
    for _ in range(20):
        try:
            return Servidor(("127.0.0.1", PORTA), H)
        except OSError:
            time.sleep(0.5)
    print("A porta do painel está ocupada. Feche a outra janela do painel.", flush=True)
    return None


def _abrir_pagina():
    """Só abre aba nova se nenhuma página do painel estiver aberta (a que já existe se atualiza sozinha)."""
    ini = time.time()
    while time.time() - ini < 6:
        if PAGINA["t"] > ini:
            return
        time.sleep(0.3)
    webbrowser.open(f"http://localhost:{PORTA}")


class H(BaseHTTPRequestHandler):
    def do_POST(self):
        # só outro painel deste PC manda este cabeçalho; site nenhum consegue (o navegador bloqueia)
        if self.path == "/api/sair" and self.headers.get("X-Painel") == "1":
            self._manda("ok"); threading.Timer(0.3, lambda: os._exit(0)).start()
        else:
            self.send_error(404)

    def _manda(self, corpo, tipo="text/html; charset=utf-8"):
        b = corpo.encode("utf-8")
        self.send_response(200); self.send_header("Content-Type", tipo); self.send_header("Cache-Control", "no-store")
        self.end_headers(); self.wfile.write(b)

    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        if u.path == "/api/versao":
            return self._manda(json.dumps({"versao": VERSAO}), "application/json; charset=utf-8")
        if u.path == "/api/estado":
            if q.get("p"):
                PAGINA["t"] = time.time()
            return self._manda(json.dumps(estado(), ensure_ascii=False), "application/json; charset=utf-8")
        if u.path == "/overlay/views":
            return self._manda(OVERLAY_VIEWS)
        if u.path == "/overlay/chat":
            return self._manda(OVERLAY_CHAT)
        if u.path == "/asset/qr":
            b = QR.read_bytes(); self.send_response(200); self.send_header("Content-Type", "image/png")
            self.end_headers(); self.wfile.write(b); return
        if u.path == "/overlay/elo":
            return self._manda(OVERLAY_ELO)
        if u.path == "/overlay/pix":
            return self._manda(OVERLAY_PIX)
        if u.path == "/overlay/redes":
            return self._manda(OVERLAY_REDES)
        if u.path == "/overlay/tela":
            k = (q.get("t") or ["comecando"])[0]
            t, s = TELAS.get(k, TELAS["comecando"])
            return self._manda(OVERLAY_TELA.replace("__T__", t).replace("__S__", s).replace("__K__", k)
                               .replace("__V__", "v" if q.get("v") else ""))
        return self._manda(PAINEL)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    servidor = abrir_servidor()
    if servidor is None:
        time.sleep(4); sys.exit(0)
    try:   # 22/12: abre os workers do chat antes, para o painel não ligar um 2.º leitor
        from barramento_chat import garantir_workers
        garantir_workers()
    except Exception as e:
        print(f"workers do chat não abriram: {e}", flush=True)
    threading.Thread(target=_espectadores, daemon=True).start()
    threading.Thread(target=_tiktok_thread, daemon=True).start()
    threading.Thread(target=_elo_thread, daemon=True).start()
    print(f"Painel da live em http://localhost:{PORTA} (feche esta janela para desligar)", flush=True)
    if "--sem-navegador" not in sys.argv:
        threading.Thread(target=_abrir_pagina, daemon=True).start()
    servidor.serve_forever()
