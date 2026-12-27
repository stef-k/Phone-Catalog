@echo off
setlocal EnableExtensions DisableDelayedExpansion
if not exist "%~dp0Katalogos.exe" (
    echo Katalogos.exe is missing. Extract the complete package. 1>&2
    exit /b 2
)
"%~dp0Katalogos.exe" --scheduled %*
exit /b %ERRORLEVEL%
