import json
import re
from math import isfinite

from dash import dcc, html

from spirometry_qc.gli import INDICES, PATTERNS, bronchodilator_response

from .components import GRADE_ORDER, STATUS_CLASS, STATUS_ICON, _grade_rule_text
from .i18n import STRINGS, DEFAULT_LANG, grade_text, sex_text, status_text, tr
from .selection import phase_reports, report_status

FINDINGS = ("concavity", "plateau", "clipped", "termination", "cough", "closure", "start")
ETHNICITY_CODES = (1, 2, 3, 4, 5)
TABLE_ROWS = (
    ("svc", "SVC", "L", "gli_src_svc"),
    ("fvc", "FVC", "L", "gli_src_gli2022"),
    ("fev1", "FEV1", "L", "gli_src_gli2022"),
    ("fev1_fvc", "FEV1/FVC", "%", "gli_src_gli2022"),
    ("fev1_svc", "FEV1/SVC", "%", None),
    ("fef25_75", "FEF25-75", "L/s", "gli_src_fef25_75"),
    ("pef", "PEF", "L/s", None),
    ("fef50_fif50", "FEF50/FIF50", "", None),
)
GLI_KEYS = frozenset(("svc", "fvc", "fev1", "fev1_fvc", "fef25_75"))
VOLUME_KEYS = frozenset(("svc", "fvc", "fev1"))
RATIO_PCT_KEYS = frozenset(("fev1_fvc", "fev1_svc"))


def _is_finite_num(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value)


def is_simulated_patient(patient):
    if not patient:
        return False
    if patient.get("simulated") is True:
        return True
    pid = str(patient.get("id") or "").strip()
    return bool(re.fullmatch(r"SIM\d+", pid, re.IGNORECASE))


def _fmt_num(key, value):
    if not _is_finite_num(value):
        return "—"
    if key in RATIO_PCT_KEYS:
        return f"{value * 100:.2f}"
    if key in VOLUME_KEYS:
        return f"{value:.3f}"
    return f"{value:.2f}"


def _fmt_change(key, pre_val, post_val, lang):
    if not (_is_finite_num(pre_val) and _is_finite_num(post_val)):
        return "—"
    diff = post_val - pre_val
    if key in RATIO_PCT_KEYS:
        return f"{diff * 100:+.2f} {tr('gli_pp_short', lang)}"
    if key == "fef50_fif50":
        shown_diff = float(_fmt_num(key, post_val)) - float(_fmt_num(key, pre_val))
        return f"{shown_diff:+.2f}"
    decimals = 3 if key in VOLUME_KEYS else 2
    base = f"{diff:+.{decimals}f}"
    if pre_val > 0:
        return f"{base} ({diff / pre_val * 100:+.1f}%)"
    return base


def _missing_reason_text(reason_code, lang):
    if reason_code:
        key = f"gli_rsn_{reason_code}"
        if key in STRINGS[DEFAULT_LANG]:
            return tr(key, lang)
    return tr("gli_value_missing", lang)


def _phase_measurement(report, phases, phase, key):
    report_phase = (report or {}).get("phases", {}).get(phase, {})
    report_values = report_phase.get("report_values", {})
    report_reasons = report_phase.get("report_reasons", {})
    gli_row = phases.get(phase, {}).get("rows", {}).get(key, {})
    if key in report_values:
        val = report_values.get(key)
    else:
        val = gli_row.get("measured")
    if _is_finite_num(val):
        return val, None, gli_row
    reason_code = report_reasons.get(key)
    if not reason_code and gli_row.get("issue") == "value_missing":
        reason_code = "value_missing"
    return None, reason_code, gli_row


def _ref_cell(key, field, ref_row, is_gli, lang):
    label = tr("gli_col_lln" if field == "lln" else "gli_col_pred", lang)
    if ref_row and _is_finite_num(ref_row.get(field)):
        return html.Td(
            _fmt_num(key, ref_row[field]),
            className="gli-td gli-td-ref gli-num",
            **{"data-label": label},
        )
    props = {"data-label": label}
    if is_gli and ref_row and ref_row.get("issue") and ref_row["issue"] != "value_missing":
        issue_text = tr("gli_" + ref_row["issue"], lang)
        props["title"] = issue_text
        props["aria-label"] = f"{label}: {issue_text}"
    return html.Td("—", className="gli-td gli-td-ref gli-dash", **props)


