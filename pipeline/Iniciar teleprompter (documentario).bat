@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe teleprompter.py --ler config\pauta_documentario_bruntosta.txt
if errorlevel 1 pause
