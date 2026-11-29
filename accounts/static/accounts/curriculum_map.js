(function () {
    "use strict";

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
    const yearFilter = $("pcm-year");
    const semesterFilter = $("pcm-semester");
    const kindFilter = $("pcm-kind");

    const nodes = new Map(
        data.nodes.map(node => [node.id, node])
    );

    const rendered = new Map();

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

        const searchable = [
            node.code,
            node.name,
            node.group || "",
            ...node.competencies.map(item => item.name)
        ].join(" ").toLowerCase();

        const regular = [
            "required",
            "curriculum_subject"
        ].includes(node.kind);

        return (
            (!query || searchable.includes(query)) &&
            (
                yearFilter.value === "all" ||
                String(node.year) === yearFilter.value
            ) &&
            (
                semesterFilter.value === "all" ||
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

    function renderMap() {
        rendered.clear();
        columns.replaceChildren();

        visibleNodes = data.nodes.filter(matchesFilters);

        if (
            selectedId &&
            !visibleNodes.some(node => node.id === selectedId)
        ) {
            selectedId = null;
            renderDetails(null);
        }

        for (const year of [1, 2, 3, 4, 0]) {
            const subjects = visibleNodes.filter(
                node => node.year === year
            );

            if (!subjects.length) continue;

            const column = element("section", "pcm-column");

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

                for (const node of records) {
                    column.append(createNode(node));
                }
            }

            columns.append(column);
        }

        $("pcm-visible-count").textContent =
            `${visibleNodes.length} of ${data.nodes.length} subjects`;

        $("pcm-no-results").hidden = visibleNodes.length !== 0;
        viewport.hidden = visibleNodes.length === 0;

        if (visibleNodes.length) {
            refreshGeometry();
            updateHighlights();
        }
    }

    function section(title) {
        const item = element("section", "pcm-detail-section");

        item.append(element("h4", "", title));
        detail.append(item);

        return item;
    }

    function navigateToNode(id) {
        if (!rendered.has(id)) {
            clearFilters();
        }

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
        const container = section(title);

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
                    "Choose a subject to view its competencies and academic connections."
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
            const alternatives = section("Elective alternatives");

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

        const competencies = section(
            `Competencies (${node.competency_count})`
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
            detail.append(link);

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
            renderDetails(null);
            updateHighlights();
        });

        detail.append(clear);
    }

    function selectNode(id) {
        const node = nodes.get(id);

        if (!node) return;

        selectedId = id;

        renderDetails(node);
        updateHighlights();
    }

    function clearFilters() {
        search.value = "";
        yearFilter.value = "all";
        semesterFilter.value = "all";
        kindFilter.value = "all";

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

    search.addEventListener("input", renderMap);

    for (const filter of [
        yearFilter,
        semesterFilter,
        kindFilter
    ]) {
        filter.addEventListener("change", renderMap);
    }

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

    window.addEventListener("resize", refreshGeometry);

    if (document.fonts && document.fonts.ready) {
        document.fonts.ready.then(refreshGeometry);
    }

    renderMap();
})();
