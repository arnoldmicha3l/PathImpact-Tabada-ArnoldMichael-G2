(function () {
    "use strict";

    // PATHIMPACT UX08

    const root = document.getElementById("pcm-workspace");
    const payload = document.getElementById("pcm-map-data");

    if (!root || !payload) return;

    let data;

    try {
        data = JSON.parse(payload.textContent);
    } catch (error) {
        console.error("Curriculum map data is invalid.", error);
        return;
    }

    const $ = id => document.getElementById(id);

    const viewport = $("pcm-viewport");
    const canvas = $("pcm-canvas");
    const sizer = $("pcm-sizer");
    const columns = $("pcm-columns");
    const connections = $("pcm-connections");
    const detail = $("pcm-detail-content");


    const search = $("pcm-search");

    $("pcm-visible-count").setAttribute(
        "role",
        "status"
    );

    const yearFilter = $("pcm-year");
    const semesterFilter = $("pcm-semester");
    const kindFilter = $("pcm-kind");

    const nodes = new Map(
        data.nodes.map(node => [node.id, node])
    );


    const rendered = new Map();

    const searchableNodes = new Map(
        data.nodes.map(node => [
            node.id,
            [
                node.code,
                node.name,
                node.group || "",
                ...node.competencies.map(item => item.name)
            ].join(" ").toLowerCase()
        ])
    );

    let searchTimer = null;
    let geometryFrame = null;


    const yearNames = {
        1: "First year",
        2: "Second year",
        3: "Third year",
        4: "Fourth year",
        0: "Unclassified"
    };

    const semesterNames = {
        1: "First semester",
        2: "Second semester",
        3: "Summer",
        0: "Unclassified semester"
    };

    const kindNames = {
        required: "Required subject",
        curriculum_subject: "Curriculum subject",
        elective_slot: "Elective slot",
        elective_alternative: "Elective alternative"
    };

    // PATHIMPACT UX14EF

    let mode = "overview";

    // PATHIMPACT UX14G1

    const pageSize = 6;
    let currentPage = 1;
    let totalPages = 1;
    let previousFilters = "";

    const preferredYear = Number(data.current_year);

    const defaultYear = data.nodes.some(
        node => node.year === preferredYear
    )
        ? String(preferredYear)
        : String(data.nodes[0]?.year ?? 1);

    function defaultSemester(year) {
        const available = [1, 2, 3, 0].find(
            semester => data.nodes.some(
                node => String(node.year) === year &&
                        node.semester === semester
            )
        );

        return String(available ?? 1);
    }

    yearFilter.value = defaultYear;
    semesterFilter.value = defaultSemester(defaultYear);

    const yearButtons = [
        ...root.querySelectorAll("[data-pcm-year]")
    ];

    const semesterButtons = [
        ...root.querySelectorAll("[data-pcm-semester]")
    ];

    function syncQuickNavigation() {
        const browsing = mode === "overview";
        const searching = Boolean(search.value.trim());

        $("pcm-quick-navigation").hidden = !browsing;

        for (const button of yearButtons) {
            const year = button.dataset.pcmYear;

            button.hidden = !data.nodes.some(
                node => String(node.year) === year
            );

            button.setAttribute(
                "aria-pressed",
                String(!searching && yearFilter.value === year)
            );
        }

        for (const button of semesterButtons) {
            const semester = button.dataset.pcmSemester;

            button.hidden = !data.nodes.some(
                node => String(node.semester) === semester &&
                    (
                        yearFilter.value === "all" ||
                        String(node.year) === yearFilter.value
                    )
            );

            button.setAttribute(
                "aria-pressed",
                String(
                    !searching &&
                    semesterFilter.value === semester
                )
            );
        }
    }

    function updatePagination(count) {
        const browsing = mode === "overview";

        $("pcm-pagination").hidden =
            !browsing || count === 0;

        $("pcm-page-prev").disabled =
            currentPage <= 1;

        $("pcm-page-next").disabled =
            currentPage >= totalPages;

        $("pcm-page-number").textContent =
            `${currentPage} / ${totalPages}`;

        const first = count
            ? (currentPage - 1) * pageSize + 1
            : 0;

        const last = Math.min(
            currentPage * pageSize,
            count
        );

        $("pcm-page-summary").textContent =
            `Showing ${first}-${last} of ${count} subjects`;
    }


    const overviewButton = $("pcm-overview-mode");
    const dependencyButton = $("pcm-dependency-mode");
    const fullscreenButton = $("pcm-fullscreen");

    const modeDescription = $("pcm-mode-description");
    const mapHelp = $("pcm-map-help");
    const zoomControls = $("pcm-zoom-controls");

    let selectedId = null;
    let zoom = 1;
    let visibleNodes = [];
    let drag = null;

    function element(tag, className, text) {
        const item = document.createElement(tag);

        if (className) item.className = className;

        if (text !== undefined && text !== null) {
            item.textContent = String(text);
        }

        return item;
    }

    function matchesFilters(node) {
        const query = search.value.trim().toLowerCase();


        const searchable = searchableNodes.get(node.id) || "";


        const regular = [
            "required",
            "curriculum_subject"
        ].includes(node.kind);

        return (
            (!query || searchable.includes(query)) &&
            (
                query || yearFilter.value === "all" ||
                String(node.year) === yearFilter.value
            ) &&
            (
                query || semesterFilter.value === "all" ||
                String(node.semester) === semesterFilter.value
            ) &&
            (
                kindFilter.value === "all" ||
                node.kind === kindFilter.value ||
                (kindFilter.value === "regular" && regular)
            )
        );
    }

    function createNode(node) {
        const button = element("button", "pcm-node");

        button.type = "button";
        button.dataset.subjectId = node.id;
        button.setAttribute("aria-pressed", "false");

        if (node.kind.startsWith("elective_")) {
            button.classList.add("is-elective");
        }

        if (node.assessed) {
            button.classList.add("is-assessed");
        }

        button.append(
            element("span", "pcm-node-code", node.code),
            element("span", "pcm-node-name", node.name)
        );

        const meta = [];

        if (node.units !== null) {
            meta.push(`${node.units} units`);
        }

        meta.push(`${node.competency_count} competencies`);

        if (node.assessed) {
            meta.push("Assessed");
        } else if (!node.assessable) {
            meta.push("Assessment unavailable");
        }

        if (node.kind === "elective_alternative") {
            meta.push("Elective option");
        }

        button.append(
            element("span", "pcm-node-meta", meta.join(" | "))
        );

        button.addEventListener("click", () => {
            selectNode(node.id);
        });

        rendered.set(node.id, button);

        return button;
    }

    function updateSize() {

        if (mode === "overview") {
            sizer.style.width = "";
            sizer.style.height = "";
            canvas.style.transform = "";
            connections.replaceChildren();
            return;
        }

        const width = canvas.offsetWidth;
        const height = canvas.offsetHeight;

        sizer.style.width = `${width * zoom}px`;
        sizer.style.height = `${height * zoom}px`;

        canvas.style.transform = `scale(${zoom})`;

        connections.setAttribute("width", width);
        connections.setAttribute("height", height);
        connections.setAttribute(
            "viewBox",
            `0 0 ${width} ${height}`
        );

        connections.style.width = `${width}px`;
        connections.style.height = `${height}px`;
    }

    function drawConnections() {
        connections.replaceChildren();

        if (mode !== "dependency" || !selectedId) return;

        const ns = "http://www.w3.org/2000/svg";
        const defs = document.createElementNS(ns, "defs");

        function marker(id, color) {
            const item = document.createElementNS(ns, "marker");

            item.setAttribute("id", id);
            item.setAttribute("viewBox", "0 0 10 10");
            item.setAttribute("refX", "9");
            item.setAttribute("refY", "5");
            item.setAttribute("markerWidth", "6");
            item.setAttribute("markerHeight", "6");
            item.setAttribute("orient", "auto");

            const arrow = document.createElementNS(ns, "path");

            arrow.setAttribute("d", "M 0 0 L 10 5 L 0 10 z");
            arrow.setAttribute("fill", color);

            item.append(arrow);
            defs.append(item);
        }

        marker("pcm-arrow", "#bcb4c1");
        marker("pcm-arrow-active", "#781d36");

        connections.append(defs);

        const origin = canvas.getBoundingClientRect();

        for (const edge of data.edges) {

            if (
                edge.source !== selectedId &&
                edge.target !== selectedId
            ) continue;

            const source = rendered.get(edge.source);
            const target = rendered.get(edge.target);

            if (!source || !target) continue;

            const a = source.getBoundingClientRect();
            const b = target.getBoundingClientRect();

            const sameColumn = Math.abs(a.left - b.left) < 5;
            const backwards = b.left < a.left && !sameColumn;

            const x1 = (
                (backwards ? a.left : a.right) - origin.left
            ) / zoom;

            const y1 = (
                a.top + a.height / 2 - origin.top
            ) / zoom;

            const x2 = (
                (sameColumn || backwards ? b.right : b.left) -
                origin.left
            ) / zoom;

            const y2 = (
                b.top + b.height / 2 - origin.top
            ) / zoom;

            const bend = sameColumn
                ? x1 + 22
                : (x1 + x2) / 2;

            const path = document.createElementNS(ns, "path");

            path.setAttribute(
                "d",
                `M ${x1} ${y1} C ${bend} ${y1}, ${bend} ${y2}, ${x2} ${y2}`
            );

            path.setAttribute("class", "pcm-edge");

            const active = (
                selectedId === edge.source ||
                selectedId === edge.target
            );

            if (active) {
                path.classList.add("is-active");
            } else if (selectedId) {
                path.classList.add("is-dimmed");
            }

            path.setAttribute(
                "marker-end",
                active
                    ? "url(#pcm-arrow-active)"
                    : "url(#pcm-arrow)"
            );

            connections.append(path);
        }
    }

    function refreshGeometry() {
        if (!visibleNodes.length) return;

        updateSize();
        drawConnections();
    }


    function scheduleGeometry() {

        if (geometryFrame !== null) return;

        geometryFrame = window.requestAnimationFrame(() => {
            geometryFrame = null;
            refreshGeometry();
        });
    }

    function updateHighlights() {

        const selected = nodes.get(selectedId);

        for (const [id, button] of rendered) {
            const active = id === selectedId;

            const prerequisite = Boolean(
                selected && selected.prerequisites.includes(id)
            );

            const successor = Boolean(
                selected && selected.successors.includes(id)
            );

            button.classList.toggle("is-selected", active);

            button.classList.toggle(
                "is-prerequisite",
                prerequisite
            );

            button.classList.toggle(
                "is-successor",
                successor
            );

            button.classList.toggle(
                "is-dimmed",
                Boolean(
                    mode === "dependency" &&
                    selected &&
                    !active &&
                    !prerequisite &&
                    !successor
                )
            );

            button.setAttribute("aria-pressed", String(active));
        }

        drawConnections();
    }

    function syncMode() {

        const dependency = mode === "dependency";

        root.classList.toggle(
            "pcm-overview-mode",
            !dependency
        );

        root.classList.toggle(
            "pcm-dependency-mode",
            dependency
        );

        overviewButton.setAttribute(
            "aria-pressed",
            String(!dependency)
        );

        dependencyButton.setAttribute(
            "aria-pressed",
            String(dependency)
        );

        zoomControls.hidden = !dependency;

        modeDescription.textContent = dependency
            ? "Explore the subjects required before and after your selected subject."
            : "Browse subjects by year and semester. Select a subject to explore its connections.";

        mapHelp.textContent = dependency
            ? "Arrows show configured prerequisite relationships. Select another subject to continue exploring."
            : "Select any subject to open its dependency explorer and assessment details.";
    }

    function setMode(nextMode) {

        mode = nextMode;
        zoom = 1;

        if (mode === "overview" && !search.value.trim()) {
            const selected = nodes.get(selectedId);

            if (selected) {
                yearFilter.value = String(selected.year);
                semesterFilter.value = String(selected.semester);
            } else if (yearFilter.value === "all") {
                yearFilter.value = defaultYear;
                semesterFilter.value = defaultSemester(defaultYear);
            }
        }

        $("pcm-zoom-value").textContent = "100%";

        viewport.scrollLeft = 0;
        viewport.scrollTop = 0;

        if (mode === "dependency" && !selectedId) {

            const first = data.nodes.find(matchesFilters);

            if (first) {
                selectedId = first.id;
            }
        }

        renderDetails(nodes.get(selectedId) || null);
        renderMap();
    }

    function renderDependencyColumn(title, ids, emptyText) {

        const column = element(
            "section",
            "pcm-column pcm-dependency-column"
        );

        column.append(
            element("h3", "pcm-column-heading", title)
        );

        const records = [...new Set(ids)]
            .map(id => nodes.get(id))
            .filter(Boolean);

        if (!records.length) {
            column.append(
                element("p", "pcm-dependency-empty", emptyText)
            );
        }

        for (const node of records) {
            column.append(createNode(node));
        }

        columns.append(column);
    }

    function renderMap() {

        syncMode();

        rendered.clear();
        columns.replaceChildren();

        const matches = data.nodes.filter(matchesFilters);

        const filterKey = JSON.stringify([
            mode,
            search.value.trim(),
            yearFilter.value,
            semesterFilter.value,
            kindFilter.value
        ]);

        if (filterKey !== previousFilters) {
            currentPage = 1;
            previousFilters = filterKey;
        }

        totalPages = Math.max(
            1,
            Math.ceil(matches.length / pageSize)
        );

        currentPage = Math.min(
            currentPage,
            totalPages
        );

        syncQuickNavigation();
        updatePagination(matches.length);

        if (mode === "dependency") {

            if (
                !selectedId ||
                !matches.some(node => node.id === selectedId)
            ) {
                selectedId = matches.length
                    ? matches[0].id
                    : null;

                renderDetails(
                    nodes.get(selectedId) || null
                );
            }

            const selected = nodes.get(selectedId);

            if (selected) {

                const incoming = selected.prerequisites
                    .filter(id => id !== selected.id);

                const outgoing = selected.successors
                    .filter(id => id !== selected.id);

                const related = new Set([
                    ...incoming,
                    selected.id,
                    ...outgoing
                ]);

                visibleNodes = data.nodes.filter(
                    node => related.has(node.id)
                );

                renderDependencyColumn(
                    "Prerequisites",
                    incoming,
                    "No prerequisites configured."
                );

                renderDependencyColumn(
                    "Selected subject",
                    [selected.id],
                    ""
                );

                renderDependencyColumn(
                    "Succeeding subjects",
                    outgoing,
                    "No succeeding subjects configured."
                );

            } else {
                visibleNodes = [];
            }

        } else {

            visibleNodes = matches.slice(
                (currentPage - 1) * pageSize,
                currentPage * pageSize
            );

            if (
                selectedId &&
                !matches.some(node => node.id === selectedId)
            ) {
                selectedId = null;
                renderDetails(null);
            }

            for (const year of [1, 2, 3, 4, 0]) {

                const subjects = visibleNodes.filter(
                    node => node.year === year
                );

                if (!subjects.length) continue;

                const column = element(
                    "section",
                    "pcm-column"
                );

                column.append(
                    element(
                        "h3",
                        "pcm-column-heading",
                        yearNames[year]
                    )
                );

                for (const semester of [1, 2, 3, 0]) {

                    const records = subjects.filter(
                        node => node.semester === semester
                    );

                    if (!records.length) continue;

                    column.append(
                        element(
                            "h4",
                            "pcm-semester-heading",
                            semesterNames[semester]
                        )
                    );

                    const group = element(
                        "div",
                        "pcm-semester-grid"
                    );

                    for (const node of records) {
                        group.append(createNode(node));
                    }

                    column.append(group);
                }

                columns.append(column);
            }
        }

        $("pcm-visible-count").textContent =
            mode === "dependency"
                ? `${visibleNodes.length} subjects in this view`
                : `${matches.length} matching subjects / ${data.nodes.length} total`;

        $("pcm-no-results").hidden =
            visibleNodes.length !== 0;

        viewport.hidden =
            visibleNodes.length === 0;

        if (visibleNodes.length) {
            updateSize();
            updateHighlights();
        } else {
            connections.replaceChildren();
        }
    }


    function collapsibleSection(title, expanded = false) {

        const container = element(
            "details",
            "pcm-detail-section pcm-collapsible"
        );

        container.open = expanded;

        container.append(
            element("summary", "", title)
        );

        detail.append(container);

        return container;
    }

    function section(title) {

        const item = element("section", "pcm-detail-section");

        item.append(element("h4", "", title));
        detail.append(item);

        return item;
    }

    function navigateToNode(id) {

        selectNode(id);

        const target = rendered.get(id);

        if (!target) return;

        target.focus({preventScroll: true});

        const a = target.getBoundingClientRect();
        const b = viewport.getBoundingClientRect();

        viewport.scrollLeft += a.left - b.left - 30;
        viewport.scrollTop += a.top - b.top - 30;
    }


    function relatedSubjects(title, ids) {

        const container = collapsibleSection(
            `${title} (${ids.length})`,
            true
        );


        if (!ids.length) {
            container.append(
                element("p", "", "None configured.")
            );
            return;
        }

        for (const id of ids) {
            const node = nodes.get(id);

            if (!node) continue;

            const button = element(
                "button",
                "pcm-related-button",
                `${node.code} - ${node.name}`
            );

            button.type = "button";

            button.addEventListener("click", () => {
                navigateToNode(id);
            });

            container.append(button);
        }
    }

    function renderDetails(node) {
        detail.replaceChildren();

        detail.append(
            element(
                "span",
                "pcm-eyebrow",
                node ? node.code : "Subject details"
            )
        );

        if (!node) {
            detail.append(
                element("h3", "", "Select a subject"),
                element(
                    "p",
                    "",
                    "Choose a subject to see what you need to learn, its prerequisites and future subjects."
                )
            );
            return;
        }

        detail.append(
            element("h3", "", node.name),
            element(
                "p",
                "",
                `${yearNames[node.year]} | ${semesterNames[node.semester]}`
            ),
            element(
                "p",
                "",
                `${node.units === null ? "Units not specified" : node.units + " units"} | ${kindNames[node.kind] || "Subject"}`
            )
        );

        if (node.group) {
            detail.append(
                element("p", "", `Elective group: ${node.group}`)
            );
        }

        if (node.year_requirement) {
            section("Academic year requirement").append(
                element("p", "", node.year_requirement)
            );
        }

        section("Assessment status").append(
            element(
                "p",
                "",
                node.assessed
                    ? "A completed assessment is recorded."
                    : "No completed assessment recorded."
            )
        );

        if (node.readiness) {
            const readiness = section(
                "Selected assessment readiness"
            );

            readiness.append(
                element("p", "", node.readiness.level)
            );

            if (
                node.readiness.score !== null &&
                Number.isFinite(Number(node.readiness.score))
            ) {
                readiness.append(
                    element(
                        "p",
                        "",
                        `Readiness score: ${Number(node.readiness.score).toFixed(2)} / 5`
                    )
                );
            }
        }

        relatedSubjects(
            "Prerequisite subjects",
            node.prerequisites
        );

        relatedSubjects(
            "Succeeding subjects",
            node.successors
        );

        if (node.alternatives.length) {

            const alternatives = collapsibleSection(
                `Elective alternatives (${node.alternatives.length})`
            );


            for (const item of node.alternatives) {
                const alternative = data.nodes.find(
                    candidate => candidate.code === item.code
                );

                if (!alternative) {
                    alternatives.append(
                        element(
                            "p",
                            "",
                            `${item.code} - ${item.name}`
                        )
                    );
                    continue;
                }

                const button = element(
                    "button",
                    "pcm-related-button",
                    `${item.code} - ${item.name}`
                );

                button.type = "button";

                button.addEventListener("click", () => {
                    navigateToNode(alternative.id);
                });

                alternatives.append(button);
            }
        }


        const competencies = collapsibleSection(
            `Topics covered (${node.competency_count})`
        );


        if (!node.competencies.length) {
            competencies.append(
                element("p", "", "No competencies configured.")
            );
        }

        for (const competency of node.competencies) {
            const item = element("div", "pcm-competency");

            item.append(
                element("strong", "", competency.name),
                element("p", "", competency.description)
            );

            competencies.append(item);
        }

        if (node.assessable && node.assessment_url) {
            const link = element(
                "a",
                "pcm-button pcm-assessment-link",
                node.assessed
                    ? "Start another assessment"
                    : "Start self-assessment"
            );

            link.href = node.assessment_url;

            const firstSection = detail.querySelector(
                ".pcm-detail-section"
            );

            if (firstSection) {
                detail.insertBefore(link, firstSection);
            } else {
                detail.append(link);
            }


        } else {
            section("Assessment availability").append(
                element(
                    "p",
                    "",
                    "An eligible academic profile and configured competencies are required."
                )
            );
        }

        const clear = element(
            "button",
            "pcm-button",
            "Clear selection"
        );

        clear.type = "button";
        clear.style.marginTop = "12px";

        clear.addEventListener("click", () => {
            selectedId = null;
            setMode("overview");
        });

        detail.append(clear);
    }

    function selectNode(id) {

        const node = nodes.get(id);

        if (!node) return;

        if (!matchesFilters(node)) {
            window.clearTimeout(searchTimer);
            searchTimer = null;

            search.value = "";
            yearFilter.value = "all";
            semesterFilter.value = "all";
            kindFilter.value = "all";
        }

        selectedId = id;
        mode = "dependency";

        renderDetails(node);
        renderMap();

        const target = rendered.get(id);

        if (target) {
            target.focus({preventScroll: true});
        }
    }


    function clearFilters() {

        window.clearTimeout(searchTimer);
        searchTimer = null;

        search.value = "";
        yearFilter.value = defaultYear;
        semesterFilter.value = defaultSemester(defaultYear);
        kindFilter.value = "all";

        selectedId = null;
        mode = "overview";
        currentPage = 1;

        renderDetails(null);
        renderMap();
    }

    function setZoom(value) {
        const oldZoom = zoom;

        const centerX = (
            viewport.scrollLeft + viewport.clientWidth / 2
        ) / oldZoom;

        const centerY = (
            viewport.scrollTop + viewport.clientHeight / 2
        ) / oldZoom;

        zoom = Math.min(1.6, Math.max(0.5, value));

        $("pcm-zoom-value").textContent =
            `${Math.round(zoom * 100)}%`;

        refreshGeometry();

        viewport.scrollLeft =
            centerX * zoom - viewport.clientWidth / 2;

        viewport.scrollTop =
            centerY * zoom - viewport.clientHeight / 2;
    }


    function renderImmediately() {

        window.clearTimeout(searchTimer);
        searchTimer = null;

        renderMap();
    }

    search.addEventListener("input", () => {

        window.clearTimeout(searchTimer);

        searchTimer = window.setTimeout(
            renderImmediately,
            120
        );
    });

    search.addEventListener("keydown", event => {

        if (event.key === "Enter") {
            event.preventDefault();
            renderImmediately();
        }
    });


    for (const filter of [
        yearFilter,
        semesterFilter,
        kindFilter
    ]) {
        filter.addEventListener("change", renderImmediately);
    }

    for (const button of yearButtons) {
        button.addEventListener("click", () => {
            search.value = "";
            yearFilter.value = button.dataset.pcmYear;
            semesterFilter.value = defaultSemester(
                yearFilter.value
            );

            selectedId = null;
            currentPage = 1;
            renderImmediately();
        });
    }

    for (const button of semesterButtons) {
        button.addEventListener("click", () => {
            search.value = "";
            semesterFilter.value = button.dataset.pcmSemester;

            selectedId = null;
            currentPage = 1;
            renderImmediately();
        });
    }

    $("pcm-page-prev").addEventListener("click", () => {
        if (currentPage > 1) {
            currentPage -= 1;
            renderMap();
        }
    });

    $("pcm-page-next").addEventListener("click", () => {
        if (currentPage < totalPages) {
            currentPage += 1;
            renderMap();
        }
    });

    $("pcm-clear").addEventListener("click", clearFilters);

    $("pcm-zoom-in").addEventListener(
        "click",
        () => setZoom(zoom + 0.1)
    );

    $("pcm-zoom-out").addEventListener(
        "click",
        () => setZoom(zoom - 0.1)
    );

    $("pcm-reset").addEventListener("click", () => {
        selectedId = null;
        mode = "overview";
        zoom = 1;

        $("pcm-zoom-value").textContent = "100%";

        renderDetails(null);
        clearFilters();

        viewport.scrollLeft = 0;
        viewport.scrollTop = 0;
    });

    viewport.addEventListener("pointerdown", event => {
        if (
            event.pointerType !== "mouse" ||
            event.button !== 0 ||
            event.target.closest("button, a, input, select")
        ) {
            return;
        }

        drag = {
            id: event.pointerId,
            x: event.clientX,
            y: event.clientY,
            left: viewport.scrollLeft,
            top: viewport.scrollTop
        };

        viewport.setPointerCapture(event.pointerId);
        viewport.classList.add("is-dragging");
    });

    viewport.addEventListener("pointermove", event => {
        if (!drag || drag.id !== event.pointerId) return;

        viewport.scrollLeft =
            drag.left - (event.clientX - drag.x);

        viewport.scrollTop =
            drag.top - (event.clientY - drag.y);
    });

    function stopDragging() {
        drag = null;
        viewport.classList.remove("is-dragging");
    }

    viewport.addEventListener("pointerup", stopDragging);
    viewport.addEventListener("pointercancel", stopDragging);
    viewport.addEventListener("lostpointercapture", stopDragging);

    window.addEventListener("resize", scheduleGeometry);

    if (document.fonts && document.fonts.ready) {
        document.fonts.ready.then(scheduleGeometry);
    }

    overviewButton.addEventListener(
        "click",
        () => setMode("overview")
    );

    dependencyButton.addEventListener(
        "click",
        () => setMode("dependency")
    );

    $("pcm-explorer-navigation").hidden = false;
    modeDescription.hidden = false;

    if (
        document.fullscreenEnabled &&
        typeof root.requestFullscreen === "function"
    ) {

        fullscreenButton.hidden = false;

        fullscreenButton.addEventListener(
            "click",
            async () => {
                try {
                    if (document.fullscreenElement === root) {
                        await document.exitFullscreen();
                    } else {
                        await root.requestFullscreen();
                    }
                } catch (error) {
                    console.warn("Fullscreen unavailable.", error);
                    fullscreenButton.textContent =
                        "Fullscreen unavailable";
                }
            }
        );

        document.addEventListener(
            "fullscreenchange",
            () => {

                fullscreenButton.textContent =
                    document.fullscreenElement === root
                        ? "Exit fullscreen"
                        : "Fullscreen";

                scheduleGeometry();
            }
        );
    }

    renderMap();
})();
