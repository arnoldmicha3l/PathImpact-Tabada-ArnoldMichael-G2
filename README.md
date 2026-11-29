
# PathImpact

### Academic Pathway and Competency Impact Analysis System

PathImpact is a web-based academic decision-support system designed to help students understand how their current competencies may influence their readiness for succeeding academic subjects.

The system combines competency self-assessment, curriculum prerequisite relationships, readiness analysis, and prioritized review recommendations within a centralized academic workspace.

---

## 1. Project Information

| Information | Details |
|---|---|
| System Name | PathImpact |
| Developer | Arnold Michael P. Tabada |
| Group | G2 |
| Institution | Cebu Institute of Technology - University |
| Academic Program | Bachelor of Science in Information Technology |
| Course | Information Management 2 |
| Application Type | Web-based Academic Decision-Support System |
| Architecture | Django and PostgreSQL |

---

## 2. Project Objectives

PathImpact aims to:

- Identify potential competency gaps through structured self-assessment.
- Explain how competency gaps may affect succeeding subjects.
- Present academic prerequisite relationships.
- Calculate advisory subject readiness scores.
- Generate prioritized competency review recommendations.
- Provide a secure and organized academic workspace.
- Support controlled academic reference data administration.

PathImpact is an advisory system. It does not replace official academic evaluation, enrollment decisions, instructor assessment, or academic advising.

---

## 3. Student Features

### 3.1 Account Management

- Account registration
- Secure authentication
- Student dashboard
- Academic profile management
- Program and year-level information
- Secure logout

### 3.2 Academic Workspace

- My Academic Pathway
- Competency Self-Assessment
- Assessment History

### 3.3 Analysis and Results

- Path Impact Analyzer
- Readiness and Priority Results
- Academic Path Visualization
- Review Recommendations

### 3.4 Assessment Management

Students can:

- Complete competency self-assessments.
- View their previous assessments.
- Update existing assessment responses.
- Review generated academic analysis.
- Delete their own assessments through a confirmation process.

Students are restricted to their own assessment records.

---

## 4. Administrator Features

The administrator workspace supports controlled academic reference data management.

### Academic Management

- Academic programs
- Academic subjects
- Subject prerequisite relationships
- Competency definitions
- Subject competency mappings
- Competency impact relationships

### System Administration

- Administrator dashboard
- Student account management
- Account activation and deactivation
- Academic catalog health monitoring
- Analysis rules and simulation
- Aggregate assessment reports
- CSV report export

Administrator access is restricted through role-based authorization.

---

## 5. Academic Reference Scope

The current implementation focuses on selected subjects from the Bachelor of Science in Information Technology curriculum for Academic Year 2023-2024.

| Reference Component | Quantity |
|---|---:|
| Curriculum Reference Subjects | 17 |
| Prerequisite Relationships | 18 |
| Primary Assessment Subject | 1 |
| Assessment Competencies | 8 |
| Directly Connected Successor Subjects | 6 |
| Competency Impact Relationships | 48 |

### Primary Assessment Subject

CSIT226 - Information Management 1

### Assessment Competencies

| Code | Competency |
|---|---|
| IM1-01 | Database Fundamentals |
| IM1-02 | Entity-Relationship Modeling |
| IM1-03 | Primary and Foreign Keys |
| IM1-04 | Database Normalization |
| IM1-05 | SQL Fundamentals |
| IM1-06 | SQL Joins |
| IM1-07 | Data Integrity |
| IM1-08 | Database Design |

### Connected Successor Subjects

| Code | Subject |
|---|---|
| CSIT321 | Applications Development and Emerging Technologies |
| CSIT327 | Information Management 2 |
| CSITELEC1 | CSIT Elective 1 |
| IT317 | Project Management for IT |
| IT365 | Data Analytics 1 |
| ITFREEEL1 | Free Elective 1 |

Competency definitions and relevance weights are developer-defined academic reference data.

The current implementation does not represent the entire BSIT curriculum.

---

## 6. Analysis Methodology

### 6.1 Competency Rating Scale

Students assess their competencies using a five-point rating scale.

| Rating | Interpretation |
|---|---|
| 1 | Lowest self-assessed competency |
| 2 | Limited competency |
| 3 | Developing competency |
| 4 | Strong competency |
| 5 | Highest self-assessed competency |

These descriptions summarize the numerical scale and are not official academic grades.

### 6.2 Competency Gap Identification

A competency is identified as a potential gap when its self-assessment rating is less than or equal to 3.

### 6.3 Relevance Weights

| Weight | Relative Relevance |
|---|---|
| 1 | Low |
| 2 | Moderate |
| 3 | High |

### 6.4 Subject Readiness

Subject readiness is calculated using a weighted average:

    Readiness = Sum(Rating x Relevance Weight)
                / Sum(Relevance Weight)