def _phase_cells(key, phase, report, phases, lang):
    val, reason_code, gli_row = _phase_measurement(report, phases, phase, key)
    phase_short = tr(f"gli_phase_{phase}_short", lang)
    val_label = f"{phase_short} {tr('gli_col_val', lang)}"
    pct_label = f"{phase_short} {tr('gli_col_pct', lang)}"
    z_label = f"{phase_short} {tr('gli_col_z', lang)}"
    below = bool(gli_row.get("below")) if val is not None else False
    is_gli = key in GLI_KEYS

    if val is None:
        reason_msg = _missing_reason_text(reason_code, lang)
        val_cell = html.Td(
            html.Span(
                className="gli-missing",
                title=reason_msg,
                **{"aria-label": f"{tr('gli_missing_aria', lang)}: {reason_msg}"},
                children=[
                    html.Span("—", className="gli-dash"),
                    html.Span(reason_msg, className="gli-missing-reason"),
                ],
            ),
            className=f"gli-td gli-td-val is-{phase} is-missing",
            **{"data-label": val_label},
        )
    elif below:
        val_cell = html.Td(
            [
                html.Span("▼", className="gli-below-sym", **{"aria-hidden": "true"}),
                " ",
                html.Span(_fmt_num(key, val), className="gli-num"),
                html.Span(f" ({tr('gli_below', lang)})", className="sr-only"),
            ],
            className=f"gli-td gli-td-val is-{phase} is-below-lln",
            **{"data-label": val_label},
        )
    else:
        val_cell = html.Td(
            html.Span(_fmt_num(key, val), className="gli-num"),
            className=f"gli-td gli-td-val is-{phase}",
            **{"data-label": val_label},
        )

    sub_cls = f"gli-td gli-td-sub is-{phase}{' is-below-lln-muted' if below else ''}"
    if is_gli and _is_finite_num(gli_row.get("percent")) and val is not None:
        pct_cell = html.Td(
            html.Span(f"{gli_row['percent']:.1f}%", className="gli-num"),
            className=sub_cls,
            **{"data-label": pct_label},
        )
    else:
        pct_cell = html.Td("—", className=f"{sub_cls} gli-dash", **{"data-label": pct_label})

    if is_gli and _is_finite_num(gli_row.get("z")) and val is not None:
        z_cell = html.Td(
            html.Span(f"{gli_row['z']:.2f}", className="gli-num"),
            className=sub_cls,
            **{"data-label": z_label},
        )
    else:
        z_cell = html.Td("—", className=f"{sub_cls} gli-dash", **{"data-label": z_label})

    return val, [val_cell, pct_cell, z_cell]


def _source_note(key, src_key, ethnicity, lang, review_key):
    if not src_key:
        return None
    if key != "fef25_75":
        return html.Span(tr(src_key, lang), className="gli-src-note")
    eth_code = ethnicity if ethnicity in ETHNICITY_CODES else 5
    eth_label = tr(f"gli_eth_{eth_code}", lang)
    return html.Div(className="gli-src-note gli-src-fef", children=[
        html.Span(tr(src_key, lang), className="gli-src-tag"),
        html.Span(eth_label, className="gli-eth-print"),
        html.Div(className="gli-eth-select", children=[
            dcc.Dropdown(
                id={"type": "gli-ethnicity-dd", "review": review_key},
                options=[{"label": tr(f"gli_eth_{code}", lang), "value": code} for code in ETHNICITY_CODES],
                value=eth_code,
                clearable=False,
                searchable=False,
                className="gli-ethnicity-dd",
            ),
        ], **{"aria-label": tr("gli_eth_aria", lang)}),
    ])


