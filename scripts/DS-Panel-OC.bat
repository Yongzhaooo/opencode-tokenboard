@echo off
set PORT=18931

:: Check if server already running
curl -sf --max-time 2 http://localhost:%PORT%/api/ds >nul 2>&1
if not errorlevel 1 (
    echo Server already running on port %PORT%, opening DS panel...
    start "" http://localhost:%PORT%/ds
    exit /b
)

:: Start server in background
echo Starting DeepSeek Panel server on port %PORT%...
start /min "DS-Panel" py -m opencode_tokenboard
timeout /t 3 /nobreak >nul

:: Open in default browser
start "" http://localhost:%PORT%/ds
