@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0iniciar.ps1" %*
set "resultado=%errorlevel%"
echo.
pause
exit /b %resultado%
