from dash import html

from spirometry_qc import repeatability_tolerance

from .i18n import (
    criterion_label, grade_text, issue_text, reason_text, recommendation_text, redo_action,
    severity_text, sex_text, status_text, tr,
)
from .selection import (
    err_key, filter_patient_indices, focused_trial_index, parse_err_key, phase_reports, report_status, report_statuses,
)
from .theme import SEVERITY_COLOR, SLATE_500, SLATE_800, STATUS_FAIL, STATUS_PASS, STATUS_WARN

STATUS_CLASS = {
    "PASS": "status-pass",
    "USABLE_WITH_CAUTION": "status-warn",
    "NEED_REPEAT": "status-fail",
    "ERROR": "status-fail",
}

FILTER_CODES = ("ALL", "PASS", "USABLE_WITH_CAUTION", "NEED_REPEAT")
HERO_KPI_CODES = ("PASS", "USABLE_WITH_CAUTION", "NEED_REPEAT")
GRADE_ORDER = {"A": 0, "B": 1, "C": 2, "D": 3, "E": 4, "U": 5, "F": 6, "NA": 7}

NAV_ITEMS = (
    ("overview-section", "nav_overview"),
    ("charts-section", "nav_curves"),
    ("metrics-section", "nav_metrics"),
    ("trials-section", "nav_trials"),
    ("checklist-section", "nav_checklist"),
    ("patients-section", "nav_patients"),
)


def fmt_vol(value, lang="vi"):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return f"{value:.3f}"
    return tr("missing_val", lang)


def fmt_liters(value, lang="vi"):
    text = fmt_vol(value, lang)
    return f"{text} L" if text != tr("missing_val", lang) else text


def grade_label(grade, lang="vi"):
    return grade_text(grade, lang)


STATUS_ICON = {
    "PASS": "✓",
    "USABLE_WITH_CAUTION": "!",
    "NEED_REPEAT": "✕",
    "ERROR": "✕",
}


def _status_badge(status, lang="vi", phase=None, class_name=None):
    label = status_text(status, lang)
    cls = STATUS_CLASS.get(status, "status-fail")
    if phase:
        label = f"{tr(f'phase_{phase}', lang)} · {label}"
    icon = STATUS_ICON.get(status, "!")
    return html.Span(
        [html.Span(icon, className="status-icon", **{"aria-hidden": "true"}), label],
        className=class_name or f"status-badge {cls}",
    )


def _trial_name(report, trial_index, lang="vi"):
    if not report or trial_index is None:
        return None
    for t in report.get("trials", []):
        if t["trial_index"] == trial_index:
            return t["display_name"]
    return f"#{trial_index + 1}"


def _build_nav_buttons(active_tab, lang, btn_type):
    active = active_tab or "overview-section"
    buttons = []
    for target, label_key in NAV_ITEMS:
        is_active = target == active
        buttons.append(html.Button(
            tr(label_key, lang),
            id={"type": btn_type, "target": target},
            n_clicks=0,
            className=f"nav-tab{' is-active' if is_active else ''}",
            **{"aria-current": "true" if is_active else "false"},
        ))
    return buttons


def build_nav_tabs(active_tab="overview-section", lang="vi"):
    return _build_nav_buttons(active_tab, lang, "nav-tab")


def build_mobile_nav_tabs(active_tab="overview-section", lang="vi"):
    return _build_nav_buttons(active_tab, lang, "mobile-nav-tab")


def build_lang_switch(lang="vi"):
    norm = "en" if lang == "en" else "vi"
    return [
        html.Button(
            "VI",
            id={"type": "lang-btn", "lang": "vi"},
            n_clicks=0,
            className=f"lang-btn{' is-active' if norm == 'vi' else ''}",
            **{"aria-pressed": "true" if norm == "vi" else "false"},
        ),
        html.Button(
            "EN",
            id={"type": "lang-btn", "lang": "en"},
            n_clicks=0,
            className=f"lang-btn{' is-active' if norm == 'en' else ''}",
            **{"aria-pressed": "true" if norm == "en" else "false"},
        ),
    ]


def build_trial_options(report, lang="vi"):
    if not report or report.get("_error") or report.get("session_status") == "ERROR":
        return [{"label": tr("dd_all_trials", lang), "value": "all"}]
    trials = report.get("trials", [])
    if not trials:
        return [{"label": tr("dd_all_trials", lang), "value": "all"}]
    opts = [{"label": tr("dd_all_trials_count", lang, count=len(trials)), "value": "all"}]
    for t in trials:
        opts.append({
            "label": f"{t['display_name']}",
            "value": str(t["trial_index"]),
        })
    return opts


def build_reviewed_count(store, reviewed, lang="vi"):
    total = len(store) if store else 0
    reviewed_set = {i for i in (reviewed or []) if isinstance(i, int) and 0 <= i < total}
    return tr("reviewed_count", lang, done=len(reviewed_set), total=total)


