"""View 1 (owner: Gary) - MONITOR.

Question: Is weekly revenue lower than usual?
Metric:   weekly revenue = SUM(wagering_amount - payout_amount) for each Monday-Sunday week.
          Only full 7-day weeks are shown, because a part week would look like a drop.
Usual level: the 12 full weeks that end before the previous period starts.
          Dashed line = their average; grey band = their lowest to highest week.
          A week below the band is marked red.
"""

import pandas as pd
import plotly.graph_objects as go

from src.style import FALL_COLOR, INK, MUTED, PREVIOUS_COLOR, REVIEW_COLOR, finish, no_data_figure

USUAL_WEEKS = 12


def weekly_totals(bets):
    """One row per full Monday-Sunday week, with columns week_start and revenue."""
    days_since_monday = pd.to_timedelta(bets["bet_date"].dt.day_of_week, unit="D")
    with_week = bets.assign(week_start=bets["bet_date"] - days_since_monday)
    weekly = with_week.groupby("week_start").agg(revenue=("revenue", "sum"),
                                                 days=("bet_date", "nunique")).reset_index()
    full_weeks = weekly[weekly["days"] == 7]
    return full_weeks[["week_start", "revenue"]].reset_index(drop=True)


def usual_level(weekly, p):
    """Average, lowest and highest of the 12 full weeks before the previous period.
    Returns None if fewer than 4 such weeks exist."""
    week_end = weekly["week_start"] + pd.Timedelta(days=6)
    history = weekly[week_end < pd.Timestamp(p["prev_start"])].tail(USUAL_WEEKS)
    if len(history) < 4:
        return None
    return {"average": history["revenue"].mean(), "low": history["revenue"].min(),
            "high": history["revenue"].max(), "first_week": history["week_start"].min(),
            "weeks": len(history)}


def review_weeks(weekly, p):
    """Full weeks that lie inside the review period."""
    week_end = weekly["week_start"] + pd.Timedelta(days=6)
    inside = (weekly["week_start"] >= pd.Timestamp(p["start"])) & (week_end <= pd.Timestamp(p["end"]))
    return weekly[inside]


def headline(bets, p):
    """One sentence that answers the view's question."""
    weekly = weekly_totals(bets)
    usual = usual_level(weekly, p)
    weeks = review_weeks(weekly, p)
    if usual is None:
        return "Weekly revenue (too little earlier data to know the usual level)"
    if weeks.empty:
        return "Weekly revenue (choose at least one full Mon-Sun week to compare)"
    gap = 100 * (weeks["revenue"].mean() - usual["average"]) / usual["average"]
    below = (weeks["revenue"] < usual["low"]).sum()
    direction = "below" if gap < 0 else "above"
    week_word = "week" if len(weeks) == 1 else "weeks"
    return (f"Weekly revenue is {abs(gap):.0f}% {direction} usual "
            f"({below} of {len(weeks)} review {week_word} below the usual range)")


def make_figure(bets, p):
    weekly = weekly_totals(bets)
    if weekly.empty:
        return no_data_figure()
    usual = usual_level(weekly, p)
    fig = go.Figure()
    dot_colors = [INK] * len(weekly)                 # normal week: small dark dot
    dot_sizes = [7] * len(weekly)
    if usual:
        x0, x1 = usual["first_week"], weekly["week_start"].max()
        fig.add_trace(go.Scatter(x=[x0, x1, x1, x0],
                                 y=[usual["low"], usual["low"], usual["high"], usual["high"]],
                                 fill="toself", mode="lines", line=dict(width=0),
                                 fillcolor="rgba(31,42,58,0.10)", hoverinfo="skip"))
        fig.add_trace(go.Scatter(x=[x0, x1], y=[usual["average"], usual["average"]], mode="lines",
                                 line=dict(color=MUTED, dash="dot", width=1),
                                 hovertemplate="Usual average: %{y:,.0f}<extra></extra>"))
        fig.add_annotation(x=x0, y=usual["high"], text="Usual range", showarrow=False,
                           xanchor="left", yanchor="bottom", font=dict(size=11, color=MUTED))
        for i, (week, value) in enumerate(zip(weekly["week_start"], weekly["revenue"])):
            if week >= usual["first_week"] and value < usual["low"]:
                dot_colors[i] = FALL_COLOR               # below the usual range: big red dot
                dot_sizes[i] = 13
    fig.add_trace(go.Scatter(x=weekly["week_start"], y=weekly["revenue"], mode="lines+markers",
                             line=dict(color=INK, width=2.5),   # no area fill: the grey band and shading are enough
                             marker=dict(size=dot_sizes, color=dot_colors,
                                         line=dict(color="white", width=1.5)),     # white ring on each dot
                             hovertemplate="Week of %{x|%d %b}<br>%{y:,.0f} credits<extra></extra>"))
    # Shade the two periods being compared, with a small label on top of each.
    # "Before" sits at the bottom and "Review" at the top, so they never overlap on small screens.
    font = dict(size=11, color=MUTED)
    fig.add_vrect(x0=p["prev_start"], x1=p["prev_end"] + pd.Timedelta(days=1),
                  fillcolor=PREVIOUS_COLOR, opacity=0.18, line_width=0, layer="below",
                  annotation_text="Before", annotation_position="bottom left", annotation_font=font)
    fig.add_vrect(x0=p["start"], x1=p["end"] + pd.Timedelta(days=1),
                  fillcolor=REVIEW_COLOR, opacity=0.1, line_width=0, layer="below",
                  annotation_text="Review", annotation_position="top left", annotation_font=font)
    fig.update_yaxes(rangemode="tozero")
    # Fix the date range: from just before the first week to the end of the review period.
    fig.update_xaxes(tickformat="%d %b", range=[weekly["week_start"].min() - pd.Timedelta(days=4),
                                                 p["end"] + pd.Timedelta(days=1)])
    return finish(fig, unit="Credits per week", crosshair=True)
