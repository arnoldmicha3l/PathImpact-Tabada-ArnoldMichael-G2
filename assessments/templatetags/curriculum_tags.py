from django import template

from assessments.curriculum_structure import (
    get_curriculum_summary,
    get_subject_metadata,
)

register = template.Library()


@register.filter
def curriculum_metadata(subject):

    if not subject:
        return None

    return get_subject_metadata(
        subject.program.code,
        subject.code,
    )


@register.filter
def curriculum_summary(program):

    if not program:
        return None

    return get_curriculum_summary(
        program.code
    )
