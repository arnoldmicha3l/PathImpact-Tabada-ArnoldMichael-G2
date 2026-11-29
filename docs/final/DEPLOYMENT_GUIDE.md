# PathImpact Production Deployment Guide

## 1. Deployment Status

Production deployment remains pending until explicitly authorized and verified.

## 2. Pre-Deployment Requirements

- Verified source checkpoint
- Reviewed Git changes
- Successful local automated regression
- Production database backup
- Secure production environment variables
- Reviewed migration plan
- Approved deployment destination
- Browser acceptance results

## 3. Environment Separation

Local development and regression testing must remain separate from production.

Never execute automated regression tests against the production database.

Never commit private environment files.

## 4. Production Configuration

Verify the environment variables required by config/settings.py.

Production configuration must include:

- Secure Django secret key
- Disabled debug mode
- Correct database connection
- Correct allowed hosts
- Appropriate trusted origins
- HTTPS and cookie security settings
- Correct static file configuration

Use the actual application settings and hosting requirements as the configuration reference.

## 5. Database Safety

Create and verify a production database backup before applying migrations.

Review the migration plan.

Do not reset, flush, or recreate the production database.

Do not remove existing student or academic records.

## 6. Deployment Verification Commands

The following commands are intended for an authorized production environment only.

    python manage.py check --deploy

    python manage.py showmigrations

    python manage.py migrate --plan

Review the results before proceeding.

Any deployment warnings must be investigated.

## 7. Migration and Static Assets

After backup verification and deployment authorization:

    python manage.py migrate

    python manage.py collectstatic --noinput

Use the hosting platform's supported production application server.

Do not use Django's development server for production traffic.

## 8. Post-Deployment Smoke Tests

Verify:

- Public application pages
- Registration
- Student login
- Administrator login
- Student dashboard
- Academic pathway
- Competency self-assessment
- Academic analysis
- Readiness results
- Academic visualization
- Review recommendations
- Notifications
- Administrative management
- Static assets
- Logout

Use authorized test accounts and avoid modifying genuine student records.

## 9. Rollback

If deployment acceptance fails:

1. Stop further deployment changes.
2. Preserve diagnostic logs.
3. Restore the previously verified application release when appropriate.
4. Review database migration compatibility.
5. Restore database backups only through an authorized recovery procedure.
6. Repeat smoke tests.

Application rollback does not automatically reverse database migrations.

## 10. Release Authorization

Do not merge, push, deploy, or modify the official submission branch without authorization.

Record the release commit, deployment date, environment, and acceptance results.