### 6.5 Readiness Classification

| Readiness Score | Classification |
|---|---|
| Below 3.00 | Needs strengthening |
| 3.00 to below 4.00 | Developing readiness |
| 4.00 and above | Higher readiness |

### 6.6 Recommendation Priority

    Priority Score = (5 - Competency Rating) x Relevance Weight

Review recommendations are prioritized according to the calculated priority scores for identified competency gaps.

Analysis results are advisory and depend on student-provided ratings and configured academic reference relationships.

---

## 7. Technology Stack

| Layer | Technology |
|---|---|
| Programming Language | Python |
| Backend Framework | Django |
| Frontend | HTML, CSS, JavaScript |
| Template Engine | Django Templates |
| Database | PostgreSQL |
| Application Database Hosting | Supabase |
| Database Driver | Psycopg |
| Environment Configuration | Python-dotenv |
| Version Control | Git |
| Repository Hosting | GitHub |
| Automated Testing | Django Test Framework |
| Local Test Automation | PowerShell |

---

## 8. Project Structure

    PathImpact/
    |
    |-- accounts/
    |   |-- migrations/
    |   |-- management/
    |   |-- static/
    |   |-- templates/
    |   |-- forms.py
    |   |-- models.py
    |   |-- urls.py
    |   |-- views.py
    |   |-- test_*.py
    |
    |-- assessments/
    |   |-- migrations/
    |   |-- management/
    |   |-- templates/
    |   |-- models.py
    |   |-- forms.py
    |   |-- urls.py
    |   |-- views.py
    |   |-- student_views.py
    |   |-- curriculum_reference.py
    |   |-- competency_reference.py
    |   |-- eligibility.py
    |   |-- test_*.py
    |
    |-- config/
    |   |-- settings.py
    |   |-- test_settings.py
    |   |-- verify_test_database.py
    |   |-- urls.py
    |
    |-- manage.py
    |-- requirements.txt
    |-- test_local.ps1
    |-- .gitignore
    |-- README.md

The structure above highlights the primary academic application components and testing utilities.

Historical prototype components may remain in the repository for migration compatibility. They are not part of the intended academic feature scope.

---

## 9. Installation and Setup

### 9.1 Requirements

- Python 3.12 or a compatible supported version
- Git
- PostgreSQL database access
- Windows PowerShell for the provided local test runner
- Internet connection when using the hosted application database

### 9.2 Clone the Repository

```powershell
git clone https://github.com/arnoldmicha3l/PathImpact-Tabada-ArnoldMichael-G2.git
```

```powershell
cd PathImpact-Tabada-ArnoldMichael-G2
```

Use the branch corresponding to the intended project version.

### 9.3 Create a Virtual Environment

```powershell
python -m venv .venv
```

### 9.4 Activate the Virtual Environment

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

```powershell
.\.venv\Scripts\Activate.ps1
```

### 9.5 Install Dependencies

```powershell
python -m pip install -r requirements.txt
```

### 9.6 Configure Environment Variables

Create a private `.env` file in the project root.

Example configuration:

```dotenv
DJANGO_SECRET_KEY=replace-with-a-secure-secret-key
DJANGO_DEBUG=False
DJANGO_PRODUCTION=False
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
DJANGO_CSRF_TRUSTED_ORIGINS=
DJANGO_HSTS_SECONDS=0

DB_NAME=postgres
DB_USER=replace-with-database-user
DB_PASSWORD=replace-with-database-password
DB_HOST=replace-with-database-host
DB_PORT=5432
DB_SSLMODE=require
```

Replace all placeholders with authorized database configuration values.

Never commit actual database credentials or application secret keys.

### 9.7 Apply Database Migrations

For a newly configured application database:

```powershell
python manage.py migrate
```

For an existing application database, review the migration plan and create an appropriate backup before applying schema changes.

### 9.8 Verify Application Configuration

```powershell
python manage.py check
```

```powershell
python manage.py makemigrations --check --dry-run
```

```powershell
python manage.py migrate --check
```

---

## 10. Academic Reference Data

For a newly configured academic database, preview the curriculum catalog:

```powershell
python manage.py load_academic_catalog
```

Apply the curriculum reference data:

```powershell
python manage.py load_academic_catalog --apply
```

Preview the competency catalog:

```powershell
python manage.py load_competency_catalog
```

Apply the competency reference data:

```powershell
python manage.py load_competency_catalog --apply
```

The reference loaders validate academic relationships and preserve compatible existing records.

Existing populated databases should be backed up before reference data changes.

---

## 11. Running the Application

Start the local development server:

```powershell
python manage.py runserver 127.0.0.1:8000 --insecure
```

Open:

    http://127.0.0.1:8000/

The `--insecure` option is intended only for local development when DEBUG is disabled.

Do not use Django's development server or this option for public production hosting.

