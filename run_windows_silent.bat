@echo off
setlocal
cd /d "%~dp0" || exit /b 1

if not defined LOCALAPPDATA set "LOCALAPPDATA=%USERPROFILE%\AppData\Local"
set "APP_LOG_DIR=%LOCALAPPDATA%\CHERNOZEM FORGE\logs"
if not exist "%APP_LOG_DIR%" mkdir "%APP_LOG_DIR%" >nul 2>&1
set "LAUNCH_LOG=%APP_LOG_DIR%\launcher.log"

>>"%LAUNCH_LOG%" echo.
>>"%LAUNCH_LOG%" echo ============================================================
>>"%LAUNCH_LOG%" echo [%DATE% %TIME%] CHERNOZEM FORGE silent launcher started.

rem Python 3.11+ and the Python Launcher are required for source execution.
where py >nul 2>&1
if errorlevel 1 (
    >>"%LAUNCH_LOG%" echo ERROR: Python Launcher 'py' was not found.
    exit /b 10
)

rem Create a private environment on first launch.
if not exist ".venv\Scripts\python.exe" (
    >>"%LAUNCH_LOG%" echo Creating virtual environment...
    py -3 -m venv .venv >>"%LAUNCH_LOG%" 2>&1
    if errorlevel 1 (
        >>"%LAUNCH_LOG%" echo ERROR: Could not create .venv. Install Python 3.11 or newer and enable Python Launcher.
        exit /b 11
    )
)

rem Refuse to run on an unsupported Python version.
".venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >>"%LAUNCH_LOG%" 2>&1
if errorlevel 1 (
    >>"%LAUNCH_LOG%" echo ERROR: The .venv environment uses Python older than 3.11. Remove .venv and install Python 3.11 or newer.
    exit /b 12
)

rem Install runtime packages only when the environment does not have them yet.
".venv\Scripts\python.exe" -c "import PySide6, PIL, numpy" >nul 2>&1
if errorlevel 1 (
    >>"%LAUNCH_LOG%" echo Runtime packages are missing; installing requirements.txt...
    ".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt >>"%LAUNCH_LOG%" 2>&1
    if errorlevel 1 (
        >>"%LAUNCH_LOG%" echo ERROR: Dependency installation failed. Check the network and launcher.log.
        exit /b 13
    )
)

if not exist ".venv\Scripts\pythonw.exe" (
    >>"%LAUNCH_LOG%" echo ERROR: pythonw.exe was not found in the virtual environment.
    exit /b 14
)

set "PYTHONPATH=%~dp0src"
>>"%LAUNCH_LOG%" echo Starting GUI with pythonw.exe; no console window will be shown.
start "" /B /D "%~dp0" "%~dp0.venv\Scripts\pythonw.exe" -m chernozem_forge
if errorlevel 1 (
    >>"%LAUNCH_LOG%" echo ERROR: Windows could not start pythonw.exe.
    exit /b 15
)

>>"%LAUNCH_LOG%" echo GUI process launch requested successfully.
exit /b 0
