# PathImpact Manual Browser Acceptance Checklist

Status: Pending manual execution

Record the actual result of each check.

Do not mark a check as passed without executing it.

## Authentication

- [ ] Registration displays correctly.
- [ ] Valid login succeeds.
- [ ] Invalid login displays an appropriate error.
- [ ] Unauthorized users cannot access protected pages.
- [ ] Logout returns the user to the appropriate public page.

## Student Workspace

- [ ] Dashboard displays academic progress correctly.
- [ ] Academic profile can be completed.
- [ ] Program-specific subjects are displayed.
- [ ] Academic pathway filters operate correctly.
- [ ] Subject selection operates correctly.
- [ ] Competency ratings can be submitted.
- [ ] Assessment history displays correctly.
- [ ] Path impact analysis displays correctly.
- [ ] Readiness results display correctly.
- [ ] Academic visualization controls operate correctly.
- [ ] Review recommendations display correctly.
- [ ] Available CSV exports operate correctly.

## Notifications and Onboarding

- [ ] Notification bell displays correctly.
- [ ] Unread notification count is accurate.
- [ ] Notifications can be marked as read.
- [ ] Mark all as read operates correctly.
- [ ] Notification center filters operate correctly.
- [ ] Onboarding can be completed.
- [ ] Onboarding can be skipped.
- [ ] Onboarding can be reopened.
- [ ] Account-specific notification privacy is maintained.

## Administrator Workspace

- [ ] Administrator dashboard displays correctly.
- [ ] Academic management overview displays correctly.
- [ ] Program management operates correctly.
- [ ] Subject management operates correctly.
- [ ] Competency management operates correctly.
- [ ] Mapping management operates correctly.
- [ ] Prerequisite management operates correctly.
- [ ] Competency impact management operates correctly.
- [ ] Administrative reporting operates correctly.
- [ ] Unauthorized student access is rejected.

## Responsive Design

Test the following viewport widths:

- [ ] 360 pixels
- [ ] 390 pixels
- [ ] 768 pixels
- [ ] 1024 pixels
- [ ] 1440 pixels
- [ ] 1920 pixels

For each viewport:

- [ ] Header is readable.
- [ ] Sidebar navigation remains usable.
- [ ] Content does not overlap.
- [ ] Buttons remain accessible.
- [ ] Tables remain usable.
- [ ] Dialogs remain within the viewport.
- [ ] Academic visualization remains usable.
- [ ] No unintended horizontal page overflow.

## Accessibility

- [ ] Keyboard navigation operates correctly.
- [ ] Focus indicators are visible.
- [ ] Dialogs support keyboard dismissal.
- [ ] Form labels are understandable.
- [ ] Validation messages are understandable.
- [ ] Interactive controls have accessible names.
- [ ] Reduced motion preferences are respected.
- [ ] Text contrast is manually reviewed.

## Browser Compatibility

- [ ] Google Chrome
- [ ] Microsoft Edge
- [ ] Mozilla Firefox
- [ ] Safari where available

## Production Acceptance

- [ ] Production environment variables are verified.
- [ ] HTTPS is verified.
- [ ] Production debug mode is disabled.
- [ ] Database backup is verified.
- [ ] Migration plan is reviewed.
- [ ] Static assets load correctly.
- [ ] Student authentication operates correctly.
- [ ] Administrator authentication operates correctly.
- [ ] Production smoke tests are completed.

## Acceptance Record

Tester:
Date:
Browser:
Application version:
Passed:
Failed:
Blocked:
Notes:

Final acceptance status: Pending