def _report_table(report, phases, ethnicity, lang, review_key):
    has_post = "post" in phases
    if has_post:
        thead = html.Thead([
            html.Tr([
                html.Th(tr("gli_col_index", lang), rowSpan=2, scope="col", className="gli-th gli-th-index"),
                html.Th(tr("gli_col_lln", lang), rowSpan=2, scope="col", className="gli-th gli-th-ref"),
                html.Th(tr("gli_col_pred", lang), rowSpan=2, scope="col", className="gli-th gli-th-ref"),
                html.Th(tr("phase_pre", lang), colSpan=3, scope="colgroup", className="gli-th gli-th-group is-pre"),
                html.Th(tr("phase_post", lang), colSpan=3, scope="colgroup", className="gli-th gli-th-group is-post"),
                html.Th(tr("gli_col_change", lang), rowSpan=2, scope="col", className="gli-th gli-th-change"),
            ]),
            html.Tr([
                html.Th(tr("gli_col_val", lang), scope="col", className="gli-th gli-th-sub is-pre"),
                html.Th(tr("gli_col_pct", lang), scope="col", className="gli-th gli-th-sub is-pre"),
                html.Th(tr("gli_col_z", lang), scope="col", className="gli-th gli-th-sub is-pre"),
                html.Th(tr("gli_col_val", lang), scope="col", className="gli-th gli-th-sub is-post"),
                html.Th(tr("gli_col_pct", lang), scope="col", className="gli-th gli-th-sub is-post"),
                html.Th(tr("gli_col_z", lang), scope="col", className="gli-th gli-th-sub is-post"),
            ]),
        ])
    else:
        thead = html.Thead([
            html.Tr([
                html.Th(tr("gli_col_index", lang), rowSpan=2, scope="col", className="gli-th gli-th-index"),
                html.Th(tr("gli_col_lln", lang), rowSpan=2, scope="col", className="gli-th gli-th-ref"),
                html.Th(tr("gli_col_pred", lang), rowSpan=2, scope="col", className="gli-th gli-th-ref"),
                html.Th(tr("phase_pre", lang), colSpan=3, scope="colgroup", className="gli-th gli-th-group is-pre"),
            ]),
            html.Tr([
                html.Th(tr("gli_col_val", lang), scope="col", className="gli-th gli-th-sub is-pre"),
                html.Th(tr("gli_col_pct", lang), scope="col", className="gli-th gli-th-sub is-pre"),
                html.Th(tr("gli_col_z", lang), scope="col", className="gli-th gli-th-sub is-pre"),
            ]),
        ])

    body_rows = []
    for key, label, unit, src_key in TABLE_ROWS:
        is_gli = key in GLI_KEYS
        ref_row = None
        if is_gli:
            for phase in ("pre", "post"):
                candidate = phases.get(phase, {}).get("rows", {}).get(key)
                if candidate and _is_finite_num(candidate.get("lln")) and _is_finite_num(candidate.get("predicted")):
                    ref_row = candidate
                    break
            if ref_row is None:
                ref_row = phases.get("pre", {}).get("rows", {}).get(key) or phases.get("post", {}).get("rows", {}).get(key)

        pre_val, pre_cells = _phase_cells(key, "pre", report, phases, lang)
        any_below = bool(phases.get("pre", {}).get("rows", {}).get(key, {}).get("below")) if pre_val is not None else False
        cells = [
            html.Th(
                scope="row",
                className="gli-td gli-td-index",
                children=[
                    html.Div(className="gli-idx-head", children=[
                        html.Span(label, className="gli-idx-name"),
                        html.Span(f"({unit})", className="gli-idx-unit") if unit else None,
                    ]),
                    _source_note(key, src_key, ethnicity, lang, review_key),
                ],
            ),
            _ref_cell(key, "lln", ref_row, is_gli, lang),
            _ref_cell(key, "predicted", ref_row, is_gli, lang),
            *pre_cells,
        ]
        if has_post:
            post_val, post_cells = _phase_cells(key, "post", report, phases, lang)
            post_below = bool(phases.get("post", {}).get("rows", {}).get(key, {}).get("below")) if post_val is not None else False
            any_below = any_below or post_below
            change_text = _fmt_change(key, pre_val, post_val, lang)
            cells.extend(post_cells)
            cells.append(html.Td(
                html.Span(change_text, className="gli-num" if change_text != "—" else "gli-dash"),
                className="gli-td gli-td-change",
                **{"data-label": tr("gli_col_change", lang)},
            ))
        body_rows.append(html.Tr(
            key=key,
            className=f"gli-row{' is-row-low' if any_below else ''}",
            children=cells,
        ))

    return html.Section(
        className="gli-table-wrap",
        **{"aria-label": tr("gli_table_aria", lang)},
        children=[
            html.Table(
                className=f"gli-report-table{' has-post' if has_post else ' is-single'}",
                children=[thead, html.Tbody(body_rows)],
            ),
        ],
    )


