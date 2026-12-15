"""Technical tests. Expected values come from SQL run directly on the database;
actual values come from the same functions the dashboard uses.   Run:  python -m pytest -q
"""

from datetime import date

import pytest

import app
from src.data import connect, load_bets, load_channels, load_vips
from src.kpis import kpis
from src.periods import get_periods
from src.views import channel_shift, vip_channel_heatmap, vip_comparison, weekly_trend

BETS = load_bets()
VIPS = load_vips()
CHANNELS = load_channels()
VIP_NAMES = list(VIPS["vip_name"])
CHANNEL_NAMES = list(CHANNELS["channel_name"])
DEFAULT = get_periods(date(2026, 11, 16), date(2026, 11, 29))

REVENUE_SQL = """
SELECT SUM(w.wagering_amount - w.payout_amount)
FROM wagering_transactions w
JOIN players p      ON p.player_id  = w.player_id
JOIN vip_segments v ON v.vip_id     = p.vip_id
JOIN channels c     ON c.channel_id = w.channel_id
WHERE date(w.bet_datetime) BETWEEN ? AND ?
"""


def sql(query, *params):
    with connect() as conn:
        return conn.execute(query, params).fetchone()[0]


# --- Data and periods -----------------------------------------------------------------

def test_join_keeps_one_row_per_bet():
    """Joining bets to players and channels must not repeat or lose bets."""
    assert len(BETS) == sql("SELECT COUNT(*) FROM wagering_transactions")
    assert BETS["bet_id"].is_unique


def test_previous_period_has_same_length_and_ends_the_day_before():
    assert (DEFAULT["prev_start"], DEFAULT["prev_end"]) == (date(2026, 11, 2), date(2026, 11, 15))


def test_cleared_date_picker_does_not_crash():
    """Clearing one date in the picker shows a single day instead of an error."""
    assert app.update_kpis(None, "2026-11-10")[0].startswith("Comparing 10 Nov - 10 Nov")
    assert app.update_kpis("2026-11-20", None)[0].startswith("Comparing 20 Nov - 20 Nov")


def test_end_before_start_is_rejected():
    with pytest.raises(ValueError):
        get_periods(date(2026, 11, 20), date(2026, 11, 19))


# --- KPI cards --------------------------------------------------------------------------

def test_revenue_card_matches_sql():
    assert kpis(BETS, DEFAULT)["revenue"]["cur"] == sql(REVENUE_SQL, "2026-11-16", "2026-11-29")


def test_active_players_card_matches_sql():
    expected = sql("SELECT COUNT(DISTINCT player_id) FROM wagering_transactions "
                   "WHERE date(bet_datetime) BETWEEN '2026-11-02' AND '2026-11-15'")
    assert kpis(BETS, DEFAULT)["players"]["prev"] == expected


def test_single_day_includes_the_whole_day():
    """Start = end = 29 Nov must count every bet from 00:00 to 23:59."""
    expected = sql("SELECT COUNT(*) FROM wagering_transactions "
                   "WHERE bet_datetime >= '2026-11-29' AND bet_datetime < '2026-11-30'")
    one_day = get_periods(date(2026, 11, 29), date(2026, 11, 29))
    assert kpis(BETS, one_day)["bets"]["cur"] == expected


# --- One displayed value per view (same checks as docs/value_checks.md) -------------------

def test_view1_week_of_23_nov_matches_sql():
    weekly = weekly_trend.weekly_totals(BETS).set_index("week_start")["revenue"]
    assert weekly.loc["2026-11-23"] == sql(REVENUE_SQL, "2026-11-23", "2026-11-29")
    # Data start Thu 4 Jun and end Mon 30 Nov: those part weeks are left out.
    assert weekly.index.min().date() == date(2026, 6, 8)
    assert weekly.index.max().date() == date(2026, 11, 23)


def test_view2_vip3_matches_sql():
    query = REVENUE_SQL + " AND v.vip_name = 'VIP3'"
    row = vip_comparison.vip_table(BETS, VIPS, DEFAULT).set_index("vip_name").loc["VIP3"]
    assert row["previous"] == sql(query, "2026-11-02", "2026-11-15")
    assert row["review"] == sql(query, "2026-11-16", "2026-11-29")


