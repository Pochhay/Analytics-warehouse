# =============================================================================
# AngkorMart Commerce — Reproducible 1-Command Analytics Warehouse Pipeline
# Steps: fetch_data -> ingest_raw -> dbt build -> dbt docs -> export -> queries
# Usage: pwsh -File .\run_pipeline.ps1   (or .\run_pipeline.ps1)
# =============================================================================
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

$Python = Join-Path $Root ".venv\Scripts\python.exe"
$Dbt    = Join-Path $Root ".venv\Scripts\dbt.exe"

if (-not (Test-Path $Python)) {
    throw "Virtual environment not found at .venv. Run: python -m venv .venv && .\.venv\Scripts\python.exe -m pip install -r requirements.txt"
}

$ProfileExample = Join-Path $Root "dbt_project\profiles.yml.example"
$ProfileTarget  = Join-Path $Root "dbt_project\profiles.yml"
if (-not (Test-Path $ProfileTarget)) {
    Copy-Item $ProfileExample $ProfileTarget
    Write-Host "[setup] Created dbt_project\profiles.yml from profiles.yml.example" -ForegroundColor Cyan
}

Write-Host "`n[1/6] Generating deterministic synthetic Cambodian retail dataset..." -ForegroundColor Green
& $Python scripts\fetch_data.py
if ($LASTEXITCODE -ne 0) { throw "fetch_data.py failed with exit code $LASTEXITCODE" }

Write-Host "`n[2/6] Ingesting raw CSVs into DuckDB & profiling data quality..." -ForegroundColor Green
& $Python scripts\ingest_raw.py
if ($LASTEXITCODE -ne 0) { throw "ingest_raw.py failed with exit code $LASTEXITCODE" }

Write-Host "`n[3/6] Running dbt build (models + generic & custom reconciliation tests)..." -ForegroundColor Green
Push-Location (Join-Path $Root "dbt_project")
try {
    & $Dbt build --profiles-dir .
    if ($LASTEXITCODE -ne 0) { throw "dbt build failed with exit code $LASTEXITCODE" }

    Write-Host "`n[4/6] Generating dbt docs catalog & lineage graph..." -ForegroundColor Green
    & $Dbt docs generate --profiles-dir .
    if ($LASTEXITCODE -ne 0) { throw "dbt docs generate failed with exit code $LASTEXITCODE" }
}
finally {
    Pop-Location
}

Write-Host "`n[5/6] Exporting Star Schema & marts to Parquet/CSV..." -ForegroundColor Green
& $Python scripts\export_marts.py
if ($LASTEXITCODE -ne 0) { throw "export_marts.py failed with exit code $LASTEXITCODE" }

Write-Host "`n[6/6] Running executive SQL showcase & writing verified_metrics.json..." -ForegroundColor Green
& $Python scripts\run_queries.py
if ($LASTEXITCODE -ne 0) { throw "run_queries.py failed with exit code $LASTEXITCODE" }

Write-Host "`nPipeline completed successfully with 0 errors and 0 failed tests!" -ForegroundColor Green
