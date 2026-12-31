import time
from uuid import uuid4

from dash import ALL, Input, Output, State, callback, clientside_callback, ctx, html, no_update

import spirometry_qc as qc
from spirometry_qc.gli import compare_phase, compare_report

from .components import (
    build_checklist_counter, build_checks_panel, build_error_list, build_filter_bar,
    build_grade_card, build_hero, build_hero_kpis, build_lang_switch, build_metrics_row,
    build_metrics_table,
    build_mobile_nav_tabs, build_nav_tabs, build_patient_list, build_reviewed_count,
    build_sticky_status, build_trial_options,
)
from .figures import build_figure, build_svc_figure, has_svc_data, resolve_ref_phase
from .gli_panel import build_gli_panel, build_gli_ref_controls, build_plot_legend
from .i18n import normalize_lang, recommendation_text, tr
from .selection import (
    filter_patient_indices, focused_trial_index, nav_button_states, parse_err_key,
    step_patient, visible_indices,
)
from .theme import DEFAULT_OFFSET, STATUS_FAIL


def _triggered_value():
    if not ctx.triggered:
        return None
    return ctx.triggered[0].get("value")


def _get_report(store, pidx):
    if store is None or pidx is None or not isinstance(pidx, int):
        return None
    if pidx < 0 or pidx >= len(store):
        return None
    return store[pidx]


@callback(
    Output("lang-store", "data"),
    Input({"type": "lang-btn", "lang": ALL}, "n_clicks"),
    State("lang-store", "data"),
    prevent_initial_call=True,
)
def switch_language(_, current_lang):
    tid = ctx.triggered_id
    if not isinstance(tid, dict) or tid.get("type") != "lang-btn":
        return no_update
    if not _triggered_value():
        return no_update
    target = normalize_lang(tid.get("lang"))
    if target == normalize_lang(current_lang):
        return no_update
    return target


@callback(
    Output("active-tab", "data"),
    Output("scroll-target", "data", allow_duplicate=True),
    Input({"type": "nav-tab", "target": ALL}, "n_clicks"),
    Input({"type": "mobile-nav-tab", "target": ALL}, "n_clicks"),
    Input("btn-jump-trials", "n_clicks"),
    prevent_initial_call=True,
)
def handle_nav_click(_desktop, _mobile, _jump):
    tid = ctx.triggered_id
    if not _triggered_value():
        return no_update, no_update
    if tid == "btn-jump-trials":
        return "trials-section", {"target": "trials-section", "ts": time.time_ns()}
    if isinstance(tid, dict) and tid.get("type") in ("nav-tab", "mobile-nav-tab"):
        target = tid.get("target")
        if target:
            return target, {"target": target, "ts": time.time_ns()}
    return no_update, no_update


