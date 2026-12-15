"""Headline numbers (team): review period and previous period."""

from src.periods import filter_dates


def kpis(bets, p):
    """{'revenue': {'prev': .., 'cur': ..}, 'players': {...}, 'bets': {...}}"""
    prev = filter_dates(bets, p["prev_start"], p["prev_end"])
    cur = filter_dates(bets, p["start"], p["end"])
    return {
        "revenue": {"prev": prev["revenue"].sum(), "cur": cur["revenue"].sum()},
        "players": {"prev": prev["player_id"].nunique(), "cur": cur["player_id"].nunique()},
        "bets": {"prev": len(prev), "cur": len(cur)},
    }
