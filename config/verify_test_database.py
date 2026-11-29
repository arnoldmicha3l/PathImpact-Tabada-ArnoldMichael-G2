"""
PathImpact local PostgreSQL database isolation verifier.

This script verifies the local testing database before
the automated regression suite is executed.
"""

import os
import sys

from pathlib import Path


# ============================================================
# 01 | PROJECT CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(PROJECT_ROOT))

os.environ["DJANGO_SETTINGS_MODULE"] = "config.test_settings"

# Required by the restricted local testing settings.
sys.argv = [
    str(PROJECT_ROOT / "manage.py"),
    "shell",
]

import django

django.setup()

from django.db import connection


# ============================================================
# 02 | EXPECTED DATABASE CONFIGURATION
# ============================================================

EXPECTED_DATABASE = "pathimpact_local"
EXPECTED_USER = "pathimpact_test"
EXPECTED_HOST = "127.0.0.1"
EXPECTED_PORT = 5432
EXPECTED_TEST_DATABASE = "test_pathimpact_local"


# ============================================================
# 03 | CONFIGURATION VERIFICATION
# ============================================================

def verify_configuration():
    database = connection.settings_dict

    if (
        database["ENGINE"]
        != "django.db.backends.postgresql"
        or database["NAME"] != EXPECTED_DATABASE
        or database["USER"] != EXPECTED_USER
        or database["HOST"] != EXPECTED_HOST
        or str(database["PORT"]) != str(EXPECTED_PORT)
        or database["TEST"]["NAME"]
        != EXPECTED_TEST_DATABASE
    ):
        raise RuntimeError(
            "Unsafe local testing configuration detected."
        )

    print("[PASS] Local database configuration")


# ============================================================
# 04 | ACTUAL DATABASE CONNECTION VERIFICATION
# ============================================================

def verify_connection():
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT
                current_database(),
                current_user,
                host(inet_server_addr()),
                inet_server_port()
            """
        )

        actual = cursor.fetchone()

    expected = (
        EXPECTED_DATABASE,
        EXPECTED_USER,
        EXPECTED_HOST,
        EXPECTED_PORT,
    )

    if actual != expected:
        raise RuntimeError(
            "Database isolation verification failed."
        )

    print("DATABASE:", actual[0])
    print("USER:", actual[1])
    print("HOST:", actual[2])
    print("PORT:", actual[3])
    print("TEST DATABASE:", EXPECTED_TEST_DATABASE)
    print("DATABASE ISOLATION: PASS")


# ============================================================
# 05 | EXECUTION
# ============================================================

def main():
    try:
        verify_configuration()
        verify_connection()

        return 0

    except Exception as error:
        print(
            f"DATABASE VERIFICATION FAILED: {error}",
            file=sys.stderr,
        )

        return 1

    finally:
        connection.close()


if __name__ == "__main__":
    sys.exit(main())