def _filter_label(code, lang="vi"):
    return {
        "ALL": tr("kpi_all", lang),
        "PASS": tr("status_pass", lang),
        "USABLE_WITH_CAUTION": tr("status_caution", lang),
        "NEED_REPEAT": tr("status_repeat", lang),
        "ERROR": tr("status_error", lang),
    }.get(code, code)


def build_filter_bar(store, status_filter, lang="vi"):
    codes = list(FILTER_CODES)
    statuses = [report_statuses(r) for r in (store or [])]
    if any("ERROR" in status for status in statuses):
        codes.append("ERROR")
    buttons = []
    for code in codes:
        count = len(statuses) if code == "ALL" else sum(1 for s in statuses if code in s)
        active = (status_filter or "ALL") == code
        cls = "filter-btn is-active" if active else "filter-btn"
        buttons.append(html.Button(
            f"{_filter_label(code, lang)} {count}",
            id={"type": "filter-btn", "status": code},
            n_clicks=0,
            className=cls,
            **{"aria-pressed": "true" if active else "false"},
        ))
    return buttons


def build_hero_kpis(store, status_filter, lang="vi"):
    statuses = [report_statuses(r) for r in (store or [])]
    codes = list(HERO_KPI_CODES)
    if any("ERROR" in status for status in statuses):
        codes.append("ERROR")
    labels = {
        "PASS": tr("kpi_pass", lang),
        "USABLE_WITH_CAUTION": tr("kpi_caution", lang),
        "NEED_REPEAT": tr("kpi_repeat", lang),
        "ERROR": tr("kpi_error", lang),
    }
    dot_cls = {
        "PASS": "kpi-dot dot-pass",
        "USABLE_WITH_CAUTION": "kpi-dot dot-warn",
        "NEED_REPEAT": "kpi-dot dot-fail",
        "ERROR": "kpi-dot dot-fail",
    }
    tiles = []
    for code in codes:
        count = sum(1 for s in statuses if code in s)
        active = (status_filter or "ALL") == code
        label = labels[code]
        tiles.append(html.Button(
            id={"type": "hero-filter-btn", "status": code},
            n_clicks=0,
            title=tr("kpi_filter_title", lang, label=label),
            className=f"hero-kpi{' is-active' if active else ''}",
            **{"aria-pressed": "true" if active else "false"},
            children=[
                html.Span(str(count), className="hero-kpi-value"),
                html.Span(className="hero-kpi-label-row", children=[
                    html.Span(className=dot_cls[code], **{"aria-hidden": "true"}),
                    html.Span(label, className="hero-kpi-label"),
                ]),
            ],
        ))
    return tiles


def _hero_content(report, lang, phase, phase_counts=None):
    if report is None:
        eyebrow_txt = tr("eyebrow_empty", lang)
        dot_cls = "eyebrow-dot"
        line_main = tr("hero_empty_main", lang)
        line_sub = tr("hero_empty_sub", lang)
        rec = None
    elif report.get("_error") or report.get("session_status") == "ERROR":
        pid = report.get("patient", {}).get("id") or tr("missing_val", lang)
        eyebrow_txt = tr("eyebrow_error", lang, patient_id=pid)
        dot_cls = "eyebrow-dot dot-fail"
        line_main = tr("hero_error_main", lang)
        line_sub = tr("hero_error_sub", lang)
        rec = report.get("_error") or recommendation_text(report, lang)
    else:
        patient = report.get("patient", {})
        pid = patient.get("id") or tr("missing_val", lang)
        count = len(report.get("trials", []))
        eyebrow_txt = tr("eyebrow_session", lang, patient_id=pid, count=count)
        status = report.get("session_status")
        if status == "PASS":
            dot_cls = "eyebrow-dot dot-pass"
            line_main = tr("hero_pass_main", lang)
            line_sub = tr("hero_pass_sub", lang)
            if phase_counts is not None:
                eyebrow_txt = tr("eyebrow_sessions", lang, patient_id=pid, **phase_counts)
                line_main = tr("hero_both_pass_main", lang)
        elif status == "USABLE_WITH_CAUTION":
            dot_cls = "eyebrow-dot dot-warn"
            line_main = tr("hero_caution_main", lang)
            line_sub = tr("hero_caution_sub", lang)
        elif status == "NEED_REPEAT":
            dot_cls = "eyebrow-dot dot-fail"
            line_main = tr("hero_repeat_main", lang)
            line_sub = tr("hero_repeat_sub", lang)
        else:
            dot_cls = "eyebrow-dot"
            line_main = tr("hero_unknown_main", lang)
            line_sub = tr("hero_unknown_sub", lang)
        rec_raw = recommendation_text(report, lang)
        rec = rec_raw if phase_counts is None and rec_raw and rec_raw != line_sub else None

    return html.Div(className="hero-left", children=[
        html.Div(className="hero-eyebrow", children=[
            html.Span(className=dot_cls, **{"aria-hidden": "true"}),
            html.Span(f"{tr(f'phase_{phase}', lang)} · {eyebrow_txt}" if phase else eyebrow_txt),
        ]),
        _hero_meta(report, lang),
        html.H1(className="hero-headline", children=[
            html.Span(line_main, className="hero-line-main"),
            html.Br(),
            html.Span(line_sub, className="hero-line-sub"),
        ]),
        html.P(rec, className="hero-rec") if rec else None,
    ])


