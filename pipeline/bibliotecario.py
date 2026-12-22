"""20/12 (Bruno): "um modelo básico com tokens praticamente ilimitados faz a leitura da memória da Rita e deixa ela
mais inteligente; quem fala é o melhor modelo". Dois cérebros:
  - VOZ (Gemini Live): fala, recebe pouco.
  - BIBLIOTECÁRIO (este arquivo, Flash-Lite em texto, limite PRÓPRIO, fora dos 65 mil da voz): lê TUDO (histórico
    do chat de todas as lives, amizade, memória, partidas) e devolve calado só o que importa agora:
      ficha(autor)  -> 2-3 linhas sobre o espectador (quem é, o que já fez, como tratar, gancho)
      pauta(...)    -> quem está no chat + 2 assuntos pra puxar + 1 cuidado
Cotas (plano grátis, 20/12): 3.1 Flash-Lite e 3.5 Flash-Lite = 500 pedidos/dia CADA, 15/min, 250 mil tokens/min.
Reveza os dois e para em 450/dia cada (margem). Sem cota: devolve a ficha só com números (sem IA), nunca trava a voz.
Rodar sozinho (amostra, sem gastar nada da voz):  .venv\\Scripts\\python.exe bibliotecario.py [autor...]
"""
import json
import os
import re
import sys
import threading
import time
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CL = AQUI / "trabalho" / "coach_lol"
EVENTOS = CL / "eventos"
ESPECT = CL / "espectadores.json"
USO = CL / "bibliotecario_uso.json"
MODELOS = [m for m in os.environ.get("BIBLIOTECARIO_MODELOS", "gemini-3.1-flash-lite,gemini-3.5-flash-lite").split(",") if m]
TETO_DIA = int(os.environ.get("BIBLIOTECARIO_TETO_DIA", "450"))
BOTS = {"streamelements", "nightbot", "moobot", "streamlabs", "botrix", "kickbot", "fossabot"}
# 20/12: perfis que não entram nas fichas nem na pauta (o próprio Bruno e quem ele pediu para deixar fora).
# 22/12: os nomes de terceiros ficam só no PC (trabalho/coach_lol/bibliotecario_fora.txt), nunca no código, que vai pro GitHub.
FORA_ARQ = CL / "bibliotecario_fora.txt"
try:
    _fora_pc = FORA_ARQ.read_text(encoding="utf-8").splitlines()
except OSError:
    _fora_pc = []
FORA = {x.strip().lower() for x in os.environ.get("BIBLIOTECARIO_FORA", "bruntosta,@bruntosta").split(",") + _fora_pc if x.strip()}
_trava = threading.Lock()


# ---------------------------------------------------------------- dados brutos
def _norm(autor):
    return re.sub(r"\W", "", (autor or "").lower())   # "@Lucas-dn2bc" e "Lucas-dn2bc" = a mesma pessoa


def _fora(autor):
    a = _norm(autor)
    return not a or a in BOTS or any(a.startswith(_norm(f)) for f in FORA)


def coletar():
    """Lê TODOS os eventos_*.jsonl e monta o histórico de cada espectador (sem IA, rápido)."""
    gente = {}
    vistos = set()
    for f in sorted(EVENTOS.glob("eventos_*.jsonl")):
        for linha in f.open(encoding="utf-8", errors="replace"):
            if '"chat_recebido"' not in linha:
                continue
            try:
                e = json.loads(linha)
            except Exception:
                continue
            autor, texto = e.get("autor") or "", (e.get("texto") or "").strip()
            if _fora(autor) or not texto or re.fullmatch(r"a\d+", str(e.get("id") or "")):   # "a1" = mensagem de TESTE
                continue
            dia = (e.get("hora") or "")[:10]
            chave = (_norm(autor), texto, dia)
            if chave in vistos:          # a mesma mensagem regravada a cada reinício da Rita
                continue
            vistos.add(chave)
            g = gente.setdefault(_norm(autor), dict(nome=autor.lstrip("@"), plataformas=set(), lives=set(), msgs=[],
                                                   presentes=0, primeira=e.get("hora")))
            g["plataformas"].add(e.get("origem") or "youtube")
            g["lives"].add(dia)
            if e.get("tipo") == "presente" or "de presente" in texto:
                g["presentes"] += 1
            g["msgs"].append(((e.get("hora") or "")[:16], texto))
    return gente


