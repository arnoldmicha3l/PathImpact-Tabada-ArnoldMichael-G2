# Database Dictionary

Generated from Django model metadata.

This document describes application models, not private records.

## Model inventory

| Model | Database table | Concrete fields |
| --- | --- | --- |
| accounts.CustomUser | accounts_customuser | 12 |
| accounts.StudentNotification | accounts_studentnotification | 9 |
| accounts.StudentOnboarding | accounts_studentonboarding | 5 |
| accounts.StudentProfile | accounts_studentprofile | 4 |
| assessments.AcademicProgram | assessments_academicprogram | 3 |
| assessments.AssessmentResponse | assessments_assessmentresponse | 4 |
| assessments.AssessmentSession | assessments_assessmentsession | 4 |
| assessments.Competency | assessments_competency | 4 |
| assessments.CompetencyImpact | assessments_competencyimpact | 4 |
| assessments.ReadinessResult | assessments_readinessresult | 13 |
| assessments.ReviewRecommendation | assessments_reviewrecommendation | 14 |
| assessments.Subject | assessments_subject | 7 |
| assessments.SubjectCompetency | assessments_subjectcompetency | 3 |
| assessments.SubjectPrerequisite | assessments_subjectprerequisite | 3 |

## accounts.CustomUser

Database table: `accounts_customuser`

| Field | Column | Type | Nullable | Blank allowed | Related model | On delete | Attributes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| id | id | BigAutoField | No | Yes | - | - | Primary key; Unique |
| password | password | CharField | No | No | - | - | Max length: 128 |
| last_login | last_login | DateTimeField | Yes | Yes | - | - | - |
| is_superuser | is_superuser | BooleanField | No | No | - | - | - |
| username | username | CharField | No | No | - | - | Unique; Max length: 150 |
| first_name | first_name | CharField | No | Yes | - | - | Max length: 150 |
| last_name | last_name | CharField | No | Yes | - | - | Max length: 150 |
| email | email | CharField | No | Yes | - | - | Max length: 254 |
| is_staff | is_staff | BooleanField | No | No | - | - | - |
| is_active | is_active | BooleanField | No | No | - | - | - |
| date_joined | date_joined | DateTimeField | No | No | - | - | - |
| role | role | CharField | No | No | - | - | Max length: 20 |

### Constraints

- `accounts_username_ci_unique`: UniqueConstraint
- `accounts_email_ci_unique`: UniqueConstraint
- `accounts_valid_role`: CheckConstraint

### Field choices

**role**
- `student`: Student
- `administrator`: Administrator

## accounts.StudentNotification

Database table: `accounts_studentnotification`

| Field | Column | Type | Nullable | Blank allowed | Related model | On delete | Attributes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| id | id | BigAutoField | No | Yes | - | - | Primary key; Unique |
| user | user_id | ForeignKey | No | No | accounts.CustomUser | CASCADE | Indexed |
| event_key | event_key | CharField | No | No | - | - | Max length: 150 |
| kind | kind | CharField | No | No | - | - | Max length: 20 |
| title | title | CharField | No | No | - | - | Max length: 150 |
| message | message | TextField | No | No | - | - | - |
| destination | destination | CharField | No | Yes | - | - | Max length: 300 |
| created_at | created_at | DateTimeField | No | Yes | - | - | - |
| read_at | read_at | DateTimeField | Yes | Yes | - | - | - |

### Constraints

- `unique_student_notification_event`: UniqueConstraint

### Field choices

**kind**
- `welcome`: Welcome
- `profile`: Academic profile
- `pathway`: Academic pathway
- `assessment`: Assessment
- `review`: Review recommendations

## accounts.StudentOnboarding

Database table: `accounts_studentonboarding`

| Field | Column | Type | Nullable | Blank allowed | Related model | On delete | Attributes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| id | id | BigAutoField | No | Yes | - | - | Primary key; Unique |
| user | user_id | OneToOneField | No | No | accounts.CustomUser | CASCADE | Unique; Indexed |
| completed_at | completed_at | DateTimeField | Yes | Yes | - | - | - |
| skipped_at | skipped_at | DateTimeField | Yes | Yes | - | - | - |
| updated_at | updated_at | DateTimeField | No | Yes | - | - | - |

### Constraints

No additional Meta.constraints declared.

### Field choices

No explicit field choices.

## accounts.StudentProfile

Database table: `accounts_studentprofile`

| Field | Column | Type | Nullable | Blank allowed | Related model | On delete | Attributes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| id | id | BigAutoField | No | Yes | - | - | Primary key; Unique |
| user | user_id | OneToOneField | No | No | accounts.CustomUser | CASCADE | Unique; Indexed |
| program | program_id | ForeignKey | No | No | assessments.AcademicProgram | PROTECT | Indexed |
| year_level | year_level | PositiveSmallIntegerField | No | No | - | - | - |

### Constraints