def _hero_meta(report, lang="vi"):
    if not report or report.get("_error") or report.get("session_status") == "ERROR":
        return None
    patient = report.get("patient", {})
    age = patient.get("age")
    if isinstance(age, float) and age.is_integer():
        age = int(age)
    items = [
        tr("age_fmt", lang, age=age) if age is not None else tr("missing_val", lang),
        sex_text(patient.get("sex"), lang),
    ]
    if patient.get("height_cm") is not None:
        items.append(f"{patient['height_cm']} cm")
    return html.Div(" · ".join(items), className="hero-meta mono-text")


def build_hero(store, report, status_filter, lang="vi"):
    phases = phase_reports(report)
    if len(phases) == 1:
        phase, view = phases[0]
        headings = [_hero_content(view, lang, phase)]
    else:
        flagged = [(phase, view) for phase, view in phases if report_status(view) != "PASS"]
        if flagged:
            headings = [_hero_content(view, lang, phase) for phase, view in flagged]
        else:
            counts = {phase: len(view["trials"]) for phase, view in phases}
            headings = [_hero_content(phases[0][1], lang, None, phase_counts=counts)]
    return html.Div(className="hero-inner", children=[
        headings[0] if len(headings) == 1 else html.Div(headings, className="phase-headings"),
    ])


def _dot_gauge(diff, tolerance):
    position = min(diff / (2 * tolerance), 1) * 100
    dot_count = 19
    dots = []
    for idx in range(dot_count):
        pct = (idx / (dot_count - 1)) * 100
        filled = pct <= position
        dots.append(html.Span(className=f"gauge-dot{' is-filled' if filled else ''}"))
    return html.Div(className="dot-gauge", **{"aria-hidden": "true"}, children=[
        html.Div(className="gauge-dots", children=dots),
        html.Span(className="gauge-limit", style={"left": "50%"}),
        html.Span(className="gauge-marker", style={"left": f"{position}%"}),
    ])


def _repeatability_tile(measure, grade, value, age, lang="vi"):
    name = tr(f"metric_name_{measure}", lang)
    diff = grade["best_diff"] if grade else None
    g_code = grade["grade"] if grade else "NA"
    if diff is not None and value is not None:
        tolerance = repeatability_tolerance(age, value)
        within = diff <= tolerance
        chip = html.Span(
            tr("chip_within", lang) if within else tr("chip_over", lang),
            className=f"tile-chip {'status-pass' if within else 'status-fail'}",
        )
        foot = html.Div(className="tile-foot", children=[
            _dot_gauge(diff, tolerance),
            html.P(
                tr("repeatability_detail", lang, diff=fmt_vol(diff, lang), tol=fmt_vol(tolerance, lang)),
                className="tile-note",
            ),
            html.P(tr("source_acceptable_max", lang), className="tile-note tile-note-muted"),
        ])
        notes = [
            tr("repeatability_detail", lang, diff=fmt_vol(diff, lang), tol=fmt_vol(tolerance, lang)),
            tr("source_acceptable_max", lang),
        ]
    else:
        chip = html.Span(
            grade_label(g_code, lang) if value is not None else tr("chip_na", lang),
            className="tile-chip status-neutral",
        )
        source_key = "source_usable_max" if g_code == "U" else "source_acceptable_max"
        src_note = tr(source_key if value is not None else "source_no_usable", lang)
        notes = [tr("repeatability_need_two", lang), src_note]
        foot = html.Div(className="tile-foot", children=[
            html.P(notes[0], className="tile-note"),
            html.P(notes[1], className="tile-note tile-note-muted"),
        ])

    return html.Div(className="metric-tile repeatability-card", title=" \u00b7 ".join(notes), children=[
        html.Div(className="tile-top", children=[
            html.Span(tr("cat_volume", lang), className="tile-cat"),
            chip,
        ]),
        html.Div(className="tile-value-row", children=[
            html.Span(fmt_vol(value, lang), className="tile-value"),
            html.Span("L", className="tile-unit") if value is not None else None,
        ]),
        html.Div(name, className="tile-name"),
        foot,
    ])


def _extract_ratio_and_pef(report, lang="vi"):
    if not report or report.get("_error") or report.get("session_status") == "ERROR":
        return None, None, None, None
    rv = report.get("report_values", {})
    fev1_rv, fvc_rv = rv.get("fev1"), rv.get("fvc")
    ratio_val = None
    ratio_src = None
    if isinstance(fev1_rv, (int, float)) and isinstance(fvc_rv, (int, float)) and fvc_rv > 0:
        ratio_val = fev1_rv / fvc_rv
        ratio_src = tr("source_ratio_reported", lang)
    pef_val = rv.get("pef")
    pef_src = (
        tr("source_pef_acceptable", lang, trial=rv["pef_trial"])
        if pef_val is not None else None
    )
    return ratio_val, ratio_src, pef_val, pef_src


