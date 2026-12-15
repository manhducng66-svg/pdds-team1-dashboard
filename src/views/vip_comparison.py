"""View 2 (owner: Jenny) - COMPARE.

Question: Which VIP segment lost the most revenue?
Metric:   revenue per VIP segment in the previous and in the review period.
          % change = 100 * (review - previous) / previous ("n/a" if previous is 0).
Clicking a pair of bars selects that segment for the whole dashboard.
"""

import plotly.graph_objects as go

from src.periods import filter_dates
from src.style import (FALL_COLOR, PREVIOUS_COLOR, REVIEW_COLOR, RISE_COLOR, finish, fmt_credits,
                       fmt_pct, no_data_figure, pct_change)


def vip_table(bets, vips, p):
    """One row per VIP segment: previous, review, change and pct_change."""
    prev = filter_dates(bets, p["prev_start"], p["prev_end"]).groupby("vip_name")["revenue"].sum()
    cur = filter_dates(bets, p["start"], p["end"]).groupby("vip_name")["revenue"].sum()
    table = vips.copy()
    table["previous"] = table["vip_name"].map(prev).fillna(0)
    table["review"] = table["vip_name"].map(cur).fillna(0)
    table["change"] = table["review"] - table["previous"]
    table["pct_change"] = [pct_change(a, b) for a, b in zip(table["previous"], table["review"])]
    return table


def headline(table):
    worst = table.loc[table["change"].idxmin()]
    if worst["change"] >= 0:
        return "No VIP segment lost revenue"
    return (f"{worst['vip_name']} lost the most revenue: {fmt_credits(worst['change'])} credits "
            f"({fmt_pct(worst['pct_change'])})")


def make_figure(table, selected_vip):
    if table["previous"].sum() == 0 and table["review"].sum() == 0:
        return no_data_figure()
    # Fade the segments that are not selected.
    opacity = [1.0 if selected_vip in (None, vip) else 0.35 for vip in table["vip_id"]]
    fig = go.Figure()
    fig.add_trace(go.Bar(name="Previous period", x=table["vip_name"], y=table["previous"],
                         marker=dict(color=PREVIOUS_COLOR, opacity=opacity),
                         hovertemplate="%{x}, previous: %{y:,.0f} credits<extra></extra>"))
    fig.add_trace(go.Bar(name="Review period", x=table["vip_name"], y=table["review"],
                         marker=dict(color=REVIEW_COLOR, opacity=opacity),
                         hovertemplate="%{x}, review: %{y:,.0f} credits<extra></extra>"))
    for (_, row), fade in zip(table.iterrows(), opacity):
        color = FALL_COLOR if row["change"] < 0 else RISE_COLOR
        fig.add_annotation(x=row["vip_name"], y=max(row["previous"], row["review"]), yshift=12,
                           text=fmt_pct(row["pct_change"]), showarrow=False,
                           font=dict(color=color, size=12, weight=600),
                           bgcolor="white", borderpad=3,        # small white tag behind the %
                           opacity=fade)                          # faded like its bars
    fig.update_layout(barmode="group")
    fig.update_yaxes(title="Credits", tickformat=",.0f")
    fig.update_xaxes(title="VIP level (0 = lowest, 4 = highest)")
    return finish(fig, legend=True)
