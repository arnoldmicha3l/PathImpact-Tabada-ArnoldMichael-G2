
param(
    [switch]$SkipRegression
)

$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

$Python = Join-Path `
    $PSScriptRoot `
    ".venv\Scripts\python.exe"

$Passed = 0

$Stopwatch = [System.Diagnostics.Stopwatch]::StartNew()

function Write-Section {

    param(
        [string]$Title
    )

    Write-Host ""
    Write-Host "========================================" `
        -ForegroundColor DarkGray

    Write-Host $Title `
        -ForegroundColor Cyan

    Write-Host "========================================" `
        -ForegroundColor DarkGray
}

function Invoke-Verification {

    param(
        [string]$Name,

        [string]$Executable,

        [string[]]$Arguments
    )

    Write-Host ""
    Write-Host "[CHECK] $Name" `
        -ForegroundColor Cyan

    & $Executable @Arguments

    $ExitCode = $LASTEXITCODE

    if ($ExitCode -ne 0) {

        throw "$Name failed with exit code $ExitCode."
    }

    $script:Passed++

    Write-Host "[PASS] $Name" `
        -ForegroundColor Green
}

try {

    Clear-Host

    Write-Section `
        "PATHIMPACT - FINAL PROJECT VERIFICATION"

    Write-Host "Project: $PSScriptRoot"
    Write-Host "Started: $(Get-Date)"

    # =========================================
    # 01 | REQUIRED FILES
    # =========================================

    Write-Section "01 | REQUIRED FILES"

    $RequiredFiles = @(
        ".venv\Scripts\python.exe",
        "manage.py",
        "README.md",
        "requirements.txt",
        ".gitignore",
        ".env.example",
        ".env",
        ".env.test",
        "config\settings.py",
        "config\test_settings.py",
        "config\verify_test_database.py",
        "config\urls.py",
        "accounts\urls.py",
        "assessments\urls.py",
        "accounts\test_academic_scope.py",
        "accounts\test_workspace_acceptance.py",
        "accounts\static\accounts\premium.css",
        "accounts\static\accounts\premium.js",
        "accounts\templates\accounts\_premium_assets.html",
        "test_local.ps1"
    )

    foreach ($File in $RequiredFiles) {

        if (-not (Test-Path $File -PathType Leaf)) {

            throw "Required file missing: $File"
        }

        Write-Host "[PASS] $File" `
            -ForegroundColor Green
    }

    $Passed++

    # =========================================
    # 02 | CREDENTIAL PROTECTION
    # =========================================

    Write-Section "02 | CREDENTIAL PROTECTION"

    foreach ($File in @(".env", ".env.test")) {

        git check-ignore --quiet --no-index -- $File

        if ($LASTEXITCODE -ne 0) {

            throw "$File is not protected by Git ignore rules."
        }

        Write-Host "[PASS] $File is ignored" `
            -ForegroundColor Green
    }

    $TrackedFiles = @(git ls-files)

    if ($LASTEXITCODE -ne 0) {

        throw "Unable to inspect Git tracked files."
    }

    $TrackedSecrets = @(
        $TrackedFiles |
            Where-Object {

                $FileName = Split-Path $_ -Leaf

                (
                    $FileName -eq ".env" -or
                    $FileName -like ".env.*"
                ) -and (
                    $FileName -ne ".env.example"
                )
            }
    )

    if ($TrackedSecrets.Count -gt 0) {

        $TrackedSecrets | ForEach-Object {

            Write-Host "[FAIL] Tracked credential file: $_" `
                -ForegroundColor Red
        }

        throw "Credential files are tracked by Git."
    }

    $Passed++

    Write-Host "[PASS] No tracked private environment files" `
        -ForegroundColor Green

    # =========================================
    # 03 | PYTHON AND DJANGO
    # =========================================

    Write-Section "03 | PYTHON AND DJANGO"

    Invoke-Verification `
        -Name "Python version" `
        -Executable $Python `
        -Arguments @("--version")

    Invoke-Verification `
        -Name "Django version" `
        -Executable $Python `
        -Arguments @("-m", "django", "--version")

    Invoke-Verification `
        -Name "Dependency consistency" `
        -Executable $Python `
        -Arguments @("-m", "pip", "check")

    Invoke-Verification `
        -Name "Python source compilation" `
        -Executable $Python `
        -Arguments @(
            "-m",
            "compileall",
            "-q",
            "accounts",
            "assessments",
            "config"
        )

    # =========================================
    # 04 | APPLICATION CONFIGURATION
    # =========================================

    Write-Section "04 | APPLICATION CONFIGURATION"

    Invoke-Verification `
        -Name "Django system check" `
        -Executable $Python `
        -Arguments @(
            "manage.py",
            "check"
        )

    Invoke-Verification `
        -Name "Model and migration consistency" `
        -Executable $Python `
        -Arguments @(
            "manage.py",
            "makemigrations",
            "--check",
            "--dry-run"
        )

    Invoke-Verification `
        -Name "Applied migration verification" `
        -Executable $Python `
        -Arguments @(
            "manage.py",
            "migrate",
            "--check"
        )

    # =========================================
    # 05 | FRONTEND VERIFICATION
    # =========================================

    Write-Section "05 | FRONTEND VERIFICATION"

    if (-not (Get-Command node -ErrorAction SilentlyContinue)) {

        throw "Node.js is required for JavaScript syntax verification."
    }

    Invoke-Verification `
        -Name "Premium JavaScript syntax" `
        -Executable "node" `
        -Arguments @(
            "--check",
            "accounts/static/accounts/premium.js"
        )

    # =========================================
    # 06 | REPOSITORY VERIFICATION
    # =========================================

    Write-Section "06 | REPOSITORY VERIFICATION"

    Invoke-Verification `
        -Name "Working tree whitespace" `
        -Executable "git" `
        -Arguments @(
            "diff",
            "--check"
        )

    Invoke-Verification `
        -Name "Staged whitespace" `
        -Executable "git" `
        -Arguments @(
            "diff",
            "--cached",
            "--check"
        )

    Write-Host ""
    Write-Host "Current branch:"

    git branch --show-current

    Write-Host ""
    Write-Host "Latest commits:"

    git log -5 --oneline

    Write-Host ""
    Write-Host "Working tree status:"

    git status --short

    # =========================================
    # 07 | DATA INTEGRITY
    # =========================================

    Write-Section "07 | DATA INTEGRITY"

    Invoke-Verification `
        -Name "Application data integrity audit" `
        -Executable $Python `
        -Arguments @(
            "manage.py",
            "audit_data_integrity"
        )

    # =========================================
    # 08 | ISOLATED REGRESSION
    # =========================================

    Write-Section "08 | ISOLATED REGRESSION"

    if ($SkipRegression) {

        Write-Host `
            "[SKIPPED] Full automated regression" `
            -ForegroundColor Yellow

    } else {

        Invoke-Verification `
            -Name "Local PostgreSQL regression" `
            -Executable "powershell.exe" `
            -Arguments @(
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                ".\test_local.ps1"
            )
    }

    # =========================================
    # 09 | FINAL SUMMARY
    # =========================================

    $Stopwatch.Stop()

    Write-Section "FINAL VERIFICATION SUMMARY"

    Write-Host "Verification groups passed: $Passed"
    Write-Host "Elapsed: $($Stopwatch.Elapsed)"
    Write-Host "Branch: $(git branch --show-current)"
    Write-Host "Commit: $(git rev-parse --short HEAD)"

    if ($SkipRegression) {

        Write-Host ""
        Write-Host "STATIC AND CONFIGURATION CHECKS PASSED" `
            -ForegroundColor Green

        Write-Host "Full regression was skipped." `
            -ForegroundColor Yellow

    } else {

        Write-Host ""
        Write-Host "AUTOMATED PROJECT VERIFICATION PASSED" `
            -ForegroundColor Green
    }

    Write-Host ""
    Write-Host "Manual browser acceptance remains separate."
    Write-Host "Official report and submission checks remain separate."

    exit 0

} catch {

    $Stopwatch.Stop()

    Write-Host ""
    Write-Host "========================================" `
        -ForegroundColor Red

    Write-Host "FINAL VERIFICATION FAILED" `
        -ForegroundColor Red

    Write-Host "========================================" `
        -ForegroundColor Red

    Write-Host $_.Exception.Message `
        -ForegroundColor Red

    Write-Host "Verification groups passed: $Passed"
    Write-Host "Elapsed: $($Stopwatch.Elapsed)"

    exit 1
}
