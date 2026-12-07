
(function () {
    "use strict";

    function initializeReadiness() {

        const root = document.querySelector(".ux07-enhanced");
        if (!root) return;

        const toolbar = root.querySelector(
            ".ux07-readiness-toolbar"
        );

        const search = root.querySelector(
            "#ux07-subject-search"
        );

        const filter = root.querySelector(
            "#ux07-readiness-filter"
        );

        const clear = root.querySelector(
            "#ux07-clear-filter"
        );

        const count = root.querySelector(
            "#ux07-visible-count"
        );

        const empty = root.querySelector(
            "#ux07-filter-empty"
        );

        if (
            !toolbar || !search || !filter ||
            !clear || !count || !empty
        ) return;

        const records = Array.from(
            root.querySelectorAll("[data-readiness-record]")
        ).map(row => {

            const next = row.nextElementSibling;

            const detail = next &&
                next.hasAttribute("data-readiness-detail")
                ? next
                : null;

            return {
                row: row,
                detail: detail,
                affected: row.dataset.affected === "yes",
                missing: row.dataset.missing === "yes",
                text: row.cells[0].textContent
                    .replace(/\s+/g, " ")
                    .trim()
                    .toLowerCase()
            };
        });

        if (!records.length) return;

        function render() {

            const query = search.value.trim().toLowerCase();
            const selected = filter.value;

            let visible = 0;

            records.forEach(record => {

                const matchesText =
                    !query || record.text.includes(query);

                const matchesStatus =
                    selected === "all" ||
                    (selected === "affected" && record.affected) ||
                    (selected === "missing" && record.missing) ||
                    (selected === "clear" &&
                        !record.affected && !record.missing);

                const matches =
                    matchesText && matchesStatus;

                record.row.hidden = !matches;

                if (record.detail) {
                    record.detail.hidden = !matches;
                }

                if (matches) visible++;
            });

            count.textContent =
                visible + " of " + records.length +
                " related subjects shown";

            count.hidden = false;
            empty.hidden = visible !== 0;
        }

        search.addEventListener("input", render);
        filter.addEventListener("change", render);

        clear.addEventListener("click", function () {
            search.value = "";
            filter.value = "all";
            render();
            search.focus();
        });

        toolbar.hidden = false;

        render();
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            initializeReadiness,
            { once: true }
        );
    } else {
        initializeReadiness();
    }

})();
