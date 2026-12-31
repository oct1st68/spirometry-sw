const gliReviewPrefix = "spirometry-gli-review.";
let gliReviewBatch;
let gliAllowedChoicesByReviewKey = Object.create(null);
let gliObserver = null;
let gliIsEnhancing = false;
let gliSchedulePending = false;

function gliSafeStorage() {
    try {
        return typeof sessionStorage !== "undefined" ? sessionStorage : null;
    } catch {
        return null;
    }
}

function gliReadReviewValues(reviewKey) {
    const store = gliSafeStorage();
    if (!store || !reviewKey) return {};
    try {
        return JSON.parse(store.getItem(gliReviewPrefix + reviewKey) || "{}") || {};
    } catch {
        return {};
    }
}

function gliReadAllowedChoices(host) {
    const map = Object.create(null);
    if (!host?.dataset?.fields) return map;
    try {
        const fields = JSON.parse(host.dataset.fields);
        for (const field of fields) {
            if (field && typeof field.key === "string" && field.key.startsWith("decision-") && Array.isArray(field.choices)) {
                const phase = field.key.slice("decision-".length);
                map[phase] = new Set(field.choices.map(choice => choice[0]));
            }
        }
    } catch {}
    return map;
}

function gliPhaseSignState(values, phase, allowedChoices) {
    const decision = values["decision-" + phase];
    if (!decision) return "pending";
    if (!allowedChoices || !allowedChoices.has(decision)) return "pending";
    if (decision === "confirm") return "confirmed";
    const reason = String(values["override_reason_" + phase] || "").trim();
    return reason ? "override" : "missing-reason";
}

function gliApplySignPill(node, state, labels, phase) {
    if (!node) return;
    const isMissing = state === "missing-reason";
    const baseText = state === "confirmed"
        ? labels.confirmed
        : (state === "override" || isMissing ? labels.override : labels.pending);
    const phasePrefix = phase
        ? (phase === "post" ? labels.post : labels.pre)
        : "";
    const text = phasePrefix
        ? (isMissing ? phasePrefix + ": ! " + baseText : phasePrefix + ": " + baseText)
        : (isMissing ? "! " + baseText : baseText);
    if (node.textContent !== text) {
        node.textContent = text;
    }
    const nextClass = node.className
        .replace(/\bis-(pending|confirmed|override|missing-reason)\b/g, "")
        .trim() + " is-" + state;
    if (node.className !== nextClass) {
        node.className = nextClass;
    }
}

function gliWithObserverPaused(fn) {
    if (gliIsEnhancing) return;
    gliIsEnhancing = true;
    gliObserver?.disconnect?.();
    try {
        fn();
    } finally {
        gliIsEnhancing = false;
        if (gliObserver && document.documentElement) {
            gliObserver.observe(document.documentElement, {
                childList: true,
                subtree: true,
                attributes: true,
                attributeFilter: ["data-fields", "data-review-key"],
            });
        }
    }
}

function gliSyncSignBadges() {
    if (!document.querySelectorAll) return;
    const host = document.querySelector?.(".gli-fields[data-review-key]");
    if (host?.dataset?.reviewKey) {
        const parsed = gliReadAllowedChoices(host);
        if (Object.keys(parsed).length) {
            gliAllowedChoicesByReviewKey[host.dataset.reviewKey] = parsed;
        }
    }
    for (const row of document.querySelectorAll(".patient-row[data-review-key]")) {
        const key = row.dataset.reviewKey;
        const values = gliReadReviewValues(key);
        const allowedByPhase = gliAllowedChoicesByReviewKey[key] || null;
        const labels = {
            pending: row.dataset.labelPending || "Pending",
            confirmed: row.dataset.labelConfirmed || "Confirmed",
            override: row.dataset.labelOverride || "Override",
            pre: row.dataset.labelPre || "Pre",
            post: row.dataset.labelPost || "Post",
        };
        for (const pill of row.querySelectorAll(".patient-sign-pill[data-phase]")) {
            const phase = pill.dataset.phase;
            const allowed = allowedByPhase ? allowedByPhase[phase] : null;
            gliApplySignPill(pill, gliPhaseSignState(values, phase, allowed), labels, phase);
        }
    }
    if (!host) return;
    const key = host.dataset.reviewKey;
    const values = gliReadReviewValues(key);
    const allowedByPhase = gliAllowedChoicesByReviewKey[key] || null;
    const labels = {
        pending: host.dataset.labelPending || "Pending",
        confirmed: host.dataset.labelConfirmed || "Confirmed",
        override: host.dataset.labelOverride || "Override",
        pre: host.dataset.labelPre || "Pre",
        post: host.dataset.labelPost || "Post",
    };
    const doctor = host.closest?.(".gli-doctor");
    if (doctor) {
        for (const badge of doctor.querySelectorAll(".gli-sign-badge[data-phase]")) {
            const phase = badge.dataset.phase;
            const allowed = allowedByPhase ? allowedByPhase[phase] : null;
            gliApplySignPill(badge, gliPhaseSignState(values, phase, allowed), labels, "");
        }
    }
    for (const wrap of host.querySelectorAll(".gli-override-field[data-phase]")) {
        const phase = wrap.dataset.phase;
        const allowed = allowedByPhase ? allowedByPhase[phase] : null;
        const missing = gliPhaseSignState(values, phase, allowed) === "missing-reason";
        const hasClass = Boolean(wrap.classList?.contains?.("is-missing-reason"));
        if (hasClass !== missing) {
            wrap.classList.toggle("is-missing-reason", missing);
        }
    }
}

