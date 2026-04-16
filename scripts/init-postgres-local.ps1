$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$PgBin = Join-Path (Split-Path -Parent $Root) "pgsql-portable\pgsql\bin"
$PgData = Join-Path $Root "local-postgres-data"
$PgLog = Join-Path $Root "local-postgres.log"
$PasswordFile = Join-Path $Root ".pg-password"

if (!(Test-Path (Join-Path $PgBin "initdb.exe"))) {
  throw "Portable PostgreSQL was not found. Expected $PgBin"
}

if (!(Test-Path $PasswordFile)) {
  Set-Content -LiteralPath $PasswordFile -Value "recipeops" -NoNewline
}

if (!(Test-Path $PgData)) {
  & (Join-Path $PgBin "initdb.exe") -D $PgData -U postgres --pwfile $PasswordFile -A scram-sha-256 -E UTF8
  if ($LASTEXITCODE -ne 0) {
    throw "initdb failed."
  }
}

$ready = & (Join-Path $PgBin "pg_isready.exe") -h localhost -p 5432 2>$null
if ($LASTEXITCODE -ne 0) {
  & (Join-Path $PgBin "pg_ctl.exe") -D $PgData -l $PgLog -o "-p 5432" start | Out-Host
}

$env:PGPASSWORD = "recipeops"
& (Join-Path $PgBin "psql.exe") -h localhost -p 5432 -U postgres -d postgres -v ON_ERROR_STOP=1 -c "SELECT version();"

& (Join-Path $PgBin "psql.exe") -h localhost -p 5432 -U postgres -d postgres -v ON_ERROR_STOP=1 -c "DO `$`$ BEGIN IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'recipeops') THEN CREATE ROLE recipeops LOGIN PASSWORD 'recipeops'; END IF; END `$`$;"
$dbExists = & (Join-Path $PgBin "psql.exe") -h localhost -p 5432 -U postgres -d postgres -t -A -c "SELECT 1 FROM pg_database WHERE datname = 'recipeops';"
if (($dbExists -join "").Trim() -ne "1") {
  & (Join-Path $PgBin "createdb.exe") -h localhost -p 5432 -U postgres -O recipeops recipeops
}
& (Join-Path $PgBin "psql.exe") -h localhost -p 5432 -U postgres -d postgres -v ON_ERROR_STOP=1 -c "GRANT ALL PRIVILEGES ON DATABASE recipeops TO recipeops;"

Write-Host ""
Write-Host "Local PostgreSQL is ready on localhost:5432"
Write-Host "Database: recipeops"
Write-Host "User:     recipeops"
Write-Host "Password: recipeops"