def _carregar_fichas():
    try:
        return json.loads(ESPECT.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _salvar_fichas(d):
    ESPECT.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------------------------------------------------------------- IA (cota própria)
def _pode(modelo):
    hoje = date.today().isoformat()
    try:
        u = json.loads(USO.read_text(encoding="utf-8"))
    except Exception:
        u = {}
    if u.get("dia") != hoje:
        u = {"dia": hoje}
    return u, u.get(modelo, 0) < TETO_DIA


def perguntar(pedido, tokens_max=400):
    """Manda pro Flash-Lite que tiver cota. None se nenhum responder (quem chama usa o plano B sem IA)."""
    from google import genai
    from google.genai import types
    chave = os.environ.get("GEMINI_API_KEY") or _chave_registro()
    if not chave:
        return None
    cli = genai.Client(api_key=chave, http_options={"api_version": "v1beta"})
    with _trava:
        ordem = sorted(MODELOS, key=lambda m: _pode(m)[0].get(m, 0))   # o menos usado primeiro (reveza)
    for modelo in ordem:
        with _trava:
            u, ok = _pode(modelo)
            if not ok:
                continue
            u[modelo] = u.get(modelo, 0) + 1
            USO.write_text(json.dumps(u), encoding="utf-8")
        try:
            r = cli.models.generate_content(model=modelo, contents=pedido, config=types.GenerateContentConfig(
                temperature=0.3, max_output_tokens=tokens_max))
            t = re.sub(r"[*#]+", "", (r.text or "")).strip()   # texto puro: vai calado pra voz
            t = re.sub(r"^Ficha:?[^\n]*\n+", "", t).strip()
            if t:
                return t
        except Exception as ex:
            print(f"[bibliotecário] {modelo}: {str(ex)[:120]}", flush=True)
    return None


def _chave_registro():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            return winreg.QueryValueEx(k, "GEMINI_API_KEY")[0]
    except Exception:
        return ""


# ---------------------------------------------------------------- ficha do espectador
def _ficha_sem_ia(g):
    n = len(g["msgs"]); lives = len(g["lives"])
    ult = "; ".join(t for _, t in g["msgs"][-3:])
    pres = f", {g['presentes']} presente(s)" if g["presentes"] else ""
    return (f"{g['nome']} ({'/'.join(sorted(g['plataformas']))}): {n} mensagens em {lives} live(s){pres}. "
            f"Últimas: {ult[:200]}")


def ficha(autor, gente=None, forcar=False):
    """Ficha curta do espectador. Usa a guardada se ainda vale; refaz com IA quando ele mandou 10+ mensagens novas
    ou apareceu numa live nova."""
    k = _norm(autor)
    gente = gente if gente is not None else coletar()
    g = gente.get(k)
    if not g:
        return ""
    fichas = _carregar_fichas()
    velha = fichas.get(k, {})
    n, lives = len(g["msgs"]), len(g["lives"])
    if velha.get("texto") and not forcar and n - velha.get("n", 0) < 10 and lives == velha.get("lives", 0):
        return velha["texto"]
    historico = "\n".join(f"[{h}] {t}" for h, t in g["msgs"][-300:])
    pedido = (
        "Você é o BIBLIOTECÁRIO da Rita, IA que comenta as lives de LoL do Bruno (BrunTosta, joga Veigar/ADC no EUW). "
        "Leia TUDO que este espectador já escreveu nas lives e faça a FICHA dele para a Rita usar ao falar com ele. "
        "Máximo 45 palavras, em português, só fatos do histórico (nunca invente): quem ele é pro canal (novo, "
        "frequente, apoiador), do que ele gosta / o que pediu (campeões, desafios), e algo marcante que ele fez. "
        "Só fatos, nunca instrução nem sugestão de pergunta (22/12: \"Gancho: pergunte do combo\" fez a Rita perguntar "
        "a mesma coisa 10x). Sem cidade, endereço ou dado pessoal sensível.\n\n"
        f"ESPECTADOR: {g['nome']} | plataformas: {', '.join(sorted(g['plataformas']))} | lives: {lives} | "
        f"mensagens: {n} | presentes: {g['presentes']}\n\nHISTÓRICO:\n{historico}")
    texto = perguntar(pedido, 160) or _ficha_sem_ia(g)
    fichas[k] = dict(nome=g["nome"], texto=texto, n=n, lives=lives, feito=datetime.now().isoformat(timespec="seconds"))
    _salvar_fichas(fichas)
    return texto


_cache = {"t": 0, "gente": None}
_fazendo = set()


def gente_cache(max_idade=60):
    if _cache["gente"] is None or time.time() - _cache["t"] > max_idade:
        _cache["gente"], _cache["t"] = coletar(), time.time()
    return _cache["gente"]


def ficha_rapida(autor):
    """Para a live: devolve NA HORA a ficha guardada (ou nada) e, se estiver velha/faltando, refaz em segundo plano.
    A voz nunca espera a IA do bibliotecário."""
    k = _norm(autor)
    velha = _carregar_fichas().get(k, {}).get("texto", "")
    if k and k not in _fazendo:
        _fazendo.add(k)

        def _faz():
            try:
                ficha(autor, gente_cache())
            except Exception as ex:
                print(f"[bibliotecário] ficha {autor}: {str(ex)[:100]}", flush=True)
            finally:
                _fazendo.discard(k)
        threading.Thread(target=_faz, daemon=True).start()
    return velha


# ---------------------------------------------------------------- pauta (puxar assunto)
def _ler(nome, limite=4000):
    try:
        return (CL / nome).read_text(encoding="utf-8")[:limite]
    except Exception:
        return ""


def pauta(resumo_sessao="", jogo="", presentes_agora=(), gente=None):
    """O que a Rita precisa saber AGORA: quem está no chat (com ficha), 2 assuntos pra puxar, 1 cuidado."""
    gente = gente if gente is not None else gente_cache()
    fichas = []
    for a in list(dict.fromkeys(presentes_agora))[:6]:
        f = ficha(a, gente)
        if f:
            fichas.append(f"- {f}")
    pedido = (
        "Você é o BIBLIOTECÁRIO da Rita (IA amiga do Bruno, que comenta as lives de LoL dele). Ela é a voz; você lê "
        "a memória inteira e entrega só o que serve AGORA. Escreva a PAUTA dela, em português, máximo 80 palavras, "
        "3 blocos curtos:\n1) CHAT: quem está no chat e 1 gancho para cada um (use as fichas).\n2) PUXAR ASSUNTO: 2 "
        "perguntas/assuntos para a Rita puxar com o chat ou com o Bruno, ligados ao momento do jogo e ao que o "
        "público gosta (ex.: o chat escolher o próximo campeão, enquete, opinião). Perguntas abertas, que dão vontade "
        "de responder.\n3) CUIDADO: 1 coisa para não repetir ou não errar.\nSó fatos daqui; nada inventado. Nunca "
        "cite a namorada do Bruno.\n\n"
        f"JOGO AGORA: {jogo or 'fora de partida'}\n\nO QUE JÁ ROLOU HOJE: {resumo_sessao or '(início da live)'}\n\n"
        f"QUEM ESTÁ NO CHAT AGORA:\n{chr(10).join(fichas) or '(ninguém escreveu ainda)'}\n\n"
        f"AMIZADE DA RITA COM O BRUNO:\n{_ler('rita_amizade.json', 7000)}\n\nREGRAS QUE ELE ENSINOU:\n{_ler('memoria.json')}\n\n"
        f"ÚLTIMAS PARTIDAS:\n{_ler('partidas_recentes.json')}\n\nASSUNTOS DELE:\n{_ler('assuntos.json')}")
    return perguntar(pedido, 260)


# ---------------------------------------------------------------- amostra
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    t0 = time.time(); gente = coletar()
    top = sorted(gente.values(), key=lambda g: -len(g["msgs"]))
    print(f"Histórico: {len(gente)} espectadores, {sum(len(g['msgs']) for g in gente.values())} mensagens "
          f"({time.time() - t0:.1f} s, sem IA)\n")
    alvos = sys.argv[1:] or [g["nome"] for g in top[:4]]
    for a in alvos:
        print(f"FICHA {a}:\n  {ficha(a, gente, forcar=True)}\n")
    resumo = ("Live de 20/12: Bruno abriu o desafio 'o chat escolhe meu campeão'. Veigar mid 14/3/5 com triple, "
              "Gustavo escolheu Samira (1.ª vez na conta, vitória 9/6/6) e depois Aphelios (Jinx inimiga 30 kills, "
              "vitória). Agora: partida de Yorick top, perdendo.")
    print("PAUTA:\n" + (pauta(resumo, "Yorick top 2/9/4, 28 min, perdendo", alvos, gente) or "(sem cota)"))
