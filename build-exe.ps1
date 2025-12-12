param(
  [string]$Name = "Katalogos",
  [string]$Entry = "app.py"
)

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

$venvPython = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $venvPython)) {
  Write-Host "ERROR: .venv not found. Create it first: py -3.14 -m venv .venv" -ForegroundColor Red
  exit 1
}

Write-Host "Using: $venvPython"

Write-Host "Cleaning build artifacts..."
Remove-Item -Recurse -Force ".\build" -ErrorAction SilentlyContinue
Remove-Item -Recurse -Force ".\dist" -ErrorAction SilentlyContinue
Remove-Item -Force ".\${Name}.spec" -ErrorAction SilentlyContinue

Write-Host "Installing build requirements..."
& $venvPython -m pip install -U pip setuptools wheel | Out-Host
& $venvPython -m pip install -r ".\requirements-build.txt" | Out-Host

Write-Host "Building EXE (keeping PyInstaller _internal layout)..."
& $venvPython -m PyInstaller `
  --noconfirm `
  --clean `
  --onedir `
  --name $Name `
  --add-data "templates;templates" `
  --add-data "static;static" `
  $Entry | Out-Host

$target = Join-Path $PSScriptRoot "dist\$Name"
if (-not (Test-Path $target)) {
  throw "Build output not found: $target"
}

function Copy-IfExists($path, $dest) {
  if (Test-Path $path) {
    Copy-Item $path -Destination $dest -Force
    Write-Host "Copied: $path -> $dest"
  }
  else {
    Write-Host "Skip missing: $path"
  }
}

Write-Host "Copying external runtime files next to the EXE..."
Copy-IfExists ".\server.txt" $target
Copy-IfExists ".\password.txt" $target
Copy-IfExists ".\diadromi_basis_dedomenon.txt" $target

# DB + WAL/SHM (WAL mode needs these)
Copy-IfExists ".\katalogos.sqlite" $target
Copy-IfExists ".\katalogos.sqlite-wal" $target
Copy-IfExists ".\katalogos.sqlite-shm" $target
Copy-IfExists ".\run.cmd" $target
Copy-IfExists ".\run-scheduled.cmd" $target

Write-Host ""
Write-Host "Done. Output: dist\$Name\" -ForegroundColor Green
Write-Host "Run from: dist\$Name\$Name.exe"
