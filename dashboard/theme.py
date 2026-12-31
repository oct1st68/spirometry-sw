"""Design tokens dùng chung cho toàn bộ UI."""

SLATE_50 = "#fafafa"
SLATE_100 = "#f5f5f5"
SLATE_200 = "#e5e5e5"
SLATE_300 = "#d4d4d4"
SLATE_400 = "#a3a3a3"
SLATE_500 = "#595959"
SLATE_600 = "#525252"
SLATE_700 = "#404040"
SLATE_800 = "#171717"
SLATE_900 = "#0a0a0a"

CANVAS = "#f5f5f5"
CARD = "#ffffff"
TILE = "#fafafa"
TINT = "#f5f5f5"
LIME = "#171717"
GREEN = "#15803d"
CAUTION = "#fffbeb"
ALERT = "#fef2f2"

ACCENT = "#171717"
ACCENT_HOVER = "#0a0a0a"
ACCENT_LIGHT = "#f5f5f5"

STATUS_PASS = "#15803d"
STATUS_WARN = "#b45309"
STATUS_FAIL = "#b91c1c"

GLI_REF_COLOR = "#171717"
GLI_REF_FILL = "rgba(52, 57, 67, 0.16)"

PRE_TRIAL_COLORS = ("#0072b2", "#006666", "#0b2c5e", "#2b5d8f")
POST_TRIAL_COLORS = ("#c25900", "#6b21a8", "#831843", "#92400e")
TRIAL_COLORS = list(PRE_TRIAL_COLORS[:3] + POST_TRIAL_COLORS[:3])
PRE_MARKER_SYMBOLS = ("circle", "square", "triangle-up", "hexagon")
POST_MARKER_SYMBOLS = ("diamond", "triangle-left", "pentagon", "star")
MARKER_FRACTIONS = (
    (0.14, 0.36, 0.60, 0.84),
    (0.20, 0.43, 0.67, 0.90),
    (0.26, 0.50, 0.74, 0.95),
    (0.17, 0.40, 0.64, 0.87),
)
SEVERITY_COLOR = {
    "critical": STATUS_FAIL,
    "major": STATUS_WARN,
    "warning": "#854d0e",
    "ok": STATUS_PASS,
}

GRID_COLOR = "#e5e5e5"
DEFAULT_OFFSET = 0
DIMMED_OPACITY = 0.78

FONT_UI = "Geist, system-ui, -apple-system, 'Segoe UI', Arial, sans-serif"
FONT_MONO = "'Geist Mono', ui-monospace, monospace"
