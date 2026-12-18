@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" python -m venv .venv
if errorlevel 1 goto err
".venv\Scripts\python.exe" -c "import cv2,numpy,PIL,imageio_ffmpeg" >nul 2>nul
if errorlevel 1 ".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto err
".venv\Scripts\python.exe" live_app.py
if errorlevel 1 goto err
exit /b 0
:err
echo Errore: verifica Python 3.11 e le dipendenze.
pause
exit /b 1
