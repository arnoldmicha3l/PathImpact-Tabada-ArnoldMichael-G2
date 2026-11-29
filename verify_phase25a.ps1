$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

$env:DJANGO_SETTINGS_MODULE = "config.local_settings"

Write-Host ""
Write-Host "PATHIMPACT PHASE 25A VERIFICATION" -ForegroundColor Cyan
Write-Host "=================================" -ForegroundColor Cyan

$requiredFiles = @(
    "accounts/static/accounts/responsive_accessibility.css",
    "accounts/static/accounts/responsive_accessibility.js",
    "accounts/templates/accounts/base.html",
    "accounts/templates/accounts/auth_base.html",
    "accounts/test_responsive_accessibility.py"
)

foreach ($file in $requiredFiles) {
    if (-not (Test-Path $file)) {
        throw "Missing required file: $file"
    }

    Write-Host "[OK] $file" -ForegroundColor Green
}

Write-Host ""
Write-Host "Checking local database configuration..." -ForegroundColor Cyan

@"
import os

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "config.local_settings",
)

import django
django.setup()

from django.db import connection

config = connection.settings_dict

host = str(config.get("HOST"))
name = str(config.get("NAME"))

assert host in {
    "127.0.0.1",
    "localhost",
    "::1",
}, "Non-local database detected"

assert name == "pathimpact_local", "Unexpected database"

print("Database:", name)
print("Host:", host)
print("Local database isolation verified.")
"@ | python -

if ($LASTEXITCODE -ne 0) {
    throw "Local database verification failed."
}

Write-Host ""
Write-Host "Running Django system checks..." -ForegroundColor Cyan

python manage.py check --settings=config.local_settings

if ($LASTEXITCODE -ne 0) {
    throw "Django system check failed."
}

Write-Host ""
Write-Host "Checking for unexpected migrations..." -ForegroundColor Cyan

python manage.py makemigrations --check --dry-run --settings=config.local_settings

if ($LASTEXITCODE -ne 0) {
    throw "Unexpected model changes detected."
}

Write-Host ""
Write-Host "Checking JavaScript syntax..." -ForegroundColor Cyan

if (Get-Command node -ErrorAction SilentlyContinue) {
    node --check "accounts/static/accounts/responsive_accessibility.js"

    if ($LASTEXITCODE -ne 0) {
        throw "JavaScript syntax check failed."
    }

    Write-Host "[OK] JavaScript syntax" -ForegroundColor Green
} else {
    Write-Host "[SKIPPED] Node.js is not installed." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Running Phase 25A automated tests..." -ForegroundColor Cyan

python manage.py test accounts.test_responsive_accessibility --settings=config.test_settings --keepdb --noinput -v 2

if ($LASTEXITCODE -ne 0) {
    throw "Phase 25A automated tests failed."
}

Write-Host ""
Write-Host "Checking Git changes..." -ForegroundColor Cyan

git diff --check

if ($LASTEXITCODE -ne 0) {
    throw "Git diff validation failed."
}

Write-Host ""
Write-Host "=================================" -ForegroundColor Green
Write-Host "PHASE 25A AUTOMATED CHECKS PASSED" -ForegroundColor Green
Write-Host "=================================" -ForegroundColor Green
Write-Host "Database schema changes: None"
Write-Host "Supabase changes: None"
Write-Host "Browser visual verification: Pending"
Write-Host "Next: Run complete regression suite."
