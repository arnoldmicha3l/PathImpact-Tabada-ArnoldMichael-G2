(function () {
    "use strict";

    const mobile = window.matchMedia("(max-width: 800px)");

    let resizeFrame = null;

    function initializeSkipNavigation() {
        const main = document.querySelector("main");

        if (!main) return;

        if (!main.id) {
            main.id = "main";
        }

        main.setAttribute("tabindex", "-1");

        let skip = document.querySelector(
            ".workspace-skip, .pa-skip-link"
        );

        if (!skip) {
            skip = document.createElement("a");
            skip.textContent = "Skip to content";
            document.body.prepend(skip);
        }

        skip.classList.add("pa-skip-link");

        skip.setAttribute("href", "#" + main.id);

        skip.addEventListener("click", function () {
            main.focus({ preventScroll: true });
            main.scrollIntoView({ block: "start" });
        });
    }

    function initializeTables() {
        const tables = document.querySelectorAll(
            "main table"
        );

        tables.forEach(function (table, index) {
            if (table.closest(".pa-table-scroll")) {
                return;
            }

            const parent = table.parentElement;

            if (!parent) return;

            const parentStyle = getComputedStyle(parent);

            let wrapper;

            if (
                parent.children.length === 1 &&
                ["auto", "scroll"].includes(
                    parentStyle.overflowX
                )
            ) {
                wrapper = parent;
            } else {
                wrapper = document.createElement("div");

                parent.insertBefore(wrapper, table);

                wrapper.appendChild(table);
            }

            wrapper.classList.add("pa-table-scroll");

            wrapper.setAttribute("role", "region");

            const caption = table.querySelector("caption");

            const label = caption
                ? caption.textContent.trim()
                : "Data table " + (index + 1);

            wrapper.setAttribute(
                "aria-label",
                label
            );

            table.querySelectorAll("thead th")
                .forEach(function (header) {
                    if (
                        !header.hasAttribute("scope") &&
                        !header.hasAttribute("colspan") &&
                        !header.hasAttribute("rowspan")
                    ) {
                        header.setAttribute("scope", "col");
                    }
                });
        });
    }

    function updateTableOverflow() {
        document.querySelectorAll(".pa-table-scroll")
            .forEach(function (wrapper) {
                const overflow =
                    wrapper.scrollWidth >
                    wrapper.clientWidth + 2;

                wrapper.dataset.paOverflow =
                    String(overflow);

                if (overflow) {
                    wrapper.setAttribute("tabindex", "0");
                } else {
                    wrapper.removeAttribute("tabindex");
                }
            });
    }

    function initializeNavigation() {
        const sidebar = document.getElementById(
            "workspace-sidebar"
        );

        const toggle = document.getElementById(
            "sidebar-toggle"
        );

        if (!sidebar || !toggle) return;

        toggle.setAttribute(
            "aria-controls",
            sidebar.id
        );

        function synchronizeNavigation() {
            const open = sidebar.classList.contains(
                "is-open"
            );

            toggle.setAttribute(
                "aria-expanded",
                String(open)
            );

            if (mobile.matches) {
                sidebar.inert = !open;

                if (open) {
                    sidebar.removeAttribute("aria-hidden");
                } else {
                    sidebar.setAttribute(
                        "aria-hidden",
                        "true"
                    );
                }
            } else {
                sidebar.inert = false;
                sidebar.removeAttribute("aria-hidden");
            }
        }

        const observer = new MutationObserver(
            synchronizeNavigation
        );

        observer.observe(sidebar, {
            attributes: true,
            attributeFilter: ["class"]
        });

        mobile.addEventListener(
            "change",
            synchronizeNavigation
        );

        synchronizeNavigation();

        sidebar.querySelectorAll("a[href]")
            .forEach(function (link) {
                const current = new URL(
                    window.location.href
                );

                const destination = new URL(
                    link.href,
                    window.location.href
                );

                if (
                    destination.origin === current.origin &&
                    destination.pathname === current.pathname
                ) {
                    link.setAttribute(
                        "aria-current",
                        "page"
                    );
                }
            });
    }

    function initializeHeaderPanels() {
        const panels = document.querySelectorAll(
            ".mm-header details"
        );

        panels.forEach(function (panel) {
            const summary = panel.querySelector("summary");

            if (!summary) return;

            Array.from(panel.children)
                .filter(function (element) {
                    return element !== summary &&
                        element.tagName !== "SCRIPT";
                })
                .forEach(function (element) {
                    element.classList.add(
                        "pa-mobile-panel"
                    );
                });

            panel.addEventListener("toggle", function () {
                if (!panel.open) return;

                panels.forEach(function (other) {
                    if (other !== panel) {
                        other.open = false;
                    }
                });
            });
        });

        document.addEventListener(
            "keydown",
            function (event) {
                if (
                    event.key !== "Escape" ||
                    event.defaultPrevented ||
                    document.querySelector("dialog[open]")
                ) {
                    return;
                }

                const openPanel = Array.from(panels)
                    .find(function (panel) {
                        return panel.open;
                    });

                if (!openPanel) return;

                openPanel.open = false;

                const summary = openPanel.querySelector(
                    "summary"
                );

                if (summary) {
                    summary.focus();
                }
            }
        );
    }

    function initializeForms() {
        document.querySelectorAll(
            "input, select, textarea"
        ).forEach(function (field) {
            if (field.type === "hidden") return;

            if (field.required) {
                field.setAttribute(
                    "aria-required",
                    "true"
                );
            }

            if (
                field.classList.contains("is-invalid") ||
                field.getAttribute("aria-invalid") === "true"
            ) {
                field.setAttribute(
                    "aria-invalid",
                    "true"
                );
            }
        });

        document.querySelectorAll(
            "main .errorlist"
        ).forEach(function (errors) {
            if (!errors.hasAttribute("role")) {
                errors.setAttribute("role", "alert");
            }
        });
    }

    function initializeDialogs() {
        document.querySelectorAll("dialog")
            .forEach(function (dialog, index) {
                if (
                    dialog.hasAttribute("aria-label") ||
                    dialog.hasAttribute("aria-labelledby")
                ) {
                    return;
                }

                const heading = dialog.querySelector(
                    "h1, h2, h3"
                );

                if (heading) {
                    if (!heading.id) {
                        heading.id =
                            "pa-dialog-heading-" +
                            (index + 1);
                    }

                    dialog.setAttribute(
                        "aria-labelledby",
                        heading.id
                    );
                } else {
                    dialog.setAttribute(
                        "aria-label",
                        "PathImpact dialog"
                    );
                }
            });
    }

    function initializeMessages() {
        document.querySelectorAll(
            ".auth-messages, .workspace-messages, .mm-messages"
        ).forEach(function (element) {
            if (!element.hasAttribute("aria-live")) {
                element.setAttribute(
                    "aria-live",
                    "polite"
                );
            }
        });
    }

    function initializeAdaptiveLayouts() {
        const selectors = [
            ".pdo-workspace [class*='grid']",
            ".pdo-workspace [class*='metrics']",
            ".pdo-workspace [class*='shortcuts']",
            ".sc-workspace [class*='grid']",
            ".pcm-workspace [class*='grid']",
            "[class*='curriculum'][class*='grid']",
            "[class*='review'][class*='grid']",
            "[class*='readiness'][class*='grid']",
            "[class*='management'][class*='grid']"
        ];

        document.querySelectorAll(
            selectors.join(",")
        ).forEach(function (element) {
            const style = getComputedStyle(element);

            if (style.display !== "grid") return;

            const columns = style.gridTemplateColumns
                .trim()
                .split(/\s+/)
                .filter(Boolean)
                .length;

            if (columns < 2) return;

            element.classList.add("pa-grid-safe");

            element.dataset.paColumns =
                columns > 2 ? "many" : "two";
        });

        const controlSelectors = [
            ".pdo-workspace [class*='actions']",
            ".sc-workspace [class*='filters']",
            ".pcm-workspace [class*='toolbar']",
            "[class*='review'][class*='filters']",
            "[class*='management'][class*='filters']"
        ];

        document.querySelectorAll(
            controlSelectors.join(",")
        ).forEach(function (element) {
            if (
                getComputedStyle(element).display === "flex"
            ) {
                element.classList.add(
                    "pa-wrap-controls"
                );
            }
        });
    }

    function scheduleLayoutUpdate() {
        if (resizeFrame !== null) {
            cancelAnimationFrame(resizeFrame);
        }

        resizeFrame = requestAnimationFrame(function () {
            updateTableOverflow();
            initializeAdaptiveLayouts();
            resizeFrame = null;
        });
    }

    function initialize() {
        initializeSkipNavigation();
        initializeTables();
        initializeNavigation();
        initializeHeaderPanels();
        initializeForms();
        initializeDialogs();
        initializeMessages();
        initializeAdaptiveLayouts();
        updateTableOverflow();

        window.addEventListener(
            "resize",
            scheduleLayoutUpdate,
            { passive: true }
        );

        window.addEventListener(
            "pageshow",
            scheduleLayoutUpdate
        );

        if ("ResizeObserver" in window) {
            const observer = new ResizeObserver(
                scheduleLayoutUpdate
            );

            document.querySelectorAll(
                "main, .pa-table-scroll"
            ).forEach(function (element) {
                observer.observe(element);
            });
        }

        document.documentElement.dataset.paReady =
            "true";
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            initialize,
            { once: true }
        );
    } else {
        initialize();
    }
})();