@callback(
    Output("nav-tabs", "children"),
    Output("mobile-nav", "children"),
    Output("lang-switch", "children"),
    Output("brand-name", "children"),
    Output("btn-prev-patient", "children"),
    Output("btn-next-patient", "children"),
    Output("raw-input", "placeholder"),
    Output("raw-input", "title"),
    Output("btn-run", "children"),
    Output("curves-title", "children"),
    Output("curves-subtitle", "children"),
    Output("trial-dd-label", "children"),
    Output("trial-dd", "labels"),
    Output("offset-label", "children"),
    Output("btn-reset-view", "children"),
    Output("svc-title", "children"),
    Output("fv-title", "children"),
    Output("vt-title", "children"),
    Output("checklist-title", "children"),
    Output("checklist-subtitle", "children"),
    Output("checklist-issues-heading", "children"),
    Output("checklist-trials-heading", "children"),
    Output("trials-title", "children"),
    Output("trials-subtitle", "children"),
    Output("patients-title", "children"),
    Output("patients-subtitle", "children"),
    Output("patient-search", "placeholder"),
    Output("patient-search-label", "children"),
    Output("kbd-hints", "children"),
    Input("lang-store", "data"),
    Input("active-tab", "data"),
)
def sync_chrome_labels(lang, active_tab):
    lang = normalize_lang(lang)
    return (
        build_nav_tabs(active_tab, lang),
        build_mobile_nav_tabs(active_tab, lang),
        build_lang_switch(lang),
        tr("brand_name", lang),
        tr("btn_prev_patient", lang),
        tr("btn_next_patient", lang),
        tr("raw_placeholder", lang),
        tr("raw_title", lang),
        tr("btn_run", lang),
        tr("curves_title", lang),
        tr("curves_subtitle", lang),
        tr("trial_label", lang),
        {
            "search": tr("dd_search", lang),
            "clear_search": tr("dd_clear", lang),
            "no_options_found": tr("dd_empty", lang),
        },
        tr("offset_label", lang),
        tr("btn_reset_view", lang),
        tr("svc_title", lang),
        tr("fv_title", lang),
        tr("vt_title", lang),
        tr("checklist_title", lang),
        tr("checklist_subtitle", lang),
        tr("checklist_issues_heading", lang),
        tr("checklist_trials_heading", lang),
        tr("trials_title", lang),
        tr("trials_subtitle", lang),
        tr("patients_title", lang),
        tr("patients_subtitle", lang),
        tr("patient_search_placeholder", lang),
        tr("patient_search_aria", lang),
        [
            html.Span(tr("kbd_hint_nav", lang), className="kbd-chip"),
            html.Span(tr("kbd_hint_search", lang), className="kbd-chip"),
            html.Span(tr("kbd_hint_gli", lang), className="kbd-chip"),
        ],
    )


@callback(
    Output("qc-store", "data"),
    Output("run-error-store", "data"),
    Output("raw-open", "data"),
    Output("qc-filter", "data"),
    Output("reviewed-store", "data"),
    Output("selected-patient", "data"),
    Input("btn-run", "n_clicks"),
    State("raw-input", "value"),
    prevent_initial_call=True,
)
def run_qc(_, raw):
    if not raw or not raw.strip():
        return None, {"key": "err_empty_raw", "params": {}}, True, "ALL", [], None
    try:
        reports = qc.run_all_patients(raw)
    except Exception as exc:
        return None, {"key": "err_parse_raw", "params": {"error": str(exc)}}, True, "ALL", [], None
    if not reports:
        return None, {"key": "err_no_patients", "params": {}}, True, "ALL", [], None
    review_batch = uuid4().hex
    return [{**report, "_review_batch": review_batch} for report in reports], None, False, "ALL", [], 0


@callback(
    Output("run-error", "children"),
    Input("run-error-store", "data"),
    Input("lang-store", "data"),
)
def render_run_error(error_state, lang="vi"):
    if not error_state:
        return ""
    key = error_state.get("key")
    params = error_state.get("params") or {}
    return tr(key, normalize_lang(lang), **params)


@callback(
    Output("raw-open", "data", allow_duplicate=True),
    Input("btn-toggle-raw", "n_clicks"),
    State("raw-open", "data"),
    prevent_initial_call=True,
)
def toggle_raw(n_clicks, is_open):
    if not n_clicks:
        return no_update
    return not bool(is_open)


@callback(
    Output("raw-panel", "className"),
    Output("btn-toggle-raw", "children"),
    Input("raw-open", "data"),
    Input("lang-store", "data"),
)
def sync_raw_visibility(is_open, lang="vi"):
    lang = normalize_lang(lang)
    if is_open:
        return "raw-panel", tr("btn_hide_data", lang)
    return "raw-panel is-collapsed", tr("btn_load_data", lang)


@callback(
    Output("qc-filter", "data", allow_duplicate=True),
    Input({"type": "filter-btn", "status": ALL}, "n_clicks"),
    Input({"type": "hero-filter-btn", "status": ALL}, "n_clicks"),
    State("qc-filter", "data"),
    prevent_initial_call=True,
)
def update_filter(_bar, _hero, current="ALL"):
    if isinstance(_hero, str):
        current = _hero
    tid = ctx.triggered_id
    if not isinstance(tid, dict):
        return no_update
    if not _triggered_value():
        return no_update
    if tid.get("type") == "filter-btn":
        return tid["status"]
    if tid.get("type") == "hero-filter-btn":
        status = tid["status"]
        return "ALL" if current == status else status
    return no_update