def _plain_metric_tile(cat_key, name_key, value, unit, source_text, lang="vi"):
    has_val = isinstance(value, (int, float)) and not isinstance(value, bool)
    chip = html.Span(
        tr("chip_no_threshold", lang) if has_val else tr("chip_na", lang),
        className="tile-chip status-neutral",
    )
    notes = [text for text in (source_text, tr("no_threshold_note", lang)) if text]
    return html.Div(className="metric-tile", title=" \u00b7 ".join(notes), children=[
        html.Div(className="tile-top", children=[
            html.Span(tr(cat_key, lang), className="tile-cat"),
            chip,
        ]),
        html.Div(className="tile-value-row", children=[
            html.Span(fmt_vol(value, lang), className="tile-value"),
            html.Span(unit, className="tile-unit") if (has_val and unit) else None,
        ]),
        html.Div(tr(name_key, lang), className="tile-name"),
        html.Div(className="tile-foot", children=[
            html.P(source_text, className="tile-note") if source_text else None,
            html.P(tr("no_threshold_note", lang), className="tile-note tile-note-muted"),
        ]),
    ])


def build_metrics_row(report, lang="vi"):
    valid = report is not None and not report.get("_error") and report.get("session_status") != "ERROR"
    trials = report.get("trials", []) if valid else []
    count = len(trials)
    btn_txt = tr("btn_all_trials_count", lang, count=count) if count else tr("btn_all_trials", lang)
    subtitle = tr("metrics_subtitle", lang) if valid else tr("metrics_subtitle_empty", lang)

    return html.Div(className="metrics-card-inner", children=[
        html.Div(className="bento-head", children=[
            html.Div(children=[
                html.H2(tr("metrics_title", lang), className="bento-title"),
                html.P(subtitle, className="bento-subtitle"),
            ]),
            html.Button(btn_txt, id="btn-jump-trials", n_clicks=0, className="secondary-pill-btn"),
        ]),
        *[_phase_metrics(view, lang, phase) for phase, view in phase_reports(report if valid else None)],
    ])


def _phase_metrics(report, lang, phase):
    report = report or {}
    grades = report.get("grades", {})
    rv = report.get("report_values", {})
    age = report.get("patient", {}).get("age")
    ratio_val, ratio_src, pef_val, pef_src = _extract_ratio_and_pef(report, lang)
    grid = html.Div(className="metrics-grid-4", children=[
        _repeatability_tile("fev1", grades.get("fev1"), rv.get("fev1"), age, lang),
        _repeatability_tile("fvc", grades.get("fvc"), rv.get("fvc"), age, lang),
        _plain_metric_tile("cat_ratio", "metric_name_fev1_fvc", ratio_val, "", ratio_src, lang),
        _plain_metric_tile("cat_flow", "metric_name_pef", pef_val, "L/s", pef_src, lang),
    ])
    if phase:
        return html.Div(className="phase-metrics", children=[
            html.H3(tr(f"phase_{phase}", lang), className="phase-metrics-title"),
            grid,
        ])
    return grid


def _session_grade(grades):
    g1 = grades.get("fev1", {}).get("grade", "NA")
    g2 = grades.get("fvc", {}).get("grade", "NA")
    if g1 == "NA" and g2 == "NA":
        return "NA"
    return max((g1, g2), key=lambda g: GRADE_ORDER.get(g, 99))


def _grade_thresholds(age, value):
    largest = value if isinstance(value, (int, float)) and not isinstance(value, bool) else 0.0
    if age is not None and age <= 6:
        return (
            max(0.100, 0.10 * largest),
            max(0.150, 0.10 * largest),
            max(0.200, 0.10 * largest),
        )
    return (0.150, 0.200, 0.250)


def _fmt_boundary_diff(diff, thresholds, lang="vi"):
    if not (isinstance(diff, (int, float)) and not isinstance(diff, bool)):
        return tr("missing_val", lang)
    limits = [
        t for t in thresholds
        if isinstance(t, (int, float)) and not isinstance(t, bool)
    ]
    for precision in range(3, 10):
        text = f"{diff:.{precision}f}"
        if all(diff == limit or text != f"{limit:.{precision}f}" for limit in limits):
            return text
    return repr(diff)


