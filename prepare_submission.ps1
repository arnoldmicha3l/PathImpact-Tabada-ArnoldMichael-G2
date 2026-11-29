
param(
    [switch]$SkipRegression
)

$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

$Python = Join-Path `
    $PSScriptRoot `
    ".venv\Scripts\python.exe"

$Passed = 0

$Warnings = @()

$Stopwatch = `
    [System.Diagnostics.Stopwatch]::StartNew()

function Write-Section {

    param(
        [string]$Title
    )

    Write-Host ""

    Write-Host `
        "============================================" `
        -ForegroundColor DarkGray

    Write-Host $Title `
        -ForegroundColor Cyan

    Write-Host `
        "============================================" `
        -ForegroundColor DarkGray
}

function Invoke-Check {

    param(
        [string]$Name,

        [string]$Executable,

        [string[]]$Arguments
    )

    Write-Host ""

    Write-Host "[CHECK] $Name" `
        -ForegroundColor Cyan

    $PreviousPreference = `
        $ErrorActionPreference

    try {

        $ErrorActionPreference = "Continue"

        & $Executable @Arguments

        $ExitCode = $LASTEXITCODE

    } finally {

        $ErrorActionPreference = `
            $PreviousPreference
    }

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
        "PATHIMPACT - SUBMISSION READINESS"

    Write-Host "Project: $PSScriptRoot"

    Write-Host "Date: $(Get-Date)"

    # ==========================================
    # 01 | REQUIRED PROJECT FILES
    # ==========================================

    Write-Section "01 | REQUIRED PROJECT FILES"

    $RequiredFiles = @(
        ".venv\Scripts\python.exe",
        "manage.py",
        "README.md",
        "requirements.txt",
        ".gitignore",
        ".env.example",
        "config\settings.py",
        "config\urls.py",
        "config\test_settings.py",
        "config\verify_test_database.py",
        "accounts\models.py",
        "accounts\forms.py",
        "accounts\views.py",
        "accounts\urls.py",
        "accounts\test_academic_scope.py",
        "accounts\test_workspace_acceptance.py",
        "accounts\test_final_security.py",
        "assessments\models.py",
        "assessments\forms.py",
        "assessments\views.py",
        "assessments\student_views.py",
        "assessments\analysis_services.py",
        "assessments\result_services.py",
        "assessments\urls.py",
        "test_local.ps1",
        "verify_final.ps1"
    )

    foreach ($File in $RequiredFiles) {

        if (-not (
            Test-Path $File -PathType Leaf
        )) {

            throw "Required file missing: $File"
        }

        Write-Host "[PASS] $File" `
            -ForegroundColor Green
    }

    $Passed++

    # ==========================================
    # 02 | REPOSITORY AND BRANCH
    # ==========================================

    Write-Section "02 | REPOSITORY AND BRANCH"

    $Branch = git branch --show-current

    if ($LASTEXITCODE -ne 0) {

        throw "Unable to determine Git branch."
    }

    $Commit = git rev-parse --short HEAD

    if ($LASTEXITCODE -ne 0) {

        throw "Unable to determine Git commit."
    }

    Write-Host "Branch: $Branch"

    Write-Host "Commit: $Commit"

    if (
        $Branch -ne
        "feature/premium-academic-experience"
    ) {

        $Warnings += `
            "Current branch differs from the expanded academic workspace branch."
    }

    $Passed++

    # ==========================================
    # 03 | PRIVATE FILE PROTECTION
    # ==========================================

    Write-Section "03 | PRIVATE FILE PROTECTION"

    foreach ($File in @(".env", ".env.test")) {

        git check-ignore `
            --quiet `
            --no-index `
            -- $File

        if ($LASTEXITCODE -ne 0) {

            throw "$File is not protected by Git ignore rules."
        }

        Write-Host "[PASS] $File is ignored" `
            -ForegroundColor Green
    }

    $Tracked = @(git ls-files)

    if ($LASTEXITCODE -ne 0) {

        throw "Unable to inspect tracked files."
    }

    $PrivateFiles = @(
        $Tracked |
            Where-Object {

                $Name = Split-Path $_ -Leaf

                $PrivateEnvironment = (
                    (
                        $Name -eq ".env" -or
                        $Name -like ".env.*"
                    ) -and
                    $Name -ne ".env.example"
                )

                $PrivateBackup = (
                    $_ -match `
                        "(?i)(^|/)(private_backups|private-backups)(/|$)"
                )

                $LocalDatabase = (
                    $Name -eq "db.sqlite3"
                )

                $PrivateEnvironment -or
                $PrivateBackup -or
                $LocalDatabase
            }
    )

    if ($PrivateFiles.Count -gt 0) {

        foreach ($File in $PrivateFiles) {

            Write-Host "[FAIL] $File" `
                -ForegroundColor Red
        }

        throw "Private files are tracked by Git."
    }

    Write-Host `
        "[PASS] No matching tracked private files" `
        -ForegroundColor Green

    $Passed++

    # ==========================================
    # 04 | APPLICATION VERIFICATION
    # ==========================================

    Write-Section "04 | APPLICATION VERIFICATION"

    $VerificationArguments = @(
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        ".\verify_final.ps1"
    )

    if ($SkipRegression) {

        $VerificationArguments += `
            "-SkipRegression"
    }

    Invoke-Check `
        -Name "Consolidated project verification" `
        -Executable "powershell.exe" `
        -Arguments $VerificationArguments

    # ==========================================
    # 05 | GIT VALIDATION
    # ==========================================

    Write-Section "05 | GIT VALIDATION"

    Invoke-Check `
        -Name "Working tree whitespace" `
        -Executable "git" `
        -Arguments @(
            "diff",
            "--check"
        )

    Invoke-Check `
        -Name "Staged whitespace" `
        -Executable "git" `
        -Arguments @(
            "diff",
            "--cached",
            "--check"
        )

    $Changes = @(
        git status --porcelain
    )

    if ($LASTEXITCODE -ne 0) {

        throw "Unable to inspect working tree."
    }

    if ($Changes.Count -gt 0) {

        Write-Host `
            "Uncommitted changes detected:" `
            -ForegroundColor Yellow

        $Changes | ForEach-Object {

            Write-Host $_
        }

        $Warnings += `
            "Working tree contains uncommitted changes."

    } else {

        Write-Host `
            "[PASS] Working tree is clean" `
            -ForegroundColor Green
    }

    # ==========================================
    # 06 | OFFICIAL REPORTS
    # ==========================================

    Write-Section "06 | OFFICIAL REPORTS"

    $Reports = @(
        "docs\PathImpact-Tabada-ArnoldMichael-G2-PD2.pdf",
        "docs\PathImpact-Tabada-ArnoldMichael-G2-PD3.pdf"
    )

    foreach ($Report in $Reports) {

        if (Test-Path $Report -PathType Leaf) {

            Write-Host "[PRESENT] $Report" `
                -ForegroundColor Green

        } else {

            Write-Host "[PENDING] $Report" `
                -ForegroundColor Yellow

            $Warnings += `
                "Official report pending: $Report"
        }
    }

    Write-Host ""

    Write-Host `
        "Report presence does not verify report accuracy."

    # ==========================================
    # 07 | COMMIT HISTORY
    # ==========================================

    Write-Section "07 | COMMIT HISTORY"

    git log -8 --oneline

    if ($LASTEXITCODE -ne 0) {

        throw "Unable to inspect commit history."
    }

    # ==========================================
    # 08 | FINAL SUMMARY
    # ==========================================

    $Stopwatch.Stop()

    Write-Section "FINAL READINESS SUMMARY"

    Write-Host "Branch: $Branch"

    Write-Host "Commit: $Commit"

    Write-Host "Checks passed: $Passed"

    Write-Host "Warnings: $($Warnings.Count)"

    Write-Host "Elapsed: $($Stopwatch.Elapsed)"

    if ($SkipRegression) {

        Write-Host ""

        Write-Host `
            "Full regression was skipped." `
            -ForegroundColor Yellow
    }

    if ($Warnings.Count -gt 0) {

        Write-Host ""

        Write-Host "REMAINING ITEMS" `
            -ForegroundColor Yellow

        foreach ($Warning in $Warnings) {

            Write-Host "- $Warning" `
                -ForegroundColor Yellow
        }
    }

    Write-Host ""

    Write-Host `
        "AUTOMATED READINESS CHECKS PASSED" `
        -ForegroundColor Green

    Write-Host ""

    Write-Host `
        "Manual student and administrator acceptance is required."

    Write-Host `
        "Official reports and GitHub pull requests require review."

    Write-Host `
        "Git history secret scanning is not included."

    Write-Host `
        "No automatic commits, pushes or merges were performed."

    exit 0

} catch {

    $Stopwatch.Stop()

    Write-Section "VERIFICATION FAILED"

    Write-Host $_.Exception.Message `
        -ForegroundColor Red

    Write-Host "Checks passed: $Passed"

    Write-Host "Elapsed: $($Stopwatch.Elapsed)"

    exit 1
}