@callback(
    Output("reviewed-store", "data", allow_duplicate=True),
    Input({"type": "review-toggle", "index": ALL}, "n_clicks"),
    State("reviewed-store", "data"),
    State("qc-store", "data"),
    prevent_initial_call=True,
)
def toggle_reviewed(_, reviewed, store):
    tid = ctx.triggered_id
    if not isinstance(tid, dict) or tid.get("type") != "review-toggle":
        return no_update
    if not _triggered_value():
        return no_update
    if not store:
        return no_update
    idx = int(tid["index"])
    if idx < 0 or idx >= len(store):
        return no_update
    current = set(reviewed or [])
    if idx in current:
        current.remove(idx)
    else:
        current.add(idx)
    return sorted(current)


@callback(
    Output("selected-patient", "data", allow_duplicate=True),
    Input({"type": "patient-item", "index": ALL}, "n_clicks"),
    Input("btn-prev-patient", "n_clicks"),
    Input("btn-next-patient", "n_clicks"),
    Input("qc-filter", "data"),
    State("selected-patient", "data"),
    State("qc-store", "data"),
    prevent_initial_call=True,
)
def navigate_patient(_items, _prev, _next, status_filter, current, store):
    tid = ctx.triggered_id
    filtered = filter_patient_indices(store, status_filter)
    if tid == "btn-prev-patient":
        if not _triggered_value():
            return no_update
        return step_patient(current, filtered, -1)
    if tid == "btn-next-patient":
        if not _triggered_value():
            return no_update
        return step_patient(current, filtered, 1)
    if isinstance(tid, dict) and tid.get("type") == "patient-item":
        if not _triggered_value():
            return no_update
        idx = int(tid["index"])
        return idx if idx in filtered else no_update
    if tid == "qc-filter":
        if current in filtered:
            return no_update
        return filtered[0] if filtered else None
    return no_update


@callback(
    Output("filter-bar", "children"),
    Output("patient-list", "children"),
    Output("reviewed-count", "children"),
    Output("btn-prev-patient", "disabled"),
    Output("btn-next-patient", "disabled"),
    Input("qc-store", "data"),
    Input("qc-filter", "data"),
    Input("reviewed-store", "data"),
    Input("selected-patient", "data"),
    Input("lang-store", "data"),
)
def render_patient_sidebar(store, status_filter, reviewed, selected_pidx, lang="vi"):
    lang = normalize_lang(lang)
    filtered = filter_patient_indices(store, status_filter)
    prev_disabled, next_disabled = nav_button_states(selected_pidx, filtered)
    return (
        build_filter_bar(store, status_filter, lang),
        build_patient_list(store, status_filter, reviewed, selected_pidx, lang),
        build_reviewed_count(store, reviewed, lang),
        prev_disabled,
        next_disabled,
    )


