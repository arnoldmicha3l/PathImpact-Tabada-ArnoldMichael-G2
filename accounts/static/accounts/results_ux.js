
(function () {
    "use strict";

    function initializeResults() {

        const root = document.querySelector(".ux05-results");
        if (!root) return;

        const toolbar = root.querySelector(".ux05-topic-toolbar");
        const topics = Array.from(
            root.querySelectorAll(".pr-competency[data-rating]")
        );

        const buttons = Array.from(
            root.querySelectorAll("[data-topic-filter]")
        );

        const status = document.getElementById("ux05-topic-count");
        const empty = document.getElementById("ux05-topic-empty");

        if (!toolbar || !topics.length || !status || !empty) return;

        const reviewCount = topics.filter(
            topic => Number(topic.dataset.rating) <= 3
        ).length;

        const strongCount = topics.filter(
            topic => Number(topic.dataset.rating) >= 4
        ).length;

        document.getElementById("ux05-review-count").textContent =
            "(" + reviewCount + ")";

        document.getElementById("ux05-strong-count").textContent =
            "(" + strongCount + ")";

        function render(filter) {

            let visible = 0;

            topics.forEach(topic => {

                const rating = Number(topic.dataset.rating);

                const matches =
                    filter === "all" ||
                    (filter === "review" && rating <= 3) ||
                    (filter === "strong" && rating >= 4);

                topic.hidden = !matches;

                if (matches) visible++;
            });

            buttons.forEach(button => {
                button.setAttribute(
                    "aria-pressed",
                    String(button.dataset.topicFilter === filter)
                );
            });

            status.textContent =
                visible + " of " + topics.length + " topics shown";

            empty.hidden = visible !== 0;
        }

        buttons.forEach(button => {
            button.addEventListener("click", function () {
                render(button.dataset.topicFilter);
            });
        });

        toolbar.hidden = false;
        render("all");
    }

    function initializeHistory() {

        const root = document.querySelector(".ux05-history");
        if (!root) return;

        const toolbar = root.querySelector(".ux05-history-toolbar");

        const search = document.getElementById("ux05-history-search");
        const statusFilter = document.getElementById("ux05-history-status");
        const clear = document.getElementById("ux05-history-clear");
        const count = document.getElementById("ux05-history-count");
        const empty = document.getElementById("ux05-history-empty");

        if (
            !toolbar || !search || !statusFilter ||
            !clear || !count || !empty
        ) return;

        const records = Array.from(
            root.querySelectorAll("[data-assessment-record]")
        ).map(row => ({
            row: row,
            text: row.cells[0].textContent
                .replace(/\s+/g, " ")
                .trim()
                .toLowerCase()
        }));

        function render() {

            const query = search.value.trim().toLowerCase();
            const selected = statusFilter.value;

            let visible = 0;

            records.forEach(record => {

                const matchesText =
                    !query || record.text.includes(query);

                const matchesStatus =
                    selected === "all" ||
                    record.row.dataset.status === selected;

                const matches = matchesText && matchesStatus;

                record.row.hidden = !matches;

                if (matches) visible++;
            });

            count.textContent =
                visible + " of " + records.length + " assessments shown";

            count.hidden = false;
            empty.hidden = visible !== 0;
        }

        search.addEventListener("input", render);
        statusFilter.addEventListener("change", render);

        clear.addEventListener("click", function () {
            search.value = "";
            statusFilter.value = "all";
            render();
            search.focus();
        });

        toolbar.hidden = false;
        render();
    }

    function initialize() {
        initializeResults();
        initializeHistory();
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
