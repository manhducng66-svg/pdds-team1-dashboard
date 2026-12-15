"""The review period chosen by the user and the previous period it is compared with.

The previous period has the same number of days and ends the day before the review period
starts. Both periods include their first and last day.
"""

from datetime import date, timedelta

import pandas as pd

DATA_START = date(2026, 6, 4)
DATA_END = date(2026, 11, 30)
FESTIVAL_LAUNCH = date(2026, 11, 15)

# Default: the last two full weeks (Mon 16 Nov - Sun 29 Nov).
DEFAULT_START = date(2026, 11, 16)
DEFAULT_END = date(2026, 11, 29)


def get_periods(start, end):
    """Return the review period and the previous period as a dictionary of dates."""
    if end < start:
        raise ValueError("The end date must not be before the start date.")
    days = (end - start).days + 1
    return {
        "start": start,
        "end": end,
        "days": days,
        "prev_start": start - timedelta(days=days),
        "prev_end": start - timedelta(days=1),
    }


def read_picker(start_date, end_date):
    """Turn the date picker's text values into a periods dictionary."""
    start = date.fromisoformat(start_date[:10]) if start_date else None
    end = date.fromisoformat(end_date[:10]) if end_date else None
    if start is None and end is None:
        start, end = DEFAULT_START, DEFAULT_END
    elif start is None:          # only the end date is set: show that one day
        start = end
    elif end is None:            # only the start date is set: show that one day
        end = start
    return get_periods(start, end)


def filter_dates(bets, start, end):
    """Bets placed from start to end, both days included."""
    keep = (bets["bet_date"] >= pd.Timestamp(start)) & (bets["bet_date"] <= pd.Timestamp(end))
    return bets[keep]


def describe(p):
    """Plain sentence shown under the date picker."""
    return (f"Comparing {p['start']:%d %b} - {p['end']:%d %b} ({p['days']} days) with the "
            f"{p['days']} days before ({p['prev_start']:%d %b} - {p['prev_end']:%d %b}).")
