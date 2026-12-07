(function () {
    "use strict";

    function initialize() {

        const root = document.querySelector(".pathway-workspace");
        if (!root) return;

        const links = Array.from(
            root.querySelectorAll(".pathway-year-link")
        );

        const panels = Array.from(
            root.querySelectorAll(".pathway-year-panel")
        );

        const search = document.getElementById("pathway-search");
        const clear = document.getElementById("pathway-clear");
        const count = document.getElementById("pathway-result-count");
        const empty = document.getElementById("pathway-no-results");

        const semesterNav = root.querySelector(
            ".ux14-semester-navigation"
        );

        const pagination = root.querySelector(".ux14-pagination");

        const prev = document.getElementById("ux14-prev");
        const next = document.getElementById("ux14-next");
        const pageLabel = document.getElementById("ux14-page-label");

        if (
            !panels.length || !links.length ||
            !search || !clear || !count || !empty ||
            !semesterNav || !pagination ||
            !prev || !next || !pageLabel
        ) return;

        const semesterButtons = Array.from(
            semesterNav.querySelectorAll("[data-semester-filter]")
        );

        const directory = new Map(
            panels.map(panel => [
                panel.id,
                Array.from(
                    panel.querySelectorAll("tbody tr")
                ).map(row => ({
                    row,
                    semester: row.dataset.semester || "0",
                    text: row.textContent
                        .replace(/\s+/g, " ")
                        .trim()
                        .toLowerCase()
                }))
            ])
        );

        const current = "year-" + root.dataset.currentYear;
        const hash = window.location.hash.slice(1);

        let year = directory.has(hash)
            ? hash
            : directory.has(current)
                ? current
                : panels[0].id;

        let semester = "1";
        let page = 1;

        const PAGE_SIZE = 6;

        function chooseDefaultSemester() {

            const entries = directory.get(year) || [];

            const available = new Set(
                entries.map(entry => entry.semester)
            );

            semester = ["1", "2", "3", "0"]
                .find(value => available.has(value)) || "all";
        }

        function render() {

            const query = search.value.trim().toLowerCase();

            const entries = directory.get(year) || [];

            const available = new Set(
                entries.map(entry => entry.semester)
            );

            const matches = entries.filter(entry => {

                const semesterMatch =
                    semester === "all" ||
                    entry.semester === semester;

                const searchMatch =
                    !query || entry.text.includes(query);

                return semesterMatch && searchMatch;
            });

            const pages = Math.max(
                1,
                Math.ceil(matches.length / PAGE_SIZE)
            );

            page = Math.max(1, Math.min(page, pages));

            const visible = new Set(
                matches.slice(
                    (page - 1) * PAGE_SIZE,
                    page * PAGE_SIZE
                ).map(entry => entry.row)
            );

            panels.forEach(panel => {

                panel.hidden = panel.id !== year;

                (directory.get(panel.id) || []).forEach(entry => {
                    entry.row.hidden = !visible.has(entry.row);
                });
            });

            links.forEach(link => {

                const active =
                    link.getAttribute("href") === "#" + year;

                if (active) {
                    link.setAttribute("aria-current", "true");
                } else {
                    link.removeAttribute("aria-current");
                }
            });

            semesterButtons.forEach(button => {

                const value = button.dataset.semesterFilter;

                button.hidden =
                    value !== "all" && !available.has(value);

                button.setAttribute(
                    "aria-pressed",
                    String(value === semester)
                );
            });

            const first = matches.length
                ? (page - 1) * PAGE_SIZE + 1
                : 0;

            const last = Math.min(
                page * PAGE_SIZE,
                matches.length
            );

            count.textContent =
                "Showing " + first + "-" + last +
                " of " + matches.length + " subjects";

            count.hidden = false;

            empty.hidden = matches.length !== 0;

            empty.textContent =
                "No subjects match the selected filters.";

            pagination.hidden = pages <= 1;

            pageLabel.textContent =
                "Page " + page + " of " + pages;

            prev.disabled = page <= 1;
            next.disabled = page >= pages;
        }

        links.forEach(link => {

            link.addEventListener("click", event => {

                const target =
                    link.getAttribute("href").slice(1);

                if (!directory.has(target)) return;

                event.preventDefault();

                year = target;
                page = 1;
                search.value = "";

                chooseDefaultSemester();
                render();
            });
        });

        semesterButtons.forEach(button => {

            button.addEventListener("click", () => {

                semester = button.dataset.semesterFilter;
                page = 1;

                render();
            });
        });

        search.addEventListener("input", () => {
            page = 1;
            render();
        });

        clear.addEventListener("click", () => {
            search.value = "";
            page = 1;
            render();
            search.focus();
        });

        prev.addEventListener("click", () => {
            page--;
            render();
        });

        next.addEventListener("click", () => {
            page++;
            render();
        });

        window.addEventListener("hashchange", () => {

            const target = window.location.hash.slice(1);

            if (!directory.has(target)) return;

            year = target;
            page = 1;
            search.value = "";

            chooseDefaultSemester();
            render();
        });

        const filterBar = root.querySelector(".pathway-filter-bar");

        if (filterBar) filterBar.hidden = false;

        semesterNav.hidden = false;

        chooseDefaultSemester();
        render();

        initializeRelationships(root);
    }

    function initializeRelationships(root) {

        const details = root.querySelector(".ux14-prerequisites");

        if (!details) return;

        const list = details.querySelector(
            ".pathway-relationship-list"
        );

        root.querySelectorAll('a[href="#prerequisites"]')
            .forEach(link => {

                link.addEventListener("click", () => {
                    details.open = true;
                });
            });

        if (!list) return;

        const entries = Array.from(
            list.querySelectorAll(".pathway-relationship-row")
        ).map(row => ({
            row,
            text: row.textContent
                .replace(/\s+/g, " ")
                .toLowerCase()
        }));

        const controls = document.createElement("div");

        controls.className = "ux14-relationship-controls";

        const search = document.createElement("input");

        search.type = "search";
        search.placeholder = "Find a prerequisite or subject...";
        search.setAttribute("aria-label", "Search subject connections");

        controls.append(search);
        list.before(controls);

        const nav = document.createElement("nav");

        nav.className = "ux14-pagination";

        nav.setAttribute(
            "aria-label",
            "Subject connection pages"
        );

        const prev = document.createElement("button");
        const next = document.createElement("button");
        const label = document.createElement("span");

        prev.type = "button";
        next.type = "button";

        prev.textContent = "Previous";
        next.textContent = "Next";

        label.setAttribute("aria-live", "polite");

        nav.append(prev, label, next);
        list.after(nav);

        let page = 1;
        const size = 4;

        function render() {

            const query = search.value.trim().toLowerCase();

            const matches = entries.filter(
                entry => entry.text.includes(query)
            );

            const pages = Math.max(
                1,
                Math.ceil(matches.length / size)
            );

            page = Math.max(1, Math.min(page, pages));

            const visible = new Set(
                matches.slice(
                    (page - 1) * size,
                    page * size
                ).map(entry => entry.row)
            );

            entries.forEach(entry => {
                entry.row.hidden = !visible.has(entry.row);
            });

            label.textContent = matches.length
                ? "Page " + page + " of " + pages +
                    " | " + matches.length + " connections"
                : "No matching connections";

            prev.disabled = page <= 1;
            next.disabled = page >= pages;
        }

        search.addEventListener("input", () => {
            page = 1;
            render();
        });

        prev.addEventListener("click", () => {
            page--;
            render();
        });

        next.addEventListener("click", () => {
            page++;
            render();
        });

        render();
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
