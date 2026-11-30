@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe teleprompter.py config\pauta_historia.txt
pause
