@echo off
echo Stopping MusicDL Player (port 8771)...
for /f "tokens=5" %%a in ('netstat -aon ^| find ":8771" ^| find "LISTENING"') do taskkill /F /PID %%a
echo Done.
timeout /t 2 /nobreak >nul
