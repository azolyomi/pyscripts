@echo off
setlocal

set "SCRIPT_DIR=%USERPROFILE%\code\pyscripts"

if "%1"=="stop" (
    call "%SCRIPT_DIR%\.venv\Scripts\activate.bat"
    python "%SCRIPT_DIR%\toggle_minecraft_server.py" stop
    call deactivate
) else (
    call "%SCRIPT_DIR%\.venv\Scripts\activate.bat"
    python "%SCRIPT_DIR%\toggle_minecraft_server.py" start
    call deactivate
)

endlocal
