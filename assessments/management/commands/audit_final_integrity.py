from collections import defaultdict, deque
import json

from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.db.models import Count, F, Q

from assessments.models import (
    AcademicProgram,
    Subject,
    Competency,
    SubjectCompetency,
    SubjectPrerequisite,
    CompetencyImpact,
    AssessmentSession,
    AssessmentResponse,
    ReadinessResult,
    ReviewRecommendation,
)


class Command(BaseCommand):

    help = (
        "Perform a read-only PathImpact academic "
        "database integrity audit."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--strict",
            action="store_true",
            help="Return an error when integrity violations exist.",
        )

        parser.add_argument(
            "--json",
            action="store_true",
            help="Output structured JSON.",
        )

    def handle(self, *args, **options):
        config = connection.settings_dict

        host = str(config.get("HOST", ""))
        database = str(config.get("NAME", ""))

        if host not in {
            "127.0.0.1",
            "localhost",
            "::1",
        }:
            raise CommandError(
                "Audit restricted to local PostgreSQL."
            )

        if database != "pathimpact_local":
            raise CommandError(
                "Unexpected database configuration."
            )

        errors = []
        warnings = []

        def verify(label, count):
            count = int(count)

            if count:
                errors.append({
                    "check": label,
                    "violations": count,
                })

            return count

        counts = {
            "programs": AcademicProgram.objects.count(),
            "subjects": Subject.objects.count(),
            "competencies": Competency.objects.count(),
            "subject_mappings": SubjectCompetency.objects.count(),
            "prerequisites": SubjectPrerequisite.objects.count(),
            "competency_impacts": CompetencyImpact.objects.count(),
            "assessment_sessions": AssessmentSession.objects.count(),
            "assessment_responses": AssessmentResponse.objects.count(),
            "readiness_results": ReadinessResult.objects.count(),
            "review_recommendations": ReviewRecommendation.objects.count(),
        }

        checks = {}

        checks["duplicate_subject_codes"] = verify(
            "Duplicate subject codes within a program",
            Subject.objects.values(
                "program_id",
                "code",
            ).annotate(
                total=Count("pk")
            ).filter(
                total__gt=1
            ).count(),
        )

        checks["duplicate_competency_codes"] = verify(
            "Duplicate competency codes",
            Competency.objects.values(
                "code"
            ).annotate(
                total=Count("pk")
            ).filter(
                total__gt=1
            ).count(),
        )

        checks["duplicate_subject_mappings"] = verify(
            "Duplicate subject competency mappings",
            SubjectCompetency.objects.values(
                "subject_id",
                "competency_id",
            ).annotate(
                total=Count("pk")
            ).filter(
                total__gt=1
            ).count(),
        )

        checks["duplicate_prerequisites"] = verify(
            "Duplicate prerequisite relationships",
            SubjectPrerequisite.objects.values(
                "prerequisite_id",
                "successor_id",
            ).annotate(
                total=Count("pk")
            ).filter(
                total__gt=1
            ).count(),
        )

        checks["self_prerequisites"] = verify(
            "Self-referencing prerequisites",
            SubjectPrerequisite.objects.filter(
                prerequisite_id=F("successor_id")
            ).count(),
        )

        checks["cross_program_prerequisites"] = verify(
            "Cross-program prerequisite relationships",
            SubjectPrerequisite.objects.exclude(
                prerequisite__program_id=F(
                    "successor__program_id"
                )
            ).count(),
        )

        checks["invalid_impact_source"] = verify(
            "Impact mapping does not belong to prerequisite",
            CompetencyImpact.objects.exclude(
                subject_competency__subject_id=F(
                    "prerequisite__prerequisite_id"
                )
            ).count(),
        )

        checks["invalid_relevance"] = verify(
            "Competency relevance outside 1 to 3",
            CompetencyImpact.objects.exclude(
                relevance__in=[1, 2, 3]
            ).count(),
        )

        checks["duplicate_impacts"] = verify(
            "Duplicate competency impact relationships",
            CompetencyImpact.objects.values(
                "prerequisite_id",
                "subject_competency_id",
            ).annotate(
                total=Count("pk")
            ).filter(
                total__gt=1
            ).count(),
        )

        checks["invalid_ratings"] = verify(
            "Assessment ratings outside 1 to 5",
            AssessmentResponse.objects.exclude(
                self_rating__in=[1, 2, 3, 4, 5]
            ).count(),
        )

        checks["duplicate_responses"] = verify(
            "Duplicate competency responses per assessment",
            AssessmentResponse.objects.values(
                "assessment_id",
                "subject_competency_id",
            ).annotate(
                total=Count("pk")
            ).filter(
                total__gt=1
            ).count(),
        )

        checks["invalid_completion_time"] = verify(
            "Assessment completed before it started",
            AssessmentSession.objects.filter(
                completed_at__lt=F("started_at")
            ).count(),
        )

        checks["duplicate_readiness_results"] = verify(
            "Duplicate readiness results",
            ReadinessResult.objects.values(
                "assessment_id",
                "succeeding_subject_id",
            ).annotate(
                total=Count("pk")
            ).filter(
                total__gt=1
            ).count(),
        )

        checks["duplicate_recommendations"] = verify(
            "Duplicate review recommendations",
            ReviewRecommendation.objects.values(
                "response_id",
                "succeeding_subject_id",
            ).annotate(
                total=Count("pk")
            ).filter(
                total__gt=1
            ).count(),
        )

        graph = defaultdict(set)
        indegree = {}

        subject_ids = Subject.objects.values_list(
            "pk",
            flat=True,
        )

        for subject_id in subject_ids:
            indegree[subject_id] = 0

        for source, target in (
            SubjectPrerequisite.objects.values_list(
                "prerequisite_id",
                "successor_id",
            )
        ):
            if target not in graph[source]:
                graph[source].add(target)
                indegree[target] = indegree.get(target, 0) + 1

        queue = deque(
            node
            for node, degree in indegree.items()
            if degree == 0
        )

        visited = 0

        while queue:
            node = queue.popleft()
            visited += 1

            for successor in graph[node]:
                indegree[successor] -= 1

                if indegree[successor] == 0:
                    queue.append(successor)

        checks["cyclic_or_cycle_blocked_subjects"] = verify(
            "Subjects participating in or blocked by prerequisite cycles",
            len(indegree) - visited,
        )

        unconfigured = (
            Subject.objects.exclude(
                code="DB-FND"
            ).annotate(
                mapping_count=Count("subjectcompetency")
            ).filter(
                mapping_count=0
            ).count()
        )

        if unconfigured:
            warnings.append({
                "check": "Subjects without competency mappings",
                "count": unconfigured,
            })

        incomplete = AssessmentSession.objects.filter(
            completed_at__isnull=True
        ).count()

        if incomplete:
            warnings.append({
                "check": "Incomplete assessment sessions",
                "count": incomplete,
            })

        mixed_subject_sessions = (
            AssessmentResponse.objects.values(
                "assessment_id"
            ).annotate(
                subject_count=Count(
                    "subject_competency__subject_id",
                    distinct=True,
                )
            ).filter(
                subject_count__gt=1
            ).count()
        )

        if mixed_subject_sessions:
            warnings.append({
                "check": "Historical multi-subject assessments",
                "count": mixed_subject_sessions,
            })

        programs = []

        for program in AcademicProgram.objects.order_by("code"):
            subjects = Subject.objects.filter(
                program=program
            ).exclude(
                code="DB-FND"
            )

            assessable = subjects.annotate(
                mapping_count=Count("subjectcompetency")
            ).filter(
                mapping_count__gt=0
            ).count()

            programs.append({
                "code": program.code,
                "name": program.name,
                "subjects": subjects.count(),
                "assessable": assessable,
                "mappings": SubjectCompetency.objects.filter(
                    subject__program=program
                ).exclude(
                    subject__code="DB-FND"
                ).count(),
                "prerequisites": SubjectPrerequisite.objects.filter(
                    prerequisite__program=program,
                    successor__program=program,
                ).count(),
                "impacts": CompetencyImpact.objects.filter(
                    prerequisite__prerequisite__program=program,
                    prerequisite__successor__program=program,
                ).count(),
            })

        report = {
            "database": database,
            "host": host,
            "read_only": True,
            "counts": counts,
            "checks": checks,
            "programs": programs,
            "errors": errors,
            "warnings": warnings,
            "passed": not errors,
        }

        if options["json"]:
            self.stdout.write(
                json.dumps(report, indent=2)
            )
        else:
            self.stdout.write("=" * 64)
            self.stdout.write("PATHIMPACT DATABASE INTEGRITY AUDIT")
            self.stdout.write("=" * 64)

            for name, count in counts.items():
                self.stdout.write(
                    f"{name}: {count}"
                )

            self.stdout.write("\nINTEGRITY CHECKS")

            for name, count in checks.items():
                status = "PASS" if count == 0 else "FAIL"

                self.stdout.write(
                    f"[{status}] {name}: {count}"
                )

            self.stdout.write("\nPROGRAM COVERAGE")

            for program in programs:
                self.stdout.write(
                    f"{program['code']}: "
                    f"{program['assessable']}/"
                    f"{program['subjects']} assessable | "
                    f"{program['mappings']} mappings | "
                    f"{program['prerequisites']} prerequisites | "
                    f"{program['impacts']} impacts"
                )

            self.stdout.write("\nWARNINGS")

            if not warnings:
                self.stdout.write("None")

            for warning in warnings:
                self.stdout.write(
                    f"{warning['check']}: "
                    f"{warning['count']}"
                )

            self.stdout.write(
                f"\nIntegrity violations: {len(errors)}"
            )

            self.stdout.write(
                "Database records modified: 0"
            )

            if errors:
                self.stdout.write(
                    self.style.ERROR("AUDIT FAILED")
                )
            else:
                self.stdout.write(
                    self.style.SUCCESS("AUDIT PASSED")
                )

        if options["strict"] and errors:
            raise CommandError(
                "Database integrity violations detected."
            )
