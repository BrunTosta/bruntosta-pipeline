@echo off
cd /d "%~dp0"
REM 20/12: abre o painel (views + chat de todas as redes, 2.o monitor) e a Rita juntos
start "Painel da live" .venv\Scripts\python.exe painel_live.py
call "Iniciar Rita sozinha.bat"
