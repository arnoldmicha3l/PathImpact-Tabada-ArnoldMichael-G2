(function () {
    "use strict";

    const dialog = document.getElementById("pxe-guide");
    const form = document.getElementById("pxe-guide-form");

    if (!dialog || !form) {
        return;
    }

    const steps = Array.from(
        dialog.querySelectorAll("[data-pxe-step]")
    );

    const previous = dialog.querySelector("[data-pxe-previous]");
    const next = dialog.querySelector("[data-pxe-next]");
    const skip = dialog.querySelector("[data-pxe-skip]");
    const close = dialog.querySelector("[data-pxe-guide-close]");

    const progress = document.getElementById(
        "pxe-guide-progress-fill"
    );

    const progressBar = dialog.querySelector(
        ".pxe-guide-progress"
    );

    const stepNumber = document.getElementById(
        "pxe-guide-step-number"
    );

    const error = document.getElementById(
        "pxe-guide-error"
    );

    let currentStep = 0;
    let saving = false;
    let previousFocus = null;

    function renderStep() {
        steps.forEach(function (step, index) {
            step.hidden = index !== currentStep;
        });

        previous.disabled = currentStep === 0 || saving;

        next.disabled = saving;

        next.textContent =
            currentStep === steps.length - 1
                ? "Get started"
                : "Continue";

        progress.style.width =
            ((currentStep + 1) / steps.length * 100) + "%";

        progressBar.setAttribute(
            "aria-valuenow",
            String(currentStep + 1)
        );

        stepNumber.textContent =
            "STEP " + (currentStep + 1) +
            " OF " + steps.length;

        const heading = steps[currentStep].querySelector("h2");

        if (heading) {
            heading.id = "pxe-current-guide-title";

            steps.forEach(function (step, index) {
                if (index !== currentStep) {
                    const other = step.querySelector("h2");

                    if (
                        other &&
                        other.id === "pxe-current-guide-title"
                    ) {
                        other.removeAttribute("id");
                    }
                }
            });

            dialog.setAttribute(
                "aria-labelledby",
                heading.id
            );
        }
    }

    function openGuide() {
        if (dialog.open) {
            return;
        }

        previousFocus = document.activeElement;
        currentStep = 0;
        error.hidden = true;

        renderStep();

        if (typeof dialog.showModal === "function") {
            dialog.showModal();
        } else {
            dialog.setAttribute("open", "");
        }

        next.focus();
    }

    function closeGuide() {
        if (typeof dialog.close === "function") {
            dialog.close();
        } else {
            dialog.removeAttribute("open");
        }

        if (
            previousFocus &&
            typeof previousFocus.focus === "function"
        ) {
            previousFocus.focus();
        }
    }

    function setSaving(value) {
        saving = value;

        previous.disabled = value || currentStep === 0;
        next.disabled = value;
        skip.disabled = value;
        close.disabled = value;
    }

    async function saveOnboarding(action) {
        if (saving) {
            return;
        }

        setSaving(true);
        error.hidden = true;

        const originalLabel = next.textContent;

        next.textContent = "Saving...";

        try {
            const payload = new FormData(form);

            payload.set("action", action);

            const response = await fetch(form.action, {
                method: "POST",
                body: payload,
                credentials: "same-origin",
                headers: {
                    "Accept": "application/json",
                    "X-Requested-With": "XMLHttpRequest"
                }
            });

            if (!response.ok || response.redirected) {
                throw new Error("Unable to save onboarding.");
            }

            const result = await response.json();

            if (!result.success) {
                throw new Error("Unable to save onboarding.");
            }

            dialog.dataset.autoOpen = "false";

            closeGuide();

        } catch (exception) {
            error.textContent =
                "Your progress could not be saved. " +
                "Please try again.";

            error.hidden = false;

        } finally {
            setSaving(false);
            next.textContent = originalLabel;
        }
    }

    document.querySelectorAll(
        "[data-pxe-guide-open]"
    ).forEach(function (button) {
        button.addEventListener("click", openGuide);
    });

    previous.addEventListener("click", function () {
        if (currentStep > 0 && !saving) {
            currentStep -= 1;
            renderStep();
        }
    });

    next.addEventListener("click", function () {
        if (saving) {
            return;
        }

        if (currentStep < steps.length - 1) {
            currentStep += 1;
            renderStep();
        } else {
            saveOnboarding("complete");
        }
    });

    skip.addEventListener("click", function () {
        saveOnboarding("skip");
    });

    close.addEventListener("click", function () {
        if (!saving) {
            closeGuide();
        }
    });

    dialog.addEventListener("cancel", function (event) {
        event.preventDefault();

        if (!saving) {
            closeGuide();
        }
    });

    form.addEventListener("submit", function (event) {
        event.preventDefault();
    });

    const notificationMenus = document.querySelectorAll(
        ".pxe-notifications"
    );

    document.addEventListener("click", function (event) {
        notificationMenus.forEach(function (menu) {
            if (menu.open && !menu.contains(event.target)) {
                menu.open = false;
            }
        });
    });

    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape") {
            notificationMenus.forEach(function (menu) {
                if (menu.open) {
                    menu.open = false;

                    const summary = menu.querySelector("summary");

                    if (summary) {
                        summary.focus();
                    }
                }
            });
        }
    });

    // PATHIMPACT UX10
    // The guide remains available through explicit
    // Getting Started buttons. Do not interrupt navigation
    // by opening the modal automatically.

})();