@callback(
    Output("trial-dd", "options"),
    Output("trial-dd", "value"),
    Output("active-error", "data"),
    Output("selected-trial", "data"),
    Output("scroll-target", "data"),
    Input("selected-patient", "data"),
    Input("qc-store", "data"),
    Input("btn-reset-view", "n_clicks"),
    Input({"type": "err-btn", "key": ALL}, "n_clicks"),
    Input({"type": "trial-row", "index": ALL}, "n_clicks"),
    State("active-error", "data"),
    State("selected-trial", "data"),
    Input("lang-store", "data"),
)
def update_selection_state(pidx, store, _reset, _errs, _rows, current_err, current_trial, lang="vi"):
    tid = ctx.triggered_id
    report = _get_report(store, pidx)
    lang = normalize_lang(lang)
    if tid is None or tid in ("selected-patient", "qc-store"):
        return build_trial_options(report, lang), "all", None, None, no_update
    if tid == "lang-store":
        return build_trial_options(report, lang), no_update, no_update, no_update, no_update
    if tid == "btn-reset-view":
        if not _triggered_value():
            return no_update, no_update, no_update, no_update, no_update
        return no_update, "all", None, None, no_update
    if isinstance(tid, dict) and tid.get("type") == "err-btn":
        val = _triggered_value()
        if not val:
            return no_update, no_update, no_update, no_update, no_update
        key = tid["key"]
        if key == current_err:
            return no_update, no_update, None, None, no_update
        chart, _, trial_idx = parse_err_key(key)
        target = "vt-card" if chart == "volume-time" else "fv-card"
        return no_update, no_update, key, trial_idx, {"target": target, "key": key, "ts": time.time_ns()}
    if isinstance(tid, dict) and tid.get("type") == "trial-row":
        val = _triggered_value()
        if not val:
            return no_update, no_update, no_update, no_update, no_update
        trial_idx = int(tid["index"])
        if current_err is None and current_trial == trial_idx:
            return no_update, no_update, None, None, no_update
        return no_update, no_update, None, trial_idx, {"target": "charts-section", "trial": trial_idx, "ts": time.time_ns()}
    return no_update, no_update, no_update, no_update, no_update


@callback(
    Output("active-error", "data", allow_duplicate=True),
    Output("selected-trial", "data", allow_duplicate=True),
    Input("trial-dd", "value"),
    State("active-error", "data"),
    State("selected-trial", "data"),
    prevent_initial_call=True,
)
def sync_selection_with_trial_dd(trial_value, current_err, current_trial):
    if trial_value in (None, "all"):
        if current_err is None and current_trial is None:
            return no_update, no_update
        return None, None
    try:
        chosen = int(trial_value)
    except (ValueError, TypeError):
        return None, None
    _, _, err_trial = parse_err_key(current_err)
    new_err = current_err if (current_err is not None and err_trial == chosen) else None
    new_trial = chosen
    if new_err == current_err and new_trial == current_trial:
        return no_update, no_update
    return new_err, new_trial


clientside_callback(
    """
    function(index, reports) {
        const batch = reports?.[0]?._review_batch || "";
        const reviewKey = reports?.[index] ? batch + ":" + index : "";
        window.gliSelectedReview = reviewKey;
        window.gliSetReviewBatch?.(batch);
        return reviewKey;
    }
    """,
    Output("gli-selection", "data-review-key"),
    Input("selected-patient", "data"),
    Input("qc-store", "data"),
)


@callback(
    Output("gli-ref-visible", "data"),
    Input({"type": "gli-ref-toggle", "role": ALL}, "n_clicks"),
    State("gli-ref-visible", "data"),
    prevent_initial_call=True,
)
def toggle_gli_ref(_, visible):
    tid = ctx.triggered_id
    if not isinstance(tid, dict) or tid.get("type") != "gli-ref-toggle":
        return no_update
    if not _triggered_value():
        return no_update
    current = True if visible is None else bool(visible)
    return not current


@callback(
    Output("gli-ref-phase", "data"),
    Input({"type": "gli-ref-phase-btn", "phase": ALL}, "n_clicks"),
    Input("selected-patient", "data"),
    Input("qc-store", "data"),
    prevent_initial_call=True,
)
def select_gli_ref_phase(_, _pidx, _store):
    tid = ctx.triggered_id
    if tid in ("selected-patient", "qc-store"):
        return "pre"
    if not isinstance(tid, dict) or tid.get("type") != "gli-ref-phase-btn":
        return no_update
    if not _triggered_value():
        return no_update
    phase = tid.get("phase")
    return phase if phase in ("pre", "post") else no_update


def _ethnicity_for(choices, review_key):
    code = choices.get(review_key) if isinstance(choices, dict) else None
    return code if type(code) is int and 1 <= code <= 5 else 5


