@echo off
setlocal
cd /d "%~dp0"
set "PYEXE=python-3.12.10-amd64.exe"
set "PKGS=musicdl_offline_install"

rem ---- 1) find python ----
set "PY="
where python >nul 2>nul && set "PY=python"
if "%PY%"=="" where py >nul 2>nul && set "PY=py -3"

rem ---- 2) no python: install silently from local installer ----
if "%PY%"=="" (
    if not exist "%PYEXE%" (
        echo [ERROR] Python not found and "%PYEXE%" is missing.
        pause
        exit /b 1
    )
    echo Installing Python 3.12.10 silently ^(adds to PATH^)...
    "%PYEXE%" /quiet InstallAllUsers=0 PrependPath=1 Include_pip=1 Include_launcher=1
    set "CAND=%LocalAppData%\Programs\Python\Python312\python.exe"
    if exist "%CAND%" set "PY=%CAND%"
)
if "%PY%"=="" (
    echo [ERROR] Python still not detected. Open a NEW terminal and re-run setup.bat.
    pause
    exit /b 1
)

rem ---- 3) install musicdl offline if missing ----
%PY% -m pip show musicdl >nul 2>nul
if "%errorlevel%"=="0" (
    echo musicdl already installed, skip.
) else (
    echo Installing musicdl offline from "%PKGS%"...
    %PY% -m pip install --no-index --find-links="%PKGS%" musicdl
)

echo.
echo Setup finished. Launching MusicDL.exe...
start "" "%~dp0MusicDL.exe"
pause
