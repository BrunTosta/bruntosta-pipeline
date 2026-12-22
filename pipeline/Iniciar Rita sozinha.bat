@echo off
cd /d "%~dp0"
set COACH_LIVE_PAPO=1
set COACH_LIVE_DISCRETO=1
set COACH_LIVE_TELEPROMPTER_VOZ=0
REM 08/12: voz Kore (o Bruno testou Aoede e Leda e voltou para a Kore)
set COACH_LIVE_VOZ=Nika
set COACH_LIVE_MIC_LIVRE_S=10
set COACH_LIVE_SELECAO=1
set COACH_LIVE_SEMPRE=1
set COACH_LIVE_TRIO=0
set COACH_LIVE_CHAT=0
set COACH_LIVE_LANCES_TELA=1
REM 12/12 (Bruno: "preferia quando eu só falava e ela interagia"): sem botão pelo nome
set COACH_LIVE_PELO_NOME=0
REM 12/12: escuta do voice do time DESLIGADA (suspeita de prender o League of Legends.exe; o voice nem funciona no EUW)
set COACH_LIVE_ESCUTA_TIME=0
REM 18/12: Rita proativa para cenas de conflito (Gomes desligado, lances na tela ligados, gancho 120 s)
set COACH_LIVE_GANCHO=120
set COACH_LIVE_INTERVALO_PAUTA=360
set COACH_LIVE_INTERVALO_ASSUNTO=360
set COACH_LIVE_AUTO_MAX=1
set COACH_LIVE_AUTO_GAP=90
set COACH_LIVE_YOUTUBE_INTERVALO=20
.venv\Scripts\python.exe coach_live.py
REM 22/12: sem "pause", para nao deixar um terminal aberto a cada reinicio. Quedas: trabalho\coach_lol\rita_quedas.log
echo.
echo A Rita fechou. Esta janela fecha sozinha em 15 segundos.
timeout /t 15 >nul
exit
