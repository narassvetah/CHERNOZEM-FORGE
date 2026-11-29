@echo off
setlocal
cd /d "%~dp0"

if not exist .venv\Scripts\python.exe (
    py -3 -m venv .venv
    if errorlevel 1 goto :error
)

.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
if errorlevel 1 goto :error

.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean "CHERNOZEM FORGE.spec"
if errorlevel 1 goto :error

echo.
echo Build complete: dist\CHERNOZEM FORGE\CHERNOZEM FORGE.exe
echo Copy the entire dist\CHERNOZEM FORGE folder to the target PC.
pause
endlocal
exit /b 0

:error
echo.
echo Build failed. Review the error above.
pause
endlocal
exit /b 1
