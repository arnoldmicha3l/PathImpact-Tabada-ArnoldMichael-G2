
(function () {
    "use strict";

    function initializeAnalyzer() {

        const root = document.querySelector(".ux06-analyzer");
        if (!root) return;

        const toolbar = root.querySelector(".ux06-filter-toolbar");

        const subjects = Array.from(
            root.querySelectorAll(".aw-subject[data-affected]")
        );

        const buttons = Array.from(
            root.querySelectorAll("[data-impact-filter]")
        );

        const count = document.getElementById("ux06-result-count");
        const empty = document.getElementById("ux06-empty");

        if (
            !toolbar || !subjects.length ||
            !buttons.length || !count || !empty
        ) return;

        const affectedCount = subjects.filter(
            subject => subject.dataset.affected === "yes"
        ).length;

        buttons.forEach(button => {

            const affected =
                button.dataset.impactFilter === "affected";

            button.textContent = affected
                ? "Affected subjects (" + affectedCount + ")"
                : "All related subjects (" + subjects.length + ")";
        });

        function render(filter) {

            let visible = 0;

            subjects.forEach(subject => {

                const matches =
                    filter === "all" ||
                    subject.dataset.affected === "yes";

                subject.hidden = !matches;

                if (matches) visible++;
            });

            buttons.forEach(button => {
                button.setAttribute(
                    "aria-pressed",
                    String(button.dataset.impactFilter === filter)
                );
            });

            count.textContent =
                visible + " of " + subjects.length +
                " related subjects shown";

            empty.textContent =
                filter === "affected"
                    ? "No affected subjects were identified from the available ratings and configured impacts. Check any missing information notices."
                    : "No related subjects are available.";

            empty.hidden = visible !== 0;
        }

        buttons.forEach(button => {
            button.addEventListener("click", function () {
                render(button.dataset.impactFilter);
            });
        });

        toolbar.hidden = false;

        render(affectedCount > 0 ? "affected" : "all");
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            initializeAnalyzer,
            { once: true }
        );
    } else {
        initializeAnalyzer();
    }

})();
