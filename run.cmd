@echo off
setlocal EnableExtensions DisableDelayedExpansion
if not exist "%~dp0Katalogos.exe" (
    echo Katalogos.exe is missing. Extract the complete package. 1>&2
    pause
    exit /b 2
)
"%~dp0Katalogos.exe" --open-browser %*
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
exit /b %RESULT%
