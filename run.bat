@echo off
setlocal
cd /d "%~dp0"
set "PY=.venv\Scripts\python.exe"

echo ==========================================
echo  Campus Second-hand Book Platform
echo  One-click launcher (Windows)
echo ==========================================

if not exist "%PY%" (
    echo [1/3] Creating virtual environment .venv ...
    where py >nul 2>nul
    if not errorlevel 1 (
        py -3 -m venv .venv
    ) else (
        python -m venv .venv
    )
    if not exist "%PY%" (
        echo.
        echo [ERROR] Failed to create virtual environment.
        echo         Please install Python 3.11+ and make sure it is on PATH.
        pause
        exit /b 1
    )
) else (
    echo [1/3] Virtual environment found, skip creation.
)

echo [2/3] Installing dependencies from requirements.txt ...
"%PY%" -m pip install -q -r requirements.txt
if errorlevel 1 (
    echo.
    echo [ERROR] Dependency installation failed. Check your network or pip mirror.
    pause
    exit /b 1
)

echo [3/3] Applying migrations and starting dev server ...
"%PY%" manage.py migrate --noinput
if errorlevel 1 (
    echo.
    echo [ERROR] Migration failed.
    pause
    exit /b 1
)

echo.
echo Server: http://127.0.0.1:8000/    (Ctrl+C to stop)
start "" http://127.0.0.1:8000/
"%PY%" manage.py runserver 127.0.0.1:8000

endlocal
