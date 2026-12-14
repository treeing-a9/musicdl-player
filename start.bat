@echo off
set "PYW=C:\Users\Administrator\AppData\Local\Programs\Python\Python312\pythonw.exe"
set "DIR=%~dp0"
if "%DIR:~-1%"=="\" set "DIR=%DIR:~0,-1%"
echo Starting MusicDL Player (background)...
start "" "%PYW%" "%DIR%\app.py"
timeout /t 2 /nobreak >nul
start "" http://127.0.0.1:8771/
echo Done. You can close this window; the player keeps running.
