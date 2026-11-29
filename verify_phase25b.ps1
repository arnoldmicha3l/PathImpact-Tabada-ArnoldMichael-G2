$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

$env:DJANGO_SETTINGS_MODULE = "config.local_settings"

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"

$desktop = [Environment]::GetFolderPath("Desktop")

$evidence = Join-Path $desktop "PathImpact_Phase25B_QA_$timestamp"

New-Item -ItemType Directory -Path $evidence -Force | Out-Null

$env:PATHIMPACT_QA_OUTPUT = Join-Path $evidence "source_audit.json"

$summary = Join-Path $evidence "QA_SUMMARY.txt"

$script:completed = @()

function Invoke-QAStep {
    param(
        [string]$Name,
        [string]$LogName,
        [scriptblock]$Action
    )

    Write-Host ""
    Write-Host "==============================================" -ForegroundColor Cyan
    Write-Host $Name -ForegroundColor Cyan
    Write-Host "==============================================" -ForegroundColor Cyan

    $log = Join-Path $evidence $LogName

    $previousPreference = $ErrorActionPreference

    try {
        $ErrorActionPreference = "Continue"

        & $Action 2>&1 |
            ForEach-Object { $_.ToString() } |
            Tee-Object -FilePath $log

        $exitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $previousPreference
    }

    if ($exitCode -ne 0) {
        throw "$Name failed with exit code $exitCode. See $log"
    }

    $script:completed += $Name

    Write-Host "[PASS] $Name" -ForegroundColor Green
}

$started = Get-Date

try {
    Invoke-QAStep `
        -Name "01 Local database isolation" `
        -LogName "01_database_isolation.txt" `
        -Action {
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

assert str(config.get("HOST")) in {
    "127.0.0.1",
    "localhost",
    "::1",
}

assert str(config.get("NAME")) == "pathimpact_local"

assert connection.vendor == "postgresql"

print("Database:", config["NAME"])
print("Host:", config["HOST"])
print("Engine:", connection.vendor)
print("LOCAL DATABASE VERIFIED")
"@ | python -
        }

    Invoke-QAStep `
        -Name "02 Django system checks" `
        -LogName "02_django_checks.txt" `
        -Action {
            python manage.py check --settings=config.local_settings
        }

    Invoke-QAStep `
        -Name "03 Migration consistency" `
        -LogName "03_migrations.txt" `
        -Action {
            python manage.py makemigrations --check --dry-run --settings=config.local_settings
        }

    Invoke-QAStep `
        -Name "04 Source and configuration audit" `
        -LogName "04_source_audit.txt" `
        -Action {
            python phase25b_source_audit.py
        }

    Invoke-QAStep `
        -Name "05 Academic database integrity" `
        -LogName "05_database_integrity.txt" `
        -Action {
            python manage.py audit_final_integrity --strict --settings=config.local_settings
        }

    Invoke-QAStep `
        -Name "06 Structured database integrity evidence" `
        -LogName "database_integrity.json" `
        -Action {
            python manage.py audit_final_integrity --strict --json --settings=config.local_settings
        }

    if (Get-Command node -ErrorAction SilentlyContinue) {
        Invoke-QAStep `
            -Name "07 JavaScript syntax checks" `
            -LogName "07_javascript.txt" `
            -Action {
                $scripts = Get-ChildItem `
                    "accounts/static/accounts" `
                    -Filter "*.js" `
                    -Recurse

                foreach ($file in $scripts) {
                    node --check $file.FullName

                    if ($LASTEXITCODE -ne 0) {
                        Write-Output "FAILED: $($file.Name)"
                        break
                    }

                    Write-Output "PASS: $($file.Name)"
                }
            }
    }
    else {
        Write-Host "JavaScript syntax check skipped: Node.js unavailable." -ForegroundColor Yellow

        "SKIPPED: Node.js unavailable" |
            Set-Content `
                (Join-Path $evidence "07_javascript.txt") `
                -Encoding UTF8
    }

    Invoke-QAStep `
        -Name "08 New Phase 25B automated tests" `
        -LogName "08_phase25b_tests.txt" `
        -Action {
            python manage.py test accounts.test_final_release assessments.test_final_academic_calculations --settings=config.test_settings --keepdb --noinput -v 2
        }

    Invoke-QAStep `
        -Name "09 Complete local regression" `
        -LogName "09_full_regression.txt" `
        -Action {
            & powershell.exe `
                -NoProfile `
                -ExecutionPolicy Bypass `
                -File "$PSScriptRoot\test_local.ps1"
        }

    $regressionLog = Get-Content `
        (Join-Path $evidence "09_full_regression.txt") `
        -Raw

    $matches = [regex]::Matches(
        $regressionLog,
        'Ran\s+(\d+)\s+tests?\s+in'
    )

    if ($matches.Count -eq 0) {
        throw "Regression test count could not be verified."
    }

    $testCount = [int]$matches[
        $matches.Count - 1
    ].Groups[1].Value

    if ($testCount -lt 781) {
        throw "Expected at least 781 tests. Found $testCount."
    }

    if ($regressionLog -notmatch '(?m)^\s*OK\s*$') {
        throw "Regression success marker was not found."
    }

    if ($regressionLog -match '(?m)^\s*FAILED') {
        throw "Regression failure marker detected."
    }

    Invoke-QAStep `
        -Name "10 Git diff verification" `
        -LogName "10_git_diff.txt" `
        -Action {
            git diff --check
        }

    $elapsed = (Get-Date) - $started

    $report = @(
        "PATHIMPACT PHASE 25B FINAL QA"
        "=============================================="
        "Status: AUTOMATED QA PASSED"
        "Date: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
        "Regression tests: $testCount"
        "Regression failures: 0"
        "Regression errors: 0"
        "Database: Local PostgreSQL"
        "Elapsed: $($elapsed.ToString())"
        "Database schema changes: None intended"
        "Production deployment: Pending"
        "Browser acceptance: Pending"
        "Academic content approval: Pending where applicable"
        ""
        "COMPLETED CHECKS"
    )

    $report += $script:completed

    $report += @(
        ""
        "Evidence folder: $evidence"
    )

    $report |
        Set-Content $summary -Encoding UTF8

    Copy-Item `
        "docs/FINAL_QA_CHECKLIST.md" `
        (Join-Path $evidence "FINAL_QA_CHECKLIST.md")

    Write-Host ""
    Get-Content $summary

    Write-Host ""
    Write-Host "PHASE 25B AUTOMATED QA PASSED" -ForegroundColor Green
    Write-Host "Evidence: $evidence" -ForegroundColor Green

    exit 0
}
catch {
    @(
        "PATHIMPACT PHASE 25B FINAL QA"
        "Status: FAILED OR INCOMPLETE"
        "Error: $($_.Exception.Message)"
        ""
        "COMPLETED CHECKS"
    ) + $script:completed |
        Set-Content $summary -Encoding UTF8

    Write-Host ""
    Write-Host $_.Exception.Message -ForegroundColor Red
    Write-Host "Evidence: $evidence" -ForegroundColor Yellow

    exit 1
}
finally {
    Remove-Item Env:PATHIMPACT_QA_OUTPUT `
        -ErrorAction SilentlyContinue
}
