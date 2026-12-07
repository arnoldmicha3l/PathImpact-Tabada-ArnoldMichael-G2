(function () {
    "use strict";

    function initializePagination(root, rowSelector, tableSelector) {
        if (!root) return;

        const rows = Array.from(root.querySelectorAll(rowSelector));
        const table = root.querySelector(tableSelector);

        if (!table || !rows.length) return;

        const pageSize = 8;
        let currentPage = 1;

        const navigation = document.createElement("nav");
        navigation.className = "ux15d-pagination";
        navigation.setAttribute("aria-label", "Record pagination");

        const status = document.createElement("span");
        status.setAttribute("role", "status");

        const controls = document.createElement("div");
        controls.className = "ux15d-pagination-controls";

        const previous = document.createElement("button");
        previous.type = "button";
        previous.textContent = "Previous";

        const position = document.createElement("span");

        const next = document.createElement("button");
        next.type = "button";
        next.textContent = "Next";

        controls.append(previous, position, next);
        navigation.append(status, controls);
        table.insertAdjacentElement("afterend", navigation);

        function render() {
            const filtered = rows.filter(row =>
                !row.hidden &&
                row.style.display !== "none" &&
                !row.classList.contains("is-hidden")
            );

            const total = filtered.length;
            const pages = Math.max(1, Math.ceil(total / pageSize));

            currentPage = Math.max(1, Math.min(currentPage, pages));

            const start = (currentPage - 1) * pageSize;
            const end = Math.min(start + pageSize, total);
            const visible = new Set(filtered.slice(start, end));

            rows.forEach(row => {
                row.toggleAttribute(
                    "data-ux15d-page-hidden",
                    !visible.has(row)
                );
            });

            status.textContent = total
                ? `Showing ${start + 1}-${end} of ${total} records`
                : "No matching records";

            position.textContent = `${currentPage} / ${pages}`;

            previous.disabled = currentPage <= 1;
            next.disabled = currentPage >= pages;

            navigation.hidden = total === 0;
        }

        previous.addEventListener("click", () => {
            currentPage--;
            render();
        });

        next.addEventListener("click", () => {
            currentPage++;
            render();
        });

        const observer = new MutationObserver(() => {
            currentPage = 1;
            render();
        });

        rows.forEach(row => {
            observer.observe(row, {
                attributes: true,
                attributeFilter: ["hidden", "style", "class"]
            });
        });

        root.addEventListener("input", event => {
            if (event.target.matches("input, select")) {
                currentPage = 1;
                requestAnimationFrame(render);
            }
        });

        root.addEventListener("change", event => {
            if (event.target.matches("input, select")) {
                currentPage = 1;
                requestAnimationFrame(render);
            }
        });

        window.addEventListener("pageshow", render);

        render();
    }

    function initialize() {
        initializePagination(
            document.querySelector(".sc-workspace"),
            "[data-catalog-row]",
            ".sc-table-wrap"
        );

        initializePagination(
            document.querySelector(".ux05-history"),
            "[data-assessment-record]",
            ".pa-table-scroll"
        );
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded", initialize, { once: true }
        );
    } else {
        initialize();
    }
})();
