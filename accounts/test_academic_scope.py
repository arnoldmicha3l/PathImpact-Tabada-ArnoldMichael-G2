
"""
PathImpact
Academic Scope Regression Tests

Protect the approved academic application scope.
"""

from django.test import SimpleTestCase
from django.urls import (
    NoReverseMatch,
    Resolver404,
    URLPattern,
    URLResolver,
    get_resolver,
    resolve,
    reverse,
)


class AcademicScopeTests(SimpleTestCase):

    AUTHENTICATION_ROUTES = (
        "home",
        "accounts:register",
        "accounts:login",
        "accounts:logout",
        "accounts:dashboard",
    )

    STUDENT_ROUTES = (
        "accounts:student_dashboard",
        "accounts:profile",
        "accounts:edit_profile",
        "academic_pathway",
        "assessment_create",
        "assessment_index",
        "path_impact_analyzer",
        "readiness_results",
        "academic_visualization",
        "review_recommendations",
    )

    ADMINISTRATOR_ROUTES = (
        "accounts:administrator_dashboard",
        "accounts:programs",
        "accounts:subjects",
        "accounts:prerequisites",
        "accounts:competencies",
        "accounts:mappings",
        "accounts:impacts",
        "accounts:users",
        "accounts:assessment_reports",
        "accounts:assessment_reports_export",
        "accounts:analysis_rules",
    )

    LEGACY_TERMS = (
        "opportunities",
        "opportunity",
        "volunteer",
    )

    def collect_routes(
        self,
        patterns,
        prefix="",
        namespace="",
    ):

        routes = []

        for pattern in patterns:

            route = prefix + str(pattern.pattern)

            if isinstance(pattern, URLResolver):

                if pattern.namespace == "admin":
                    continue

                child_namespace = namespace

                if pattern.namespace:
                    child_namespace += (
                        pattern.namespace + ":"
                    )

                routes.extend(
                    self.collect_routes(
                        pattern.url_patterns,
                        prefix=route,
                        namespace=child_namespace,
                    )
                )

            elif isinstance(pattern, URLPattern):

                routes.append(
                    (
                        route,
                        namespace + (pattern.name or ""),
                    )
                )

        return routes

    def assert_route_available(
        self,
        name,
        kwargs=None,
    ):

        url = reverse(
            name,
            kwargs=kwargs,
        )

        match = resolve(url)

        self.assertEqual(
            match.view_name,
            name,
        )

    def test_authentication_routes_available(self):

        for name in self.AUTHENTICATION_ROUTES:

            with self.subTest(route=name):

                self.assert_route_available(name)

    def test_student_routes_available(self):

        for name in self.STUDENT_ROUTES:

            with self.subTest(route=name):

                self.assert_route_available(name)

    def test_administrator_routes_available(self):

        for name in self.ADMINISTRATOR_ROUTES:

            with self.subTest(route=name):

                self.assert_route_available(name)

    def test_assessment_record_routes_available(self):

        routes = (
            "assessment_detail",
            "assessment_edit",
            "assessment_delete",
        )

        for name in routes:

            with self.subTest(route=name):

                self.assert_route_available(
                    name,
                    kwargs={"pk": 1},
                )

    def test_administrator_create_routes_available(self):

        entities = (
            "program",
            "subject",
            "prerequisite",
            "competency",
            "mapping",
            "impact",
        )

        for entity in entities:

            name = f"accounts:{entity}_create"

            with self.subTest(route=name):

                self.assert_route_available(name)

    def test_administrator_record_routes_available(self):

        entities = (
            "program",
            "subject",
            "prerequisite",
            "competency",
            "mapping",
            "impact",
        )

        for entity in entities:

            for action in ("edit", "delete"):

                name = f"accounts:{entity}_{action}"

                with self.subTest(route=name):

                    self.assert_route_available(
                        name,
                        kwargs={"pk": 1},
                    )

    def test_administrator_user_detail_available(self):

        self.assert_route_available(
            "accounts:user_detail",
            kwargs={"pk": 1},
        )

    def test_no_legacy_application_routes(self):

        routes = self.collect_routes(
            get_resolver().url_patterns
        )

        for route, name in routes:

            searchable = f"{route} {name}".lower()

            for term in self.LEGACY_TERMS:

                with self.subTest(
                    route=route,
                    name=name,
                    term=term,
                ):

                    self.assertNotIn(
                        term,
                        searchable,
                    )

    def test_legacy_namespace_unavailable(self):

        names = (
            "opportunities:list",
            "opportunities:create",
            "opportunities:my_applications",
            "opportunities:review_list",
        )

        for name in names:

            with self.subTest(route=name):

                with self.assertRaises(NoReverseMatch):

                    reverse(name)

    def test_legacy_public_urls_unavailable(self):

        paths = (
            "/opportunities/",
            "/opportunities/new/",
            "/opportunities/applications/",
            "/opportunities/review/",
            "/opportunities/1/",
        )

        for path in paths:

            with self.subTest(path=path):

                with self.assertRaises(Resolver404):

                    resolve(path)

    def test_analysis_routes_are_distinct(self):

        names = (
            "academic_pathway",
            "path_impact_analyzer",
            "readiness_results",
            "academic_visualization",
            "review_recommendations",
        )

        urls = [
            reverse(name)
            for name in names
        ]

        self.assertEqual(
            len(urls),
            len(set(urls)),
        )
