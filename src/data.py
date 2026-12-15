"""Load the data from the SQLite database.

One SQL query joins each bet (wagering_transactions) to its player, the player's VIP segment
and the channel. The result has one row per bet.
"""

import sqlite3
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).resolve().parents[1] / "data" / "fishing_game.db"

BETS_SQL = """
SELECT
    w.bet_id,
    w.player_id,
    date(w.bet_datetime) AS bet_date,
    w.wagering_amount,
    w.payout_amount,
    v.vip_id,
    v.vip_name,
    c.channel_name
FROM wagering_transactions AS w
JOIN players      AS p ON p.player_id  = w.player_id
JOIN vip_segments AS v ON v.vip_id     = p.vip_id
JOIN channels     AS c ON c.channel_id = w.channel_id
"""


def connect():
    """Open the database read-only, so the dashboard can never change the data."""
    return sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)


def load_bets():
    """One row per bet. Revenue of a bet = amount bet - amount paid out to the player."""
    with connect() as conn:
        bets = pd.read_sql_query(BETS_SQL, conn)
    bets["bet_date"] = pd.to_datetime(bets["bet_date"])
    bets["revenue"] = bets["wagering_amount"] - bets["payout_amount"]
    return bets


def load_table(sql):
    """Run a small query, e.g. to read the list of VIP segments or channels."""
    with connect() as conn:
        return pd.read_sql_query(sql, conn)


def load_vips():
    return load_table("SELECT vip_id, vip_name FROM vip_segments ORDER BY vip_id")


def load_channels():
    return load_table("SELECT channel_name, launch_date FROM channels ORDER BY channel_id")
