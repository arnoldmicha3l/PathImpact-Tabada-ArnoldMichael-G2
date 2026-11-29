from pathlib import Path

from django.conf import settings
from django.core.management.base import (
    BaseCommand,
    CommandError,
)
from django.core.management import call_command
from django.contrib.staticfiles import finders
from django.template.loader import get_template
from django.db import connection
from django.urls import reverse, resolve


class Command(BaseCommand):

    help = "Verify PathImpact system integration."

    def handle(self, *args, **options):

        passed = 0
        failed = 0

        def verify(label, operation):

            nonlocal passed, failed

            try:

                result = operation()

                if result is False:
                    raise RuntimeError(
                        "Verification returned False."
                    )

                passed += 1

                self.stdout.write(
                    self.style.SUCCESS(
                        f"[PASS] {label}"
                    )
                )

            except Exception as exc:

                failed += 1

                self.stdout.write(
                    self.style.ERROR(
                        f"[FAIL] {label}: {exc}"
                    )
                )

        def verify_static(filename):

            if not finders.find(filename):

                raise RuntimeError(
                    f"Static file missing: {filename}"
                )

            return True

        def verify_route(name):

            url = reverse(name)

            resolve(url)

            return True

        def verify_database():

            with connection.cursor() as cursor:

                cursor.execute("SELECT 1")

                return cursor.fetchone()[0] == 1

        self.stdout.write("=" * 70)

        self.stdout.write(
            "PATHIMPACT COMPLETE SYSTEM VERIFICATION"
        )

        self.stdout.write("=" * 70)

        self.stdout.write(
            f"DEBUG: {settings.DEBUG}"
        )

        self.stdout.write(
            f"DATABASE: "
            f"{connection.settings_dict.get('NAME')}"
        )

        self.stdout.write(
            f"DATABASE HOST: "
            f"{connection.settings_dict.get('HOST')}"
        )

        self.stdout.write("")
        self.stdout.write("01 | SYSTEM CONFIGURATION")

        verify(
            "Django configuration",
            lambda: call_command(
                "check",
                verbosity=0,
            ),
        )

        verify(
            "Database connectivity",
            verify_database,
        )

        self.stdout.write("")
        self.stdout.write("02 | STATIC ASSETS")

        static_files = [
            "accounts/pathimpact.css",
            "accounts/workspace.css",
            "accounts/premium.css",
            "accounts/premium.js",
            "accounts/auth.css",
            "accounts/academic_workspace.css",
            "accounts/academic_pathway.css",
            "accounts/assessments.css",
            "accounts/results.css",
            "accounts/analysis_workspace.css",
        ]

        for filename in static_files:

            verify(
                filename,
                lambda filename=filename:
                    verify_static(filename),
            )

        self.stdout.write("")
        self.stdout.write("03 | DJANGO TEMPLATES")

        templates = [
            "accounts/base.html",
            "accounts/auth_base.html",
            "assessments/academic_workspace.html",
            "assessments/analysis_workspace.html",
            "assessments/select_subject.html",
            "assessments/form.html",
            "assessments/index.html",
        ]

        for template in templates:

            verify(
                template,
                lambda template=template:
                    get_template(template),
            )

        self.stdout.write("")
        self.stdout.write("04 | ASSESSMENT ROUTES")

        routes = [
            "assessment_create",
        ]

        for name in routes:

            verify(
                name,
                lambda name=name:
                    verify_route(name),
            )

        self.stdout.write("")
        self.stdout.write("05 | SOURCE INTEGRATION")

        root = Path(settings.BASE_DIR)

        source_checks = [
            (
                "assessments/eligibility.py",
                "def available_subjects",
                "Dynamic subject selection",
            ),
            (
                "assessments/views.py",
                "subject_values",
                "Duplicate subject protection",
            ),
            (
                "assessments/templates/assessments/form.html",
                'name="subject"',
                "Assessment subject persistence",
            ),
            (
                "assessments/templates/assessments/index.html",
                "item.subject_label",
                "Subject-specific history",
            ),
            (
                "assessments/student_views.py",
                "analysis_workspace.html",
                "Academic analysis integration",
            ),
        ]

        def verify_source(filename, marker):

            path = root / filename

            if not path.exists():

                raise RuntimeError(
                    f"Missing file: {filename}"
                )

            content = path.read_text(
                encoding="utf-8-sig"
            )

            if marker not in content:

                raise RuntimeError(
                    f"Missing expected integration: {marker}"
                )

            return True

        for filename, marker, label in source_checks:

            verify(
                label,
                lambda filename=filename, marker=marker:
                    verify_source(filename, marker),
            )

        total = passed + failed

        percentage = (
            passed / total * 100
            if total
            else 0
        )

        self.stdout.write("")
        self.stdout.write("=" * 70)
        self.stdout.write("FINAL VERIFICATION SUMMARY")
        self.stdout.write("=" * 70)

        self.stdout.write(
            f"Total checks: {total}"
        )

        self.stdout.write(
            f"Passed: {passed}"
        )

        self.stdout.write(
            f"Failed: {failed}"
        )

        self.stdout.write(
            f"Verification score: {percentage:.2f}%"
        )

        self.stdout.write(
            "No database records modified."
        )

        if failed:

            raise CommandError(
                "SYSTEM VERIFICATION FAILED"
            )

        self.stdout.write(
            self.style.SUCCESS(
                "SYSTEM INTEGRATION CHECKS PASSED"
            )
        )
