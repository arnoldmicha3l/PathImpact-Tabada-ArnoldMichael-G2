# Application Module Reference

Generated from top-level Python declarations.

| Module | Functions | Classes |
| --- | --- | --- |
| accounts/academic_forms.py | - | ProgramForm, SubjectForm |
| accounts/academic_management.py | percentage, build_academic_management | - |
| accounts/academic_management_views.py | filter_catalog, academic_management, safe_csv, academic_management_export | - |
| accounts/academic_views.py | lock_academic_catalog, paginate, programs, subjects, save_record, program_edit, subject_edit, protected_record_reason, delete_record, program_delete, subject_delete | - |
| accounts/access.py | active_account_required, role_required | - |
| accounts/administrator_views.py | administrator_only, dashboard | - |
| accounts/analysis_rule_views.py | analysis_rules | AnalysisSimulatorForm |
| accounts/apps.py | - | AccountsConfig |
| accounts/catalog_services.py | build_catalog_health | - |
| accounts/competency_forms.py | - | CompetencyForm |
| accounts/competency_views.py | competencies, competency_edit, competency_delete | - |
| accounts/dashboard_overview.py | calculate_percentage, build_year_progress, build_dashboard_overview | - |
| accounts/error_views.py | bad_request, permission_denied, page_not_found, server_error | - |
| accounts/experience_models.py | - | StudentNotification, StudentOnboarding |
| accounts/experience_services.py | is_active_student, create_notification, synchronize_student_experience, get_student_experience | - |
| accounts/experience_views.py | student_experience_required, safe_return, notifications, mark_notification_read, mark_all_notifications_read, update_onboarding | - |
| accounts/forms.py | academic_program_field, academic_year_field | RegistrationForm, ProfileForm, StudentAcademicForm |
| accounts/impact_forms.py | - | PrerequisiteChoiceField, MappingChoiceField, ImpactForm |
| accounts/impact_views.py | impact_catalog, lock_programs, has_assessment_responses, impacts, impact_edit, impact_delete | - |
| accounts/management/commands/audit_data_integrity.py | - | Command |
| accounts/mapping_forms.py | - | SubjectChoiceField, CompetencyChoiceField, MappingForm |
| accounts/mapping_views.py | valid_filter, protected_mapping, lock_programs, mappings, mapping_edit, mapping_delete | - |
| accounts/models.py | - | CustomUser, StudentProfile |
| accounts/prerequisite_forms.py | - | SubjectChoiceField, PrerequisiteForm |
| accounts/prerequisite_views.py | prerequisites, prerequisite_edit, prerequisite_delete | - |
| accounts/report_services.py | valid_id, safe_date, rounded, report_filters, build_report | - |
| accounts/report_views.py | csv_safe, assessment_reports, assessment_reports_export | - |
| accounts/templatetags/experience_tags.py | student_experience | - |
| accounts/user_management_views.py | manageable_account, users, user_detail, user_status | - |
| accounts/views.py | home, register, dashboard, student_dashboard, administrator_dashboard, profile, edit_profile | - |
| assessments/analysis_rules.py | validate_rating, relevance_weight, is_competency_gap, gap_description, weighted_readiness, classify_readiness, display_score, priority_score, recommendation_text | - |
| assessments/analysis_services.py | empty_result, analyze_assessment | - |
| assessments/consolidated_readiness.py | calculate_weighted_score, build_consolidated_readiness | - |
| assessments/curriculum_map.py | build_curriculum_map | - |
| assessments/curriculum_structure.py | read_records, load_bsit_curriculum, get_subject_metadata, get_curriculum_summary | - |
| assessments/eligibility.py | available_subjects, get_assessment_eligibility, get_assessment_catalog | AssessmentEligibility |
| assessments/forms.py | - | AssessmentForm |
| assessments/management/commands/audit_academic_catalog.py | - | Command |
| assessments/management/commands/audit_academic_management.py | - | Command |
| assessments/management/commands/audit_final_integrity.py | - | Command |
| assessments/management/commands/complete_academic_catalog.py | read_rows, save_validated | Command |
| assessments/management/commands/configure_bsit_competencies.py | - | Command |
| assessments/management/commands/configure_bsit_impacts.py | - | Command |
| assessments/management/commands/import_complete_bsit.py | read_data | Command |
| assessments/management/commands/import_sample_programs.py | load_catalog, ensure_local_database, validated_get_or_create | Command |
| assessments/management/commands/load_academic_catalog.py | - | Command |
| assessments/management/commands/load_competency_catalog.py | - | Command |
| assessments/management/commands/prepare_expanded_impacts.py | - | Command |
| assessments/management/commands/verify_curriculum_structure.py | - | Command |
| assessments/management/commands/verify_pathimpact.py | - | Command |
| assessments/management/commands/verify_program_coverage.py | - | Command |
| assessments/models.py | - | AcademicProgram, Subject, Competency, SubjectCompetency, AssessmentSession, AssessmentResponse, SubjectPrerequisite, CompetencyImpact, ReadinessResult, ReviewRecommendation |
| assessments/result_services.py | require_student, generate_assessment_results, get_saved_assessment_results | - |
| assessments/review_plan.py | classify_priority, build_review_plan | - |
| assessments/student_views.py | student_workspace, select_assessment, render_workspace, path_impact_analyzer, readiness_results, academic_visualization, review_recommendations, academic_pathway | - |
| assessments/templatetags/curriculum_tags.py | curriculum_metadata, curriculum_summary | - |
| assessments/views.py | student_only, own, lock_academic_catalog, selected_subject_id, index, detail, edit, delete | - |
| config/verify_test_database.py | verify_configuration, verify_connection, main | - |
