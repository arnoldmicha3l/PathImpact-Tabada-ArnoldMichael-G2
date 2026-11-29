
"""
PathImpact competency reference configuration.

Academic pathway:
BSIT - Information Management 1 (CSIT226)

Competencies and relevance weights are developer-defined.
They are not officially validated university learning
outcomes or objective measures of student competence.
"""

PROGRAM_CODE = "BSIT"

SOURCE_SUBJECT_CODE = "CSIT226"

REFERENCE_VERSION = "1.0.0"

REFERENCE_DISCLAIMER = (
    "Competency definitions and relevance weights "
    "are developer-defined academic reference data. "
    "Results are advisory and based on self-assessment."
)


# =====================================================
# 01 | COMPETENCY DEFINITIONS
# =====================================================

# Format:
# Competency code, competency name, description

COMPETENCIES = (
    (
        "IM1-01",
        "Database Fundamentals",
        "Explain relational databases, tables, records, "
        "attributes, and the purpose of a database "
        "management system.",
    ),
    (
        "IM1-02",
        "Entity-Relationship Modeling",
        "Identify entities, attributes, relationships, "
        "and cardinalities when modeling information.",
    ),
    (
        "IM1-03",
        "Primary and Foreign Keys",
        "Identify primary and foreign keys and explain "
        "how they establish relationships between tables.",
    ),
    (
        "IM1-04",
        "Database Normalization",
        "Organize relational tables using normalization "
        "principles to reduce unnecessary redundancy.",
    ),
    (
        "IM1-05",
        "SQL Fundamentals",
        "Construct basic SQL statements to retrieve, "
        "insert, update, and delete database records.",
    ),
    (
        "IM1-06",
        "SQL Joins",
        "Retrieve information from related tables using "
        "appropriate SQL join operations.",
    ),
    (
        "IM1-07",
        "Data Integrity",
        "Explain and apply database constraints, "
        "referential integrity, and data validation.",
    ),
    (
        "IM1-08",
        "Database Design",
        "Translate basic information requirements "
        "into an organized relational database schema.",
    ),
)


# =====================================================
# 02 | SUCCEEDING SUBJECTS
# =====================================================

SUCCESSORS = (
    "CSIT321",
    "CSIT327",
    "CSITELEC1",
    "IT317",
    "IT365",
    "ITFREEEL1",
)


# =====================================================
# 03 | RELEVANCE MATRIX
# =====================================================

# 1 = Low relevance
# 2 = Medium relevance
# 3 = High relevance
#
# Column order follows SUCCESSORS.
# Elective relevance is provisional.

RELEVANCE_MATRIX = {
    "IM1-01": (3, 3, 2, 1, 2, 1),
    "IM1-02": (3, 3, 2, 2, 1, 1),
    "IM1-03": (3, 3, 2, 1, 3, 1),
    "IM1-04": (3, 3, 2, 1, 2, 1),
    "IM1-05": (3, 3, 2, 1, 3, 1),
    "IM1-06": (3, 3, 2, 1, 3, 1),
    "IM1-07": (3, 3, 2, 2, 2, 1),
    "IM1-08": (3, 3, 2, 2, 2, 1),
}


# =====================================================
# 04 | GENERATED IMPACT RELATIONSHIPS
# =====================================================

IMPACTS = tuple(
    (
        competency_code,
        successor_code,
        relevance,
    )
    for competency_code, weights
    in RELEVANCE_MATRIX.items()
    for successor_code, relevance
    in zip(SUCCESSORS, weights)
)
