$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"

if (-not (Test-Path $python)) {
    throw "Existing virtual environment not found."
}

$desktop = [Environment]::GetFolderPath("Desktop")

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"

$evidence = Join-Path $desktop "PathImpact_Phase26B_PreDeployment_$stamp"

New-Item -ItemType Directory -Path $evidence -Force | Out-Null

$script:completed = @()

$originalSettings = $env:DJANGO_SETTINGS_MODULE
$originalDebug = $env:DJANGO_DEBUG
$originalConnectTimeout = $env:PGCONNECT_TIMEOUT

function Invoke-AuditStep {
    param(
        [string]$Name,
        [string]$LogName,
        [scriptblock]$Command
    )

    Write-Host ""
    Write-Host "============================================================" -ForegroundColor Cyan
    Write-Host $Name -ForegroundColor Cyan
    Write-Host "============================================================" -ForegroundColor Cyan

    $previous = $ErrorActionPreference

    $log = Join-Path $evidence $LogName

    try {
        $ErrorActionPreference = "Continue"

        $global:LASTEXITCODE = 0

        & $Command 2>&1 |
            ForEach-Object {
                $_.ToString()
            } |
            Tee-Object -FilePath $log

        $exitCode = $LASTEXITCODE
    }
    finally {
        $ErrorActionPreference = $previous
    }

    if ($exitCode -ne 0) {
        throw "$Name failed. Review $log"
    }

    $script:completed += $Name

    Write-Host "[COMPLETED] $Name" -ForegroundColor Green
}

$started = Get-Date

try {
    $env:DJANGO_SETTINGS_MODULE = "config.local_settings"

    $env:DJANGO_DEBUG = "True"

    $env:PGCONNECT_TIMEOUT = "10"

    Invoke-AuditStep `
        -Name "01 Dependency compatibility" `
        -LogName "01_dependencies.txt" `
        -Command {
            & $python -m pip check
        }

    Invoke-AuditStep `
        -Name "02 Local Django system checks" `
        -LogName "02_local_checks.txt" `
        -Command {
            & $python manage.py check `
                --settings=config.local_settings
        }

    Invoke-AuditStep `
        -Name "03 Migration source consistency" `
        -LogName "03_migration_consistency.txt" `
        -Command {
            & $python manage.py makemigrations `
                --check `
                --dry-run `
                --settings=config.local_settings
        }

    Invoke-AuditStep `
        -Name "04 Local database audit" `
        -LogName "04_local_audit.txt" `
        -Command {
            & $python scripts/audit_deployment_target.py `
                --target local `
                --output (Join-Path $evidence "local_audit.json")
        }

    Invoke-AuditStep `
        -Name "05 Read-only production database audit" `
        -LogName "05_production_audit.txt" `
        -Command {
            & $python scripts/audit_deployment_target.py `
                --target production `
                --output (Join-Path $evidence "production_audit.json")
        }

    Invoke-AuditStep `
        -Name "06 Academic and database comparison" `
        -LogName "06_database_comparison.txt" `
        -Command {
            & $python scripts/compare_deployment_databases.py `
                --local (Join-Path $evidence "local_audit.json") `
                --production (Join-Path $evidence "production_audit.json") `
                --output (Join-Path $evidence "database_comparison.json")
        }

    Invoke-AuditStep `
        -Name "07 Git source validation" `
        -LogName "07_git_validation.txt" `
        -Command {
            git diff --check
        }

    $local = Get-Content `
        (Join-Path $evidence "local_audit.json") `
        -Raw | ConvertFrom-Json

    $production = Get-Content `
        (Join-Path $evidence "production_audit.json") `
        -Raw | ConvertFrom-Json

    $comparison = Get-Content `
        (Join-Path $evidence "database_comparison.json") `
        -Raw | ConvertFrom-Json

    $blockers = @(
        $production.blockers |
            Where-Object { $_ }
    )

    $localBlockers = @(
        $local.blockers |
            Where-Object { $_ }
    )

    $pending = @(
        $production.migration_plan |
            Where-Object { $_ }
    )

    $localPrograms = @(
        $local.academic_programs |
            Where-Object { $_ }
    )

    $productionPrograms = @(
        $production.academic_programs |
            Where-Object { $_ }
    )

    $localSubjects = (
        $localPrograms |
            Measure-Object -Property assessable -Sum
    ).Sum

    $productionSubjects = (
        $productionPrograms |
            Measure-Object -Property assessable -Sum
    ).Sum

    $elapsed = (Get-Date) - $started

    $report = @(
        "PATHIMPACT PHASE 26B PREDEPLOYMENT REPORT"
        "============================================================"
        "Status: READ-ONLY AUDIT COMPLETED"
        "Date: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')"
        "Previously verified regression baseline: 781"
        "Local academic programs: $($localPrograms.Count)"
        "Local assessable subjects: $localSubjects"
        "Production academic programs: $($productionPrograms.Count)"
        "Production assessable subjects: $productionSubjects"
        "Pending production migrations: $($pending.Count)"
        "Local blockers: $($localBlockers.Count)"
        "Production blockers: $($blockers.Count)"
        "Production database records modified: 0"
        "Production migrations applied: 0"
        "Production backup verification: Pending"
        "Production deployment: NOT PERFORMED"
        "Elapsed: $elapsed"
        ""
        "COMPLETED CHECKS"
    )

    $report += $script:completed

    $report += @(
        ""
        "PRODUCTION BLOCKERS"
    )

    if ($blockers.Count -eq 0) {
        $report += "None detected by this limited audit."
    }
    else {
        $report += $blockers
    }

    $report += @(
        ""
        "PENDING PRODUCTION MIGRATIONS"
    )

    foreach ($migration in $pending) {
        $report += (
            $migration.application +
            "." +
            $migration.migration +
            " [" +
            $migration.direction +
            "]"
        )
    }

    $report += @(
        ""
        "RELEASE GATE"
        "Deployment remains blocked pending complete review."
        "Verify production backup, security and academic approval."
        ""
        "Evidence folder: $evidence"
    )

    $report | Set-Content `
        (Join-Path $evidence "PHASE26B_SUMMARY.txt") `
        -Encoding UTF8

    Write-Host ""

    Get-Content (
        Join-Path $evidence "PHASE26B_SUMMARY.txt"
    )

    Write-Host ""
    Write-Host "PREDEPLOYMENT AUDIT COMPLETE" -ForegroundColor Green

    Write-Host "Evidence folder: $evidence" -ForegroundColor Cyan
}
catch {
    @(
        "PATHIMPACT PHASE 26B PREDEPLOYMENT REPORT"
        "Status: FAILED OR INCOMPLETE"
        "Error: $($_.Exception.Message)"
        "Production writes intended: None"
        ""
        "COMPLETED CHECKS"
    ) + $script:completed |
        Set-Content `
            (Join-Path $evidence "PHASE26B_SUMMARY.txt") `
            -Encoding UTF8

    Write-Host $_.Exception.Message -ForegroundColor Red

    Write-Host "Evidence folder: $evidence" -ForegroundColor Yellow

    throw
}
finally {
    $env:DJANGO_SETTINGS_MODULE = $originalSettings

    $env:DJANGO_DEBUG = $originalDebug

    $env:PGCONNECT_TIMEOUT = $originalConnectTimeout
}