def _grade_rule_text(grade_code, acc, use, diff, age, value, lang="vi"):
    t150, t200, t250 = _grade_thresholds(age, value)
    diff_txt = _fmt_boundary_diff(diff, (t150, t200, t250), lang)
    if grade_code == "A":
        return tr("grade_rule_A", lang, acc=acc, diff=diff_txt, t150=fmt_vol(t150, lang))
    if grade_code == "B":
        return tr("grade_rule_B", lang, acc=acc, diff=diff_txt, t150=fmt_vol(t150, lang))
    if grade_code == "C":
        return tr("grade_rule_C", lang, acc=acc, diff=diff_txt, t150=fmt_vol(t150, lang), t200=fmt_vol(t200, lang))
    if grade_code == "D":
        return tr("grade_rule_D", lang, acc=acc, diff=diff_txt, t200=fmt_vol(t200, lang), t250=fmt_vol(t250, lang))
    if grade_code == "E":
        if acc >= 2 and diff is not None:
            return tr("grade_rule_E_diff", lang, acc=acc, diff=diff_txt, t250=fmt_vol(t250, lang))
        return tr("grade_rule_E_one", lang, acc=acc, use=use)
    if grade_code == "U":
        return tr("grade_rule_U", lang, acc=acc, use=use)
    if grade_code == "F":
        return tr("grade_rule_F", lang, acc=acc, use=use)
    return tr("grade_rule_no_diff", lang, acc=acc)


def _grade_ruler(measure, grade, value, age, lang="vi"):
    name = measure.upper()
    diff = grade.get("best_diff") if grade else None
    g_code = grade.get("grade", "NA") if grade else "NA"
    acc = grade.get("acceptable_count", 0) if grade else 0
    use = grade.get("usable_count", 0) if grade else 0
    tick_count = 21
    ticks = []
    for idx in range(tick_count):
        is_major = idx in (0, 10, 20) or idx % 5 == 0
        ticks.append(html.Span(className=f"ruler-tick{' is-major' if is_major else ''}"))

    marker = None
    tol = None
    if diff is not None and value is not None:
        tol = repeatability_tolerance(age, value)
        pct = min(diff / (2 * tol), 1) * 100
        diff_txt = _fmt_boundary_diff(diff, _grade_thresholds(age, value), lang)
        marker = html.Span(className="ruler-active", style={"left": f"{pct}%"})
        detail = tr("grade_diff_short", lang, diff=diff_txt, tol=fmt_vol(tol, lang))
        aria = tr("grade_ruler_label", lang, measure=name, diff=diff_txt, tol=fmt_vol(tol, lang))
        scale_labels = ["0", f"{tol:.3f} L", f"{2 * tol:.3f} L"]
    else:
        detail = tr("grade_no_diff", lang)
        aria = f"{name}: {detail}"
        scale_labels = None

    return html.Div(className="grade-ruler-block", children=[
        html.Div(className="grade-ruler-head", children=[
            html.Span(f"{name} · {grade_label(g_code, lang)}", className="grade-ruler-name"),
            html.Span(detail, className="grade-ruler-diff mono-text"),
        ]),
        html.Div(
            className="grade-ruler-track",
            role="img",
            **{"aria-label": aria},
            children=[
                html.Div(className="ruler-ticks", **{"aria-hidden": "true"}, children=ticks),
                marker,
            ],
        ),
        html.Div(className="ruler-scale mono-text", children=[
            html.Span(s) for s in scale_labels
        ]) if scale_labels else None,
        html.Div(tr("grade_counts", lang, acc=acc, use=use), className="grade-ruler-counts"),
        html.P(
            _grade_rule_text(g_code, acc, use, diff, age, value, lang),
            className="grade-rule",
        ),
    ])


def build_grade_card(report, lang="vi"):
    cards = [_phase_grade_card(view, lang, phase) for phase, view in phase_reports(report)]
    return cards[0] if len(cards) == 1 else html.Div(cards, className="phase-grades")


def _phase_grade_card(report, lang, phase):
    valid = report is not None and not report.get("_error") and report.get("session_status") != "ERROR"
    if not valid:
        return html.Div(className="grade-inner", children=[
            html.Div(className="grade-content", children=[
                html.Div(className="bento-head", children=[
                    html.H2(tr("grade_card_title", lang), className="grade-title"),
                    html.Span(tr("grade_na", lang), className="grade-pill"),
                ]),
                html.P(tr("grade_card_subtitle_empty", lang), className="grade-subtitle"),
                html.Div(className="grade-figure", children=[
                    html.Span(tr("missing_val", lang), className="grade-big-value"),
                    html.Span(tr("grade_session_label", lang), className="grade-big-unit"),
                ]),
            ]),
        ])

    grades = report.get("grades", {})
    rv = report.get("report_values", {})
    age = report.get("patient", {}).get("age")
    session_g = _session_grade(grades)
    status = report.get("session_status")

    return html.Div(className="grade-inner", children=[
        html.Div(className="grade-content", children=[
            html.Div(className="bento-head", children=[
                html.H2(tr("grade_card_title", lang), className="grade-title"),
                _status_badge(status, lang, phase, "grade-pill"),
            ]),
            html.P(tr("grade_card_subtitle", lang), className="grade-subtitle"),
            html.Div(className="grade-figure", children=[
                html.Span(session_g if session_g != "NA" else tr("missing_val", lang),
                          className="grade-big-value"),
                html.Div(className="grade-big-meta", children=[
                    html.Span(tr("grade_session_label", lang), className="grade-big-unit"),
                    html.Span(
                        f"{tr('grade_badge_fev1', lang, grade=grades['fev1']['grade'])} · {tr('grade_badge_fvc', lang, grade=grades['fvc']['grade'])}",
                        className="grade-sub-line mono-text",
                    ),
                ]),
            ]),
            html.Div(className="grade-rulers", children=[
                _grade_ruler("fev1", grades.get("fev1", {}), rv.get("fev1"), age, lang),
                _grade_ruler("fvc", grades.get("fvc", {}), rv.get("fvc"), age, lang),
            ]),
        ]),
    ])


