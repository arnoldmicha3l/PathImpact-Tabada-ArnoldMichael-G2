# PathImpact

## Academic Prerequisite Impact and Readiness Analyzer

**Final Deployed System - PD4**

Cebu Institute of Technology - University
College of Computer Studies
CSIT 327 - Group 2
Developer: Arnold Michael P. Tabada
Instructor: Frederick Revilleza

## 1. Live Deployment

- Application: https://pathimpact-tabada-g2.onrender.com/
- Repository: https://github.com/arnoldmicha3l/PathImpact-Tabada-ArnoldMichael-G2
- Hosting: Render
- Production Database: Supabase PostgreSQL
- Production Branch: main
- Deployment Protocol: HTTPS

The application is publicly deployed using Django,
Gunicorn, WhiteNoise, and hosted PostgreSQL.

The free hosting service may require additional time
to respond after a period of inactivity.

## 2. System Overview

PathImpact is a web-based academic support system
that helps students evaluate their prerequisite
competencies, identify knowledge gaps, understand
their academic dependencies, and prepare for
succeeding subjects.

The system provides evidence-based readiness
indicators and prioritized review recommendations
using student self-assessment responses and
configured academic relationships.

The application supports two primary roles:
Student and Administrator.

## 3. Demonstration Accounts

Use the deployed application login page:

https://pathimpact-tabada-g2.onrender.com/accounts/login/

| Role | Username | Password |
|---|---|---|
| Student | student_demo1 | Pending evaluation credential publication |
| Administrator | admin_demo | Pending secure evaluation credential delivery |

Both accounts are active in the production Supabase
database and were successfully tested during
production acceptance testing.

A secondary student demonstration account,
student_demo2, also exists in production.

Database credentials, secret keys, and personal
account passwords are not included in this repository.

## 4. Student Features

- Account registration and authentication
- Student dashboard
- Academic profile management
- Program-based academic pathway
- Subject selection
- Competency self-assessment
- Assessment history
- Assessment editing and deletion
- Path impact analysis
- Individual readiness results
- Consolidated academic readiness
- Interactive academic visualization
- Prioritized review recommendations
- Consolidated review plan
- Notifications
- Student onboarding
- Secure logout

## 5. Administrator Features

- Administrator dashboard
- Academic program management
- Subject management
- Prerequisite relationship management
- Competency management
- Subject-competency mapping management
- Competency impact configuration
- Academic management workspace
- User management
- Academic reports
- CSV report exports
- Analysis rule information
- Role-based access enforcement

## 6. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.12 |
| Backend Framework | Django 6.1.3 |
| Frontend | HTML, CSS, JavaScript |
| Database | PostgreSQL |
| Hosted Database | Supabase |
| Application Hosting | Render |
| Production Server | Gunicorn |
| Static File Management | WhiteNoise |
| Database Driver | Psycopg |
| Version Control | Git and GitHub |

## 7. System Architecture

Browser
  -> HTTPS
  -> Render Web Service
  -> Gunicorn
  -> Django Application
  -> Supabase PostgreSQL

Django handles authentication, authorization,
application logic, academic calculations,
database transactions, and HTML rendering.

Supabase provides persistent hosted PostgreSQL
storage for the deployed application.

## 8. Academic Catalog

| Academic Component | Active Catalog |
|---|---:|
| Academic Programs | 10 |
| Academic Subjects | 366 |
| Subject-Competency Mappings | 1257 |
| Prerequisite Relationships | 307 |
| Competency Impacts | 1081 |

The production database retains 367 subject records
and 1260 competency mappings because one historical
prototype subject, DB-FND, and its three mappings
are preserved for compatibility.

These historical records are excluded from the
active academic assessment catalog.

The BSIT curriculum follows the supplied curriculum
reference. Nine additional programs contain
demonstration academic datasets.

Developer-configured competency topics and relevance
weights are provisional academic reference data,
not officially validated institutional standards.

## 9. Academic Analysis

Students assess their competencies using a
five-point self-rating scale.

Configured competency impact relationships connect
prerequisite competencies to succeeding subjects.

Readiness calculations use available assessment
evidence and configured relevance weights.

Missing evidence is distinguished from low readiness.

Review recommendation priority is calculated using:

Priority Score = (5 - Self Rating) x Relevance

Recommendations support academic preparation and
do not represent official grades, enrollment
decisions, or guaranteed academic performance.

## 10. Production Deployment Procedure

### 10.1 Hosted PostgreSQL

A Supabase PostgreSQL project was configured as
the persistent production database.

Django database connection settings are supplied
through private environment variables.

Required Django migrations were applied to the
hosted database, and academic reference data
was configured and verified.

### 10.2 Render Web Service

The GitHub repository was connected to a Render
web service using the main branch.

Runtime: Python 3.12.7

Build command:

    pip install -r requirements.txt && python manage.py collectstatic --noinput

Start command:

    gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 1 --threads 2 --timeout 120

