"""Late-November Revenue Review - Dash dashboard.

User:     the operations team leader of a fish-shooting game.
Decision: which VIP segment and which channel should the team investigate first,
          after revenue fell in late November?

Run locally:  python app.py   -> open http://127.0.0.1:8050
On Render:    gunicorn app:server
"""

import dash_bootstrap_components as dbc
from dash import Dash, Input, Output, callback, ctx, dcc, html, no_update

from src.data import load_bets, load_channels, load_vips
from src.kpis import kpis
from src.periods import DATA_END, DATA_START, DEFAULT_END, DEFAULT_START, describe, read_picker
from src.style import fmt_credits, fmt_pct, pct_change
from src.views import channel_shift, vip_channel_heatmap, vip_comparison, weekly_trend

BETS = load_bets()
VIPS = load_vips()
CHANNELS = load_channels()
VIP_NAMES = list(VIPS["vip_name"])
CHANNEL_NAMES = list(CHANNELS["channel_name"])
NAME_TO_ID = dict(zip(VIPS["vip_name"], VIPS["vip_id"]))
ID_TO_NAME = dict(zip(VIPS["vip_id"], VIPS["vip_name"]))

# Fonts: Outfit for headlines and big numbers, IBM Plex Sans for everything else.
FONTS = ("https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600"
         "&family=IBM+Plex+Sans:wght@400;500;600&display=swap")

app = Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP, FONTS], title="Revenue Review")
server = app.server  # used by gunicorn on Render

NO_TOOLBAR = {"displayModeBar": False}


# ---------- Layout ----------
# Soft-UI (neumorphism) panels: same blue-grey as the page, raised by two soft shadows.
# The fish photo (assets/fish.jpg) is only in the title band.
# The control bar stays at the top while scrolling. Top to bottom:
#   title -> controls (stay at the top while scrolling) -> the short answer and the three
#   headline numbers -> the four views as evidence (what, who, where, why).
# Views sit two per row on wide screens (xl) and one per row on smaller ones.
# All the styling lives in assets/style.css; here we only name the parts.

def view_block(number, owner, title_id, graph_id, note, clickable=False):
    """One view: who built it, a headline (filled in by a callback), the chart and a short note."""
    return html.Section([
        html.P(f"View {number} · built by {owner}", className="view-label"),
        html.H2(id=title_id, className="view-title"),
        dcc.Graph(id=graph_id, config=NO_TOOLBAR, className="view-graph"),
        html.P(note, className="view-note"),
    ], className="panel view clickable" if clickable else "panel view")


def kpi(name, label):
    return html.Div([
        html.Div(label, className="kpi-label"),
        html.Div(id=f"{name}-value", className="kpi-value"),
        html.Div(id=f"{name}-change", className="kpi-change"),
    ], className="kpi")


toolbar = html.Div([
    html.Div([
        html.Label("1. Choose the review period", htmlFor="period", className="control-label"),
        dcc.DatePickerRange(id="period", min_date_allowed=DATA_START, max_date_allowed=DATA_END,
                            start_date=DEFAULT_START, end_date=DEFAULT_END,
                            display_format="D MMM YYYY", first_day_of_week=1, minimum_nights=0),
        html.Div([html.Span(id="period-text"),
                  html.Span(f" Data available: {DATA_START:%d %b} - {DATA_END:%d %b %Y}.")],
                 className="control-hint"),
    ], className="control control-period"),
    html.Div([
        html.Label("2. Focus on one VIP segment (optional)", htmlFor="vip-select",
                   className="control-label"),
        dcc.Dropdown(id="vip-select", placeholder="All VIP segments", clearable=True,
                     searchable=False, maxHeight=260,     # only 5 choices: show all, no search box
                     options=[{"label": name, "value": int(vip_id)}
                              for vip_id, name in ID_TO_NAME.items()]),
        html.Div("You can also click a bar in View 2 or a cell in View 3.", className="control-hint"),
    ], className="control control-vip"),
], className="toolbar")

