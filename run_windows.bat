@echo off
setlocal
cd /d "%~dp0"

rem Remove retired starter profiles from older project copies.
for %%F in (OUTSIDE.json Default.json Custom_Project.json CRYENGINE_GameSDK.json) do del /q "src\chernozem_forge\resources\profiles\%%F" 2>nul

if not exist .venv\Scripts\python.exe (
    py -3 -m venv .venv
    if errorlevel 1 goto :error
)

.venv\Scripts\python.exe -c "import PySide6, PIL, numpy" >nul 2>&1
if errorlevel 1 (
    .venv\Scripts\python.exe -m pip install -r requirements.txt
    if errorlevel 1 goto :error
)

set PYTHONPATH=src
.venv\Scripts\python.exe -m chernozem_forge
if errorlevel 1 goto :error
endlocal
exit /b 0

:error
echo.
echo CHERNOZEM FORGE could not be started. Review the error above.
pause
endlocal
exit /b 1
