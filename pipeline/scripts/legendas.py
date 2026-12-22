"""Faixas de legenda (CC) do vídeo longo no YouTube: português (a fala do Bruno, revista) e inglês (tradução).

Pedido do Bruno (03/11): legenda em inglês para quem é de fora, SEM queimar no vídeo (o público é BR).
A faixa CC só aparece a quem a liga; o YouTube também a usa para indexar o vídeo.

  1) .venv\\Scripts\\python.exe scripts\\legendas.py exportar <projeto>
     → trabalho\\<projeto>\\legendas_pt.json: cada fala do Bruno no segundo certo do vídeo EDITADO
       (o mapa vem do editar.plano_longo; a duração de cada bloco é a do ficheiro já renderizado em longo\\)
  2) o Claude traduz para trabalho\\<projeto>\\legendas_en.json: [{"i": 0, "en": "..."}, ...]
     (gíria de LoL em inglês: kill, double kill, ADC, bot lane, Baron; nomes de campeões e itens oficiais em inglês)
  3) .venv\\Scripts\\python.exe scripts\\legendas.py enviar <projeto> <id do vídeo>
     → .srt em pt-BR e en, enviados como faixas CC (precisa do escopo youtube.force-ssl do auth_youtube.py)
"""
import json
import sys
from pathlib import Path

import editar

PASTA = editar.PASTA


def _ts(x):
    ms = int(round(x * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def exportar(projeto):
    pasta = editar.TRABALHO / projeto
    info = json.loads((pasta / "momentos.json").read_text(encoding="utf-8"))
    proj = editar.carregar_projeto(pasta, info)
    transcricao = json.loads((pasta / "transcricao.json").read_text(encoding="utf-8"))["segmentos"]
    blocos, fim_falas, melhor, *_ = editar.plano_longo(info, proj, pasta)
    falas, t = [], 0.0
    for nome, ini, fim in editar.mapa_longo(blocos, fim_falas, melhor, info["partidas"]):
        f = pasta / "longo" / nome
        if not f.exists():
            raise SystemExit(f"Falta {f.name}: o longo foi editado com outro plano (correr o editar.py de novo)")
        d = editar.duracao(f)
        if ini is not None:
            if abs(d - (fim - ini)) > 0.6:
                raise SystemExit(f"{nome}: {d:.1f} s no ficheiro, {fim - ini:.1f} s no plano — o projeto mudou")
            for s in editar.falas_entre(transcricao, ini, fim):
                if s["fim"] - s["inicio"] > 30:  # alucinação do Whisper
                    continue
                # 08/11: partir pelas palavras (pausa > 0,7 s, pontuação final ou 14 palavras) e só as palavras
                # dentro do bloco — antes uma fala de 54 s do Whisper caía inteira no início do bloco
                ws = [w for w in s.get("palavras") or [] if ini <= w["i"] < fim and w["p"].strip()]
                if not ws:
                    a, b = max(s["inicio"], ini), min(s["fim"], fim)
                    if b - a >= 0.4:
                        falas.append({"i": len(falas), "ini": round(t + a - ini, 2), "fim": round(t + b - ini, 2),
                                      "pt": editar.censurar(s["texto"].strip())})
                    continue
                grupos = [[ws[0]]]
                for w in ws[1:]:
                    ult = grupos[-1][-1]
                    if (w["i"] - min(ult["f"], ult["i"] + 1.2) > 0.7 or len(grupos[-1]) >= 14
                            or (ult["p"].rstrip()[-1:] in ".?!" and len(grupos[-1]) >= 3)):
                        grupos.append([w])
                    else:
                        grupos[-1].append(w)
                for g in grupos:
                    a, b = g[0]["i"], min(max(g[-1]["f"], g[-1]["i"] + 0.3), g[-1]["i"] + 1.2, fim)
                    falas.append({"i": len(falas), "ini": round(t + a - ini, 2), "fim": round(t + max(b, a + 0.8) - ini, 2),
                                  "pt": editar.censurar(" ".join(w["p"].strip() for w in g))})
        t += d
    (pasta / "legendas_pt.json").write_text(json.dumps(falas, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(falas)} falas em {editar.mmss(t)} → {pasta / 'legendas_pt.json'}")


def srt(falas, chave):
    return "\n".join(f"{k}\n{_ts(f['ini'])} --> {_ts(f['fim'])}\n{f[chave]}\n" for k, f in enumerate(falas, 1) if f.get(chave))


def enviar(projeto, video_id):
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    from auth_youtube import obter_credenciais
    pasta = editar.TRABALHO / projeto
    falas = json.loads((pasta / "legendas_pt.json").read_text(encoding="utf-8"))
    en = {e["i"]: e["en"] for e in json.loads((pasta / "legendas_en.json").read_text(encoding="utf-8"))}
    falta = [f["i"] for f in falas if f["i"] not in en]
    if falta:
        raise SystemExit(f"Faltam {len(falta)} traduções em legendas_en.json (ex.: {falta[:5]})")
    for f in falas:
        f["en"] = en[f["i"]]
    yt = build("youtube", "v3", credentials=obter_credenciais())
    existentes = {c["snippet"]["language"]: c["id"] for c in
                  yt.captions().list(part="snippet", videoId=video_id).execute().get("items", [])
                  if c["snippet"]["trackKind"] == "standard"}
    for lingua, chave, nome in (("pt-BR", "pt", "Português"), ("en", "en", "English")):
        ficheiro = pasta / f"legendas_{chave}.srt"
        ficheiro.write_text(srt(falas, chave), encoding="utf-8")
        media = MediaFileUpload(str(ficheiro), mimetype="application/octet-stream")
        if lingua in existentes:  # voltar a correr substitui a faixa em vez de duplicar
            yt.captions().update(part="snippet", body={"id": existentes[lingua]}, media_body=media).execute()
        else:
            yt.captions().insert(part="snippet", media_body=media, body={"snippet": {
                "videoId": video_id, "language": lingua, "name": nome, "isDraft": False}}).execute()
        print(f"  faixa {nome} ({lingua}) enviada")


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("exportar", "enviar"):
        raise SystemExit(__doc__)
    exportar(sys.argv[2]) if sys.argv[1] == "exportar" else enviar(sys.argv[2], sys.argv[3])
