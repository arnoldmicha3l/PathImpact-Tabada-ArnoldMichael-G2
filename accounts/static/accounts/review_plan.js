(function () {
    "use strict";

    const root = document.getElementById("prp-workspace");

    if (!root) return;

    const search = document.getElementById("prp-search");
    const priority = document.getElementById("prp-priority");
    const source = document.getElementById("prp-source");
    const target = document.getElementById("prp-target");
    const clear = document.getElementById("prp-clear");
    const exportButton = document.getElementById("prp-export");
    const count = document.getElementById("prp-visible-count");
    const empty = document.getElementById("prp-no-results");

    if (
        !search ||
        !priority ||
        !source ||
        !target ||
        !clear ||
        !exportButton ||
        !count ||
        !empty
    ) {
        return;
    }

    const tasks = Array.from(
        root.querySelectorAll(".prp-task")
    );

    function normalize(value) {
        return String(value || "")
            .trim()
            .toLowerCase();
    }

    function matches(task) {

        const query = normalize(search.value);

        const searchable = normalize([
            task.dataset.sourceCode,
            task.dataset.sourceName,
            task.dataset.competency,
            task.textContent
        ].join(" "));

        const targetIds = (
            task.dataset.targets || ""
        ).trim().split(/\s+/);

        return (
            (!query || searchable.includes(query)) &&
            (
                priority.value === "all" ||
                task.dataset.priority === priority.value
            ) &&
            (
                source.value === "all" ||
                task.dataset.source === source.value
            ) &&
            (
                target.value === "all" ||
                targetIds.includes(target.value)
            )
        );
    }

    function applyFilters() {

        let visible = 0;

        for (const task of tasks) {

            const show = matches(task);

            task.hidden = !show;

            if (show) visible += 1;
        }

        count.textContent =
            `${visible} of ${tasks.length} review tasks`;

        empty.hidden = visible !== 0;

        exportButton.disabled = visible === 0;
    }

    function clearFilters() {

        search.value = "";
        priority.value = "all";
        source.value = "all";
        target.value = "all";

        applyFilters();
    }

    function csvCell(value) {

        let text = String(value ?? "");

        if (
            /^[\s\u0000-\u001f]*[=+\-@]/.test(text) ||
            /^[\t\r\n]/.test(text)
        ) {
            text = "'" + text;
        }

        return '"' + text.replace(/"/g, '""') + '"';
    }

    function exportCsv() {

        const visible = tasks.filter(
            task => !task.hidden
        );

        if (!visible.length) return;

        const rows = [
            [
                "Overall Rank",
                "Priority",
                "Priority Score",
                "Source Subject Code",
                "Source Subject",
                "Competency",
                "Self Rating",
                "Affected Subjects"
            ]
        ];

        for (const task of visible) {

            const affected = Array.from(
                task.querySelectorAll(".prp-target")
            ).map(item => {
                return (
                    item.dataset.targetCode +
                    " - " +
                    item.dataset.targetName
                );
            }).join("; ");

            rows.push([
                task.dataset.rank,
                task.dataset.priorityLabel,
                task.dataset.score,
                task.dataset.sourceCode,
                task.dataset.sourceName,
                task.dataset.competency,
                task.dataset.rating,
                affected
            ]);
        }

        const csv = rows.map(
            row => row.map(csvCell).join(",")
        ).join("\r\n");

        const blob = new Blob(
            ["\uFEFF", csv],
            {
                type: "text/csv;charset=utf-8;"
            }
        );

        const url = URL.createObjectURL(blob);

        const link = document.createElement("a");

        const date = new Date();

        const year = date.getFullYear();

        const month = String(
            date.getMonth() + 1
        ).padStart(2, "0");

        const day = String(
            date.getDate()
        ).padStart(2, "0");

        link.href = url;

        link.download =
            `PathImpact_Review_Plan_${year}-${month}-${day}.csv`;

        document.body.appendChild(link);

        link.click();

        link.remove();

        window.setTimeout(() => {
            URL.revokeObjectURL(url);
        }, 1000);
    }

    search.addEventListener(
        "input",
        applyFilters
    );

    for (const filter of [
        priority,
        source,
        target
    ]) {
        filter.addEventListener(
            "change",
            applyFilters
        );
    }

    clear.addEventListener(
        "click",
        clearFilters
    );

    exportButton.addEventListener(
        "click",
        exportCsv
    );

    applyFilters();

})();
