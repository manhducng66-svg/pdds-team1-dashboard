"""View 4 (owner: Lucas) - EXPLORE.

Question: Did players move from other channels to the new Festival channel?
Metric:   number of bets per day in each channel (COUNT of bets).
          A channel has no line before its launch date (Festival opened on 15 Nov).
"""

import pandas as pd
import plotly.graph_objects as go

from src.periods import FESTIVAL_LAUNCH, filter_dates
from src.style import CHANNEL_COLORS, INK, MUTED, REVIEW_COLOR, finish, no_data_figure, soft_fill


def daily_bets(bets, channels, start, end, vip_id=None):
    """Table: one row per day, one column per channel, value = number of bets."""
    part = filter_dates(bets, start, end)
    if vip_id is not None:
        part = part[part["vip_id"] == vip_id]
    table = part.groupby(["bet_date", "channel_name"]).size().unstack(fill_value=0)
    table = table.reindex(index=pd.date_range(start, end), columns=channels["channel_name"],
                          fill_value=0).astype(float)
    for name, launch in zip(channels["channel_name"], channels["launch_date"]):
        table.loc[table.index < pd.Timestamp(launch), name] = None   # not open yet: no line
    return table


def headline(table):
    launch = pd.Timestamp(FESTIVAL_LAUNCH)
    before = table.loc[table.index < launch, "Main"]
    after = table.loc[table.index >= launch, "Main"]
    if before.empty or after.empty:
        return "Bets per day in each channel"
    return (f"Main fell from {before.mean():.0f} to {after.mean():.0f} bets a day "
            f"after Festival opened (15 Nov)")


def spread(values, gap):
    """Move label heights apart so no two are closer than `gap` (keeps their order)."""
    order = sorted(values, key=values.get)
    placed = {}
    for name in order:
        lowest_allowed = max(placed.values()) + gap if placed else values[name]
        placed[name] = max(values[name], lowest_allowed)
    return placed


def make_figure(table, p):
    if table.fillna(0).sum().sum() == 0:
        return no_data_figure()
    fig = go.Figure()
    for name in table.columns:
        story = name in ("Main", "Festival")          # the two channels the headline is about
        fig.add_trace(go.Scatter(x=table.index, y=table[name], name=name, mode="lines",
                                 line=dict(color=CHANNEL_COLORS[name], width=2.6 if story else 1.2),
                                 # the new Festival channel gets a soft green area underneath
                                 fill="tozeroy" if name == "Festival" else None,
                                 fillgradient=soft_fill(CHANNEL_COLORS[name], 0.22) if name == "Festival" else None,
                                 hovertemplate="%{y:,.0f} bets<extra>" + name + "</extra>"))
    # Write each channel's name at the end of its line instead of using a legend.
    last_values = {name: table[name].dropna().iloc[-1] for name in table.columns
                   if table[name].notna().any()}
    heights = spread(last_values, gap=0.08 * table.max().max())   # at least ~8% of the chart apart
    for name, y in heights.items():
        story = name in ("Main", "Festival")
        fig.add_annotation(x=table.index[-1], y=y, text=name, showarrow=False, xanchor="left",
                           xshift=6, font=dict(size=12, color=CHANNEL_COLORS[name] if story else MUTED))
    fig.add_vrect(x0=p["start"], x1=p["end"] + pd.Timedelta(days=1), fillcolor=REVIEW_COLOR,
                  opacity=0.08, line_width=0, layer="below")
    launch = pd.Timestamp(FESTIVAL_LAUNCH)
    if table.index.min() <= launch <= table.index.max():
        fig.add_vline(x=launch, line=dict(color=INK, dash="dot", width=1))
        fig.add_annotation(x=launch, y=1, yref="paper", text="Festival opens", showarrow=False,
                           xanchor="right", xshift=-4, yanchor="top", font=dict(color=MUTED, size=11))
    fig.update_yaxes(title="Bets per day", rangemode="tozero")
    # Fix the date range to the data; otherwise Plotly widens it to fit the labels (bad on phones).
    fig.update_xaxes(tickformat="%d %b", range=[table.index[0], table.index[-1]])
    fig.update_layout(hovermode="x unified")
    fig = finish(fig)
    fig.update_layout(margin=dict(r=72))              # room for the channel names
    return fig