def build_summary(report, lang="vi"):
    if report is None:
        return html.Div(className="summary-grid", children=[
            build_hero([], None, "ALL", lang),
        ])
    return html.Div(className="summary-grid", children=[
        build_hero([report], report, "ALL", lang),
        *[_phase_metrics(view, lang, phase) for phase, view in phase_reports(report)],
        build_grade_card(report, lang),
    ])


def _phase_grade_label(grades, lang, phase):
    fev1 = grade_label(grades.get("fev1", {}).get("grade", "NA"), lang)
    fvc = grade_label(grades.get("fvc", {}).get("grade", "NA"), lang)
    label = f"FEV1 {fev1}, FVC {fvc}"
    return f"{tr(f'phase_{phase}', lang)} · {label}" if phase else label


def build_patient_list(store, status_filter, reviewed, selected_pidx, lang="vi"):
    if not store:
        return [html.Div(tr("patients_empty", lang), className="empty-hint")]
    filtered = filter_patient_indices(store, status_filter)
    if not filtered:
        return [html.Div(tr("patients_filtered_empty", lang), className="empty-hint")]
    reviewed_set = set(reviewed or [])
    rows = []
    for i in filtered:
        r = store[i]
        p = r.get("patient", {})
        views = phase_reports(r)
        is_sel = i == selected_pidx
        is_rev = i in reviewed_set
        age = p.get("age")
        if age is not None:
            age_num = int(age) if isinstance(age, float) and age.is_integer() else age
            age_txt = tr("age_fmt", lang, age=age_num)
        else:
            age_txt = tr("missing_val", lang)
        s_txt = sex_text(p.get("sex"), lang)
        rows.append(html.Div(
            className=f"patient-row{' is-selected' if is_sel else ''}{' is-reviewed' if is_rev else ''}",
            **{
                "data-patient-index": str(i),
                "data-review-key": f"{r.get('_review_batch', '')}:{i}",
                "data-phases": ",".join((phase or "pre") for phase, _ in views),
                "data-search-text": f"{p.get('id') or f'#{i + 1}'} {age_txt} {s_txt}".lower(),
                "data-label-pending": tr("gli_sign_pending", lang),
                "data-label-confirmed": tr("gli_sign_confirmed", lang),
                "data-label-override": tr("gli_sign_override", lang),
                "data-label-pre": tr("gli_sign_pre_short", lang),
                "data-label-post": tr("gli_sign_post_short", lang),
            },
            children=[
                html.Button(
                    id={"type": "patient-item", "index": i},
                    n_clicks=0,
                    className=f"patient-item{' is-selected' if is_sel else ''}",
                    children=[
                        html.Div(className="patient-item-top", children=[
                            html.Span(p.get("id") or f"#{i + 1}", className="patient-id"),
                            html.Span([_status_badge(report_status(view), lang, phase) for phase, view in views]),
                        ]),
                        html.Div(className="patient-item-meta", children=[
                            html.Span(f"{age_txt}, {s_txt}"),
                            html.Span([
                                html.Div(_phase_grade_label(view.get("grades", {}), lang, phase))
                                for phase, view in views
                            ], className="mono-text"),
                        ]),
                        html.Div(
                            className="patient-sign-badges",
                            children=[
                                html.Span(
                                    f"{tr('gli_sign_' + (phase or 'pre') + '_short', lang)}: {tr('gli_sign_pending', lang)}",
                                    className="patient-sign-pill is-pending",
                                    **{"data-phase": phase or "pre"},
                                )
                                for phase, _ in views
                            ],
                        ),
                    ],
                ),
                html.Button(
                    tr("review_done", lang) if is_rev else tr("review_mark", lang),
                    **{"aria-pressed": str(is_rev).lower()},
                    id={"type": "review-toggle", "index": i},
                    n_clicks=0,
                    title=tr("review_title", lang),
                    className=f"review-toggle{' is-checked' if is_rev else ''}",
                ),
            ],
        ))
    return rows


def build_sticky_status(report, trial_value, active_key, selected_trial, lang="vi"):
    if report is None:
        return [html.Span(tr("no_patient_loaded", lang), className="topbar-empty")]
    p = report.get("patient", {})
    status = report_status(report)
    trials = report.get("trials", [])
    if status == "ERROR":
        view_label = tr("err_patient_data", lang)
    elif trial_value not in (None, "all"):
        chosen = int(trial_value)
        _, err_label, err_trial = parse_err_key(active_key)
        tname = _trial_name(report, chosen, lang)
        if active_key and err_trial == chosen:
            view_label = f"{tname}, {issue_text(err_label, lang)}"
        else:
            view_label = tname
    elif active_key:
        _, err_label, err_trial = parse_err_key(active_key)
        tname = _trial_name(report, err_trial, lang)
        view_label = f"{tname}, {issue_text(err_label, lang)}"
    elif selected_trial is not None:
        view_label = _trial_name(report, focused_trial_index(None, selected_trial), lang)
    else:
        view_label = None
    items = [
        html.Span(p.get("id") or tr("missing_val", lang), className="topbar-patient-id"),
        *[_status_badge(report_status(view), lang, phase) for phase, view in phase_reports(report)],
    ]
    if view_label:
        items.append(html.Span(view_label, className="topbar-view"))
    return items


