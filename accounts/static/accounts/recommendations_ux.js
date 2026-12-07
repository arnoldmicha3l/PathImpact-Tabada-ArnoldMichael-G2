
(function () {

    "use strict";

    function initializeRecommendations() {

        const root = document.querySelector(
            ".ux09-workspace"
        );

        if (!root) return;

        const toolbar = root.querySelector(".ux09-toolbar");
        const search = root.querySelector("#ux09-search");
        const count = root.querySelector("#ux09-count");
        const empty = root.querySelector("#ux09-empty");

        const expand = root.querySelector("#ux09-expand");
        const collapse = root.querySelector("#ux09-collapse");
        const clear = root.querySelector("#ux09-clear");

        if (
            !toolbar || !search || !count || !empty ||
            !expand || !collapse || !clear
        ) return;

        const records = Array.from(
            root.querySelectorAll("[data-review-card]")
        ).map(card => ({

            card: card,

            details: card.querySelector(
                ".ux09-review-details"
            ),

            text: card.textContent
                .replace(/\s+/g, " ")
                .trim()
                .toLowerCase()

        }));

        if (!records.length) return;

        function render() {

            const query = search.value
                .trim()
                .toLowerCase();

            let visible = 0;

            records.forEach(record => {

                const matches =
                    !query || record.text.includes(query);

                record.card.hidden = !matches;

                if (matches) visible++;
            });

            count.textContent =
                visible + " of " + records.length +
                " recommendations shown";

            count.hidden = false;
            empty.hidden = visible !== 0;

            expand.disabled = visible === 0;
            collapse.disabled = visible === 0;
        }

        function setExpanded(expanded) {

            records.forEach(record => {

                if (
                    !record.card.hidden &&
                    record.details
                ) {
                    record.details.open = expanded;
                }
            });
        }

        search.addEventListener("input", render);

        expand.addEventListener("click", () => {
            setExpanded(true);
        });

        collapse.addEventListener("click", () => {
            setExpanded(false);
        });

        clear.addEventListener("click", () => {

            search.value = "";

            render();

            search.focus();
        });

        toolbar.hidden = false;

        render();
    }

    if (document.readyState === "loading") {

        document.addEventListener(
            "DOMContentLoaded",
            initializeRecommendations,
            { once: true }
        );

    } else {

        initializeRecommendations();
    }

})();
