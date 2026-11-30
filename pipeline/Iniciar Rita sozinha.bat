@echo off
cd /d "%~dp0"
set COACH_LIVE_PAPO=1
set COACH_LIVE_DISCRETO=1
set COACH_LIVE_TELEPROMPTER_VOZ=0
set COACH_LIVE_VOZ=Kore
set COACH_LIVE_SELECAO=1
set COACH_LIVE_SEMPRE=1
.venv\Scripts\python.exe coach_live.py
pause