@callback(
    Output("gli-ethnicity", "data"),
    Input({"type": "gli-ethnicity-dd", "review": ALL}, "value"),
    State("gli-ethnicity", "data"),
    prevent_initial_call=True,
)
def select_gli_ethnicity(_values, current):
    trigger = ctx.triggered_id
    if not isinstance(trigger, dict):
        return no_update
    review_key = trigger.get("review")
    code = _triggered_value()
    if not review_key or type(code) is not int or not 1 <= code <= 5:
        return no_update
    if code == _ethnicity_for(current, review_key):
        return no_update
    return {**(current if isinstance(current, dict) else {}), review_key: code}


@callback(
    Output("gli-ref-controls", "children"),
    Input("gli-ref-visible", "data"),
    Input("gli-ref-phase", "data"),
    Input("selected-patient", "data"),
    Input("qc-store", "data"),
    Input("trial-dd", "value"),
    Input("lang-store", "data"),
    Input("gli-ethnicity", "data"),
)
def sync_gli_ref_controls(ref_visible, ref_phase, pidx, store, trial_value, lang="vi", ethnicity=None):
    lang = normalize_lang(lang)
    report = _get_report(store, pidx)
    if report is None or report.get("_error") or report.get("session_status") == "ERROR":
        return []
    eth = _ethnicity_for(ethnicity, f"{report.get('_review_batch', '')}:{pidx}")
    gli = compare_report(report, ethnicity=eth)
    vis = visible_indices(report, trial_value)
    active_phase = resolve_ref_phase(report, vis, gli, ref_phase)
    show_ref = True if ref_visible is None else bool(ref_visible)
    return build_gli_ref_controls(gli, show_ref, active_phase, lang)


