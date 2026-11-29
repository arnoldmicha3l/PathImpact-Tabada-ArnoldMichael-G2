# PathImpact Installation and Startup Guide

## 1. System Overview

PathImpact is an academic competency self-assessment and academic pathway analysis application.

The application uses Django, Python, PostgreSQL, HTML, CSS, and JavaScript.

## 2. Prerequisites

- Windows with PowerShell
- Git
- Python compatible with requirements.txt
- PostgreSQL
- Visual Studio Code or equivalent editor
- Node.js for optional JavaScript syntax verification

Refer to generated/DEPENDENCY_INVENTORY.md for dependency information.

## 3. Open the Project

    Set-Location "E:\PathImpact\PathImpact-Tabada-ArnoldMichael-G2"

## 4. Virtual Environment

For a fresh installation only:

    python -m venv .venv

For an existing installation, reuse the current virtual environment.

    .\.venv\Scripts\Activate.ps1

## 5. Install Dependencies

    python -m pip install -r requirements.txt
    python -m pip check

## 6. Environment Configuration

Use .env.example as the configuration reference.

Create the required private environment files locally.

Never commit actual database credentials, secret keys, or private environment files.

Local regression testing requires the dedicated PostgreSQL configuration and .env.test.

The local database is pathimpact_local.

The isolated regression database is test_pathimpact_local.

Production credentials must remain separate from local credentials.

## 7. Local Database Configuration

Ensure PostgreSQL is running.

The existing local configuration uses:

- Host: 127.0.0.1
- Port: 5432
- Database: pathimpact_local
- Database user: pathimpact_test

Configure the correct local password through the private environment configuration.

For a fresh local database, review and apply migrations using the local settings module.

    python manage.py migrate --settings=config.local_settings

Do not reset an existing database.

## 8. Application Verification

    python manage.py check --settings=config.local_settings

    python manage.py makemigrations --check --dry-run --settings=config.local_settings

## 9. Start the Local Application

    python manage.py runserver 127.0.0.1:8000 --settings=config.local_settings

Open the application at:

http://127.0.0.1:8000/

Stop the development server using Ctrl+C.

## 10. Create a Local Administrator

Only when a new administrator is required:

    python manage.py createsuperuser --settings=config.local_settings

Verify the account has the required application administrator role.

Never publish administrator credentials.

## 11. Automated Regression Testing

Run the dedicated local regression script.

    .\test_local.ps1

Do not run regression tests against the production database.

## 12. Technical Documentation

Generate the technical reference documents:

    python scripts/generate_final_documentation.py

Generated documentation is stored under docs/final/generated.

## 13. Troubleshooting

### Virtual environment permission denied

Do not recreate an active virtual environment.

Reuse the existing environment.

### PowerShell PSReadLine rendering error

Cancel the incomplete command using Ctrl+C.

Temporarily disable PSReadLine:

    Remove-Module PSReadLine -ErrorAction SilentlyContinue

### Database connection error

Verify PostgreSQL is running and confirm the selected settings module.

Do not substitute production credentials for local test credentials.

### Static files are not displayed

Verify local development settings and static file configuration.

Production static files must follow the selected hosting configuration.

### Migration inconsistency

Inspect migration status before making changes.

Never delete migration history or reset a database as a troubleshooting shortcut.

## 14. Production Safety

Production deployment requires a verified backup, environment configuration, migration review, static asset preparation, and post-deployment acceptance testing.

Local automated QA does not independently establish production readiness.