def _svc_note_line(report, lang):
    parts = []
    for phase in ("pre", "post"):
        svc = (report or {}).get("phases", {}).get(phase, {}).get("svc")
        if not svc or not svc.get("trials"):
            continue
        trials = svc["trials"]
        usable = sum(1 for t in trials if t.get("usable"))
        rejected = sum(1 for t in trials if t.get("operator_rejected"))
        rep = svc.get("repeatability") or {}
        if rep.get("pass") is True:
            rep_txt = tr("gli_svc_rep_pass", lang, diff=f"{rep['difference_l']:.3f}", tol=f"{rep['tolerance_l']:.3f}")
        elif rep.get("pass") is False:
            rep_txt = tr("gli_svc_rep_fail", lang, diff=f"{rep['difference_l']:.3f}", tol=f"{rep['tolerance_l']:.3f}")
        else:
            rep_txt = tr("gli_svc_rep_need", lang)
        seg = [tr("phase_" + phase, lang) + ": " + tr("gli_svc_usable", lang, usable=usable, total=len(trials))]
        if rejected:
            seg.append(tr("gli_svc_rejected", lang, count=rejected))
        if svc.get("selected_trial"):
            seg.append(svc["selected_trial"])
        seg.append(rep_txt)
        parts.append(" · ".join(seg))
    if not parts:
        return None
    return html.P(
        className="gli-svc-note",
        children=[
            html.Strong(f"SVC ({tr('gli_svc_tech', lang)})"),
            " · ",
            " | ".join(parts),
        ],
    )


def _summary_line(phases, lang):
    segments = []
    for phase, data in phases.items():
        pattern = data.get("pattern")
        text = tr("gli_" + (pattern or "unavailable"), lang)
        sev = data.get("severity")
        if sev:
            text += f" ({tr('gli_' + sev, lang)})"
        if data.get("caution"):
            text += f" · {tr('gli_caution_short', lang)}"
        prefix = f"{tr('gli_phase_' + phase + '_short', lang)}: " if "post" in phases else ""
        segments.append(f"{prefix}{text}")
    items = [html.Strong(tr("gli_suggestion", lang)), ": ", "; ".join(segments)]
    if "post" in phases:
        response = bronchodilator_response(phases)
        if any(positive for _, positive in response.values()):
            bdr_key = "gli_bdr_pos_short"
        elif len(response) == 2:
            bdr_key = "gli_bdr_neg_short"
        else:
            bdr_key = "gli_bdr_na_short"
        detail = ", ".join(f"{INDICES[key]} {change:+.2f}%" for key, (change, _) in response.items())
        items.extend([
            " · ",
            html.Strong(tr("gli_bdr_short", lang)),
            ": ",
            tr(bdr_key, lang),
            f" ({detail})" if detail else "",
        ])
    return html.P(className="gli-summary-line", children=items)


def _reference_missing_banner(phases, lang):
    row_labels = {key: label for key, label, _, _ in TABLE_ROWS}
    missing_keys = []
    core_missing = False
    core_present = False
    for data in (phases or {}).values():
        rows = data.get("rows") or {}
        for key, row in rows.items():
            if key in INDICES and _is_finite_num(row.get("predicted")) and _is_finite_num(row.get("lln")):
                core_present = True
            if row.get("issue") == "reference_missing":
                if key in INDICES:
                    core_missing = True
                if key not in missing_keys:
                    missing_keys.append(key)
    if not missing_keys:
        return None
    if core_missing and not core_present:
        msg = tr("gli_ref_missing_banner", lang)
    else:
        indices = ", ".join(row_labels.get(k, k.upper()) for k in missing_keys)
        msg = tr("gli_ref_partial_missing_banner", lang, indices=indices)
    return html.Div(
        [
            html.Span("!", className="gli-banner-icon", **{"aria-hidden": "true"}),
            html.Span(msg),
        ],
        className="gli-ref-missing-banner",
        role="alert",
    )