window.gliSetReviewBatch = batch => {
    if (gliReviewBatch === batch) return;
    gliReviewBatch = batch;
    gliAllowedChoicesByReviewKey = Object.create(null);
    const store = gliSafeStorage();
    if (!store) return;
    try {
        for (const key of Object.keys(store)) {
            if (key.startsWith(gliReviewPrefix) || key.startsWith("_dash_persistence.gli-")) {
                store.removeItem(key);
            }
        }
    } catch {}
    gliWithObserverPaused(gliSyncSignBadges);
};

function gliBuildFields() {
    const host = document.querySelector?.(".gli-fields");
    const key = host?.dataset.reviewKey;
    const fields = host?.dataset.fields;
    if (!fields || key !== window.gliSelectedReview || host.gliFields === fields) return;
    host.gliFields = fields;
    const parsedAllowed = gliReadAllowedChoices(host);
    if (Object.keys(parsedAllowed).length) {
        gliAllowedChoicesByReviewKey[key] = parsedAllowed;
    }
    const storageKey = gliReviewPrefix + key;
    const values = gliReadReviewValues(key);
    const store = gliSafeStorage();
    const element = (tag, text) => {
        const node = document.createElement(tag);
        if (text !== undefined) node.textContent = text;
        return node;
    };
    const warningText = host.dataset.overrideWarning || "";
    const controls = JSON.parse(fields).map(field => {
        const id = "gli-field-" + key + "-" + field.key;
        const group = element(field.choices ? "fieldset" : "div");
        const save = value => {
            if (!host.isConnected || key !== window.gliSelectedReview || host.gliFields !== fields) return;
            values[field.key] = value;
            if (store) {
                try {
                    store.setItem(storageKey, JSON.stringify(values));
                } catch {}
            }
            gliWithObserverPaused(gliSyncSignBadges);
        };
        if (field.choices) {
            group.className = "gli-" + field.key;
            group.append(element("legend", field.label));
            for (const [value, text] of field.choices) {
                const input = element("input");
                input.type = field.kind;
                input.name = id;
                input.value = value;
                input.checked = field.kind === "radio" ? values[field.key] === value
                    : (values[field.key] || []).includes(value);
                input.addEventListener("change", () => save(field.kind === "radio" ? value
                    : Array.from(group.querySelectorAll("input:checked"), item => item.value)));
                const label = element("label");
                label.append(input, document.createTextNode(" " + text));
                group.append(label);
            }
        } else {
            const label = element("label", field.label);
            label.htmlFor = id;
            const input = element(field.kind === "textarea" ? "textarea" : "input");
            input.id = id;
            input.className = "gli-" + field.key;
            if (field.kind === "text") input.type = "text";
            input.autocomplete = "off";
            input.value = values[field.key] || "";
            input.addEventListener("input", () => save(input.value));
            group.append(label, input);
            if (field.key.startsWith("override_reason_")) {
                const phase = field.key.slice("override_reason_".length);
                group.className = "gli-override-field";
                group.dataset.phase = phase;
                if (warningText) {
                    const warning = element("div", warningText);
                    warning.className = "gli-override-warning";
                    warning.setAttribute("role", "alert");
                    group.append(warning);
                }
            }
        }
        return group;
    });
    host.replaceChildren(...controls);
    gliSyncSignBadges();
}

