@echo off
chcp 65001 >nul
title Backup do pipeline @bruntosta
echo.
echo  Backup do pipeline @bruntosta para o HD externo
echo  ------------------------------------------------
echo  Copia a pasta bruntosta-pipeline inteira (gravacoes, videos, scripts, assets, configuracoes)
echo  e a memoria do Claude. NAO apaga nada no HD: pode rodar de novo para atualizar.
echo  Precisa de uns 180 GB livres no HD (menos se as gravacoes ja tiverem sido copiadas antes).
echo.
set /p D=Letra do HD externo (ex.: E) e Enter:
if "%D%"=="" goto fim
if not exist "%D%:\" (
  echo  Nao encontrei o disco %D%:  Confere a letra no Explorador de Arquivos.
  goto fim
)
set DEST=%D%:\bruntosta-backup
echo.
echo  Copiando para %DEST% ...
robocopy "C:\Users\brunn\Videos\bruntosta-pipeline" "%DEST%\bruntosta-pipeline" /E /XD .venv __pycache__ /R:1 /W:2 /NP /TEE /LOG+:"%DEST%\backup_log.txt"
robocopy "C:\Users\brunn\.claude\projects\C--Users-brunn-Videos\memory" "%DEST%\memoria-claude" /E /R:1 /W:2 /NP /LOG+:"%DEST%\backup_log.txt"
echo.
echo  Pronto. Log em %DEST%\backup_log.txt
echo  O ambiente Python (.venv) nao e copiado: recria-se com config\requirements_congelado.txt (Python 3.12).
echo  ATENCAO: a pasta config tem as chaves do YouTube e da Riot. Guarde o HD em lugar seguro.
:fim
echo.
pause
