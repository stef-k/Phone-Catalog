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
& $venvPython -m pip install -r ".\requirements.txt" -r ".\requirements-build.txt" | Out-Host
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed." }

Write-Host "Building EXE (keeping PyInstaller _internal layout)..."
& $venvPython -m PyInstaller `
  --noconfirm `
  --clean `
  --onedir `
  --name $Name `
  --add-data "templates;templates" `
  --add-data "static;static" `
  $Entry | Out-Host
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed." }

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

# Only distributable launch scripts are copied. The user's database,
# credentials and settings belong to the deployment, not the release.
Copy-IfExists ".\run.cmd" $target
Copy-IfExists ".\run-scheduled.cmd" $target
Copy-IfExists ".\UPGRADE.md" $target
Copy-IfExists ".\README.md" $target
Copy-IfExists ".\README.el.md" $target
Copy-IfExists ".\LICENSE" $target
Copy-IfExists ".\schema.sql" $target
Copy-IfExists ".\access_to_sqlite.py" $target

Write-Host ""
Write-Host "Done. Output: dist\$Name\" -ForegroundColor Green
Write-Host "Run from: dist\$Name\$Name.exe"
