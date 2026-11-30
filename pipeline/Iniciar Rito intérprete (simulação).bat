@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe rito_inteligente.py --simular --audio --interface
pause