- `valid_student_profile_year`: CheckConstraint

### Field choices

**year_level**
- `1`: First year
- `2`: Second year
- `3`: Third year
- `4`: Fourth year

## assessments.AcademicProgram

Database table: `assessments_academicprogram`

| Field | Column | Type | Nullable | Blank allowed | Related model | On delete | Attributes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| id | id | BigAutoField | No | Yes | - | - | Primary key; Unique |
| code | code | CharField | No | No | - | - | Unique; Max length: 20 |
| name | name | CharField | No | No | - | - | Unique; Max length: 120 |

### Constraints

No additional Meta.constraints declared.

### Field choices

No explicit field choices.

## assessments.AssessmentResponse

Database table: `assessments_assessmentresponse`

| Field | Column | Type | Nullable | Blank allowed | Related model | On delete | Attributes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| id | id | BigAutoField | No | Yes | - | - | Primary key; Unique |
| assessment | assessment_id | ForeignKey | No | No | assessments.AssessmentSession | CASCADE | Indexed |
| subject_competency | subject_competency_id | ForeignKey | No | No | assessments.SubjectCompetency | PROTECT | Indexed |
| self_rating | self_rating | PositiveSmallIntegerField | No | No | - | - | - |

### Constraints

- `unique_session_competency`: UniqueConstraint
- `self_rating_between_1_and_5`: CheckConstraint

### Field choices

**self_rating**
- `1`: 1 — I need a walkthrough
- `2`: 2 — I can do this with help
- `3`: 3 — I can usually do this on my own
- `4`: 4 — I can do this independently
- `5`: 5 — I can do this and explain it

## assessments.AssessmentSession

Database table: `assessments_assessmentsession`

| Field | Column | Type | Nullable | Blank allowed | Related model | On delete | Attributes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| id | id | BigAutoField | No | Yes | - | - | Primary key; Unique |
| user | user_id | ForeignKey | No | No | accounts.CustomUser | CASCADE | Indexed |
| started_at | started_at | DateTimeField | No | No | - | - | - |
| completed_at | completed_at | DateTimeField | Yes | Yes | - | - | - |

### Constraints

No additional Meta.constraints declared.

### Field choices

No explicit field choices.

## assessments.Competency

Database table: `assessments_competency`

| Field | Column | Type | Nullable | Blank allowed | Related model | On delete | Attributes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| id | id | BigAutoField | No | Yes | - | - | Primary key; Unique |
| code | code | CharField | No | No | - | - | Unique; Max length: 24 |
| name | name | CharField | No | No | - | - | Max length: 120 |
| description | description | TextField | No | No | - | - | - |

### Constraints

No additional Meta.constraints declared.

### Field choices

No explicit field choices.

## assessments.CompetencyImpact

Database table: `assessments_competencyimpact`

| Field | Column | Type | Nullable | Blank allowed | Related model | On delete | Attributes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| id | id | BigAutoField | No | Yes | - | - | Primary key; Unique |
| prerequisite | prerequisite_id | ForeignKey | No | No | assessments.SubjectPrerequisite | PROTECT | Indexed |
| subject_competency | subject_competency_id | ForeignKey | No | No | assessments.SubjectCompetency | PROTECT | Indexed |
| relevance | relevance | PositiveSmallIntegerField | No | No | - | - | - |

### Constraints

- `unique_competency_impact`: UniqueConstraint
- `valid_impact_relevance`: CheckConstraint

### Field choices

**relevance**
- `1`: Low
- `2`: Medium
- `3`: High

## assessments.ReadinessResult

Database table: `assessments_readinessresult`

| Field | Column | Type | Nullable | Blank allowed | Related model | On delete | Attributes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| id | id | BigAutoField | No | Yes | - | - | Primary key; Unique |
| assessment | assessment_id | ForeignKey | No | No | assessments.AssessmentSession | CASCADE | Indexed |
| succeeding_subject | succeeding_subject_id | ForeignKey | No | No | assessments.Subject | PROTECT | Indexed |
| readiness_level | readiness_level | CharField | No | No | - | - | Max length: 30 |
| readiness_score | readiness_score | DecimalField | Yes | Yes | - | - | Digits: 3; Decimals: 2 |
| is_affected | is_affected | BooleanField | No | No | - | - | - |
| required_competency_count | required_competency_count | PositiveIntegerField | No | No | - | - | - |
| missing_count | missing_count | PositiveIntegerField | No | No | - | - | - |
| gap_count | gap_count | PositiveIntegerField | No | No | - | - | - |
| rule_version | rule_version | CharField | No | No | - | - | Max length: 20 |
| subject_code_snapshot | subject_code_snapshot | CharField | No | No | - | - | Max length: 20 |
| subject_name_snapshot | subject_name_snapshot | CharField | No | No | - | - | Max length: 120 |
| generated_at | generated_at | DateTimeField | No | No | - | - | - |

### Constraints

