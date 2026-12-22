"""20/12: depois de cada live, diz quanto tempo CADA rede ficou realmente no ar (lê o log do OBS).
Rodar pelo terminal do Windows (o Bash vê uma cópia do AppData):
  .venv\\Scripts\\python.exe scripts\\relatorio_saidas_live.py            (log mais recente)
  .venv\\Scripts\\python.exe scripts\\relatorio_saidas_live.py <log.txt>
Não imprime chave nenhuma (só o nome da saída)."""
import os, re, sys
from datetime import datetime, timedelta
from pathlib import Path

LOGS = Path(os.environ["APPDATA"]) / "obs-studio" / "logs"
NOMES = {"adv_stream": "YouTube (horizontal, principal)"}
RX_T = re.compile(r"^(\d\d:\d\d:\d\d)\.\d+: (.*)")


def nome(saida):
    if saida in NOMES: return NOMES[saida]
    return saida.replace("vertical_canvas_stream_", "").replace("aitum_multi_output_", "") + \
        (" (vertical)" if saida.startswith("vertical_canvas") else "")


def sessao(linhas):
    """Só a última live de verdade (principal > 10 min); testes de antes ficam de fora."""
    ini = [i for i, l in enumerate(linhas) if "==== Streaming Start" in l]
    fim = [i for i, l in enumerate(linhas) if "==== Streaming Stop" in l]
    hora = lambda l: datetime.strptime(l[:8], "%H:%M:%S")
    for i in reversed(ini):
        f = next((j for j in fim if j > i), None)
        if f is None or (hora(linhas[f]) - hora(linhas[i])).total_seconds() % 86400 > 600:
            return linhas[i - 40 if i >= 40 else 0:]
    return linhas


def ler(log):
    dia = datetime(2000, 1, 1); ult = None; ab = {}; tot = {}; quedas = {}; falhas = {}
    for linha in sessao(log.read_text(encoding="utf-8", errors="replace").splitlines()):
        m = RX_T.match(linha)
        if not m: continue
        t = datetime.strptime(m.group(1), "%H:%M:%S").replace(year=2000)
        if ult and t < ult: dia += timedelta(days=1)          # passou da meia-noite
        ult = t; t = t + (dia - datetime(2000, 1, 1)); msg = m.group(2)
        c = re.match(r"\[rtmp stream: '([^']+)'\] Connection to .* successful", msg)
        if c: ab.setdefault(c.group(1), t); continue
        c = re.match(r"\[rtmp stream: '([^']+)'\] Connection to .* failed", msg)
        if c: falhas[c.group(1)] = falhas.get(c.group(1), 0) + 1; continue
        c = re.match(r"Output '([^']+)': stopping", msg)
        if c and c.group(1) in ab:
            s = c.group(1); dur = (t - ab.pop(s)).total_seconds()
            if dur > 20:                                        # ignora testes de segundos
                tot.setdefault(s, []).append(dur)
            continue
        c = re.match(r"Output '([^']+)': Number of dropped frames due to insufficient bandwidth/connection stalls: (\d+) \(([\d.]+)%\)", msg)
        if c: quedas[c.group(1)] = (int(c.group(2)), float(c.group(3)))
    return tot, quedas, falhas, ab


def main():
    log = Path(sys.argv[1]) if len(sys.argv) > 1 else max(LOGS.glob("*.txt"), key=lambda p: p.stat().st_mtime)
    tot, quedas, falhas, aberto = ler(log)
    print(f"Log: {log.name}")
    for s in sorted(set(tot) | set(aberto) | set(falhas), key=nome):
        trechos = tot.get(s, []); soma = sum(trechos) / 60
        maior = max(trechos) / 60 if trechos else 0
        aviso = []
        if len(trechos) > 1: aviso.append(f"caiu {len(trechos) - 1}x")
        if falhas.get(s): aviso.append(f"{falhas[s]} reconexão(ões) RECUSADA(S)")
        if s in aberto: aviso.append("ainda no ar")
        if maior < 30 and s not in aberto: aviso.append("ATENÇÃO: quase não ficou no ar")
        q = quedas.get(s)
        if q and q[1] > 1: aviso.append(f"{q[1]}% de quadros perdidos pela internet")
        print(f"  {nome(s):34s} {soma:6.0f} min no ar  (maior trecho {maior:.0f} min)  {' · '.join(aviso)}")
    print("Lembrete: Instagram/Facebook pelo Live Producer só aparecem pro público depois de clicar 'Transmitir ao vivo' no site.")


if __name__ == "__main__":
    main()