def build_checklist_counter(report, vis, lang="vi"):
    if not report or report.get("_error") or report.get("session_status") == "ERROR":
        return tr("checklist_counter", lang, failed=0, total=0)
    total = 0
    failed = 0
    for t in report.get("trials", []):
        if t["trial_index"] not in vis:
            continue
        for c in t.get("checks", []):
            total += 1
            if not c.get("pass"):
                failed += 1
    return tr("checklist_counter", lang, failed=failed, total=total)


def build_error_list(report, vis, active_key=None, lang="vi"):
    if report is None:
        return [html.Div(tr("checklist_empty", lang), className="empty-hint")]
    items = []
    for t in report["trials"]:
        if t["trial_index"] not in vis:
            continue
        for e in t.get("errors", []) + t.get("warnings", []):
            if not e.get("region"):
                continue
            key = err_key(e.get("chart"), e["label"], t["trial_index"])
            is_active = active_key is not None and key == active_key
            severity = e.get("severity")
            c = SEVERITY_COLOR.get(severity, SLATE_500)
            sev_txt = severity_text(severity, lang)
            chart_tag = tr("fv_title", lang) if e.get("chart") == "flow-volume" else tr("vt_title", lang)
            redo = redo_action(e, lang)
            phase_key = "post" if t.get("phase") == "post" else "pre"
            items.append(html.Button(
                id={"type": "err-btn", "key": key},
                n_clicks=0,
                title=reason_text(e, lang),
                className=f"issue-btn{' is-selected' if is_active else ''}",
                style={"borderColor": c} if is_active else None,
                **{"aria-pressed": "true" if is_active else "false"},
                children=[
                    html.Div(className="issue-row-inner", children=[
                        html.Span(
                            "!" if severity == "warning" else "✕",
                            className=f"issue-circle is-{severity or 'major'}",
                            **{"aria-hidden": "true"},
                        ),
                        html.Div(className="issue-copy", children=[
                            html.Div(className="issue-btn-meta", children=[
                                html.Span(tr(f"phase_{phase_key}", lang), className=f"issue-phase-tag is-{phase_key}"),
                                html.Span(t["display_name"], className="issue-trial"),
                                html.Span(sev_txt, className="issue-severity"),
                            ]),
                            html.Div(issue_text(e["label"], lang), className="issue-label"),
                            html.Div(redo, className="issue-redo") if redo else None,
                        ]),
                        html.Span(chart_tag, className="issue-chart mono-text"),
                    ]),
                ],
            ))
    if not items:
        return [html.Div(tr("checklist_no_issues", lang), className="empty-hint")]
    return items


def _check_row(c, lang="vi"):
    passed = c.get("pass")
    sev = c.get("severity", "ok")
    color = SEVERITY_COLOR.get(sev, SLATE_500)
    icon = "✓" if passed else "✕"
    redo = "" if passed else redo_action(c, lang)
    return html.Div(
        className=f"check-row{' is-pass' if passed else ' is-fail'}",
        children=[
            html.Span(
                icon,
                className="check-circle",
                style={"color": color},
                **{"aria-hidden": "true"},
            ),
            html.Div(className="check-body", children=[
                html.Span(
                    criterion_label(c, lang),
                    className="check-criterion",
                    style={"color": SLATE_800 if passed else color},
                ),
                html.Span(reason_text(c, lang), className="check-reason"),
                html.Span(redo, className="check-redo") if redo else None,
            ]),
        ],
    )


def _trial_card(t, lang="vi"):
    fev1 = t["fev1"]
    fvc = t["fvc"]
    checks = t.get("checks", [])
    failed = [c for c in checks if not c.get("pass")]
    passed = [c for c in checks if c.get("pass")]

    def _badge(name, st):
        if st["acceptable"]:
            txt, cls = tr("accept_ok", lang), "status-pass"
        elif st["usable"]:
            txt, cls = tr("accept_usable", lang), "status-warn"
        else:
            txt, cls = tr("accept_reject", lang), "status-fail"
        return html.Span(f"{name}: {txt}", className=f"status-badge {cls}")

    body = []
    if failed:
        body.append(html.Div([_check_row(c, lang) for c in failed], className="failed-checks"))
    else:
        body.append(html.Div(tr("checklist_all_passed", lang), className="empty-hint"))
    if passed:
        body.append(html.Details(
            className="passed-checks",
            children=[
                html.Summary(tr("passed_summary", lang, count=len(passed)), className="passed-checks-summary"),
                html.Div([_check_row(c, lang) for c in passed], className="passed-checks-body"),
            ],
        ))

    return html.Div(
        className="trial-card",
        children=[
            html.Div(className="trial-card-header", children=[
                html.Span(t["display_name"], className="trial-card-title"),
                html.Div(className="trial-card-badges", children=[_badge("FEV1", fev1), _badge("FVC", fvc)]),
            ]),
            html.Div(body),
        ],
    )


