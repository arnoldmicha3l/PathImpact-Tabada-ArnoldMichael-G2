
"""
PathImpact academic reference configuration.

Source:
Cebu Institute of Technology University
Bachelor of Science in Information Technology
Curriculum Year 2023-2024.

This is a selected academic pathway, not the
complete BSIT curriculum.

The existing program name is retained for
compatibility with the original seed migration.
"""

PROGRAM_CODE = "BSIT"

PROGRAM_NAME = "BS Information Technology"

OFFICIAL_PROGRAM_NAME = (
    "Bachelor of Science in Information Technology"
)

ACCEPTED_PROGRAM_NAMES = (
    PROGRAM_NAME,
    OFFICIAL_PROGRAM_NAME,
)

CURRICULUM_YEAR = "2023-2024"


# =========================================================
# 01 | ACADEMIC SUBJECTS
# =========================================================

# Format:
# Code, name, year level, semester, total academic units

SUBJECTS = (
    (
        "CSIT111",
        "Introduction to Computing",
        1, 1, 3,
    ),
    (
        "CSIT121",
        "Fundamentals of Programming",
        1, 1, 3,
    ),
    (
        "CSIT112",
        "Discrete Structures 1",
        1, 2, 3,
    ),
    (
        "CSIT122",
        "Intermediate Programming",
        1, 2, 3,
    ),
    (
        "CSIT213",
        "Social Issues and Professional Practice",
        2, 1, 3,
    ),
    (
        "CSIT221",
        "Data Structures and Algorithms",
        2, 1, 3,
    ),
    (
        "CSIT227",
        "Object-oriented Programming 1",
        2, 1, 3,
    ),
    (
        "CSIT212",
        "Quantitative Methods",
        2, 2, 3,
    ),
    (
        "CSIT226",
        "Information Management 1",
        2, 2, 3,
    ),
    (
        "CSIT228",
        "Object-oriented Programming 2",
        2, 2, 3,
    ),
    (
        "CSIT238",
        "Human Computer Interaction",
        2, 2, 3,
    ),
    (
        "CSIT321",
        "Applications Development and Emerging Technologies",
        3, 1, 3,
    ),
    (
        "CSIT327",
        "Information Management 2",
        3, 1, 3,
    ),
    (
        "CSITELEC1",
        "CSIT Elective 1",
        3, 1, 3,
    ),
    (
        "IT317",
        "Project Management for IT",
        3, 1, 3,
    ),
    (
        "IT365",
        "Data Analytics 1",
        3, 1, 3,
    ),
    (
        "ITFREEEL1",
        "Free Elective 1",
        3, 2, 3,
    ),
)


# =========================================================
# 02 | SUBJECT PREREQUISITES
# =========================================================

# Format:
# Prerequisite subject, succeeding subject

PREREQUISITES = (
    ("CSIT121", "CSIT122"),
    ("CSIT111", "CSIT213"),
    ("CSIT122", "CSIT221"),
    ("CSIT122", "CSIT227"),
    ("CSIT112", "CSIT212"),
    ("CSIT221", "CSIT226"),
    ("CSIT227", "CSIT228"),

    ("CSIT226", "CSIT321"),
    ("CSIT228", "CSIT321"),
    ("CSIT238", "CSIT321"),

    ("CSIT226", "CSIT327"),

    ("CSIT226", "CSITELEC1"),
    ("CSIT228", "CSITELEC1"),

    ("CSIT213", "IT317"),
    ("CSIT226", "IT317"),

    ("CSIT212", "IT365"),
    ("CSIT226", "IT365"),

    ("CSIT226", "ITFREEEL1"),
)


# =========================================================
# 03 | YEAR-LEVEL REQUIREMENTS
# =========================================================

# These are academic reference requirements.
# They are not subject prerequisite edges and
# must not be interpreted as competency impacts.

YEAR_LEVEL_REQUIREMENTS = {
    "CSIT238": 2,
}


# =========================================================
# 04 | PRIMARY ANALYSIS PATHWAY
# =========================================================

PRIMARY_SUBJECT_CODE = "CSIT226"

DIRECT_SUCCESSORS = (
    "CSIT321",
    "CSIT327",
    "CSITELEC1",
    "IT317",
    "IT365",
    "ITFREEEL1",
)

LEGACY_SUBJECT_CODE = "DB-FND"