app.layout = html.Div([
    html.Header([
        html.P("Operations review · fictional game data", className="kicker"),
        html.H1("Late-November Revenue Review", className="page-title"),
        html.P(["Which VIP segment and channel should the operations team investigate first? ",
                html.B("Revenue"), " = amount players bet minus amount paid back to them "
                "(game credits)."], className="page-lede"),
    ], className="masthead"),
    toolbar,
    dbc.Alert(id="period-warning", color="warning", is_open=False, className="period-warning"),

    html.Section([
        html.Div([
            html.H2("The short answer", className="kicker"),
            html.Span(id="summary-scope", className="scope-badge"),   # shown while a VIP is selected
        ], className="summary-head"),
        html.P(id="lead", className="lead"),
        html.Div([
            kpi("revenue", "Revenue (credits)"),
            kpi("players", "Active players (placed at least one bet)"),
            kpi("bets", "Bets placed"),
        ], className="kpis"),
        html.P("These numbers always cover all VIP segments.", className="kpi-note"),
    ], className="panel summary"),

    dbc.Row([
        dbc.Col(view_block(1, "Gary", "trend-title", "trend-graph",
                           "Each point = one full week (Mon-Sun). Grey band = usual range of the 12 "
                           "weeks before; red point = lower than that. Shading: previous (grey) "
                           "and review (blue) period."), xl=7),
        dbc.Col(view_block(2, "Jenny", "vip-title", "vip-graph",
                           "Grey = previous period, blue = review period, label = % change. "
                           "Click a bar to focus the dashboard on that VIP segment.",
                           clickable=True), xl=5),
        dbc.Col(view_block(3, "Manh", "heatmap-title", "heatmap-graph",
                           "Each cell = review-period revenue minus previous-period revenue. "
                           "Red = fell, blue = rose. Festival is blue because it only opened on "
                           "15 Nov. Click a cell to focus the dashboard on its VIP segment (the whole row).",
                           clickable=True), xl=6),
        dbc.Col(view_block(4, "Lucas", "channel-title", "channel-graph",
                           "Number of bets per day in each channel, previous and review period. "
                           "Blue shading = review period."), xl=6),
    ], className="views g-4 mt-1"),

    html.Footer(["Synthetic data made for a course project. The dashboard shows where to look, "
                 "not why it happened. Title photo: ",
                 html.A("krzhck on Unsplash",
                        href="https://unsplash.com/photos/a-school-of-fish-swimming-in-unison-rKqOfT69sL8",
                        target="_blank", rel="noopener"), "."], className="page-footer"),
], className="page")


# ---------- Callbacks ----------

@callback(
    Output("vip-select", "value"),
    Input("vip-graph", "clickData"),
    Input("heatmap-graph", "clickData"),
    prevent_initial_call=True,
)
def click_to_select(bar_click, cell_click):
    """When the user clicks a VIP bar (View 2) or a heatmap cell (View 3),
    put that VIP segment in the dropdown."""
    if ctx.triggered_id == "vip-graph":
        name = bar_click["points"][0]["x"]      # bars: VIP segment is on the x-axis
    else:
        name = cell_click["points"][0]["y"]     # heatmap: VIP segment is on the y-axis
    return int(NAME_TO_ID[name]) if name in NAME_TO_ID else no_update


@callback(Output("summary-scope", "children"), Input("vip-select", "value"))
def summary_scope(vip_id):
    """The short answer and the three numbers always cover all VIP segments.
    While one VIP is selected in the views, a small tag says so, to avoid confusion."""
    if vip_id is None:
        return ""
    return f"All VIP segments (not only {ID_TO_NAME[vip_id]})"


def change_text(previous, current, money):
    """A small coloured badge '-8.1%' followed by 'vs 298.9k in the previous period'.
    Red = fell, green = rose, grey = changed by less than 1% (not worth attention)."""
    change = pct_change(previous, current)
    if change is None:
        return html.Span("No previous value to compare", className="text-muted")
    if abs(change) < 1:
        tone = "flat"
    else:
        tone = "down" if change < 0 else "up"
    before = fmt_credits(previous) if money else f"{previous:,}"
    return [html.Span(fmt_pct(change), className=f"delta delta-{tone}"),
            html.Span(f" vs {before} in the previous period")]


@callback(
    Output("period-text", "children"),
    Output("period-warning", "children"),
    Output("period-warning", "is_open"),
    Output("revenue-value", "children"), Output("revenue-change", "children"),
    Output("players-value", "children"), Output("players-change", "children"),
    Output("bets-value", "children"), Output("bets-change", "children"),
    Input("period", "start_date"),
    Input("period", "end_date"),
)
def update_kpis(start_date, end_date):
    """When the period changes, recompute the three headline numbers (all segments)."""
    p = read_picker(start_date, end_date)
    k = kpis(BETS, p)
    warning = ""
    if p["prev_start"] < DATA_START:
        warning = (f"The previous period starts on {p['prev_start']:%d %b}, before the data begin "
                   f"({DATA_START:%d %b}), so the comparison is incomplete.")
    return (
        describe(p), warning, warning != "",
        fmt_credits(k["revenue"]["cur"]), change_text(k["revenue"]["prev"], k["revenue"]["cur"], True),
        f"{k['players']['cur']:,}", change_text(k["players"]["prev"], k["players"]["cur"], False),
        f"{k['bets']['cur']:,}", change_text(k["bets"]["prev"], k["bets"]["cur"], False),
    )


