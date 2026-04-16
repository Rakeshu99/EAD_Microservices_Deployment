$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$Packages = Join-Path $Root ".python-packages"

if (!(Test-Path $Python)) {
  throw "Bundled Python was not found at $Python"
}

if (!(Test-Path $Packages)) {
  New-Item -ItemType Directory -Force -Path $Packages | Out-Null
}

& $Python -m pip install --target $Packages -r (Join-Path $Root "services\api\requirements.txt")
if ($LASTEXITCODE -ne 0) {
  throw "Failed to install API dependencies."
}

& $Python -m pip install --target $Packages -r (Join-Path $Root "services\insights\requirements.txt")
if ($LASTEXITCODE -ne 0) {
  throw "Failed to install insights dependencies."
}

if (!(Test-Path (Join-Path $Root ".env"))) {
  Copy-Item (Join-Path $Root ".env.local.example") (Join-Path $Root ".env")
}

Write-Host ""
Write-Host "Python dependencies are installed in .python-packages."
Write-Host "Next: run scripts\init-postgres-local.ps1 once, then scripts\start-local.ps1"
