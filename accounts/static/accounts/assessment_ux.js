
(function () {
    "use strict";

    function initializeAssessment() {
        const form = document.getElementById("assessment-form");
        if (!form) return;

        const workspace = form.closest(".assessment-create");

        const questions = Array.from(
            form.querySelectorAll(".ac-question")
        );

        const previous = document.getElementById("ux04-previous");
        const next = document.getElementById("ux04-next");
        const position = document.getElementById("ux04-position");
        const toggle = document.getElementById("ux04-toggle");
        const submit = document.getElementById("assessment-submit");

        if (
            !workspace || !questions.length || !previous ||
            !next || !position || !toggle || !submit
        ) return;

        const navigation = form.querySelector(".ux04-navigation");
        const viewControl = form.querySelector(".ux04-view-control");

        if (!navigation || !viewControl) return;

        const answered = question => Boolean(
            question.querySelector('input[type="radio"]:checked')
        );

        let current = questions.findIndex(
            question => question.classList.contains("has-error")
        );

        if (current < 0) {
            current = questions.findIndex(
                question => !answered(question)
            );
        }

        if (current < 0) current = 0;

        let showAll = false;

        function render(focusQuestion = false) {
            workspace.classList.toggle("ux04-guided", !showAll);

            questions.forEach((question, index) => {
                question.hidden = !showAll && index !== current;
            });

            navigation.hidden = showAll;
            viewControl.hidden = false;

            previous.disabled = current === 0;

            next.textContent = current === questions.length - 1
                ? "Review answers"
                : "Next topic";

            position.textContent =
                "Topic " + (current + 1) + " of " + questions.length;

            toggle.textContent = showAll
                ? "One topic at a time"
                : "Show all topics";

            toggle.setAttribute("aria-pressed", String(showAll));

            submit.hidden = !showAll &&
                current !== questions.length - 1;

            if (focusQuestion && !showAll) {
                const title = questions[current].querySelector(
                    ".ac-question-title"
                );

                if (title) {
                    title.setAttribute("tabindex", "-1");
                    title.focus({ preventScroll: true });
                }
            }
        }

        previous.addEventListener("click", function () {
            current = Math.max(0, current - 1);
            render(true);
        });

        next.addEventListener("click", function () {
            if (current < questions.length - 1) {
                current++;
                render(true);
            } else {
                showAll = true;
                render();
                toggle.focus();
            }
        });

        toggle.addEventListener("click", function () {
            showAll = !showAll;
            render();
        });

        // Run before the existing submission handler.
        form.addEventListener("submit", function (event) {
            const missing = questions.findIndex(
                question => !answered(question)
            );

            if (missing === -1) return;

            event.preventDefault();
            event.stopImmediatePropagation();

            current = missing;
            showAll = false;
            render();

            position.textContent =
                "Please answer topic " + (current + 1);

            const radio = questions[current].querySelector(
                'input[type="radio"]'
            );

            if (radio) radio.focus();
        }, true);

        window.addEventListener("pageshow", function () {
            render();
        });

        render();
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            initializeAssessment,
            { once: true }
        );
    } else {
        initializeAssessment();
    }
})();