def _print_header(report, patient, pid, simulated, lang):
    age = patient.get("age")
    if isinstance(age, float) and age.is_integer():
        age = int(age)
    meta = tr(
        "gli_print_header_meta",
        lang,
        id=pid,
        age=age if age is not None else "—",
        height=patient.get("height_cm") or "—",
        sex=sex_text(patient.get("sex"), lang),
    )
    phase_items = []
    for phase, view in phase_reports(report):
        st = report_status(view)
        grades = view.get("grades") or {}
        g_fev1 = grade_text(grades.get("fev1", {}).get("grade", "NA"), lang)
        g_fvc = grade_text(grades.get("fvc", {}).get("grade", "NA"), lang)
        prefix = f"{tr('phase_' + phase, lang)}: " if phase else ""
        phase_items.append(html.Span(
            f"{prefix}{status_text(st, lang)} (FEV1 {g_fev1}, FVC {g_fvc})",
            className="gli-print-phase-pill",
        ))
    return html.Header(className="gli-print-header", children=[
        html.Div(className="gli-print-header-top", children=[
            html.Strong(tr("brand_name", lang), className="gli-print-brand"),
            html.Span(tr("gli_simulated_badge", lang), className="gli-sim-badge") if simulated else None,
        ]),
        html.Div(meta, className="gli-print-meta"),
        html.Div(phase_items, className="gli-print-phases") if phase_items else None,
    ])


def _phase_qc_block(phase_view, lang):
    if not phase_view or phase_view.get("_error"):
        return None
    grades = phase_view.get("grades") or {}
    st = report_status(phase_view)
    if not st and not grades:
        return None
    g_fev1 = grades.get("fev1", {}).get("grade", "NA")
    g_fvc = grades.get("fvc", {}).get("grade", "NA")
    rv = phase_view.get("report_values") or {}
    age = (phase_view.get("patient") or {}).get("age")
    limiting = max(("fev1", "fvc"), key=lambda m: GRADE_ORDER.get(grades.get(m, {}).get("grade", "NA"), 99))
    lg = grades.get(limiting) or {}
    rule_txt = _grade_rule_text(
        lg.get("grade", "NA"),
        lg.get("acceptable_count", 0),
        lg.get("usable_count", 0),
        lg.get("best_diff"),
        age,
        rv.get(limiting),
        lang,
    ) if lg else None
    cls = STATUS_CLASS.get(st, "status-fail")
    icon = STATUS_ICON.get(st, "!")
    return html.Div(className="gli-phase-qc-block", children=[
        html.Div(className="gli-phase-qc-line", children=[
            html.Span(
                [html.Span(icon, className="status-icon", **{"aria-hidden": "true"}), status_text(st, lang)],
                className=f"status-badge {cls} gli-phase-qc-verdict",
            ) if st else None,
            html.Span(
                f"{tr('grade_badge_fev1', lang, grade=g_fev1)} · {tr('grade_badge_fvc', lang, grade=g_fvc)}",
                className="gli-phase-qc-grades mono-text",
            ),
        ]),
        html.Div(f"{limiting.upper()}: {rule_txt}", className="gli-phase-qc-rule") if rule_txt else None,
    ])


