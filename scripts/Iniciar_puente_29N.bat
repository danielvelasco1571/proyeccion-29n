@echo off
cd /d "%~dp0"
title Puente 29N
python puente_29N.py
if errorlevel 1 py puente_29N.py
pause
