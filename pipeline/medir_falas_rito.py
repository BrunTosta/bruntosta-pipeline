"""Resumo dos logs existentes: contagem de falas e palavras, não duração de áudio."""
import collections
import json
from pathlib import Path

raiz = Path(__file__).resolve().parent / 'entrada'
arquivos = sorted(raiz.glob('ai_voice_log_*.json'), key=lambda p: p.stat().st_mtime, reverse=True)
for arquivo in arquivos[:8]:
    try:
        dados = json.loads(arquivo.read_text(encoding='utf-8'))
        if not isinstance(dados, list):
            continue
        tempos = [x['wall_epoch'] for x in dados if isinstance(x.get('wall_epoch'), (int, float))]
        if len(tempos) < 2:
            continue
        minutos = (max(tempos) - min(tempos)) / 60
        falas = [x for x in dados if x.get('speaker') in ('AI', 'GOMES') and x.get('text')]
        if minutos < 10:
            continue
        palavras = sum(len(x['text'].split()) for x in falas)
        por_pessoa = collections.Counter(x['speaker'] for x in falas)
        print(arquivo.name, f'{minutos:.1f} min', len(falas), 'falas', palavras, 'palavras',
              f'{len(falas)*30/minutos:.1f} falas por 30 min', dict(por_pessoa))
    except (ValueError, OSError, KeyError, TypeError):
        continue
