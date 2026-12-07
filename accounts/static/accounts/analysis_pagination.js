(function () {
    "use strict";

    function paginate(selector, containerSelector, size, paired) {
        const rows = Array.from(document.querySelectorAll(selector));
        if (rows.length <= size) return;

        const container = rows[0].closest(containerSelector);
        if (!container) return;

        const records = rows.filter(row => container.contains(row))
            .map(row => ({
                row,
                detail: paired &&
                    row.nextElementSibling &&
                    row.nextElementSibling.hasAttribute(
                        "data-readiness-detail"
                    )
                    ? row.nextElementSibling : null
            }));

        let page = 1;

        const navigation = document.createElement("nav");
        navigation.className = "ux15e-pagination";
        navigation.setAttribute("aria-label", "Result pagination");

        const status = document.createElement("span");
        status.setAttribute("role", "status");

        const controls = document.createElement("div");
        controls.className = "ux15e-pagination-controls";

        const previous = document.createElement("button");
        previous.type = "button";
        previous.textContent = "Previous";

        const position = document.createElement("span");

        const next = document.createElement("button");
        next.type = "button";
        next.textContent = "Next";

        controls.append(previous, position, next);
        navigation.append(status, controls);
        container.insertAdjacentElement("afterend", navigation);

        function render() {
            const filtered = records.filter(({row}) =>
                !row.hidden &&
                row.style.display !== "none" &&
                !row.classList.contains("is-hidden")
            );

            const total = filtered.length;
            const pages = Math.max(1, Math.ceil(total / size));

            page = Math.max(1, Math.min(page, pages));

            const start = (page - 1) * size;
            const end = Math.min(start + size, total);
            const visible = new Set(filtered.slice(start, end));

            records.forEach(record => {
                const hide = !visible.has(record);

                record.row.toggleAttribute(
                    "data-ux15e-page-hidden", hide
                );

                if (record.detail) {
                    record.detail.toggleAttribute(
                        "data-ux15e-page-hidden", hide
                    );
                }
            });

            status.textContent = total
                ? `Showing ${start + 1}-${end} of ${total} records`
                : "No matching records";

            position.textContent = `${page} / ${pages}`;
            previous.disabled = page <= 1;
            next.disabled = page >= pages;
            navigation.hidden = total <= size;
        }

        previous.addEventListener("click", () => {
            page--;
            render();
        });

        next.addEventListener("click", () => {
            page++;
            render();
        });

        const observer = new MutationObserver(() => {
            page = 1;
            render();
        });

        records.forEach(({row}) => {
            observer.observe(row, {
                attributes: true,
                attributeFilter: ["hidden", "style", "class"]
            });
        });

        window.addEventListener("pageshow", render);
        render();
    }

    function initialize() {
        paginate(
            ".ux06-analyzer .aw-subject[data-affected]",
            ".aw-subject-grid",
            6,
            false
        );

        paginate(
            "[data-review-card]",
            ".aw-recommendations",
            6,
            false
        );

        paginate(
            "[data-readiness-record]",
            ".pcr-table-wrap",
            8,
            true
        );

        paginate(
            "[data-ux15e-progress-record]",
            ".pcr-table-wrap",
            8,
            false
        );

        paginate(
            "[data-ux15e-assessment-readiness]",
            ".aw-table-wrap",
            8,
            false
        );
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            initialize,
            {once: true}
        );
    } else {
        initialize();
    }
})();
