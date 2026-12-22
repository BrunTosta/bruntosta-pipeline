@echo off
cd /d "%~dp0"
rem 22/11: MODO COUNTER-STRIKE 2 (dados oficiais do CS2 via Game State Integration; ver partida_cs.py)
rem Trio: Rita (voz Kore, mulher, pe no chao) + Gomes (voz Orus, grave, empolgado, narra) + voce
set COACH_LIVE_PAPO=1
set COACH_LIVE_DISCRETO=1
set COACH_LIVE_TELEPROMPTER_VOZ=0
set COACH_LIVE_VOZ=Kore
set COACH_LIVE_SELECAO=0
set COACH_LIVE_SEMPRE=1
set COACH_LIVE_ABERTO=1
rem 18/12: Gomes desligado por padrao (Rita unica IA)
set COACH_LIVE_TRIO=0
set COACH_LIVE_LANCES_TELA=1
set COACH_LIVE_GANCHO=120
set COACH_LIVE_VOZ_NARRADOR=Orus
rem 21/11: mede CPU, RAM e GPU durante a live (pasta trabalho/coach_lol, recursos_*.csv). Apagar a linha abaixo desliga
rem 22/11: monitor de recursos DESLIGADO (suspeito de travar o jogo a cada 20 s). Para religar, tire o "rem " da linha abaixo
rem start "monitor" /min .venv\Scripts\pythonw.exe monitor_recursos.py
.venv\Scripts\python.exe coach_cs.py
pause
