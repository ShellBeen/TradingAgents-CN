@echo off
setlocal EnableExtensions

set "BACKEND_PORT=8000"
set "FRONTEND_PORT=3000"
set "FOUND_ANY=0"

echo [stop_all.bat] Stopping TradingAgents services...

call :kill_window "TradingAgents Frontend"
call :kill_window "TradingAgents Backend"
call :kill_port %FRONTEND_PORT% frontend
call :kill_port %BACKEND_PORT% backend

if "%FOUND_ANY%"=="0" (
    echo [stop_all.bat] No running frontend or backend service was found.
) else (
    echo [stop_all.bat] Stop completed.
)

pause
exit /b 0

:kill_window
set "WINDOW_TITLE=%~1"
taskkill /FI "WINDOWTITLE eq %WINDOW_TITLE%" /T /F >nul 2>nul
if not errorlevel 1 (
    set "FOUND_ANY=1"
    echo [stop_all.bat] Closed window: %WINDOW_TITLE%
)
exit /b 0

:kill_port
set "PORT_TO_CHECK=%~1"
set "SERVICE_NAME=%~2"

for /f "tokens=5" %%P in ('netstat -ano ^| findstr /r /c:":%PORT_TO_CHECK% .*LISTENING"') do (
    set "FOUND_ANY=1"
    echo [stop_all.bat] Stopping %SERVICE_NAME% PID %%P on port %PORT_TO_CHECK%...
    taskkill /PID %%P /T /F >nul 2>nul
)

exit /b 0