### 10.3 Production Environment

| Variable | Configuration |
|---|---|
| PYTHON_VERSION | 3.12.7 |
| DJANGO_SETTINGS_MODULE | config.production_settings |
| DJANGO_DEBUG | False |
| DJANGO_PRODUCTION | True |
| PATHIMPACT_PRODUCTION_HOSTS | pathimpact-tabada-g2.onrender.com |
| DJANGO_SECRET_KEY | Private environment variable |
| DB_NAME | postgres |
| DB_HOST | Hosted Supabase database endpoint |
| DB_PORT | 5432 |
| DB_USER | Private environment variable |
| DB_PASSWORD | Private environment variable |
| DB_SSLMODE | require |
| PATHIMPACT_EMAIL_MODE | disabled |

Production settings configure allowed hosts,
trusted origins, HTTPS-related security settings,
database connectivity, and WhiteNoise static
file handling.

### 10.4 Database Migrations

Required migrations must be applied using the
configured production environment:

    python manage.py migrate --settings=config.production_settings

Migration status can be checked using:

    python manage.py migrate --check --settings=config.production_settings

Do not run database reset commands against
the production database.

### 10.5 Production Verification

The deployed homepage, login page, registration
page, and invalid URL response were verified.

Student and administrator login and core
application workflows were manually tested.

The hosted academic catalog was verified directly
through the Supabase SQL Editor.

## 11. Testing and Quality Assurance

### Final Recorded Results

| Verification | Result |
|---|---|
| Automated Regression Tests | 798/798 passed |
| Recorded Production Smoke Checks | 22/22 passed |
| Student Manual Acceptance Checks | 10/10 passed |
| Administrator Manual Acceptance Checks | 6/6 passed |
| Public Homepage | HTTP 200 |
| Login Page | HTTP 200 |
| Registration Page | HTTP 200 |
| Invalid URL | HTTP 404 |
| Production Academic Catalog | Verified |
| Production Demonstration Accounts | Verified |

Manual acceptance results were confirmed on
December 7, 2026.

Automated regression tests were performed using
an isolated PostgreSQL test environment, not
the live production database.

These results describe the recorded test scope
and do not establish exhaustive security or
cross-browser certification.

## 12. Security and Data Integrity

- Django password hashing
- Authentication and role-based authorization
- Assessment ownership enforcement
- CSRF protection
- Server-side input validation
- Controlled HTTP request methods
- Database uniqueness and check constraints
- Protected academic relationships
- Transactional assessment processing
- Environment-based credential configuration
- HTTPS production deployment
- Custom error handling
- CSV export protection

Production database credentials and Django secret
keys must never be committed to GitHub.

## 13. Project Documentation

- [Final Software Design Document](docs/PathImpact-Tabada-ArnoldMichael-G2-SDD.pdf)
- [Final Technical Documentation](docs/final/)
- [Deployment Guide](docs/final/DEPLOYMENT_GUIDE.md)
- [Student User Manual](docs/final/STUDENT_USER_MANUAL.md)
- [Administrator Manual](docs/final/ADMINISTRATOR_MANUAL.md)
- [Academic Calculations](docs/final/ACADEMIC_CALCULATIONS.md)
- [Final QA Report](docs/final/FINAL_QA_REPORT.md)
- [Database Dictionary](docs/final/generated/DATABASE_DICTIONARY.md)
- [Entity Relationship Documentation](docs/final/generated/ENTITY_RELATIONSHIP_DIAGRAM.md)
- [Known Limitations](docs/final/KNOWN_LIMITATIONS.md)

## 14. Development and Regression Testing

Local development and automated testing are
separated from the hosted production environment.

See the final installation and technical
documentation for environment setup.

Windows isolated regression command:

    powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\test_local.ps1

The local test environment is not used as the
public production database.

## 15. GitHub Workflow

The repository follows a development and
production branch workflow.

- main: production release
- develop: development integration
- feature/*: feature implementation
- fix/*: defect correction
- deploy/*: deployment and release preparation

Required final release workflow:

    deploy/final-documentation
        -> Pull Request into develop
        -> Pull Request from develop into main

The main branch contains the final deployed
release and submission documentation.

## 16. Known Limitations

- Results depend on student self-assessment.
- Academic relevance weights are provisional.
- Additional program datasets are demonstrations.
- Results are not official academic grades.
- The system does not make enrollment decisions.
- No official student information system integration.
- Email delivery is disabled in the demonstration deployment.
- Free hosting may experience cold-start delays.
- Notifications use periodic polling rather than real-time push.

## 17. Academic Disclaimer

PathImpact is an academic software project.

Its readiness indicators and recommendations
support student reflection and academic preparation.

Students should consult qualified instructors
and academic advisers for official academic guidance.

## 18. Developer

Arnold Michael P. Tabada

Bachelor of Science in Information Technology

Cebu Institute of Technology - University

CSIT 327 - Group 2

Final Deployment Submission - December 2026