function gliApplyCurveHalos() {
    if (!document.querySelectorAll || typeof document.createElementNS !== "function") return;
    const svgNs = "http://www.w3.org/2000/svg";
    for (const plot of document.querySelectorAll("#charts-section .js-plotly-plot")) {
        const entries = [];
        for (const line of plot.querySelectorAll("g.scatterlayer path.js-line")) {
            const widthMatch = /stroke-width:\s*([0-9.]+)/.exec(line.getAttribute("style") || "");
            const width = widthMatch ? Number(widthMatch[1]) : Number(line.getAttribute("stroke-width") || 0);
            if (!Number.isFinite(width) || width < 1.9) continue;
            const d = line.getAttribute("d");
            if (!d || !line.parentNode) continue;
            entries.push({line, d, width});
        }
        const sig = entries.map(entry => entry.width + ":" + entry.d).join("|");
        const existing = plot.querySelectorAll("path.curve-halo");
        if (plot.dataset?.haloSig === sig && existing.length === entries.length) continue;
        for (const stale of existing) {
            stale.remove();
        }
        for (const {line, d, width} of entries) {
            const isFocused = width >= 3.0;
            const halo = document.createElementNS(svgNs, "path");
            halo.setAttribute("class", "curve-halo");
            halo.setAttribute("d", d);
            halo.setAttribute("fill", "none");
            halo.setAttribute("stroke", "#ffffff");
            halo.setAttribute("stroke-opacity", isFocused ? "0.85" : "0.72");
            halo.setAttribute("stroke-width", String(width + (isFocused ? 2.6 : 1.8)));
            halo.setAttribute("stroke-linecap", "round");
            halo.setAttribute("stroke-linejoin", "round");
            halo.setAttribute("pointer-events", "none");
            line.parentNode.insertBefore(halo, line);
        }
        if (plot.dataset) {
            plot.dataset.haloSig = sig;
        }
    }
}

function gliIsOwnedNode(node) {
    if (!node || !node.classList) return false;
    return node.classList.contains("curve-halo")
        || node.classList.contains("patient-sign-pill")
        || node.classList.contains("gli-sign-badge")
        || node.classList.contains("gli-override-warning");
}

function gliMutationIsRelevant(mutations) {
    if (!Array.isArray(mutations)) return true;
    for (const mutation of mutations) {
        if (mutation.type === "attributes") {
            return true;
        }
        if (mutation.target && gliIsOwnedNode(mutation.target)) {
            continue;
        }
        const nodes = [
            ...Array.from(mutation.addedNodes || []),
            ...Array.from(mutation.removedNodes || []),
        ];
        if (!nodes.length || nodes.some(node => !gliIsOwnedNode(node))) {
            return true;
        }
    }
    return false;
}

function gliRunEnhancements() {
    gliWithObserverPaused(() => {
        gliBuildFields();
        gliSyncSignBadges();
        gliApplyCurveHalos();
    });
}

function gliScheduleEnhance(mutations) {
    if (gliIsEnhancing || !gliMutationIsRelevant(mutations)) return;
    if (gliSchedulePending) return;
    gliSchedulePending = true;
    const flush = () => {
        gliSchedulePending = false;
        gliRunEnhancements();
    };
    if (typeof requestAnimationFrame === "function") {
        requestAnimationFrame(flush);
    } else {
        flush();
    }
}

if (typeof MutationObserver !== "undefined" && document.documentElement) {
    gliObserver = new MutationObserver(gliScheduleEnhance);
    gliObserver.observe(document.documentElement, {
        childList: true, subtree: true, attributes: true, attributeFilter: ["data-fields", "data-review-key"],
    });
}

function gliPrintReady() {
    const selected = window.gliSelectedReview ?? document.getElementById("gli-selection")?.dataset.reviewKey;
    if (!selected || selected !== document.getElementById("gli-review-identity")?.dataset.reviewKey) return false;
    const fields = document.querySelector?.(".gli-fields");
    if (fields && (fields.dataset.reviewKey !== selected || fields.gliFields !== fields.dataset.fields)) return false;
    const chartIds = ["fv-graph", "vt-graph"];
    if (!document.getElementById("svc-card")?.hidden) chartIds.push("svc-graph");
    return chartIds.every(id =>
        document.getElementById(id)?.querySelector(".js-plotly-plot")?.layout?.meta?.reviewKey === selected
    );
}

