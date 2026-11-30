@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0instalar.ps1" %*
set "resultado=%errorlevel%"
echo.
pause
exit /b %resultado%