The normal application uses the database configuration defined in the private `.env` file.

---

## 12. Automated Testing

PathImpact includes automated tests covering:

- Account registration and authentication
- Student academic profiles
- Role-based authorization
- Assessment ownership
- Form validation
- Academic reference validation
- Database constraints
- CSRF protection
- HTTP request method restrictions
- Assessment creation, editing, and deletion
- Competency gap identification
- Subject readiness calculations
- Recommendation prioritization
- Persistent analysis results
- Academic catalog imports
- Administrator reports
- CSV export protection
- Custom error pages

### 12.1 Standard Django Test Command

```powershell
python manage.py test
```

The standard command uses the configured application database server to create a separate Django test database.

It requires appropriate database permissions.

For routine development, the isolated local PostgreSQL configuration described below is preferred.

### 12.2 Local PostgreSQL Test Environment

The local testing configuration is separated from the normal application database.

| Configuration | Value |
|---|---|
| Database Engine | PostgreSQL |
| Database Host | 127.0.0.1 |
| Database Port | 5432 |
| Local Configuration Database | pathimpact_local |
| Dedicated Test User | pathimpact_test |
| Django Test Database | test_pathimpact_local |
| Test Settings | config.test_settings |
| Credential File | .env.test |

Install and start a local PostgreSQL server.

Create a dedicated PostgreSQL role with login and CREATEDB permissions. The role does not require superuser privileges.

Create the `pathimpact_local` database owned by the dedicated test role.

Create a private `.env.test` file:

```dotenv
TEST_DB_PASSWORD='replace-with-your-local-test-password'
```

The `.env.test` file must not be committed.

### 12.3 Run the Local Regression

On Windows PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\test_local.ps1
```

The runner verifies local database connectivity and isolation before executing the complete automated test suite.

The existing test database may be reused to reduce execution time.

### 12.4 Direct Local Test Command

```powershell
python manage.py test --settings=config.test_settings --keepdb --verbosity 2
```

### 12.5 Latest Recorded Regression

Recorded on November 29, 2026.

| Metric | Result |
|---|---|
| Total Tests | 437 |
| Passed | 437 |
| Failures | 0 |
| Errors | 0 |
| Success Rate | 100% |
| Django Test Duration | 103.321 seconds |
| Total Runner Duration | 1 minute and 46 seconds |
| Exit Code | 0 |
| Database Isolation | Passed |
| Overall Result | Passed |

Recorded terminal result:

    Ran 437 tests in 103.321s

    OK

    REGRESSION PASSED

These results describe the verified academic workspace checkpoint. Future modifications require appropriate regression verification.

Automated tests do not replace manual browser acceptance testing.

---

## 13. Security and Data Integrity

The implementation includes:

- Django password hashing
- Server-side form validation
- Authentication requirements
- Role-based access restrictions
- Assessment ownership enforcement
- CSRF protection
- Controlled HTTP request methods
- Database uniqueness and check constraints
- Protected academic relationships
- Transactional assessment processing
- Delete confirmation workflows
- Environment-based credential configuration
- Custom error handling
- Protected aggregate report exports

Production deployment requires additional infrastructure verification, including HTTPS configuration, database access restrictions, and environment-specific security settings.

---

## 14. Data Integrity Verification

Run the application data integrity audit:

```powershell
python manage.py audit_data_integrity
```

Check migration consistency:

```powershell
python manage.py makemigrations --check --dry-run
```

```powershell
python manage.py migrate --check
```

Check repository whitespace consistency:

```powershell
git diff --check
```

These commands support application and repository verification without intentionally changing academic records.

---

## 15. Version Control Workflow

The project uses Git and GitHub for source code management.

### Branch Categories

- main
- develop
- feature/*
- fix/*
- hardening/*
- test/*

Changes should be reviewed before merging into the development or main branch.

Application credentials, virtual environments, private backups, and personal student records must not be included in the public repository.

---

## 16. System Limitations

- Analysis depends on student self-assessment.
- Academic reference coverage is limited to configured subjects.
- Competency relevance weights are developer-defined.
- Results do not represent official academic grades.
- The system does not predict final grades.
- The system does not make enrollment decisions.
- The system is not integrated with an official student information system.
- Elective subject interpretations depend on the configured reference data.
- Production infrastructure requires separate deployment verification.

---

## 17. Academic Disclaimer

PathImpact is developed as an academic software project.

Its readiness scores, competency gap classifications, and review recommendations are intended to support academic reflection and preparation.

Students should consult qualified instructors and academic advisers for official academic guidance.

---

## 18. Developer

Arnold Michael P. Tabada

Bachelor of Science in Information Technology

Cebu Institute of Technology - University

Information Management 2 | Group 2

Repository:

https://github.com/arnoldmicha3l/PathImpact-Tabada-ArnoldMichael-G2
