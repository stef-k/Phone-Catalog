param([string]$Python = (Join-Path $PSScriptRoot '.venv\Scripts\python.exe'))
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    & $Python -m scripts.build
    if ($LASTEXITCODE -ne 0) { throw "Catalog build failed ($LASTEXITCODE)" }
} finally {
    Pop-Location
}