@callback(
    Output("lead", "children"),
    Input("period", "start_date"),
    Input("period", "end_date"),
)
def update_lead(start_date, end_date):
    """The short answer at the top: the main findings in one paragraph (all VIP segments).
    It reuses the headlines of the revenue card, View 3 and View 4."""
    p = read_picker(start_date, end_date)
    revenue = kpis(BETS, p)["revenue"]
    change = pct_change(revenue["prev"], revenue["cur"])
    if change is None:
        first = f"Revenue in this period: {fmt_credits(revenue['cur'])} credits."
    else:
        word = "fell" if change < 0 else "rose"
        first = f"Revenue {word} {abs(change):.1f}% to {fmt_credits(revenue['cur'])} credits."
    cells = vip_channel_heatmap.change_grid(BETS, VIP_NAMES, CHANNEL_NAMES, p)
    sentences = [html.Strong(first), " ", vip_channel_heatmap.headline(cells) + "."]
    first_day = max(p["prev_start"], DATA_START)
    channel_sentence = channel_shift.headline(channel_shift.daily_bets(BETS, CHANNELS, first_day, p["end"]))
    if channel_sentence.startswith("Main"):       # skip it when Festival is outside the dates
        sentences += [" ", channel_sentence + "."]
    return sentences


@callback(
    Output("trend-graph", "figure"),
    Output("trend-title", "children"),
    Input("period", "start_date"),
    Input("period", "end_date"),
    Input("vip-select", "value"),
)
def update_trend(start_date, end_date, vip_id):
    """View 1: when the period or VIP focus changes, redraw weekly revenue for that selection."""
    p = read_picker(start_date, end_date)
    bets = BETS if vip_id is None else BETS[BETS["vip_id"] == vip_id]
    who = "" if vip_id is None else f"{ID_TO_NAME[vip_id]}: "
    return weekly_trend.make_figure(bets, p), who + weekly_trend.headline(bets, p)


@callback(
    Output("vip-graph", "figure"),
    Output("vip-title", "children"),
    Input("period", "start_date"),
    Input("period", "end_date"),
    Input("vip-select", "value"),
)
def update_vip_bars(start_date, end_date, vip_id):
    """View 2: when the period changes, compare revenue per VIP segment; highlight the focus."""
    p = read_picker(start_date, end_date)
    table = vip_comparison.vip_table(BETS, VIPS, p)
    return vip_comparison.make_figure(table, vip_id), vip_comparison.headline(table)


@callback(
    Output("heatmap-graph", "figure"),
    Output("heatmap-title", "children"),
    Input("period", "start_date"),
    Input("period", "end_date"),
    Input("vip-select", "value"),
)
def update_heatmap(start_date, end_date, vip_id):
    """View 3: when the period changes, recompute the change in every VIP x channel cell."""
    p = read_picker(start_date, end_date)
    change = vip_channel_heatmap.change_grid(BETS, VIP_NAMES, CHANNEL_NAMES, p)
    return (vip_channel_heatmap.make_figure(change, ID_TO_NAME.get(vip_id)),
            vip_channel_heatmap.headline(change))


@callback(
    Output("channel-graph", "figure"),
    Output("channel-title", "children"),
    Input("period", "start_date"),
    Input("period", "end_date"),
    Input("vip-select", "value"),
)
def update_channels(start_date, end_date, vip_id):
    """View 4: when the period or VIP focus changes, redraw bets per day in each channel."""
    p = read_picker(start_date, end_date)
    first_day = max(p["prev_start"], DATA_START)
    table = channel_shift.daily_bets(BETS, CHANNELS, first_day, p["end"], vip_id)
    who = "" if vip_id is None else f"{ID_TO_NAME[vip_id]}: "
    return channel_shift.make_figure(table, p), who + channel_shift.headline(table)


if __name__ == "__main__":
    app.run(debug=False)
