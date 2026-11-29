# PathImpact Production Release Checklist

## Source Preparation

- [ ] Phase 26A documentation verified.
- [ ] Predeployment source checkpoint created.
- [ ] Intended release branch verified.
- [ ] Git changes reviewed.
- [ ] Production release commit identified.
- [ ] No private credentials included in release.

## Local Verification

- [ ] Local database isolation verified.
- [ ] Django system checks passed.
- [ ] Migration source consistency passed.
- [ ] Dependency compatibility verified.
- [ ] Latest applicable full regression passed.
- [ ] Academic database integrity verified.

## Production Configuration

- [ ] Intended Supabase project verified.
- [ ] Production database connection verified.
- [ ] Database TLS verified.
- [ ] DEBUG disabled.
- [ ] Allowed hosts correctly configured.
- [ ] HTTPS configuration verified.
- [ ] Secure session cookies verified.
- [ ] CSRF protection verified.
- [ ] Deployment security warnings reviewed.

## Supabase Security

- [ ] Data API exposure settings reviewed.
- [ ] Application table grants reviewed.
- [ ] Anonymous role access reviewed.
- [ ] Authenticated role access reviewed.
- [ ] RLS policies reviewed where applicable.
- [ ] Exposed views and functions reviewed.
- [ ] Default table and sequence grants reviewed.
- [ ] Private student records protected.
- [ ] Production database credentials secured.

## Database Backup

- [ ] Production database backup created.
- [ ] Backup location verified.
- [ ] Backup access restricted.
- [ ] Restore procedure reviewed.
- [ ] Recovery point documented.

## Schema Migration

- [ ] Production migration plan reviewed.
- [ ] Migration history consistent.
- [ ] Existing production records protected.
- [ ] New table security reviewed.
- [ ] Schema migrations authorized.
- [ ] Schema migrations applied successfully.

## Academic Catalog

- [ ] Local and production catalog compared.
- [ ] Existing production curriculum reviewed.
- [ ] Natural-key conflicts reviewed.
- [ ] Canonical CSIT226 competencies preserved.
- [ ] Original validated impact mappings preserved.
- [ ] Expanded competency definitions reviewed.
- [ ] Additional sample curricula identified.
- [ ] Academic synchronization authorized.
- [ ] Post-synchronization integrity verified.

## Application Deployment

- [ ] Hosting provider confirmed.
- [ ] Production application server configured.
- [ ] Hosting environment variables configured.
- [ ] Static assets collected and served correctly.
- [ ] Intended release deployed.
- [ ] Production application URL verified.

## Browser Acceptance

- [ ] Public homepage verified.
- [ ] Student registration verified.
- [ ] Student login verified.
- [ ] Administrator login verified.
- [ ] Dashboard verified.
- [ ] Profile management verified.
- [ ] Self-assessment verified.
- [ ] Readiness results verified.
- [ ] Visualization verified.
- [ ] Review recommendations verified.
- [ ] Notifications verified.
- [ ] Onboarding verified.
- [ ] Logout verified.
- [ ] Desktop layout verified.
- [ ] Tablet layout verified.
- [ ] Mobile layout verified.

## Final Acceptance

- [ ] Production smoke tests passed.
- [ ] No unresolved critical security blockers.
- [ ] Manual browser acceptance recorded.
- [ ] Academic content restrictions documented.
- [ ] Final submission package prepared.

## Release Record

Release commit:
Development branch:
Production URL:
Hosting provider:
Backup verification:
Deployment date:
Approved by:
Remaining issues:

Release status: Pending verification