- `unique_assessment_readiness`: UniqueConstraint
- `valid_readiness_score`: CheckConstraint
- `valid_readiness_level`: CheckConstraint
- `consistent_readiness_score`: CheckConstraint
- `valid_readiness_missing_count`: CheckConstraint
- `valid_readiness_gap_count`: CheckConstraint
- `consistent_affected_subject`: CheckConstraint

### Field choices

**readiness_level**
- `Needs strengthening`: Needs strengthening
- `Developing readiness`: Developing readiness
- `Higher readiness`: Higher readiness
- `Insufficient information`: Insufficient information

## assessments.ReviewRecommendation

Database table: `assessments_reviewrecommendation`

| Field | Column | Type | Nullable | Blank allowed | Related model | On delete | Attributes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| id | id | BigAutoField | No | Yes | - | - | Primary key; Unique |
| response | response_id | ForeignKey | No | No | assessments.AssessmentResponse | CASCADE | Indexed |
| succeeding_subject | succeeding_subject_id | ForeignKey | No | No | assessments.Subject | PROTECT | Indexed |
| priority_rank | priority_rank | PositiveIntegerField | No | No | - | - | - |
| priority_score | priority_score | PositiveSmallIntegerField | No | No | - | - | - |
| relevance | relevance | PositiveSmallIntegerField | No | No | - | - | - |
| self_rating_snapshot | self_rating_snapshot | PositiveSmallIntegerField | No | No | - | - | - |
| competency_code_snapshot | competency_code_snapshot | CharField | No | No | - | - | Max length: 24 |
| competency_name_snapshot | competency_name_snapshot | CharField | No | No | - | - | Max length: 120 |
| subject_code_snapshot | subject_code_snapshot | CharField | No | No | - | - | Max length: 20 |
| subject_name_snapshot | subject_name_snapshot | CharField | No | No | - | - | Max length: 120 |
| recommendation_text | recommendation_text | TextField | No | No | - | - | - |
| rule_version | rule_version | CharField | No | No | - | - | Max length: 20 |
| generated_at | generated_at | DateTimeField | No | No | - | - | - |

### Constraints

- `unique_response_recommendation`: UniqueConstraint
- `valid_review_priority_rank`: CheckConstraint
- `valid_review_priority_score`: CheckConstraint
- `valid_review_relevance`: CheckConstraint
- `valid_review_gap_rating`: CheckConstraint
- `consistent_review_priority`: CheckConstraint

### Field choices

**relevance**
- `1`: Low
- `2`: Medium
- `3`: High

## assessments.Subject

Database table: `assessments_subject`

| Field | Column | Type | Nullable | Blank allowed | Related model | On delete | Attributes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| id | id | BigAutoField | No | Yes | - | - | Primary key; Unique |
| program | program_id | ForeignKey | No | No | assessments.AcademicProgram | PROTECT | Indexed |
| code | code | CharField | No | No | - | - | Max length: 20 |
| name | name | CharField | No | No | - | - | Max length: 120 |
| year_level | year_level | PositiveSmallIntegerField | Yes | Yes | - | - | - |
| semester | semester | PositiveSmallIntegerField | Yes | Yes | - | - | - |
| units | units | PositiveSmallIntegerField | Yes | Yes | - | - | - |

### Constraints

- `unique_program_subject`: UniqueConstraint
- `valid_subject_year_level`: CheckConstraint
- `valid_subject_semester`: CheckConstraint

### Field choices

**year_level**
- `1`: First year
- `2`: Second year
- `3`: Third year
- `4`: Fourth year

**semester**
- `1`: First semester
- `2`: Second semester
- `3`: Summer

## assessments.SubjectCompetency

Database table: `assessments_subjectcompetency`

| Field | Column | Type | Nullable | Blank allowed | Related model | On delete | Attributes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| id | id | BigAutoField | No | Yes | - | - | Primary key; Unique |
| subject | subject_id | ForeignKey | No | No | assessments.Subject | PROTECT | Indexed |
| competency | competency_id | ForeignKey | No | No | assessments.Competency | PROTECT | Indexed |

### Constraints

- `unique_subject_competency`: UniqueConstraint

### Field choices

No explicit field choices.

## assessments.SubjectPrerequisite

Database table: `assessments_subjectprerequisite`

| Field | Column | Type | Nullable | Blank allowed | Related model | On delete | Attributes |
| --- | --- | --- | --- | --- | --- | --- | --- |
| id | id | BigAutoField | No | Yes | - | - | Primary key; Unique |
| prerequisite | prerequisite_id | ForeignKey | No | No | assessments.Subject | PROTECT | Indexed |
| successor | successor_id | ForeignKey | No | No | assessments.Subject | PROTECT | Indexed |

### Constraints

- `unique_subject_prerequisite`: UniqueConstraint
- `no_self_prerequisite`: CheckConstraint

### Field choices

No explicit field choices.
