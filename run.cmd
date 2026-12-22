@echo off
setlocal
cd /d "%~dp0"
"%~dp0Katalogos.exe" --open-browser
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
exit /b %RESULT%
