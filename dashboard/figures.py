"""Biểu đồ Flow-Volume / Volume-Time có offset và vùng lỗi."""

import plotly.graph_objects as go

from .i18n import issue_text, reason_text, tr
from .selection import err_key, focused_trial_index
from .theme import (
    DIMMED_OPACITY, FONT_MONO, FONT_UI, GLI_REF_COLOR, GLI_REF_FILL, GRID_COLOR, MARKER_FRACTIONS,
    POST_MARKER_SYMBOLS, POST_TRIAL_COLORS, PRE_MARKER_SYMBOLS, PRE_TRIAL_COLORS,
    SEVERITY_COLOR, SLATE_300, SLATE_500, SLATE_600, SLATE_700,
)


def _grid_layout(fig, chart, xr, yr, lang="vi"):
    if chart == "flow-volume":
        x_major, y_major = 2, 4
        x_lab = tr("axis_volume", lang)
        y_lab = tr("axis_flow", lang)
    else:
        x_major, y_major = 1, 1
        x_lab = tr("axis_time", lang)
        y_lab = tr("axis_volume", lang)

    fig.update_xaxes(
        range=xr, gridcolor=GRID_COLOR, gridwidth=1, dtick=x_major,
        zeroline=True, zerolinecolor=SLATE_300, zerolinewidth=1,
        showline=False, ticks="outside", tickfont=dict(size=10, color=SLATE_600, family=FONT_MONO),
        title=dict(text=x_lab, standoff=8, font=dict(size=11, color=SLATE_600, family=FONT_UI)),
        automargin=True, minor=dict(showgrid=False),
    )
    fig.update_yaxes(
        range=yr, gridcolor=GRID_COLOR, gridwidth=1, dtick=y_major,
        zeroline=True, zerolinecolor=SLATE_300, zerolinewidth=1,
        showline=False, ticks="outside", tickfont=dict(size=10, color=SLATE_600, family=FONT_MONO),
        minor=dict(showgrid=False),
    )
    if chart == "flow-volume":
        fig.update_xaxes(constrain="domain")
        fig.update_yaxes(scaleanchor="x", scaleratio=0.5, constrain="domain")
    fig.add_annotation(
        text=y_lab, xref="paper", yref="paper", x=0, y=1.0, yshift=3,
        showarrow=False, font=dict(size=10, color=SLATE_600, family=FONT_UI),
        xanchor="left", yanchor="bottom",
    )
    fig.update_layout(
        plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        margin=dict(l=46, r=16, t=22, b=52), autosize=True, height=None,
        legend=dict(
            orientation="h", yanchor="bottom", y=1.08, xanchor="left", x=0,
            font=dict(size=10, color=SLATE_700, family=FONT_UI),
            bgcolor="rgba(0,0,0,0)",
            tracegroupgap=6,
        ),
        title=None, font=dict(family=FONT_UI, color=SLATE_700),
    )


def resolve_ref_phase(report, vis, gli, ref_phase=None):
    if not gli or not report:
        return None
    visible_phases = []
    for trial in report.get("trials", []):
        if trial["trial_index"] in vis:
            phase = trial.get("phase", "pre")
            if phase in gli and phase not in visible_phases:
                visible_phases.append(phase)
    if len(visible_phases) == 1:
        return visible_phases[0]
    if ref_phase and ref_phase in gli:
        return ref_phase
    if visible_phases:
        return visible_phases[0]
    return next(iter(gli), None)


def has_svc_data(report):
    if not report:
        return False
    for phase_data in report.get("phases", {}).values():
        svc = phase_data.get("svc") or {}
        if svc.get("trials"):
            return True
    return False


def resolve_svc_ref_phase(report, gli, ref_phase=None):
    if not report or not gli:
        return None
    svc_phases = [
        phase for phase in ("pre", "post")
        if ((report.get("phases", {}).get(phase, {}).get("svc") or {}).get("trials"))
        and phase in gli
    ]
    if not svc_phases:
        return None
    if ref_phase in svc_phases:
        return ref_phase
    return svc_phases[0]


