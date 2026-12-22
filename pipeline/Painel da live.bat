@echo off
cd /d "%~dp0"
title Painel da live
.venv\Scripts\python.exe painel_live.py
pause
