@echo off
cd /d C:\Users\brunn\Videos\bruntosta-pipeline
set PYTHONIOENCODING=utf-8
.venv\Scripts\python.exe scripts\publicar_youtube.py saida\lote_2026-12-21_longos.json > saida\envio_lote_2026-12-21.log 2>&1
