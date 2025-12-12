@echo off
setlocal EnableExtensions EnableDelayedExpansion

set "HOST="
set "PORT="
set "CFG=%~dp0server.txt"

if exist "%CFG%" (
  for /f "usebackq tokens=1,* delims==" %%A in ("%CFG%") do (
    set "K=%%A"
    set "V=%%B"

    rem trim spaces
    for /f "tokens=* delims= " %%K in ("!K!") do set "K=%%K"
    for /f "tokens=* delims= " %%V in ("!V!") do set "V=%%V"

    rem ignore comments/blank
    if not "!K!"=="" if not "!K:~0,1!"=="#" (
      if /I "!K!"=="HOST" set "HOST=!V!"
      if /I "!K!"=="PORT" set "PORT=!V!"
    )
  )
)

if not defined HOST set "HOST=0.0.0.0"
if not defined PORT set "PORT=5003"

set "OPENHOST=%HOST%"
if /I "%HOST%"=="0.0.0.0" set "OPENHOST=127.0.0.1"
set "URL=http://%OPENHOST%:%PORT%/"

rem Background helper: wait for port, then open browser (no Start-Process)
where powershell.exe >nul 2>&1
if %errorlevel%==0 (
  start "" /b "%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -Command ^
    "$h='%OPENHOST%'; $p=%PORT%; $u='%URL%';" ^
    "for($i=0;$i -lt 60;$i++){ try{ $c=New-Object Net.Sockets.TcpClient; $c.Connect($h,$p); $c.Close(); cmd /c start \"\" \"$u\"; exit } catch { Start-Sleep -Milliseconds 250 } }" ^
    "cmd /c start \"\" \"$u\"" >nul 2>&1
) else (
  rem Fallback: open after 2 seconds
  start "" /b cmd /c "timeout /t 2 /nobreak >nul & start "" ""%URL%"""
)

rem Run the server in THIS console so you see logs and Ctrl+C works
"%~dp0Katalogos.exe"

endlocal
