@echo off
set PORT=18931

:: Check if server already running
curl -sf --max-time 2 http://localhost:%PORT%/api/board >nul 2>&1
if not errorlevel 1 (
    echo Server already running on port %PORT%, opening dashboard...
    start "" http://localhost:%PORT%/board
    exit /b
)

:: Start server in background
echo Starting opencode Token Board server on port %PORT%...
start /min "TokenBoard" py -m opencode_tokenboard
timeout /t 3 /nobreak >nul

:: Open in default browser
start "" http://localhost:%PORT%/board
