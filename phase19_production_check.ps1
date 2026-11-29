$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    throw "Virtual environment Python was not found."
}

$desktop = [Environment]::GetFolderPath("Desktop")

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"

$report = Join-Path $desktop "PathImpact_Production_Check_$timestamp.txt"

$previousDebug = [Environment]::GetEnvironmentVariable(
    "DJANGO_DEBUG",
    "Process"
)

try {

    $env:DJANGO_DEBUG = "False"

    Write-Host ""
    Write-Host "PATHIMPACT PRODUCTION AUDIT" -ForegroundColor Cyan
    Write-Host "========================================"

    & $python manage.py shell -c "from django.conf import settings; print('DEBUG:', settings.DEBUG); assert settings.DEBUG is False"

    if ($LASTEXITCODE -ne 0) {
        throw "Production DEBUG verification failed."
    }

    & $python manage.py check

    if ($LASTEXITCODE -ne 0) {
        throw "Django system check failed."
    }

    Write-Host ""
    Write-Host "Running deployment security checks..."

    & $python manage.py check --deploy --fail-level WARNING 2>&1 |
        Tee-Object -FilePath $report

    $deploymentExit = $LASTEXITCODE

    Write-Host ""

    if ($deploymentExit -eq 0) {

        Write-Host "DEPLOYMENT CHECK PASSED" -ForegroundColor Green

    } else {

        Write-Host "DEPLOYMENT CHECK REQUIRES REVIEW" -ForegroundColor Yellow

    }

    Write-Host "Exit code: $deploymentExit"
    Write-Host "Evidence: $report"

    Write-Host ""
    Write-Host "No permanent environment settings changed."
    Write-Host "No deployment performed."
    Write-Host "No database migrations executed."

} finally {

    if ($null -eq $previousDebug) {

        Remove-Item Env:DJANGO_DEBUG -ErrorAction SilentlyContinue

    } else {

        $env:DJANGO_DEBUG = $previousDebug

    }

    Write-Host ""
    Write-Host "Original DEBUG environment restored." -ForegroundColor Cyan

}
