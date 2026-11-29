from pathlib import Path
import ast
import shutil
from datetime import datetime

ROOT = Path(__file__).resolve().parent

TEMPLATES = (
    ROOT
    / "assessments"
    / "templates"
    / "assessments"
)

BACKUP = (
    ROOT.parent
    / (
        "PathImpact_Recovery_Backup_"
        + datetime.now().strftime("%Y%m%d_%H%M%S")
    )
)


def read(path):
    return path.read_text(encoding="utf-8-sig")


def replace_once(content, old, new, filename):

    if content.count(old) != 1:
        raise RuntimeError(
            f"Expected exactly one matching section in {filename}."
        )

    return content.replace(old, new, 1)


def main():

    print("=" * 65)
    print("PATHIMPACT PHASE 16F.1 RECOVERY")
    print("=" * 65)

    changes = {}

    # =====================================================
    # 01 | RECOVER REDESIGNED ACADEMIC PATHWAY
    # =====================================================

    workspace_path = TEMPLATES / "academic_workspace.html"
    separate_path = TEMPLATES / "academic_pathway.html"

    workspace = read(workspace_path)

    if "pathway-workspace" not in workspace:

        if separate_path.exists():

            candidate = read(separate_path)

            if "pathway-workspace" in candidate:

                changes[workspace_path] = candidate

                print("Redesigned pathway recovered.")

            else:

                print("WARNING: Pathway marker not found.")
                print("Existing pathway template preserved.")

        else:

            print("WARNING: Separate pathway template not found.")
            print("Existing pathway template preserved.")

    else:

        print("PASS: Redesigned pathway already present.")

    # =====================================================
    # 02 | PRESERVE SELECTED ASSESSMENT SUBJECT
    # =====================================================

    form_path = TEMPLATES / "form.html"

    form_content = read(form_path)

    hidden_subject = """
            {% if not attempt and assessment_subject %}
                <input
                    type="hidden"
                    name="subject"
                    value="{{ assessment_subject.pk }}"
                >
            {% endif %}
"""

    if 'name="subject"' not in form_content:

        form_content = replace_once(
            form_content,
            "{% csrf_token %}",
            "{% csrf_token %}\n" + hidden_subject,
            form_path.name,
        )

        changes[form_path] = form_content

    else:

        print("PASS: Subject field already present.")

    # =====================================================
    # 03 | SUBJECT-SPECIFIC ASSESSMENT HISTORY
    # =====================================================

    history_path = TEMPLATES / "index.html"

    history = read(history_path)

    history_label = (
        '{{ item.subject_label|default:'
        '"Competency self-assessment" }}'
    )

    if "item.subject_label" not in history:

        history = replace_once(
            history,
            "Competency self-assessment",
            history_label,
            history_path.name,
        )

        changes[history_path] = history

    else:

        print("PASS: Subject-specific history already present.")

    # =====================================================
    # 04 | SUBJECT SELECTOR STYLESHEET
    # =====================================================

    selector_path = TEMPLATES / "select_subject.html"

    selector = read(selector_path)

    if "accounts/academic_workspace.css" not in selector:

        selector = replace_once(
            selector,
            "{% block extra_head %}",
            (
                "{% block extra_head %}\n"
                '<link rel="stylesheet" '
                'href="{% static '
                "'accounts/academic_workspace.css'"
                ' %}?v=16f1">\n'
            ),
            selector_path.name,
        )

        changes[selector_path] = selector

    else:

        print("PASS: Selector stylesheet already present.")

    # =====================================================
    # 05 | DUPLICATE SUBJECT VALIDATION
    # =====================================================

    views_path = ROOT / "assessments" / "views.py"

    views = read(views_path)

    if "subject_values =" not in views:

        old = """        selected = request.GET.get(
            "subject",
            "",
        )

        if request.method == "POST":

            selected = request.POST.get(
                "subject",
                "",
            )"""

        new = """        source = (
            request.POST
            if request.method == "POST"
            else request.GET
        )

        subject_values = source.getlist("subject")

        if len(subject_values) > 1:

            raise Http404(
                "Invalid subject selection."
            )

        selected = (
            subject_values[0]
            if subject_values
            else ""
        )"""

        if views.count(old) == 1:

            views = views.replace(old, new, 1)

            ast.parse(views)

            changes[views_path] = views

        else:

            print("WARNING: Assessment view structure differs.")
            print("Duplicate subject validation requires review.")

    else:

        print("PASS: Subject submission validation already present.")

    # =====================================================
    # 06 | BACK UP EXISTING FILES
    # =====================================================

    for path in changes:

        relative = path.relative_to(ROOT)

        destination = BACKUP / relative

        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        shutil.copy2(path, destination)

        print(f"BACKUP: {relative}")

    # =====================================================
    # 07 | APPLY VALIDATED SOURCE CHANGES
    # =====================================================

    for path, content in changes.items():

        path.write_text(
            content,
            encoding="utf-8",
        )

        print(f"UPDATED: {path.relative_to(ROOT)}")

    print("=" * 65)
    print("RECOVERY SCRIPT FINISHED")
    print(f"Files updated: {len(changes)}")

    if changes:
        print(f"Backup location: {BACKUP}")

    print("Review any WARNING messages above.")
    print("No database records or migrations modified.")
    print("=" * 65)


if __name__ == "__main__":

    main()