def _phase_context_cards(phases, lang, report=None):
    view_by_phase = {}
    if report:
        for ph, view in phase_reports(report):
            view_by_phase[ph or "pre"] = view
    cards = []
    for phase, data in (phases or {}).items():
        pattern = data.get("pattern")
        pattern_label = tr("gli_" + (pattern or "unavailable"), lang)
        reason_key = f"gli_reason_{pattern}" if pattern else None
        reason_txt = tr(reason_key, lang) if reason_key and reason_key in STRINGS[DEFAULT_LANG] else tr("gli_incomplete", lang)
        sev = data.get("severity")
        meta_parts = [f"{tr('gli_context_pattern', lang)}: {pattern_label}"]
        if sev:
            meta_parts.append(tr("gli_severity", lang, level=tr("gli_" + sev, lang)))
        qc_block = _phase_qc_block(view_by_phase.get(phase), lang)
        cards.append(html.Div(className="gli-phase-context-item", children=[
            html.Div(className="gli-phase-context-head", children=[
                html.Span(tr("phase_" + phase, lang), className="gli-phase-context-title"),
                html.Span(tr("gli_caution_short", lang), className="gli-context-caution")
                if data.get("caution") else None,
                html.Span(
                    tr("gli_sign_pending", lang),
                    className="gli-sign-badge is-pending",
                    **{"data-phase": phase},
                ),
            ]),
            qc_block,
            html.Div(" · ".join(meta_parts), className="gli-phase-context-summary"),
            html.Div(reason_txt, className="gli-phase-context-reason"),
        ]))
    return html.Div(className="gli-phase-context", children=cards)


def _doctor_panel(phases, review_key, lang, report=None):
    choices = list(PATTERNS) + ["unavailable"]
    fields = []
    for phase, data in phases.items():
        fields.append({
            "key": f"decision-{phase}",
            "label": tr("phase_" + phase, lang),
            "kind": "radio",
            "choices": [
                *([["confirm", f"{tr('gli_confirm', lang)} ({tr('gli_' + data['pattern'], lang)})"]]
                  if data.get("pattern") else []),
                *[[choice, tr("gli_" + choice, lang)] for choice in choices],
            ],
        })
        fields.append({
            "key": f"override_reason_{phase}",
            "label": f"{tr('gli_override_reason', lang)} · {tr('phase_' + phase, lang)}",
            "kind": "textarea",
        })
    fields.extend([
        {"key": "findings", "label": tr("gli_findings", lang), "kind": "checkbox",
         "choices": [[key, tr("gli_" + key, lang)] for key in FINDINGS]},
        {"key": "name", "label": tr("gli_name", lang), "kind": "text"},
        {"key": "notes", "label": tr("gli_notes", lang), "kind": "textarea"},
    ])
    return html.Section(className="gli-doctor", children=[
        html.H3(tr("gli_doctor", lang)),
        _phase_context_cards(phases, lang, report=report),
        html.Div(className="gli-edit", children=[
            html.Div(className="gli-fields", **{
                "data-fields": json.dumps(fields, ensure_ascii=False),
                "data-review-key": review_key,
                "data-override-warning": tr("gli_override_missing_warning", lang),
                "data-label-pending": tr("gli_sign_pending", lang),
                "data-label-confirmed": tr("gli_sign_confirmed", lang),
                "data-label-override": tr("gli_sign_override", lang),
                "data-label-pre": tr("gli_sign_pre_short", lang),
                "data-label-post": tr("gli_sign_post_short", lang),
            }),
            html.Button(tr("gli_print", lang), id="gli-print", **{"data-wait": tr("gli_print_wait", lang)}, className="reset-view-btn", type="button"),
        ]),
        html.Div(className="gli-print-review", id="gli-print-review", **{"data-empty": tr("gli_unreviewed", lang)}),
    ])


def build_gli_ref_controls(gli, ref_visible, ref_phase, lang):
    if not gli:
        return []
    has_ref = any(
        "predicted" in row and "lln" in row
        for data in gli.values()
        for key, row in data.get("rows", {}).items()
        if key in ("svc", "fev1", "fvc")
    )
    if not has_ref:
        return []
    controls = []
    if "post" in gli and ref_visible:
        controls.append(html.Div(
            className="gli-ref-phase-group",
            role="group",
            **{"aria-label": tr("gli_ref_phase_aria", lang)},
            children=[
                html.Button(
                    tr(f"gli_phase_{phase}_short", lang),
                    id={"type": "gli-ref-phase-btn", "phase": phase},
                    n_clicks=0,
                    className=f"gli-ref-phase-btn{' is-active' if phase == ref_phase else ''}",
                    **{
                        "aria-pressed": "true" if phase == ref_phase else "false",
                        "aria-label": tr("phase_" + phase, lang),
                    },
                )
                for phase in ("pre", "post")
            ],
        ))
    controls.append(html.Button(
        tr("gli_ref_on" if ref_visible else "gli_ref_off", lang),
        id={"type": "gli-ref-toggle", "role": "toggle"},
        n_clicks=0,
        className=f"gli-ref-toggle{' is-active' if ref_visible else ''}",
        **{
            "aria-pressed": "true" if ref_visible else "false",
            "aria-label": tr("gli_ref_toggle_aria", lang),
        },
    ))
    return controls


