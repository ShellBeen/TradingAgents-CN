@echo off
setlocal EnableExtensions EnableDelayedExpansion

set "ROOT_DIR=%~dp0"
if "%ROOT_DIR:~-1%"=="\" set "ROOT_DIR=%ROOT_DIR:~0,-1%"

set "BACKEND_HOST=127.0.0.1"
set "FRONTEND_HOST=127.0.0.1"
set "BACKEND_PORT=8000"
set "FRONTEND_PORT=3000"
set "PYTHON_CMD="
set "NPM_CMD="
set "VITE_CMD=%ROOT_DIR%\frontend\node_modules\.bin\vite.cmd"

echo [start_all.bat] Project root: %ROOT_DIR%

if not exist "%ROOT_DIR%\app" (
    echo [start_all.bat] ERROR: app directory not found.
    pause
    exit /b 1
)

if not exist "%ROOT_DIR%\frontend" (
    echo [start_all.bat] ERROR: frontend directory not found.
    pause
    exit /b 1
)

if exist "%ROOT_DIR%\venv\Scripts\python.exe" (
    set "PYTHON_CMD=%ROOT_DIR%\venv\Scripts\python.exe"
) else if exist "%ROOT_DIR%\.venv\Scripts\python.exe" (
    set "PYTHON_CMD=%ROOT_DIR%\.venv\Scripts\python.exe"
) else if exist "%ROOT_DIR%\env\Scripts\python.exe" (
    set "PYTHON_CMD=%ROOT_DIR%\env\Scripts\python.exe"
) else (
    where python >nul 2>nul
    if errorlevel 1 (
        echo [start_all.bat] ERROR: python not found.
        pause
        exit /b 1
    )
    set "PYTHON_CMD=python"
)

where node >nul 2>nul
if errorlevel 1 (
    echo [start_all.bat] ERROR: node not found. Install Node.js 18+ first.
    pause
    exit /b 1
)

where npm >nul 2>nul
if errorlevel 1 (
    echo [start_all.bat] ERROR: npm not found.
    pause
    exit /b 1
) else (
    set "NPM_CMD=npm"
)

"%PYTHON_CMD%" -c "import fastapi, uvicorn" >nul 2>nul
if errorlevel 1 (
    echo [start_all.bat] ERROR: backend dependencies are missing in the selected Python environment.
    echo [start_all.bat] Hint: install requirements into your venv first.
    pause
    exit /b 1
)

if not exist "%ROOT_DIR%\frontend\node_modules" (
    echo [start_all.bat] Installing frontend dependencies...
    pushd "%ROOT_DIR%\frontend"
    call "%NPM_CMD%" install
    if errorlevel 1 (
        popd
        echo [start_all.bat] ERROR: npm install failed.
        pause
        exit /b 1
    )
    popd
)

if not exist "%VITE_CMD%" (
    echo [start_all.bat] ERROR: vite launcher not found: %VITE_CMD%
    pause
    exit /b 1
)

call :check_port %BACKEND_PORT% backend
if errorlevel 1 exit /b 1

call :check_port %FRONTEND_PORT% frontend
if errorlevel 1 exit /b 1

echo [start_all.bat] Backend URL:  http://localhost:%BACKEND_PORT%
echo [start_all.bat] Frontend URL: http://localhost:%FRONTEND_PORT%
echo [start_all.bat] Starting backend and frontend in separate windows...

start "TradingAgents Backend" cmd /k "cd /d \"%ROOT_DIR%\" && set \"PYTHONPATH=%ROOT_DIR%;%%PYTHONPATH%%\" && set \"HOST=%BACKEND_HOST%\" && set \"PORT=%BACKEND_PORT%\" && \"%PYTHON_CMD%\" -u -m app"
if errorlevel 1 (
    echo [start_all.bat] ERROR: failed to launch backend window.
    pause
    exit /b 1
)

timeout /t 3 /nobreak >nul

start "TradingAgents Frontend" cmd /k "cd /d \"%ROOT_DIR%\frontend\" && \"%VITE_CMD%\" --host %FRONTEND_HOST% --port %FRONTEND_PORT%"
if errorlevel 1 (
    echo [start_all.bat] ERROR: failed to launch frontend window.
    pause
    exit /b 1
)

echo [start_all.bat] Both windows were opened.
echo [start_all.bat] Close each service window or press Ctrl+C inside it to stop that service.
pause
exit /b 0

:check_port
set "PORT_TO_CHECK=%~1"
set "PORT_NAME=%~2"
netstat -ano | findstr /r /c:":%PORT_TO_CHECK% .*LISTENING" >nul
if not errorlevel 1 (
    echo [start_all.bat] ERROR: %PORT_NAME% port %PORT_TO_CHECK% is already in use.
    pause
    exit /b 1
)
exit /b 0
