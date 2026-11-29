(() => {
    "use strict";

    function initializeCatalog() {

        const catalog = document.querySelector(
            "[data-subject-catalog]"
        );

        if (!catalog) return;

        const search = catalog.querySelector(
            "[data-catalog-search]"
        );

        const year = catalog.querySelector(
            "[data-catalog-year]"
        );

        const semester = catalog.querySelector(
            "[data-catalog-semester]"
        );

        const reset = catalog.querySelector(
            "[data-catalog-reset]"
        );

        const counter = catalog.querySelector(
            "[data-visible-count]"
        );

        const empty = catalog.querySelector(
            "[data-catalog-empty]"
        );

        const rows = Array.from(
            catalog.querySelectorAll(
                "[data-catalog-row]"
            )
        );

        function filterSubjects() {

            const query = search.value
                .trim()
                .toLowerCase();

            const selectedYear = year.value;
            const selectedSemester = semester.value;

            let visible = 0;

            rows.forEach((row) => {

                const text = (
                    row.dataset.search || ""
                ).toLowerCase();

                const matchesSearch =
                    !query || text.includes(query);

                const matchesYear =
                    !selectedYear ||
                    row.dataset.year === selectedYear;

                const matchesSemester =
                    !selectedSemester ||
                    row.dataset.semester === selectedSemester;

                const matches =
                    matchesSearch &&
                    matchesYear &&
                    matchesSemester;

                row.hidden = !matches;

                if (matches) visible += 1;
            });

            counter.textContent =
                `${visible} of ${rows.length} subjects`;

            empty.hidden =
                visible !== 0 || rows.length === 0;
        }

        search.addEventListener(
            "input",
            filterSubjects
        );

        year.addEventListener(
            "change",
            filterSubjects
        );

        semester.addEventListener(
            "change",
            filterSubjects
        );

        reset.addEventListener("click", () => {
            search.value = "";
            year.value = "";
            semester.value = "";
            filterSubjects();
            search.focus();
        });

        filterSubjects();
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            initializeCatalog
        );
    } else {
        initializeCatalog();
    }
})();