def _is_num(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _add_vertical_ref_bracket(
    fig, x_pos, y_lln, y_pred, half_w, label_pred, label_lln, hover_title,
    phase_label, lang, halo, annotations, top_label_y=None, bot_label_y=None,
    raw_lln=None, raw_pred=None, label_right=False,
):
    y_lo, y_hi = min(y_lln, y_pred), max(y_lln, y_pred)
    y_top = top_label_y if top_label_y is not None else y_hi
    y_bot = bot_label_y if bot_label_y is not None else y_lo
    disp_lln = y_lln if raw_lln is None else raw_lln
    disp_pred = y_pred if raw_pred is None else raw_pred
    fig.add_shape(
        type="rect", x0=x_pos - half_w, x1=x_pos + half_w, y0=y_lo, y1=y_hi,
        fillcolor=GLI_REF_FILL, line=dict(width=0), layer="below",
    )
    fig.add_shape(
        type="line", x0=x_pos, x1=x_pos, y0=y_lo, y1=y_hi,
        line=dict(color=GLI_REF_COLOR, width=1.6), layer="above",
    )
    fig.add_shape(
        type="line", x0=x_pos - half_w, x1=x_pos + half_w, y0=y_lln, y1=y_lln,
        line=dict(color=GLI_REF_COLOR, width=1.6), layer="above",
    )
    fig.add_shape(
        type="line", x0=x_pos - half_w, x1=x_pos + half_w, y0=y_pred, y1=y_pred,
        line=dict(color=GLI_REF_COLOR, width=1.6), layer="above",
    )
    xanchor, xshift = ("left", 4) if label_right else ("right", -4)
    annotations.append(dict(
        x=x_pos, y=y_top, text=label_pred,
        showarrow=False, xanchor=xanchor, yanchor="bottom", xshift=xshift, yshift=2,
        font=dict(size=11.5, color=GLI_REF_COLOR, family=FONT_MONO), **halo,
    ))
    annotations.append(dict(
        x=x_pos, y=y_bot, text=label_lln,
        showarrow=False, xanchor=xanchor, yanchor="top", xshift=xshift, yshift=-3,
        font=dict(size=11.5, color=GLI_REF_COLOR, family=FONT_MONO), **halo,
    ))
    fig.add_trace(go.Scatter(
        x=[x_pos], y=[(y_lo + y_hi) / 2], mode="markers", showlegend=False,
        marker=dict(size=14, color="rgba(0,0,0,0)"),
        hovertemplate=(
            f"<b>{hover_title} ({phase_label})</b><br>"
            f"LLN: {disp_lln:.3f} L<br>"
            f"{tr('gli_predicted', lang)}: {disp_pred:.3f} L<extra></extra>"
        ),
    ))


def _curve_y_bounds_in(report, vis, offset_step, x_min, x_max):
    ys = []
    for t in report.get("trials", []):
        idx = t["trial_index"]
        if idx not in vis:
            continue
        off = vis.index(idx) * offset_step
        for p in t.get("volume_time", []):
            tx, ty = p.get("time"), p.get("volume")
            if _is_num(tx) and _is_num(ty) and x_min <= (tx + off) <= x_max:
                ys.append(ty)
    return (min(ys), max(ys)) if ys else (None, None)


def _gli_reference_band(fig, report, chart, vis, offset_step, gli, ref_phase, all_x, all_y, lang):
    rows = (gli or {}).get(ref_phase, {}).get("rows", {})
    phase_trials = [
        t for t in report.get("trials", [])
        if t["trial_index"] in vis and t.get("phase", "pre") == ref_phase
    ]
    anchor_off = vis.index(phase_trials[0]["trial_index"]) * offset_step if phase_trials else 0
    phase_label = tr("phase_" + ref_phase, lang)
    annotations = []

    if chart == "flow-volume":
        row = rows.get("fvc", {})
        if "predicted" not in row or "lln" not in row:
            return annotations
        lln = row["lln"] + anchor_off
        pred = row["predicted"] + anchor_off
        x_lo, x_hi = min(lln, pred), max(lln, pred)
        min_curve_y = min(all_y) if all_y else 0
        has_insp = min_curve_y < -0.1
        ypk = max([5] + [abs(v) for v in all_y]) if all_y else 6
        bound = 4 * (int(ypk / 4) + 1)
        band_h = max(0.36, (bound * 2) * 0.028)
        if has_insp:
            band_high = min_curve_y - max(0.4, bound * 0.05)
            band_low = band_high - band_h
            all_y.append(band_low - max(1.4, bound * 0.16))
        else:
            band_low, band_high = -band_h, -band_h * 0.16
        band_mid = (band_low + band_high) / 2
        all_x.extend([x_lo, x_hi])
        fig.add_shape(
            type="rect", x0=x_lo, x1=x_hi, y0=band_low, y1=band_high,
            fillcolor=GLI_REF_FILL, line=dict(width=0), layer="below",
        )
        fig.add_shape(
            type="line", x0=x_lo, x1=x_hi, y0=band_mid, y1=band_mid,
            line=dict(color=GLI_REF_COLOR, width=1.6), layer="above",
        )
        fig.add_shape(
            type="line", x0=lln, x1=lln, y0=band_low, y1=band_high if has_insp else 0,
            line=dict(color=GLI_REF_COLOR, width=1.6), layer="above",
        )
        fig.add_shape(
            type="line", x0=pred, x1=pred, y0=band_low, y1=band_high if has_insp else 0,
            line=dict(color=GLI_REF_COLOR, width=1.6), layer="above",
        )
        halo = dict(bgcolor="rgba(255, 255, 255, 0.92)", borderpad=1.5)
        annotations.append(dict(
            x=x_lo, y=band_low, text=tr("gli_ref_lln_short", lang),
            showarrow=False, xanchor="right", yanchor="top", xshift=-4, yshift=-3,
            font=dict(size=11.5, color=GLI_REF_COLOR, family=FONT_MONO), **halo,
        ))
        annotations.append(dict(
            x=x_hi, y=band_low, text=tr("gli_ref_pred_short", lang),
            showarrow=False, xanchor="left", yanchor="top", xshift=4, yshift=-3,
            font=dict(size=11.5, color=GLI_REF_COLOR, family=FONT_MONO), **halo,
        ))
        annotations.append(dict(
            x=(x_lo + x_hi) / 2, y=band_low, text="FVC",
            showarrow=False, xanchor="center", yanchor="top", yshift=-18,
            font=dict(size=11, color=SLATE_600, family=FONT_UI), **halo,
        ))
        fig.add_trace(go.Scatter(
            x=[(x_lo + x_hi) / 2], y=[band_mid], mode="markers", showlegend=False,
            marker=dict(size=14, color="rgba(0,0,0,0)"),
            hovertemplate=(
                f"<b>FVC ({phase_label})</b><br>"
                f"LLN: {row['lln']:.3f} L<br>"
                f"{tr('gli_predicted', lang)}: {row['predicted']:.3f} L<extra></extra>"
            ),
        ))
        return annotations

    anchor = next(
        (
            t for t in phase_trials
            if _is_num(t.get("metrics", {}).get("t0"))
            and t.get("volume_time")
            and _is_num(t["volume_time"][0].get("volume"))
        ),
        None,
    )
    if anchor is None:
        return annotations
    t0 = anchor["metrics"]["t0"]
    v0 = anchor["volume_time"][0]["volume"]
    anchor_off = vis.index(anchor["trial_index"]) * offset_step
    halo = dict(bgcolor="rgba(255, 255, 255, 0.92)", borderpad=1.5)
    max_curve_x = max(all_x) if all_x else t0 + 6
    x_fev1 = t0 + 1 + anchor_off

    fev1_row = rows.get("fev1", {})
    if "predicted" in fev1_row and "lln" in fev1_row:
        lln = fev1_row["lln"] + v0
        pred = fev1_row["predicted"] + v0
        y_lo, y_hi = min(lln, pred), max(lln, pred)
        all_x.append(x_fev1)
        all_y.extend([y_lo, y_hi])
        x_span = (max(all_x) - min([0] + all_x)) if all_x else 8
        half_w = max(0.08, x_span * 0.015)
        local_min, local_max = _curve_y_bounds_in(report, vis, offset_step, x_fev1 - 0.1, x_fev1 + 2.2)
        all_curve_max = max(all_y) if all_y else y_hi
        top_label_y = max(y_hi, (local_max + 0.16) if local_max is not None else y_hi)
        if local_max is not None and top_label_y - y_hi > 0.05:
            fig.add_shape(
                type="line", x0=x_fev1, x1=x_fev1, y0=y_hi, y1=top_label_y,
                line=dict(color=GLI_REF_COLOR, width=1, dash="dot"), layer="below",
            )
        bot_anchor_y = y_lo
        if local_min is not None and local_min < y_lo + 0.28:
            bot_anchor_y = max(0.0, min(y_lo, local_min) - 0.10)
            if y_lo - bot_anchor_y > 0.05:
                fig.add_shape(
                    type="line", x0=x_fev1, x1=x_fev1, y0=bot_anchor_y, y1=y_lo,
                    line=dict(color=GLI_REF_COLOR, width=1, dash="dot"), layer="below",
                )
        all_y.append(max(top_label_y + 0.25, all_curve_max))
        _add_vertical_ref_bracket(
            fig, x_fev1, lln, pred, half_w,
            f"FEV1 {tr('gli_ref_pred_short', lang)}",
            tr("gli_ref_lln_short", lang),
            "FEV1", phase_label, lang, halo, annotations,
            top_label_y=top_label_y, bot_label_y=bot_anchor_y,
            raw_lln=fev1_row["lln"], raw_pred=fev1_row["predicted"], label_right=True,
        )

    fvc_row = rows.get("fvc", {})
    if "predicted" in fvc_row and "lln" in fvc_row:
        fvc_lln = fvc_row["lln"] + v0
        fvc_pred = fvc_row["predicted"] + v0
        x_span = (max(all_x) - min([0] + all_x)) if all_x else 8
        half_w = max(0.10, x_span * 0.015)
        x_fvc = max(max_curve_x, x_fev1 + 1.0) + max(0.35, x_span * 0.05)
        all_x.append(x_fvc)
        all_y.extend([min(fvc_lln, fvc_pred), max(fvc_lln, fvc_pred) + 0.25])
        _add_vertical_ref_bracket(
            fig, x_fvc, fvc_lln, fvc_pred, half_w,
            f"FVC {tr('gli_ref_pred_short', lang)}",
            tr("gli_ref_lln_short", lang),
            "FVC", phase_label, lang, halo, annotations,
            raw_lln=fvc_row["lln"], raw_pred=fvc_row["predicted"],
        )
    return annotations


def _trial_style(phase_key, phase_slot):
    if phase_key == "post":
        color = POST_TRIAL_COLORS[phase_slot % len(POST_TRIAL_COLORS)]
        symbol = POST_MARKER_SYMBOLS[phase_slot % len(POST_MARKER_SYMBOLS)]
    else:
        color = PRE_TRIAL_COLORS[phase_slot % len(PRE_TRIAL_COLORS)]
        symbol = PRE_MARKER_SYMBOLS[phase_slot % len(PRE_MARKER_SYMBOLS)]
    fracs = MARKER_FRACTIONS[phase_slot % len(MARKER_FRACTIONS)]
    return color, symbol, fracs


def _phase_slot_map(trials):
    counts = {"pre": 0, "post": 0}
    mapping = {}
    for t in trials:
        phase_key = "post" if t.get("phase") == "post" else "pre"
        mapping[t["trial_index"]] = (phase_key, counts[phase_key])
        counts[phase_key] += 1
    return mapping


def _sparse_marker_points(xs, ys, fracs):
    n = len(xs)
    if n == 0:
        return [], []
    if n <= len(fracs):
        return [xs[0], xs[-1]] if n > 1 else [xs[0]], [ys[0], ys[-1]] if n > 1 else [ys[0]]
    idxs = []
    for f in fracs:
        idx = min(n - 1, max(0, int(round(f * (n - 1)))))
        if idx not in idxs:
            idxs.append(idx)
    return [xs[i] for i in idxs], [ys[i] for i in idxs]


def build_figure(
    report, chart, vis, active_key, offset_step, selected_trial=None, lang="vi", gli=None,
    ref_visible=True, ref_phase=None,
):
    fig = go.Figure()
    if report is None:
        _grid_layout(fig, chart, [0, 9], [-8, 8], lang=lang)
        return fig

    focused = focused_trial_index(active_key, selected_trial)
    if focused is not None and focused not in vis:
        focused = None
    all_x, all_y = [], []
    marker_overlays = []
    slot_map = _phase_slot_map(report["trials"])
    x_unit, y_unit = ("L", "L/s") if chart == "flow-volume" else ("s", "L")
    for t in report["trials"]:
        if t["trial_index"] not in vis:
            continue
        try:
            off = vis.index(t["trial_index"]) * offset_step
            phase_key, slot = slot_map[t["trial_index"]]
            color, symbol, fracs = _trial_style(phase_key, slot)
            if chart == "flow-volume":
                pts = [p for p in t.get("flow_volume", [])
                       if p.get("volume") is not None and p.get("flow") is not None]
                raw_x = [p["volume"] for p in pts]
                ys = [p["flow"] for p in pts]
            else:
                pts = [p for p in t.get("volume_time", [])
                       if p.get("time") is not None and p.get("volume") is not None]
                raw_x = [p["time"] for p in pts]
                ys = [p["volume"] for p in pts]
            xs = [value + off for value in raw_x]
            if not xs:
                continue
            all_x += xs
            all_y += ys
            is_focused = focused is not None and t["trial_index"] == focused
            is_dimmed = focused is not None and not is_focused
            line_width = 3.6 if is_focused else (1.1 if is_dimmed else 2.2)
            trace_opacity = DIMMED_OPACITY if is_dimmed else 1.0
            line_dash = "dash" if phase_key == "post" else "solid"
            marker_size = 8.5 if is_focused else (5.0 if is_dimmed else 6.5)
            fig.add_trace(go.Scatter(
                x=xs, y=ys, customdata=raw_x, mode="lines", name=t["display_name"],
                legendgroup=t["display_name"],
                opacity=trace_opacity,
                line=dict(color=color, width=line_width, dash=line_dash),
                hovertemplate=(
                    f"<b>{t['display_name']}</b><br>"
                    f"%{{customdata:.3f}} {x_unit}, %{{y:.3f}} {y_unit}<extra></extra>"
                ),
            ))
            mx, my = _sparse_marker_points(xs, ys, fracs)
            marker_overlays.append(dict(
                x=mx, y=my, name=t["display_name"], opacity=trace_opacity,
                symbol=symbol, size=marker_size, color=color,
            ))
        except Exception:
            continue

    for t in report["trials"]:
        if t["trial_index"] not in vis:
            continue
        off = vis.index(t["trial_index"]) * offset_step
        same_trial = focused is not None and t["trial_index"] == focused
        for e in t.get("errors", []) + t.get("warnings", []):
            r = e.get("region")
            if e.get("chart") != chart or not r:
                continue
            if any(r.get(k) is None for k in ("x_min", "x_max", "y_min", "y_max")):
                continue
            try:
                key = err_key(chart, e["label"], t["trial_index"])
                is_active = active_key is not None and key == active_key
                c = SEVERITY_COLOR.get(e["severity"], SLATE_500)
                if active_key is not None:
                    line_w = 3 if is_active else 1
                    fill_op = 0.36 if is_active else 0.04
                    mk_size = 12 if is_active else 6
                    mk_op = 1.0 if is_active else 0.22
                elif focused is not None:
                    line_w = 2 if same_trial else 1
                    fill_op = 0.22 if same_trial else 0.04
                    mk_size = 9 if same_trial else 6
                    mk_op = 1.0 if same_trial else 0.2
                else:
                    line_w = 1
                    fill_op = 0.12
                    mk_size = 7
                    mk_op = 1.0
                x0, x1 = r["x_min"] + off, r["x_max"] + off
                y0, y1 = r["y_min"], r["y_max"]
                fig.add_shape(
                    type="rect", x0=x0, x1=x1, y0=y0, y1=y1,
                    line=dict(color=c, width=line_w),
                    fillcolor=c, opacity=fill_op, layer="above",
                )
                fig.add_trace(go.Scatter(
                    x=[(x0 + x1) / 2], y=[(y0 + y1) / 2], mode="markers",
                    opacity=mk_op,
                    marker=dict(symbol="square", size=mk_size, color=c,
                                line=dict(width=1, color="white")),
                    showlegend=False,
                    hovertext=f"<b>{issue_text(e['label'], lang)}</b>, {t['display_name']}<br>{reason_text(e, lang)}",
                    hoverinfo="text",
                ))
            except Exception:
                continue

    for overlay in marker_overlays:
        fig.add_trace(go.Scatter(
            x=overlay["x"], y=overlay["y"], mode="markers", name=overlay["name"],
            legendgroup=overlay["name"], showlegend=False,
            opacity=overlay["opacity"],
            marker=dict(symbol=overlay["symbol"], size=overlay["size"],
                        color=overlay["color"], line=dict(width=1, color="white")),
            hoverinfo="skip",
        ))

    curve_y = list(all_y)
    active_phase = resolve_ref_phase(report, vis, gli, ref_phase) if ref_visible else None
    ref_annotations = []
    if active_phase:
        ref_annotations = _gli_reference_band(
            fig, report, chart, vis, offset_step, gli, active_phase, all_x, all_y, lang,
        )

    has_fvc_right = any(
        ann.get("text") == f"FVC {tr('gli_ref_pred_short', lang)}" for ann in ref_annotations
    )
    if all_x:
        x_lo = min(0, min(all_x)) - 0.3
        x_hi_base = max(2, max(all_x))
        x_pad = max(1.8, (x_hi_base - x_lo) * 0.24) if has_fvc_right else 0.8
        xr = [x_lo, x_hi_base + x_pad]
    else:
        xr = [-0.3, 9]
    if chart == "flow-volume":
        ypk = max([5] + [abs(v) for v in curve_y]) if curve_y else 6
        bound = 4 * (int(ypk / 4) + 1)
        has_insp = any(v < -0.1 for v in curve_y)
        if has_insp:
            yr = [min(-bound, min(all_y)) if all_y else -bound, bound]
        else:
            y_lo = min(-2.2, min(all_y) - 0.6) if all_y else -2.2
            yr = [y_lo, bound]
    else:
        yr = [0, (max(all_y) + 0.65) if all_y else 4]
    _grid_layout(fig, chart, xr, yr, lang=lang)
    for ann in ref_annotations:
        fig.add_annotation(name="gli-reference", **ann)
    if ref_annotations:
        fig.add_annotation(
            text=f"GLI · {tr('phase_' + active_phase, lang)}", name="gli-reference",
            xref="paper", yref="paper", x=0.99, y=1, yshift=-2,
            showarrow=False, font=dict(size=11, color=SLATE_600, family=FONT_UI),
            xanchor="right", yanchor="top",
        )
    return fig


def build_svc_figure(report, offset_step=0, lang="vi", gli=None, ref_visible=True, ref_phase=None):
    fig = go.Figure()
    if not has_svc_data(report):
        fig.update_xaxes(visible=False)
        fig.update_yaxes(visible=False)
        fig.update_layout(
            plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
            margin=dict(l=0, r=0, t=0, b=0), autosize=True, height=None,
            showlegend=False,
        )
        return fig

    all_x, all_y = [], []
    phase_anchors = {}
    phase_slots = {"pre": 0, "post": 0}
    draw_idx = 0
    for phase in ("pre", "post"):
        svc = (report.get("phases", {}).get(phase, {}).get("svc") or {})
        selected_name = svc.get("selected_trial")
        for trial in svc.get("trials", []):
            pts = [
                p for p in trial.get("volume_time", [])
                if _is_num(p.get("time")) and _is_num(p.get("volume"))
            ]
            if not pts:
                continue
            off = draw_idx * offset_step
            draw_idx += 1
            raw_x = [p["time"] for p in pts]
            xs = [v + off for v in raw_x]
            ys = [p["volume"] for p in pts]
            all_x.extend(xs)
            all_y.extend(ys)
            is_selected = selected_name is not None and trial.get("display_name") == selected_name
            is_usable = bool(trial.get("usable"))
            name = trial.get("display_name") or f"SVC {phase.title()}"
            if trial.get("operator_rejected"):
                label_extra = f" ({tr('svc_rejected_tag', lang)})"
            else:
                label_extra = ""
            slot = phase_slots[phase]
            phase_slots[phase] = slot + 1
            color, symbol, fracs = _trial_style(phase, slot)
            if is_usable:
                line_dash = "dash" if phase == "post" else "solid"
            else:
                line_dash = "dashdot" if phase == "post" else "dot"
            trace_opacity = 1.0 if is_usable else DIMMED_OPACITY
            fig.add_trace(go.Scatter(
                x=xs, y=ys, customdata=raw_x, mode="lines",
                name=name, legendgroup=name,
                opacity=trace_opacity,
                line=dict(
                    color=color,
                    width=2.8 if is_selected else (2.0 if is_usable else 1.3),
                    dash=line_dash,
                ),
                hovertemplate=(
                    f"<b>{name}{label_extra}</b><br>"
                    f"%{{customdata:.3f}} s, %{{y:.3f}} L<extra></extra>"
                ),
            ))
            mx, my = _sparse_marker_points(xs, ys, fracs)
            fig.add_trace(go.Scatter(
                x=mx, y=my, mode="markers", name=name,
                legendgroup=name, showlegend=False,
                opacity=trace_opacity,
                marker=dict(symbol=symbol, size=7.5 if is_selected else 6.0, color=color,
                            line=dict(width=1, color="white")),
                hoverinfo="skip",
            ))
            if phase not in phase_anchors or is_selected:
                phase_anchors[phase] = min(ys)

    active_phase = resolve_svc_ref_phase(report, gli, ref_phase) if ref_visible else None
    ref_annotations = []
    if active_phase and active_phase in phase_anchors:
        row = (gli or {}).get(active_phase, {}).get("rows", {}).get("svc", {})
        if "predicted" in row and "lln" in row:
            v_min = phase_anchors[active_phase]
            lln = v_min + row["lln"]
            pred = v_min + row["predicted"]
            x_span = (max(all_x) - min([0] + all_x)) if all_x else 6
            half_w = max(0.10, x_span * 0.018)
            x_vc = (max(all_x) if all_x else 6) + max(0.35, x_span * 0.06)
            all_x.append(x_vc)
            all_y.extend([min(lln, pred), max(lln, pred) + 0.25])
            halo = dict(bgcolor="rgba(255, 255, 255, 0.92)", borderpad=1.5)
            _add_vertical_ref_bracket(
                fig, x_vc, lln, pred, half_w,
                f"VC {tr('gli_ref_pred_short', lang)}",
                tr("gli_ref_lln_short", lang),
                "VC", tr("phase_" + active_phase, lang), lang, halo, ref_annotations,
                raw_lln=row["lln"], raw_pred=row["predicted"],
            )

    if all_x:
        x_lo = min(0, min(all_x)) - 0.3
        x_hi_base = max(2, max(all_x))
        x_pad = max(1.8, (x_hi_base - x_lo) * 0.24) if ref_annotations else 0.6
        xr = [x_lo, x_hi_base + x_pad]
    else:
        xr = [-0.3, 6]
    y_lo = min(0, min(all_y)) - 0.1 if all_y else 0
    y_hi = (max(all_y) + 0.45) if all_y else 4
    _grid_layout(fig, "volume-time", xr, [y_lo, y_hi], lang=lang)
    for ann in ref_annotations:
        fig.add_annotation(name="gli-reference", **ann)
    if ref_annotations:
        fig.add_annotation(
            text=f"GLI · {tr('phase_' + active_phase, lang)}", name="gli-reference",
            xref="paper", yref="paper", x=0.99, y=1, yshift=-2,
            showarrow=False, font=dict(size=11, color=SLATE_600, family=FONT_UI),
            xanchor="right", yanchor="top",
        )
    return fig
