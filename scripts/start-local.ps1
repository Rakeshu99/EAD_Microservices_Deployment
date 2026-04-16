$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$Packages = Join-Path $Root ".python-packages"
$EnvPath = Join-Path $Root ".env"
$PgBin = Join-Path (Split-Path -Parent $Root) "pgsql-portable\pgsql\bin"
$PgData = Join-Path $Root "local-postgres-data"
$PgLog = Join-Path $Root "local-postgres.log"
$LogDir = Join-Path $Root "logs\local"

if (!(Test-Path $Python)) {
  throw "Bundled Python was not found at $Python"
}

if (!(Test-Path $Packages)) {
  throw "Python packages not found. Run scripts\setup-local.ps1 first."
}

if (!(Test-Path (Join-Path $PgBin "pg_ctl.exe"))) {
  throw "Portable PostgreSQL was not found. Expected $PgBin"
}

if (!(Test-Path $PgData)) {
  throw "PostgreSQL data directory not found. Run scripts\init-postgres-local.ps1 first."
}

if (Test-Path $EnvPath) {
  Get-Content $EnvPath | ForEach-Object {
    if ($_ -match "^\s*#" -or $_ -notmatch "=") {
      return
    }
    $name, $value = $_ -split "=", 2
    [Environment]::SetEnvironmentVariable($name.Trim(), $value.Trim(), "Process")
  }
}

if (!$env:DATABASE_URL) {
  $env:DATABASE_URL = "postgresql://recipeops:recipeops@localhost:5432/recipeops"
}
if (!$env:INSIGHTS_URL) {
  $env:INSIGHTS_URL = "http://localhost:8001"
}
if (!$env:APP_VERSION) {
  $env:APP_VERSION = "local-windows"
}
$env:PYTHONPATH = $Packages

$ready = & (Join-Path $PgBin "pg_isready.exe") -h localhost -p 5432 2>$null
if ($LASTEXITCODE -ne 0) {
  & (Join-Path $PgBin "pg_ctl.exe") -D $PgData -l $PgLog -o "-p 5432" start | Out-Host
}

New-Item -ItemType Directory -Force -Path $LogDir | Out-Null

$commands = @(
  @{
    Title = "RecipeOps Insights"
    Dir = Join-Path $Root "services\insights"
    Args = @("-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "8001")
    Log = "insights"
  },
  @{
    Title = "RecipeOps API"
    Dir = Join-Path $Root "services\api"
    Args = @("-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", "8000")
    Log = "api"
  },
  @{
    Title = "RecipeOps Frontend"
    Dir = Join-Path $Root "services\frontend"
    Args = @("-m", "http.server", "8080", "--bind", "127.0.0.1")
    Log = "frontend"
  }
)

foreach ($command in $commands) {
  $argText = ($command.Args | ForEach-Object {
    if ($_ -match "\s") {
      '"' + ($_ -replace '"', '\"') + '"'
    } else {
      $_
    }
  }) -join " "
  $script = "`$env:PYTHONPATH='$Packages'; `$env:DATABASE_URL='$env:DATABASE_URL'; `$env:INSIGHTS_URL='$env:INSIGHTS_URL'; `$env:APP_VERSION='$env:APP_VERSION'; Set-Location '$($command.Dir)'; & '$Python' $argText"
  Start-Process powershell.exe -ArgumentList @("-NoProfile", "-Command", $script)
}

Write-Host "Starting RecipeOps locally..."
Write-Host "Frontend: http://localhost:8080"
Write-Host "API:      http://localhost:8000/healthz"
Write-Host "Insights: http://localhost:8001/healthz"
Write-Host "Postgres log: $PgLog"
Write-Host "Service logs: $LogDir"