def test_view3_vip3_main_cell_matches_sql():
    query = REVENUE_SQL + " AND v.vip_name = 'VIP3' AND c.channel_name = 'Main'"
    expected = sql(query, "2026-11-16", "2026-11-29") - sql(query, "2026-11-02", "2026-11-15")
    change = vip_channel_heatmap.change_grid(BETS, VIP_NAMES, CHANNEL_NAMES, DEFAULT)
    assert change.loc["VIP3", "Main"] == expected


def test_view4_festival_on_20_nov_matches_sql():
    expected = sql("SELECT COUNT(*) FROM wagering_transactions w JOIN channels c "
                   "ON c.channel_id = w.channel_id WHERE c.channel_name = 'Festival' "
                   "AND date(w.bet_datetime) = '2026-11-20'")
    table = channel_shift.daily_bets(BETS, CHANNELS, DEFAULT["prev_start"], DEFAULT["end"])
    assert table.loc["2026-11-20", "Festival"] == expected


# --- The views agree with each other --------------------------------------------------------

def test_heatmap_cells_add_up_to_revenue_card_change():
    k = kpis(BETS, DEFAULT)["revenue"]
    change = vip_channel_heatmap.change_grid(BETS, VIP_NAMES, CHANNEL_NAMES, DEFAULT)
    assert change.sum().sum() == pytest.approx(k["cur"] - k["prev"])


def test_vip_bars_add_up_to_revenue_card():
    table = vip_comparison.vip_table(BETS, VIPS, DEFAULT)
    assert table["review"].sum() == pytest.approx(kpis(BETS, DEFAULT)["revenue"]["cur"])


def test_vip_focus_filters_views_1_and_4_but_not_the_cards():
    all_lines = app.update_channels("2026-11-16", "2026-11-29", None)[0]
    vip3_lines = app.update_channels("2026-11-16", "2026-11-29", 4)[0]
    assert max(vip3_lines.data[0].y) < max(all_lines.data[0].y)
    cards = app.update_kpis("2026-11-16", "2026-11-29")
    assert cards[3] == app.fmt_credits(kpis(BETS, DEFAULT)["revenue"]["cur"])


def test_clicking_a_heatmap_cell_selects_its_vip_segment(monkeypatch):
    fake_ctx = type("FakeContext", (), {"triggered_id": "heatmap-graph"})()
    monkeypatch.setattr(app, "ctx", fake_ctx)
    assert app.click_to_select(None, {"points": [{"x": "Main", "y": "VIP3"}]}) == 4


# --- Unusual situations -------------------------------------------------------------------

def test_festival_has_no_line_before_launch():
    table = channel_shift.daily_bets(BETS, CHANNELS, date(2026, 11, 10), date(2026, 11, 20))
    assert table.loc[:"2026-11-14", "Festival"].isna().all()
    assert table.loc["2026-11-15":, "Festival"].notna().all()


def test_no_previous_value_shows_na_not_infinity():
    p = get_periods(date(2026, 11, 15), date(2026, 11, 28))
    festival_only = BETS[BETS["channel_name"] == "Festival"]
    table = vip_comparison.vip_table(festival_only, VIPS, p)
    assert table["pct_change"].isna().all()


def test_empty_selection_shows_no_data_message():
    fig = weekly_trend.make_figure(BETS.iloc[0:0], DEFAULT)
    assert fig.layout.annotations[0].text == "No data for this selection"


def test_incomplete_previous_period_shows_warning():
    out = app.update_kpis("2026-06-04", "2026-06-17")
    assert out[2] is True and "before the data begin" in out[1]


# --- Usual level in View 1 ---------------------------------------------------------------

def test_usual_level_uses_the_12_weeks_before_the_previous_period():
    level = weekly_trend.usual_level(weekly_trend.weekly_totals(BETS), DEFAULT)
    assert level["first_week"].date() == date(2026, 8, 10)   # 10 Aug - 1 Nov = 12 weeks
    expected = sql(
        "SELECT AVG(week_total) FROM (SELECT SUM(wagering_amount - payout_amount) AS week_total "
        "FROM wagering_transactions WHERE date(bet_datetime) BETWEEN '2026-08-10' AND '2026-11-01' "
        "GROUP BY CAST((julianday(date(bet_datetime)) - julianday('2026-08-10')) / 7 AS INTEGER))")
    assert level["average"] == pytest.approx(expected)


def test_no_usual_level_without_enough_history():
    early = get_periods(date(2026, 6, 22), date(2026, 6, 28))
    assert weekly_trend.usual_level(weekly_trend.weekly_totals(BETS), early) is None
    assert "too little earlier data" in weekly_trend.headline(BETS, early)
