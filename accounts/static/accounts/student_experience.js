(() => {
    "use strict";

    const init = () => {
        const notifications = document.getElementById("pi-notifications");
        const guide = document.getElementById("pi-guide");

        const readStorage = (key, fallback) => {
            try {
                const value = localStorage.getItem(key);
                return value === null ? fallback : JSON.parse(value);
            } catch {
                return fallback;
            }
        };

        const writeStorage = (key, value) => {
            try {
                localStorage.setItem(key, JSON.stringify(value));
            } catch {
                // Browser storage may be unavailable.
            }
        };

        if (notifications && guide) {
            const prefix = "pathimpact.student." +
                notifications.dataset.user + ".";

            const items = Array.from(
                notifications.querySelectorAll("[data-notification]")
            );

            const count = document.getElementById(
                "pi-notification-count"
            );

            let stored = readStorage(prefix + "read", []);
            let read = new Set(Array.isArray(stored) ? stored : []);

            const refresh = () => {
                let unread = 0;

                items.forEach(item => {
                    const isUnread = !read.has(
                        item.dataset.notification
                    );

                    item.dataset.unread = String(isUnread);

                    if (isUnread) unread++;
                });

                count.textContent = String(unread);
                count.hidden = unread === 0;

                writeStorage(prefix + "read", Array.from(read));
            };

            items.forEach(item => {
                item.addEventListener("click", () => {
                    read.add(item.dataset.notification);
                    refresh();
                });
            });

            document.getElementById("pi-read-all")
                .addEventListener("click", () => {
                    items.forEach(item => {
                        read.add(item.dataset.notification);
                    });

                    refresh();
                });

            document.addEventListener("click", event => {
                if (!notifications.contains(event.target)) {
                    notifications.open = false;
                }
            });

            refresh();

            const steps = [
                {
                    title: "Welcome to PathImpact",
                    description:
                        "Understand your academic pathway, evaluate your competencies and identify areas for improvement."
                },
                {
                    title: "Complete your academic profile",
                    description:
                        "Confirm your academic program and year level so that your workspace displays the appropriate curriculum."
                },
                {
                    title: "Explore your academic pathway",
                    description:
                        "Review available subjects and discover how prerequisite relationships connect your academic journey."
                },
                {
                    title: "Take a competency self-assessment",
                    description:
                        "Select an available subject and honestly rate your current understanding of its competencies."
                },
                {
                    title: "Understand your academic results",
                    description:
                        "Explore readiness, priority results, academic visualization and personalized review recommendations."
                }
            ];

            let step = 0;

            const title = document.getElementById("pi-guide-title");
            const description = document.getElementById(
                "pi-guide-description"
            );

            const progress = document.getElementById(
                "pi-guide-progress"
            );

            const number = document.getElementById("pi-guide-number");
            const label = document.getElementById("pi-guide-step");
            const back = document.getElementById("pi-guide-back");
            const next = document.getElementById("pi-guide-next");

            const render = () => {
                title.textContent = steps[step].title;
                description.textContent = steps[step].description;
                number.textContent = String(step + 1);

                label.textContent =
                    "GETTING STARTED - " +
                    (step + 1) + " OF " + steps.length;

                back.disabled = step === 0;

                next.textContent =
                    step === steps.length - 1
                        ? "Finish"
                        : "Continue";

                progress.replaceChildren();

                steps.forEach((_, index) => {
                    const bar = document.createElement("span");

                    if (index <= step) {
                        bar.classList.add("is-active");
                    }

                    progress.appendChild(bar);
                });
            };

            const finish = () => {
                writeStorage(prefix + "guide-completed", true);

                if (guide.open) {
                    guide.close();
                }
            };

            const open = () => {
                notifications.open = false;
                step = 0;
                render();

                if (!guide.open) {
                    guide.showModal();
                }
            };

            back.addEventListener("click", () => {
                step = Math.max(0, step - 1);
                render();
            });

            next.addEventListener("click", () => {
                if (step === steps.length - 1) {
                    finish();
                    return;
                }

                step++;
                render();
            });

            document.getElementById("pi-guide-skip")
                .addEventListener("click", finish);

            document.getElementById("pi-open-guide")
                .addEventListener("click", open);

            guide.addEventListener("cancel", event => {
                event.preventDefault();
                finish();
            });

            if (!readStorage(prefix + "guide-completed", false)) {
                open();
            }
        }

        const overlay = document.createElement("div");

        overlay.className = "pi-loading-overlay";
        overlay.hidden = true;
        overlay.setAttribute("role", "status");
        overlay.setAttribute("aria-live", "polite");

        overlay.innerHTML = `
            <div class="pi-loading-content">
                <div class="pi-loading-spinner"
                     aria-hidden="true"></div>
                <strong>PathImpact</strong>
                <p>Loading your workspace...</p>
            </div>
        `;

        document.body.appendChild(overlay);

        let timer = null;

        const reset = () => {
            window.clearTimeout(timer);
            overlay.hidden = true;
            document.body.removeAttribute("aria-busy");
        };

        const start = message => {
            window.clearTimeout(timer);

            overlay.querySelector("p").textContent = message;

            timer = window.setTimeout(() => {
                overlay.hidden = false;
                document.body.setAttribute("aria-busy", "true");
            }, 150);
        };

        document.addEventListener("submit", event => {
            const form = event.target;

            if (!(form instanceof HTMLFormElement)) return;
            if (event.defaultPrevented) return;
            if (form.target && form.target !== "_self") return;

            const action = new URL(form.action, location.href);

            if (action.origin !== location.origin) return;
            if (/export|download|csv/i.test(action.pathname)) return;

            let message = "Processing your request...";

            if (/login/i.test(action.pathname)) {
                message = "Signing in...";
            } else if (/register/i.test(action.pathname)) {
                message = "Creating your account...";
            } else if (/assessments/i.test(action.pathname)) {
                message = "Saving your assessment and preparing results...";
            } else if (/profile/i.test(action.pathname)) {
                message = "Saving your profile...";
            }

            window.setTimeout(() => {
                if (!event.defaultPrevented) start(message);
            }, 0);
        });

        document.addEventListener("click", event => {
            if (
                event.defaultPrevented ||
                event.button !== 0 ||
                event.ctrlKey ||
                event.metaKey ||
                event.shiftKey ||
                event.altKey
            ) return;

            const link = event.target.closest("a[href]");

            if (!link || link.hasAttribute("download")) return;
            if (link.target && link.target !== "_self") return;

            const url = new URL(link.href, location.href);

            if (url.origin !== location.origin) return;
            if (url.pathname === location.pathname &&
                url.search === location.search) return;

            if (/export|download|csv/i.test(url.pathname)) return;

            window.setTimeout(() => {
                if (!event.defaultPrevented) {
                    start("Loading your workspace...");
                }
            }, 0);
        });

        window.addEventListener("pageshow", reset);
        window.addEventListener("focus", () => {
            if (document.visibilityState === "visible") reset();
        });
    };

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }
})();
