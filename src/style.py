"""Colours and number formats shared by all views, so the dashboard reads the same everywhere."""

import plotly.graph_objects as go

PREVIOUS_COLOR = "#A9B3C0"   # light grey = previous period
REVIEW_COLOR = "#2F6A9E"     # steel blue = review period (the only accent colour)
FALL_COLOR = "#AF3D38"       # soft red = fell
RISE_COLOR = "#2F6A9E"       # blue = rose (same blue as in the heatmap)
INK = "#1F2A3A"              # dark ink text, same as the page (assets/style.css)
MUTED = "#3E4B5C"            # axis labels
GRID = "rgba(31,42,58,0.16)" # faint dotted grid lines
LINE = "#C3CCD8"             # soft baseline and hover-card border
PAPER = "#F4F6F9"            # near-white: "no change" in the heatmap
FONT = "IBM Plex Sans, Segoe UI, Arial, sans-serif"

# Only the two channels the story is about get a colour; the others stay grey.
CHANNEL_COLORS = {
    "Main": INK,
    "Festival": "#1E8466",   # green: the one channel the story is about
    "Event": "#8D98A8",
    "Premium": "#8D98A8",
    "Practice": "#8D98A8",
}


def fmt_credits(value):
    """12345 -> '12.3k', 1580000 -> '1.58M'. Keeps the minus sign."""
    sign = "-" if value < 0 else ""
    value = abs(value)
    if value >= 1_000_000:
        return f"{sign}{value / 1_000_000:.2f}M"
    if value >= 1_000:
        return f"{sign}{value / 1_000:.1f}k"
    return f"{sign}{value:,.0f}"


def pct_change(previous, current):
    """% change from previous to current; None when there is no previous value."""
    if previous == 0:
        return None
    return 100 * (current - previous) / previous


def fmt_pct(value):
    if value is None:
        return "n/a"
    return f"{value:+.1f}%"


def finish(fig, height=330, legend=False):
    """Common look for every chart, to match the soft-UI page:
    - transparent background (the light chart "screen" from assets/style.css shows through),
    - a soft baseline and faint dotted grid lines, grey labels,
    - bars with rounded tops, a white hover card.
    Most charts label their lines directly, so the legend is off unless a view asks for it."""
    fig.update_layout(
        height=height, margin=dict(l=0, r=8, t=8, b=0),
        font=dict(family=FONT, size=12, color=INK),
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        showlegend=legend,
        legend=dict(orientation="h", x=0, xanchor="left", y=1.02, yanchor="bottom",
                    bgcolor="rgba(0,0,0,0)", font=dict(size=12, color=MUTED)),
        hoverlabel=dict(bgcolor="white", bordercolor=LINE,
                        font=dict(family=FONT, size=12, color=INK)),
        bargap=0.3, bargroupgap=0.08,
        barcornerradius=6,                       # rounded bar tops
    )
    fig.update_xaxes(showgrid=False, showline=True, linecolor=LINE, linewidth=1.5, ticks="",
                     tickfont=dict(color=MUTED), title_font=dict(size=12, color=MUTED),
                     ticklabelstandoff=8)
    fig.update_yaxes(gridcolor=GRID, griddash="dot", zeroline=False, showline=False, ticks="",
                     tickfont=dict(color=MUTED), title_font=dict(size=12, color=MUTED),
                     ticklabelstandoff=8)
    return fig


def soft_fill(hex_color, strength=0.18):
    """A see-through version of a colour that fades to nothing at the bottom of the chart.
    Used under the main lines, so they read as a soft area, like in app dashboards."""
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return dict(type="vertical",
                colorscale=[[0, f"rgba({r},{g},{b},0)"], [1, f"rgba({r},{g},{b},{strength})"]])


def no_data_figure(height=330):
    """Shown instead of an empty or all-zero chart."""
    fig = go.Figure()
    fig.add_annotation(text="No data for this selection", showarrow=False,
                       xref="paper", yref="paper", x=0.5, y=0.5, font=dict(size=15, color=MUTED))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return finish(fig, height)