def build_checks_panel(report, vis, lang="vi"):
    if report is None:
        return html.Div(tr("checklist_empty", lang), className="empty-hint")
    cards = [_trial_card(t, lang) for t in report["trials"] if t["trial_index"] in vis]
    if not cards:
        return html.Div(tr("checklist_no_trials", lang), className="empty-hint")
    return html.Div(className="checks-grid", children=cards)


def build_metrics_table(report, vis, focused_trial=None, lang="vi"):
    if report is None:
        return html.Div(tr("no_data_hint", lang), className="empty-hint")
    header = [
        (tr("th_trial", lang), "col-left"),
        (tr("th_phase", lang), "col-center"),
        (tr("th_fev1", lang), "col-center"),
        (tr("th_fvc", lang), "col-center"),
        (tr("th_ratio", lang), "col-center col-extra"),
        (tr("th_pef", lang), "col-center col-extra"),
        (tr("th_fet", lang), "col-center col-extra"),
        (tr("th_bev", lang), "col-center col-extra"),
        (tr("th_issues", lang), "col-center"),
        (tr("th_fev1_status", lang), "col-center"),
        (tr("th_fvc_status", lang), "col-center"),
    ]
    header_row = html.Tr([html.Th(h, className=f"metrics-th {cls}") for h, cls in header])
    rows = []
    for t in report["trials"]:
        if t["trial_index"] not in vis:
            continue
        m = t["metrics"]
        tidx = t["trial_index"]
        is_sel = focused_trial is not None and tidx == focused_trial
        phase = tr("phase_post", lang) if t.get("phase") == "post" else tr("phase_pre", lang)
        phase_cls = "phase-badge phase-post" if t.get("phase") == "post" else "phase-badge phase-pre"
        n_err = len(t.get("errors", []))
        n_warn = len(t.get("warnings", []))
        issue_cls = "issue-count has-err" if n_err > 0 else ("issue-count has-warn" if n_warn > 0 else "issue-count")
        a_fev1 = tr("accept_ok", lang) if t["fev1"]["acceptable"] else (tr("accept_usable", lang) if t["fev1"]["usable"] else tr("accept_reject", lang))
        a_fvc = tr("accept_ok", lang) if t["fvc"]["acceptable"] else (tr("accept_usable", lang) if t["fvc"]["usable"] else tr("accept_reject", lang))
        fev1_color = STATUS_PASS if t["fev1"]["acceptable"] else (STATUS_WARN if t["fev1"]["usable"] else STATUS_FAIL)
        fvc_color = STATUS_PASS if t["fvc"]["acceptable"] else (STATUS_WARN if t["fvc"]["usable"] else STATUS_FAIL)
        issue_title = tr("issue_count_title", lang, err=n_err, warn=n_warn)
        rows.append(html.Tr(
            id={"type": "trial-row", "index": tidx},
            n_clicks=0,
            tabIndex=0,
            role="button",
            className=f"trial-row{' is-selected' if is_sel else ''}",
            title=tr("trial_row_title", lang),
            **{"aria-pressed": "true" if is_sel else "false"},
            children=[
                html.Td(t["display_name"], className="metrics-td col-left trial-name-cell"),
                html.Td(html.Span(phase, className=phase_cls), className="metrics-td col-center"),
                html.Td(fmt_vol(m.get("fev1"), lang), className="metrics-td col-center mono-text"),
                html.Td(fmt_vol(m.get("fvc"), lang), className="metrics-td col-center mono-text"),
                html.Td(fmt_vol(m.get("fev1_fvc"), lang), className="metrics-td col-center mono-text col-extra"),
                html.Td(fmt_vol(m.get("pef"), lang), className="metrics-td col-center mono-text col-extra"),
                html.Td(fmt_vol(m.get("fet"), lang), className="metrics-td col-center mono-text col-extra"),
                html.Td(fmt_vol(m.get("bev"), lang), className="metrics-td col-center mono-text col-extra"),
                html.Td(
                    html.Span(
                        f"{n_err}/{n_warn}",
                        className=f"{issue_cls} mono-text",
                        title=issue_title,
                        **{"aria-label": issue_title},
                    ),
                    className="metrics-td col-center",
                ),
                html.Td(a_fev1, className="metrics-td col-center grade-cell", style={"color": fev1_color}),
                html.Td(a_fvc, className="metrics-td col-center grade-cell", style={"color": fvc_color}),
            ],
        ))
    return html.Table([html.Thead(header_row), html.Tbody(rows)], className="metrics-table")