window.addEventListener("beforeprint", () => {
    const ready = gliPrintReady();
    document.body.toggleAttribute("data-gli-print-blocked", !ready);
    document.getElementById("gli-page-header")?.remove();
    if (!ready) return;
    gliWithObserverPaused(gliApplyCurveHalos);
    const header = document.querySelector(".gli-print-patient")?.textContent || "";
    const escaped = Array.from(header, char => "\\" + char.codePointAt(0).toString(16) + " ").join("");
    const style = document.createElement("style");
    style.id = "gli-page-header";
    style.textContent = '@page { @top-left { content: "' + escaped + '"; font-size: 9.5pt; } }';
    document.head.append(style);
    const output = document.getElementById("gli-print-review");
    if (!output) return;

    const fields = output.parentElement.querySelector(".gli-edit");
    const review = document.createElement("dl");
    function append(label, value) {
        const term = document.createElement("dt");
        term.textContent = label;
        const detail = document.createElement("dd");
        detail.textContent = value || output.dataset.empty;
        review.append(term, detail);
    }
    for (const field of fields.querySelectorAll("fieldset")) {
        const choices = Array.from(field.querySelectorAll("input:checked"), input =>
            input.closest("label").textContent.trim()
        );
        append(field.querySelector("legend").textContent, choices.join(", "));
    }
    for (const label of fields.querySelectorAll("label[for]")) {
        append(label.textContent, document.getElementById(label.htmlFor)?.value);
    }
    output.replaceChildren(review);

    for (const chart of document.querySelectorAll("#charts-section .chart-body")) {
        chart.querySelector(".gli-print-chart")?.remove();
        if (chart.closest(".chart-tile:is(.is-empty, [hidden])")) continue;
        const layers = chart.querySelectorAll(".svg-container > svg.main-svg");
        if (!layers.length) continue;
        const width = Number(layers[0].getAttribute("width"));
        const height = Number(layers[0].getAttribute("height"));
        if (!width || !height) continue;

        const graphic = document.createElementNS("http://www.w3.org/2000/svg", "svg");
        graphic.setAttribute("class", "gli-print-chart");
        graphic.setAttribute("viewBox", `0 0 ${width} ${height}`);
        for (const layer of layers) {
            const copy = layer.cloneNode(true);
            copy.style.position = "static";
            graphic.append(copy);
        }
        chart.append(graphic);
    }
});

window.addEventListener("afterprint", () => {
    document.body.removeAttribute("data-gli-print-blocked");
    document.getElementById("gli-page-header")?.remove();
});

document.addEventListener("click", event => {
    if (event.target.id === "btn-run") {
        const err = document.getElementById("run-error");
        if (err) err.textContent = "";
        return;
    }
    if (event.target.id !== "gli-print") return;
    if (!gliPrintReady()) {
        window.alert?.(event.target.dataset?.wait);
        return;
    }
    window.print();
});

document.addEventListener("click", event => {
    const button = event.target.closest?.(".gli-legend-item");
    if (!button) return;
    const {chart, kind, series} = button.dataset;
    const plot = document.getElementById(chart)?.querySelector(".js-plotly-plot");
    if (!plot || !window.Plotly) return;
    const visible = button.getAttribute("aria-pressed") === "false";
    if (kind === "trace") {
        const indices = plot.data.flatMap((trace, index) => trace.name === series ? [index] : []);
        window.Plotly.restyle(plot, {visible}, indices);
    } else {
        const index = plot.layout.shapes.findIndex(shape => shape.name === series);
        if (index >= 0) window.Plotly.relayout(plot, {[`shapes[${index}].visible`]: visible});
    }
    button.setAttribute("aria-pressed", String(visible));
    if (plot.dataset) delete plot.dataset.haloSig;
    gliWithObserverPaused(gliApplyCurveHalos);
});

document.addEventListener("input", event => {
    if (event.target?.id !== "patient-search") return;
    const query = String(event.target.value || "").trim().toLowerCase();
    for (const row of document.querySelectorAll?.(".patient-row[data-search-text]") || []) {
        const text = String(row.dataset.searchText || "").toLowerCase();
        row.hidden = Boolean(query && !text.includes(query));
    }
});

document.addEventListener("keydown", event => {
    const target = event.target;
    const tag = String(target?.tagName || "").toUpperCase();
    const isEditable = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || Boolean(target?.isContentEditable);
    if (event.key === "Escape" && target?.id === "patient-search") {
        target.value = "";
        target.dispatchEvent?.(new Event("input", {bubbles: true}));
        target.blur?.();
        return;
    }
    if ((event.key === "Enter" || event.key === " ") && target?.classList?.contains?.("trial-row")) {
        event.preventDefault?.();
        target.click?.();
        return;
    }
    if (isEditable || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.key === "[") {
        const prev = document.getElementById("btn-prev-patient");
        if (prev && !prev.disabled) {
            event.preventDefault?.();
            prev.click?.();
        }
    } else if (event.key === "]") {
        const next = document.getElementById("btn-next-patient");
        if (next && !next.disabled) {
            event.preventDefault?.();
            next.click?.();
        }
    } else if (event.key === "/") {
        const search = document.getElementById("patient-search");
        if (search) {
            event.preventDefault?.();
            search.focus?.();
        }
    } else if (event.key === "g") {
        const gli = document.getElementById("gli-panel");
        gli?.scrollIntoView?.({behavior: "smooth", block: "start"});
    }
});
