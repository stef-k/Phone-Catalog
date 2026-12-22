@echo off
setlocal EnableExtensions EnableDelayedExpansion

cd /d "%~dp0"

rem Ensure logs folder exists
if not exist "logs" mkdir "logs"

rem Timestamp for log filename (locale-safe-ish)
for /f "tokens=1-3 delims=/- " %%a in ("%date%") do set "d=%%c-%%b-%%a"
for /f "tokens=1-3 delims=:." %%a in ("%time%") do set "t=%%a-%%b-%%c"
set "LOG=logs\katalogos-%d%_%t%.log"

rem Run and capture output
"%~dp0Katalogos.exe" --scheduled >> "%LOG%" 2>&1

set "RESULT=%ERRORLEVEL%"
endlocal & exit /b %RESULT%
