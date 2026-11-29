# Application Route Reference

Generated from the actual Django URL configuration.

The presence of a route does not imply public access. Authentication, permissions and HTTP methods are enforced by the associated views.

Registered URL patterns: 71

| URL pattern | Route name | View |
| --- | --- | --- |
| / | home | django.views.generic.base.View.as_view.<locals>.view |
| /admin/ | admin:index | django.contrib.admin.sites.AdminSite.index |
| /admin/login/ | admin:login | django.contrib.admin.sites.AdminSite.login |
| /admin/logout/ | admin:logout | django.contrib.admin.sites.AdminSite.logout |
| /admin/password_change/ | admin:password_change | django.contrib.admin.sites.AdminSite.password_change |
| /admin/password_change/done/ | admin:password_change_done | django.contrib.admin.sites.AdminSite.password_change_done |
| /admin/autocomplete/ | admin:autocomplete | django.contrib.admin.sites.AdminSite.autocomplete_view |
| /admin/jsi18n/ | admin:jsi18n | django.contrib.admin.sites.AdminSite.i18n_javascript |
| /admin/r/<path:content_type_id>/<path:object_id>/ | admin:view_on_site | django.contrib.contenttypes.views.shortcut |
| /admin/auth/group/ | admin:auth_group_changelist | django.contrib.admin.options.ModelAdmin.changelist_view |
| /admin/auth/group/add/ | admin:auth_group_add | django.contrib.admin.options.ModelAdmin.add_view |
| /admin/auth/group/<path:object_id>/history/ | admin:auth_group_history | django.contrib.admin.options.ModelAdmin.history_view |
| /admin/auth/group/<path:object_id>/delete/ | admin:auth_group_delete | django.contrib.admin.options.ModelAdmin.delete_view |
| /admin/auth/group/<path:object_id>/change/ | admin:auth_group_change | django.contrib.admin.options.ModelAdmin.change_view |
| /admin/auth/group/<path:object_id>/ | admin:- | django.views.generic.base.View.as_view.<locals>.view |
| /admin/^(?P<app_label>auth)/$ | admin:app_list | django.contrib.admin.sites.AdminSite.app_index |
| /admin/(?P<url>.*)$ | admin:- | django.contrib.admin.sites.AdminSite.catch_all_view |
| /accounts/administrator/academic-management/ | accounts:academic_management | accounts.academic_management_views.academic_management |
| /accounts/administrator/academic-management/export/ | accounts:academic_management_export | accounts.academic_management_views.academic_management_export |
| /accounts/administrator/analysis-rules/ | accounts:analysis_rules | accounts.analysis_rule_views.analysis_rules |
| /accounts/register/ | accounts:register | accounts.views.register |
| /accounts/login/ | accounts:login | django.contrib.auth.views.View.as_view.<locals>.view |
| /accounts/logout/ | accounts:logout | django.contrib.auth.views.View.as_view.<locals>.view |
| /accounts/dashboard/ | accounts:dashboard | accounts.views.dashboard |
| /accounts/dashboard/student/ | accounts:student_dashboard | accounts.views.student_dashboard |
| /accounts/dashboard/administrator/ | accounts:administrator_dashboard | accounts.administrator_views.dashboard |
| /accounts/administrator/programs/ | accounts:programs | accounts.academic_views.programs |
| /accounts/administrator/programs/new/ | accounts:program_create | accounts.academic_views.program_edit |
| /accounts/administrator/programs/<int:pk>/edit/ | accounts:program_edit | accounts.academic_views.program_edit |
| /accounts/administrator/programs/<int:pk>/delete/ | accounts:program_delete | accounts.academic_views.program_delete |
| /accounts/administrator/subjects/ | accounts:subjects | accounts.academic_views.subjects |
| /accounts/administrator/subjects/new/ | accounts:subject_create | accounts.academic_views.subject_edit |
| /accounts/administrator/subjects/<int:pk>/edit/ | accounts:subject_edit | accounts.academic_views.subject_edit |
| /accounts/administrator/subjects/<int:pk>/delete/ | accounts:subject_delete | accounts.academic_views.subject_delete |
| /accounts/administrator/prerequisites/ | accounts:prerequisites | accounts.prerequisite_views.prerequisites |
| /accounts/administrator/prerequisites/new/ | accounts:prerequisite_create | accounts.prerequisite_views.prerequisite_edit |
| /accounts/administrator/prerequisites/<int:pk>/edit/ | accounts:prerequisite_edit | accounts.prerequisite_views.prerequisite_edit |
| /accounts/administrator/prerequisites/<int:pk>/delete/ | accounts:prerequisite_delete | accounts.prerequisite_views.prerequisite_delete |
| /accounts/administrator/competencies/ | accounts:competencies | accounts.competency_views.competencies |
| /accounts/administrator/competencies/new/ | accounts:competency_create | accounts.competency_views.competency_edit |
| /accounts/administrator/competencies/<int:pk>/edit/ | accounts:competency_edit | accounts.competency_views.competency_edit |
| /accounts/administrator/competencies/<int:pk>/delete/ | accounts:competency_delete | accounts.competency_views.competency_delete |
| /accounts/administrator/mappings/ | accounts:mappings | accounts.mapping_views.mappings |
| /accounts/administrator/mappings/new/ | accounts:mapping_create | accounts.mapping_views.mapping_edit |
| /accounts/administrator/mappings/<int:pk>/edit/ | accounts:mapping_edit | accounts.mapping_views.mapping_edit |
| /accounts/administrator/mappings/<int:pk>/delete/ | accounts:mapping_delete | accounts.mapping_views.mapping_delete |
| /accounts/administrator/impacts/ | accounts:impacts | accounts.impact_views.impacts |
| /accounts/administrator/impacts/new/ | accounts:impact_create | accounts.impact_views.impact_edit |
| /accounts/administrator/impacts/<int:pk>/edit/ | accounts:impact_edit | accounts.impact_views.impact_edit |
| /accounts/administrator/impacts/<int:pk>/delete/ | accounts:impact_delete | accounts.impact_views.impact_delete |
| /accounts/administrator/users/ | accounts:users | accounts.user_management_views.users |
| /accounts/administrator/users/<int:pk>/ | accounts:user_detail | accounts.user_management_views.user_detail |
| /accounts/administrator/users/<int:pk>/status/<str:action>/ | accounts:user_status | accounts.user_management_views.user_status |
| /accounts/administrator/reports/ | accounts:assessment_reports | accounts.report_views.assessment_reports |
| /accounts/administrator/reports/export/ | accounts:assessment_reports_export | accounts.report_views.assessment_reports_export |
| /accounts/profile/ | accounts:profile | accounts.views.profile |
| /accounts/profile/edit/ | accounts:edit_profile | accounts.views.edit_profile |
| /accounts/notifications/ | accounts:notifications | accounts.experience_views.notifications |
| /accounts/notifications/<int:pk>/read/ | accounts:notification_read | accounts.experience_views.mark_notification_read |
| /accounts/notifications/read-all/ | accounts:notifications_read_all | accounts.experience_views.mark_all_notifications_read |
| /accounts/onboarding/update/ | accounts:onboarding_update | accounts.experience_views.update_onboarding |
| /assessments/ | assessment_index | assessments.views.index |
| /assessments/new/ | assessment_create | assessments.views.edit |
| /assessments/academic-pathway/ | academic_pathway | assessments.student_views.academic_pathway |
| /assessments/path-impact/ | path_impact_analyzer | assessments.student_views.path_impact_analyzer |
| /assessments/readiness/ | readiness_results | assessments.student_views.readiness_results |
| /assessments/academic-visualization/ | academic_visualization | assessments.student_views.academic_visualization |
| /assessments/recommendations/ | review_recommendations | assessments.student_views.review_recommendations |
| /assessments/<int:pk>/ | assessment_detail | assessments.views.detail |
| /assessments/<int:pk>/edit/ | assessment_edit | assessments.views.edit |
| /assessments/<int:pk>/delete/ | assessment_delete | assessments.views.delete |
