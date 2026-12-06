# ============================================================
# PATHIMPACT - LOCAL POSTGRESQL REGRESSION RUNNER
# ============================================================

param(
    [switch]$Fresh
)

$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

$Python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

$TestSettings = Join-Path $PSScriptRoot "config\test_settings.py"

$TestEnvironment = Join-Path $PSScriptRoot ".env.test"

$DatabaseVerifier = Join-Path $PSScriptRoot "config\verify_test_database.py"

$Desktop = [Environment]::GetFolderPath("Desktop")

$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"

$LogFile = Join-Path $Desktop "PathImpact_Local_Regression_$Timestamp.txt"

Clear-Host

Write-Host ""
Write-Host "=============================================="
Write-Host " PATHIMPACT - LOCAL POSTGRESQL REGRESSION"
Write-Host "=============================================="
Write-Host ""

# ------------------------------------------------------------
# 01 | REQUIRED FILES
# ------------------------------------------------------------

$RequiredFiles = @(
    $Python,
    $TestSettings,
    $TestEnvironment,
    $DatabaseVerifier
)

foreach ($File in $RequiredFiles) {
    if (-not (Test-Path $File)) {
        throw "Required file not found: $File"
    }
}

git check-ignore --quiet .env.test

if ($LASTEXITCODE -ne 0) {
    throw ".env.test is not protected by Git ignore rules."
}

$TrackedSecrets = git ls-files -- .env.test

if ($LASTEXITCODE -ne 0 -or $TrackedSecrets) {
    throw "Git secret-file verification failed."
}

Write-Host "[PASS] Required files and credential protection" -ForegroundColor Green

# ------------------------------------------------------------
# 02 | POSTGRESQL SERVICE
# ------------------------------------------------------------

$Service = Get-Service -Name "postgresql-x64-19" -ErrorAction SilentlyContinue

if (-not $Service) {
    throw "PostgreSQL 19 service was not found."
}

if ($Service.Status -ne "Running") {
    throw "PostgreSQL is not running."
}

Write-Host "[PASS] PostgreSQL service is running" -ForegroundColor Green

# ------------------------------------------------------------
# 03 | LOCAL DATABASE PORT
# ------------------------------------------------------------

$Client = New-Object System.Net.Sockets.TcpClient

try {
    $Connection = $Client.ConnectAsync("127.0.0.1", 5432)

    if (-not $Connection.Wait(5000)) {
        throw "Local PostgreSQL connection timed out."
    }

    if (-not $Client.Connected) {
        throw "Local PostgreSQL port 5432 is unavailable."
    }
}
finally {
    $Client.Dispose()
}

Write-Host "[PASS] Local PostgreSQL port is reachable" -ForegroundColor Green

# ------------------------------------------------------------
# 04 | DJANGO SYSTEM CHECK
# ------------------------------------------------------------

& $Python manage.py check --settings=config.test_settings

if ($LASTEXITCODE -ne 0) {
    throw "Django system check failed."
}

Write-Host "[PASS] Django system check" -ForegroundColor Green

# ------------------------------------------------------------
# 05 | DATABASE ISOLATION VERIFICATION
# ------------------------------------------------------------

& $Python $DatabaseVerifier

if ($LASTEXITCODE -ne 0) {
    throw "Local database isolation check failed."
}

Write-Host "[PASS] Local database isolation verified" -ForegroundColor Green

# ------------------------------------------------------------
# 06 | COMPLETE AUTOMATED REGRESSION
# ------------------------------------------------------------

Write-Host ""
Write-Host "Starting complete automated regression..." -ForegroundColor Cyan
Write-Host "Test database: test_pathimpact_local"
Write-Host "Log file: $LogFile"
Write-Host ""

$Arguments = @(
    "-u",
    "manage.py",
    "test",
    "--settings=config.test_settings",
    "--verbosity",
    "2",
    "--noinput"
)

if (-not $Fresh) {
    $Arguments += "--keepdb"
}

$Stopwatch = [System.Diagnostics.Stopwatch]::StartNew()

$PreviousErrorPreference = $ErrorActionPreference

$TestExitCode = 1

try {
    $ErrorActionPreference = "Continue"

    & cmd.exe /d /c "`"$Python`" $($Arguments -join ' ') 2>&1" |
        Tee-Object -FilePath $LogFile

    $TestExitCode = $LASTEXITCODE
}
finally {
    $ErrorActionPreference = $PreviousErrorPreference
    $Stopwatch.Stop()
}

# ------------------------------------------------------------
# 07 | FINAL REGRESSION SUMMARY
# ------------------------------------------------------------

$Duration = $Stopwatch.Elapsed.ToString("hh\:mm\:ss")

$Summary = @(
    "",
    "==============================================",
    " FINAL REGRESSION SUMMARY",
    "==============================================",
    "Database: Local PostgreSQL",
    "Test database: test_pathimpact_local",
    "Execution time: $Duration",
    "Exit code: $TestExitCode",
    "Evidence: $LogFile"
)

$Summary | Tee-Object -FilePath $LogFile -Append

if ($TestExitCode -eq 0) {
    "REGRESSION PASSED" |
        Tee-Object -FilePath $LogFile -Append

    Write-Host "All discovered tests completed successfully." -ForegroundColor Green
}
else {
    "REGRESSION FAILED" |
        Tee-Object -FilePath $LogFile -Append

    Write-Host "Review the saved regression log." -ForegroundColor Red
}

exit $TestExitCode