"""View 3 (owner: Manh) - EXPLORE.

Question: In which VIP segment AND channel did revenue fall the most?
Metric per cell: change = revenue in the review period - revenue in the previous period
(credits). We show the change in credits, not in %, because a small cell can have a huge %
change that hardly matters. All cells together add up to the change in the revenue card.
Clicking a cell selects that VIP segment for the whole dashboard.
"""

import plotly.graph_objects as go

from src.periods import filter_dates
from src.style import FALL_COLOR, FALL_TINT, INK, PAPER, REVIEW_COLOR, RISE_TINT, finish, fmt_credits, no_data_figure


def revenue_grid(bets, vip_names, channel_names, start, end):
    """Table of revenue: one row per VIP segment, one column per channel."""
    part = filter_dates(bets, start, end)
    grid = part.pivot_table(index="vip_name", columns="channel_name", values="revenue",
                            aggfunc="sum", fill_value=0)
    return grid.reindex(index=vip_names, columns=channel_names, fill_value=0)


def change_grid(bets, vip_names, channel_names, p):
    """Review-period revenue minus previous-period revenue, for every VIP x channel cell."""
    prev = revenue_grid(bets, vip_names, channel_names, p["prev_start"], p["prev_end"])
    cur = revenue_grid(bets, vip_names, channel_names, p["start"], p["end"])
    return cur - prev


def headline(change):
    vip, channel = change.stack().idxmin()      # the cell with the lowest (most negative) value
    value = change.loc[vip, channel]
    if value >= 0:
        return "No VIP segment x channel combination lost revenue"
    return f"Biggest fall: {vip} in {channel} ({fmt_credits(value)} credits)"


def make_figure(change, selected_vip_name):
    if (change == 0).all().all():
        return no_data_figure()
    limit = change.abs().max().max()
    labels = [[fmt_credits(value) for value in row] for row in change.values]
    fig = go.Figure(go.Heatmap(
        z=change.values, x=list(change.columns), y=list(change.index),
        text=labels, texttemplate="%{text}",
        colorscale=[[0, FALL_COLOR], [0.25, FALL_TINT], [0.5, PAPER],
                    [0.75, RISE_TINT], [1, REVIEW_COLOR]], zmin=-limit, zmax=limit,
        showscale=False,                     # every cell is labelled, so no colour scale needed
        xgap=4, ygap=4,                      # gaps between the cells, like tiles
        hovertemplate="%{y} in %{x}<br>Change: %{z:,.0f} credits<extra></extra>"))
    if selected_vip_name:
        row = list(change.index).index(selected_vip_name)
        # a frame just outside the row's tiles (so it does not cut through the gaps)
        fig.add_shape(type="rect", x0=-0.56, x1=len(change.columns) - 0.44, y0=row - 0.56,
                      y1=row + 0.56, line=dict(color=INK, width=2))
    fig.update_yaxes(autorange="reversed")      # VIP0 at the top
    fig = finish(fig, unit="Change in credits (review minus previous)")
    fig.update_xaxes(showline=False, ticks="")  # the cells need no baseline
    fig.update_yaxes(showgrid=False)
    return fig
