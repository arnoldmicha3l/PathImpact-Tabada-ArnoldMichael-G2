# PathImpact Final Quality Assurance Checklist

Phase: 25B

## Scope

PathImpact is an academic competency self-assessment
and prerequisite impact analysis application.

Results are advisory and based on student self-assessment.
They are not official academic grades or enrollment decisions.

## Functional Acceptance

| ID | Function | Acceptance Criteria | Browser Status |
|---|---|---|---|
| F01 | Register | Valid student registration creates an account and academic profile | Pending |
| F02 | Login | Valid credentials authenticate the correct account | Pending |
| F03 | Dashboard | Student sees private program-specific academic progress | Pending |
| F04 | Profile | Student can view and update permitted profile information | Pending |
| F05 | Self-Assessment | Student selects a subject and submits valid competency ratings | Pending |
| F06 | Path Impact Analyzer | Defined prerequisite relationships determine potential academic impact | Pending |
| F07 | Readiness Results | Weighted readiness uses available valid competency evidence | Pending |
| F08 | Academic Visualization | Program-specific subjects and prerequisite links are displayed | Pending |
| F09 | Review Recommendations | Competency gaps generate prioritized review guidance | Pending |
| F10 | Logout | Logout terminates the authenticated session | Pending |

## Extended Feature Acceptance

- [ ] All four academic years are available.
- [ ] Subject selection is limited to the registered program.
- [ ] Required subjects and elective alternatives are distinguished.
- [ ] Completed assessment history is accessible.
- [ ] Assessment editing updates applicable results.
- [ ] Assessment deletion removes dependent results correctly.
- [ ] Consolidated readiness uses latest completed competency evidence.
- [ ] Review recommendations do not duplicate competency tasks.
- [ ] Administrator academic management is available.
- [ ] CSV exports contain permitted information only.
- [ ] Notifications persist across authenticated sessions.
- [ ] Notification read state belongs to the correct account.
- [ ] Startup guide can be completed, skipped and reopened.

## Security Acceptance

- [ ] Unauthenticated requests cannot access protected workspaces.
- [ ] Students cannot access administrator-only functions.
- [ ] Administrators cannot access private student assessments.
- [ ] Students cannot access another student's assessment.
- [ ] State-changing requests require CSRF protection.
- [ ] Invalid assessment input does not create partial records.
- [ ] Environment secrets are not tracked by Git.
- [ ] Private pages are not publicly cached.
- [ ] Production DEBUG is disabled.
- [ ] Production HTTPS and secure cookies are verified.

## Responsive Acceptance

Test the following viewport widths:

- 320 pixels
- 390 pixels
- 768 pixels
- 1024 pixels
- 1440 pixels

For every major page, verify:

- [ ] No unintended horizontal page overflow.
- [ ] No overlapping sidebar or header controls.
- [ ] Forms remain usable.
- [ ] Tables can scroll within their containers.
- [ ] Notification panel remains within the viewport.
- [ ] Startup guide remains within the viewport.
- [ ] Keyboard focus is visible.
- [ ] Interactive controls are keyboard accessible.
- [ ] Curriculum visualization remains navigable.
- [ ] Reduced-motion preferences are respected.

## Academic Data Acceptance

- [ ] BSIT reference curriculum has 54 curriculum slots.
- [ ] BSIT reference curriculum has 161 required units.
- [ ] BSIT reference curriculum has 24 elective alternatives.
- [ ] Elective alternatives are not double-counted as required units.
- [ ] No circular prerequisite relationships exist.
- [ ] No invalid cross-program prerequisite relationships exist.
- [ ] Competency impact mappings belong to their source subjects.
- [ ] Relevance weights remain within 1 to 3.
- [ ] Self-assessment ratings remain within 1 to 5.
- [ ] Missing evidence is not interpreted as a low rating.
- [ ] Sample curricula are identified as non-official reference data.
- [ ] Developer-defined competency weights receive academic review.

## Release Acceptance

- [ ] Complete regression suite passes.
- [ ] Database integrity audit passes.
- [ ] Source and configuration audit passes.
- [ ] No unexpected migrations exist.
- [ ] Required migrations are applied locally.
- [ ] Static assets are discoverable.
- [ ] Production configuration is reviewed.
- [ ] Browser acceptance testing is completed.
- [ ] Final documentation is updated.
- [ ] Release is approved before production deployment.

## Evidence Policy

Automated test results must be supported by actual execution logs.

HTTP success responses do not independently establish visual quality,
accessibility compliance or complete functional correctness.

Manual checks must remain pending until performed.

Production deployment must not be marked complete until the deployed
application has been independently verified.

No student credentials, private assessment contents, database passwords
or environment secrets should appear in shared QA evidence.
