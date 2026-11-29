from django import template

from accounts.experience_services import get_student_experience


register = template.Library()


@register.simple_tag(takes_context=True)
def student_experience(context):
    request = context.get("request")

    if request is None:
        return None

    cache_attribute = "_pathimpact_student_experience"

    if not hasattr(request, cache_attribute):
        setattr(
            request,
            cache_attribute,
            get_student_experience(request.user),
        )

    return getattr(request, cache_attribute)