def build_gli_panel(report, phases, review_key, lang, ethnicity=5):
    patient = report.get("patient", {})
    pid = patient.get("id") or "—"
    simulated = is_simulated_patient(patient)
    print_patient = tr("gli_print_patient", lang, id=pid)
    if simulated:
        print_patient = f"{print_patient} · {tr('gli_simulated_badge', lang)}"
    return html.Div(id="gli-review-identity", key=review_key, **{"data-review-key": review_key}, children=[
        html.Div(print_patient, className="gli-print-patient"),
        _print_header(report, patient, pid, simulated, lang),
        html.P(tr("gli_malformed", lang), className="gli-caution", role="alert")
        if patient.get("malformed_header") else None,
        html.Div(className="gli-panel-head", children=[
            html.H2(tr("gli_table_title", lang)),
            html.Span(tr("gli_simulated_badge", lang), className="gli-sim-badge") if simulated else None,
        ]),
        _reference_missing_banner(phases, lang),
        _report_table(report, phases, ethnicity, lang, review_key),
        _svc_note_line(report, lang),
        _summary_line(phases, lang),
        _doctor_panel(phases, review_key, lang, report=report),
    ])


def build_plot_legend(fig, chart_id):
    if fig.layout.showlegend is not False:
        return None

    marker_by_name = {}
    for trace in fig.data:
        if trace.mode == "markers" and trace.name and trace.marker and trace.marker.symbol:
            marker_by_name.setdefault(trace.name, trace.marker.symbol)

    marker_glyphs = {
        "circle": "●",
        "square": "■",
        "triangle-up": "▲",
        "hexagon": "⬡",
        "diamond": "◆",
        "triangle-left": "◀",
        "pentagon": "⬟",
        "star": "★",
        "diamond-open": "◇",
        "triangle-down-open": "▽",
        "x": "×",
    }

    items = []
    for trace in fig.data:
        if trace.showlegend is False:
            continue
        if trace.mode == "lines":
            dash = getattr(trace.line, "dash", None) or "solid"
            marker_name = marker_by_name.get(trace.name)
            marker_symbol = marker_glyphs.get(marker_name, "")
            color = trace.line.color
            items.append((trace.name, marker_symbol, color, "trace", dash, marker_name or ""))
        else:
            marker_name = trace.marker.symbol
            marker_symbol = marker_glyphs.get(marker_name)
            color = trace.marker.color
            if marker_symbol:
                items.append((trace.name, marker_symbol, color, "trace", "", marker_name or ""))
    for shape in fig.layout.shapes:
        if shape.showlegend:
            dash = shape.line.dash or "dot"
            items.append((shape.name, "", shape.line.color, "shape", dash, ""))
    return [
        html.Button([
            html.Span(
                [
                    html.Span(
                        className=f"gli-swatch-line is-{dash}",
                        style={"--swatch-color": color},
                    ) if dash else None,
                    html.Span(
                        marker_symbol,
                        className="gli-legend-marker",
                        style={"color": color},
                    ) if marker_symbol else None,
                ],
                className="gli-legend-swatch",
                **{"aria-hidden": "true"},
            ),
            name,
        ], key=f"{fig.layout.meta['reviewKey']}:{kind}:{name}", type="button", className="gli-legend-item", **{
            "data-chart": chart_id,
            "data-kind": kind,
            "data-series": name,
            "data-dash": dash,
            "data-marker": marker_name,
            "aria-pressed": "true",
        })
        for name, marker_symbol, color, kind, dash, marker_name in items
    ]