@callback(
    Output("fv-graph", "figure"),
    Output("vt-graph", "figure"),
    Output("sticky-status", "children"),
    Output("summary", "children"),
    Output("metrics-row", "children"),
    Output("grade-card", "children"),
    Output("checklist-counter", "children"),
    Output("error-list", "children"),
    Output("checks-panel", "children"),
    Output("metrics-table", "children"),
    Output("btn-reset-view", "className"),
    Output("btn-reset-view", "disabled"),
    Output("gli-panel", "children"),
    Output("fv-legend", "children"),
    Output("vt-legend", "children"),
    Output("svc-graph", "figure"),
    Output("svc-card", "className"),
    Output("svc-empty", "children"),
    Output("svc-legend", "children"),
    Output("batch-kpis", "children"),
    Input("selected-patient", "data"),
    Input("trial-dd", "value"),
    Input("active-error", "data"),
    Input("selected-trial", "data"),
    Input("offset-slider", "value"),
    Input("qc-store", "data"),
    Input("qc-filter", "data"),
    Input("lang-store", "data"),
    Input("gli-ref-visible", "data"),
    Input("gli-ref-phase", "data"),
    Input("gli-ethnicity", "data"),
)
def render(
    pidx, trial_value, active_key, selected_trial, offset_step, store,
    status_filter="ALL", lang="vi", ref_visible=True, ref_phase="pre", ethnicity=None,
):
    lang = normalize_lang(lang)
    offset_step = offset_step if offset_step is not None else DEFAULT_OFFSET
    empty = build_figure(None, "flow-volume", [], None, offset_step, lang=lang)
    empty2 = build_figure(None, "volume-time", [], None, offset_step, lang=lang)
    empty_svc = build_svc_figure(None, offset_step, lang=lang)
    report = _get_report(store, pidx)
    if report is None:
        return (
            empty,
            empty2,
            build_sticky_status(None, "all", None, None, lang),
            build_hero(store, None, status_filter, lang),
            build_metrics_row(None, lang),
            build_grade_card(None, lang),
            build_checklist_counter(None, [], lang),
            build_error_list(None, [], None, lang),
            build_checks_panel(None, [], lang),
            build_metrics_table(None, [], None, lang),
            "reset-view-btn",
            True,
            None,
            None,
            None,
            empty_svc,
            "chart-tile is-empty",
            tr("svc_no_data", lang),
            None,
            build_hero_kpis(store, status_filter, lang),
        )
    review_key = f"{report.get('_review_batch', '')}:{pidx}"
    eth = _ethnicity_for(ethnicity, review_key)
    if report.get("_error") or report.get("session_status") == "ERROR":
        gli = {"pre": compare_phase(report.get("patient", {}), {}, ethnicity=eth)}
        msg = report.get("_error") or recommendation_text(report, lang) or tr("err_process_generic", lang)
        err = html.Div(msg, style={"color": STATUS_FAIL, "fontSize": "13px"})
        return (
            empty.update_layout(meta={"reviewKey": review_key}),
            empty2.update_layout(meta={"reviewKey": review_key}),
            build_sticky_status(report, "all", None, None, lang),
            build_hero(store, report, status_filter, lang),
            build_metrics_row(report, lang),
            build_grade_card(report, lang),
            build_checklist_counter(report, [], lang),
            [],
            err,
            None,
            "reset-view-btn",
            True,
            build_gli_panel(report, gli, review_key, lang, ethnicity=eth),
            None,
            None,
            empty_svc.update_layout(meta={"reviewKey": review_key}),
            "chart-tile is-empty",
            tr("svc_no_data", lang),
            None,
            build_hero_kpis(store, status_filter, lang),
        )
    vis = visible_indices(report, trial_value)
    focused = focused_trial_index(active_key, selected_trial)
    has_focus = (trial_value not in (None, "all")) or (active_key is not None) or (selected_trial is not None)
    reset_cls = "reset-view-btn is-active" if has_focus else "reset-view-btn"
    gli = compare_report(report, ethnicity=eth)
    show_ref = True if ref_visible is None else bool(ref_visible)
    figures = [
        build_figure(
            report, chart, vis, active_key, offset_step, selected_trial=selected_trial,
            lang=lang, gli=gli, ref_visible=show_ref, ref_phase=ref_phase,
        )
        .update_layout(meta={"reviewKey": review_key}, showlegend=False)
        for chart in ("flow-volume", "volume-time")
    ]
    svc_present = has_svc_data(report)
    svc_fig = build_svc_figure(
        report, offset_step, lang=lang, gli=gli, ref_visible=show_ref, ref_phase=ref_phase,
    ).update_layout(meta={"reviewKey": review_key}, showlegend=False)
    return (
        *figures,
        build_sticky_status(report, trial_value, active_key, selected_trial, lang),
        build_hero(store, report, status_filter, lang),
        build_metrics_row(report, lang),
        build_grade_card(report, lang),
        build_checklist_counter(report, vis, lang),
        build_error_list(report, vis, active_key, lang),
        build_checks_panel(report, vis, lang),
        build_metrics_table(report, vis, focused, lang),
        reset_cls,
        not has_focus,
        build_gli_panel(report, gli, review_key, lang, ethnicity=eth),
        build_plot_legend(figures[0], "fv-graph"),
        build_plot_legend(figures[1], "vt-graph"),
        svc_fig,
        "chart-tile" if svc_present else "chart-tile is-empty",
        tr("svc_no_data", lang),
        build_plot_legend(svc_fig, "svc-graph") if svc_present else None,
        build_hero_kpis(store, status_filter, lang),
    )


clientside_callback(
    """
    function(payload) {
        if (!payload || !payload.target) {
            return window.dash_clientside.no_update;
        }
        var el = document.getElementById(payload.target);
        if (el && el.scrollIntoView) {
            el.scrollIntoView({ behavior: "smooth", block: "nearest" });
        }
        return payload.target;
    }
    """,
    Output("scroll-ack", "data"),
    Input("scroll-target", "data"),
    prevent_initial_call=True,
)

clientside_callback(
    """
    function(lang) {
        var norm = lang === "en" ? "en" : "vi";
        document.documentElement.lang = norm;
        document.title = norm === "en"
            ? "Spirometry QC per ATS/ERS 2019"
            : "Hô hấp ký theo ATS/ERS 2019";
        return norm;
    }
    """,
    Output("lang-ack", "data"),
    Input("lang-store", "data"),
)
