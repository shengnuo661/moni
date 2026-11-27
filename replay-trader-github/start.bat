@echo off
cd /d "%~dp0"
where python >nul 2>nul && set "PY=python"
if not defined PY where py >nul 2>nul && set "PY=py"
if not defined PY (
  echo [ERROR] Python not found. Install from https://www.python.org/downloads/ and check "Add to PATH"
  pause
  exit /b 1
)
echo Starting Replay Trader... (log -> server_console.log)
start "ReplayTrader" %PY% server.py > server_console.log 2>&1
timeout /t 3 /nobreak >nul
echo Opening browser at http://localhost:8000 ...
start http://localhost:8000
echo.
echo If browser shows "connection refused", the server failed to start.
echo Check "server_console.log" in this folder and send it to me.
echo Or open cmd here and run: python server.py
echo Close this window anytime. To stop server: close the ReplayTrader window.
pause
