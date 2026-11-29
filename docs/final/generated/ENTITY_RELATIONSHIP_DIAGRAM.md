# Entity Relationship Diagram

Generated from declared Django foreign-key and one-to-one relationships.

```mermaid
erDiagram
    accounts_CustomUser {
        BigAutoField id PK
        CharField password
        DateTimeField last_login
        BooleanField is_superuser
        CharField username
        CharField first_name
        CharField last_name
        CharField email
        BooleanField is_staff
        BooleanField is_active
        DateTimeField date_joined
        CharField role
    }
    accounts_StudentNotification {
        BigAutoField id PK
        ForeignKey user FK
        CharField event_key
        CharField kind
        CharField title
        TextField message
        CharField destination
        DateTimeField created_at
        DateTimeField read_at
    }
    accounts_StudentOnboarding {
        BigAutoField id PK
        OneToOneField user FK
        DateTimeField completed_at
        DateTimeField skipped_at
        DateTimeField updated_at
    }
    accounts_StudentProfile {
        BigAutoField id PK
        OneToOneField user FK
        ForeignKey program FK
        PositiveSmallIntegerField year_level
    }
    assessments_AcademicProgram {
        BigAutoField id PK
        CharField code
        CharField name
    }
    assessments_AssessmentResponse {
        BigAutoField id PK
        ForeignKey assessment FK
        ForeignKey subject_competency FK
        PositiveSmallIntegerField self_rating
    }
    assessments_AssessmentSession {
        BigAutoField id PK
        ForeignKey user FK
        DateTimeField started_at
        DateTimeField completed_at
    }
    assessments_Competency {
        BigAutoField id PK
        CharField code
        CharField name
        TextField description
    }
    assessments_CompetencyImpact {
        BigAutoField id PK
        ForeignKey prerequisite FK
        ForeignKey subject_competency FK
        PositiveSmallIntegerField relevance
    }
    assessments_ReadinessResult {
        BigAutoField id PK
        ForeignKey assessment FK
        ForeignKey succeeding_subject FK
        CharField readiness_level
        DecimalField readiness_score
        BooleanField is_affected
        PositiveIntegerField required_competency_count
        PositiveIntegerField missing_count
        PositiveIntegerField gap_count
        CharField rule_version
        CharField subject_code_snapshot
        CharField subject_name_snapshot
        DateTimeField generated_at
    }
    assessments_ReviewRecommendation {
        BigAutoField id PK
        ForeignKey response FK
        ForeignKey succeeding_subject FK
        PositiveIntegerField priority_rank
        PositiveSmallIntegerField priority_score
        PositiveSmallIntegerField relevance
        PositiveSmallIntegerField self_rating_snapshot
        CharField competency_code_snapshot
        CharField competency_name_snapshot
        CharField subject_code_snapshot
        CharField subject_name_snapshot
        TextField recommendation_text
        CharField rule_version
        DateTimeField generated_at
    }
    assessments_Subject {
        BigAutoField id PK
        ForeignKey program FK
        CharField code
        CharField name
        PositiveSmallIntegerField year_level
        PositiveSmallIntegerField semester
        PositiveSmallIntegerField units
    }
    assessments_SubjectCompetency {
        BigAutoField id PK
        ForeignKey subject FK
        ForeignKey competency FK
    }
    assessments_SubjectPrerequisite {
        BigAutoField id PK
        ForeignKey prerequisite FK
        ForeignKey successor FK
    }
    accounts_CustomUser ||--o{ accounts_StudentNotification : user
    accounts_CustomUser ||--o{ assessments_AssessmentSession : user
    accounts_CustomUser ||--o| accounts_StudentOnboarding : user
    accounts_CustomUser ||--o| accounts_StudentProfile : user
    assessments_AcademicProgram ||--o{ accounts_StudentProfile : program
    assessments_AcademicProgram ||--o{ assessments_Subject : program
    assessments_AssessmentResponse ||--o{ assessments_ReviewRecommendation : response
    assessments_AssessmentSession ||--o{ assessments_AssessmentResponse : assessment
    assessments_AssessmentSession ||--o{ assessments_ReadinessResult : assessment
    assessments_Competency ||--o{ assessments_SubjectCompetency : competency
    assessments_Subject ||--o{ assessments_ReadinessResult : succeeding_subject
    assessments_Subject ||--o{ assessments_ReviewRecommendation : succeeding_subject
    assessments_Subject ||--o{ assessments_SubjectCompetency : subject
    assessments_Subject ||--o{ assessments_SubjectPrerequisite : prerequisite
    assessments_Subject ||--o{ assessments_SubjectPrerequisite : successor
    assessments_SubjectCompetency ||--o{ assessments_AssessmentResponse : subject_competency
    assessments_SubjectCompetency ||--o{ assessments_CompetencyImpact : subject_competency
    assessments_SubjectPrerequisite ||--o{ assessments_CompetencyImpact : prerequisite
```

The diagram represents declared model relationships. Application-level business rules are documented separately.
