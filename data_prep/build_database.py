"""Build the cleaned project database (data/fishing_game.db) from the v1 synthetic source.

The v1 file is fully synthetic (AI-generated) coursework data. This script keeps its
players, channels, fish types and bets, and makes four documented changes so that the
data support the dashboard's decision more clearly:

1. Remove the wash-player label: it was assigned at random and is unrelated to behaviour.
2. Remove the two pre-built views (player_activity_status, dashboard_transactions);
   the dashboard joins the tables itself, so every metric is visible in its SQL.
3. Re-draw the hour of each bet with an evening peak (the v1 hours were perfectly uniform).
   The date of every bet is unchanged, so daily and weekly totals are not affected.
4. Re-draw payouts with a fixed return-to-player (RTP) rate per fish type that does not
   change over time. In v1 a payout shift from 20 Nov overlapped the VIP decline, so a
   fall in gaming revenue could not be attributed to either cause.

Run from the project folder:  python data_prep/build_database.py
"""

import sqlite3
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "source" / "fishing_game_v1.db"
TARGET = ROOT / "data" / "fishing_game.db"
SEED = 2026

# Share of bets placed in each hour (00-23): quiet overnight, peak 20:00-23:00.
HOUR_WEIGHTS = np.array([
    3.0, 2.0, 1.2, 0.8, 0.6, 0.6, 0.8, 1.2, 1.8, 2.4, 2.8, 3.2,
    3.8, 3.8, 3.4, 3.4, 3.8, 4.4, 5.2, 6.4, 7.6, 8.0, 7.4, 5.2,
])

# Target return-to-player rate (payout / wagering) per fish_id, constant over time.
FISH_RTP = {1: 0.84, 2: 0.84, 3: 0.82, 4: 0.80, 5: 0.82, 6: 0.86, 7: 0.85, 8: 0.86}
WIN_PROBABILITY = 0.85  # share of bets that pay anything

SCHEMA = """
CREATE TABLE vip_segments (
    vip_id   INTEGER PRIMARY KEY,
    vip_name TEXT NOT NULL UNIQUE
);
CREATE TABLE players (
    player_id         INTEGER PRIMARY KEY,
    vip_id            INTEGER NOT NULL REFERENCES vip_segments(vip_id),
    registration_date TEXT NOT NULL
);
CREATE TABLE channels (
    channel_id   INTEGER PRIMARY KEY,
    channel_name TEXT NOT NULL UNIQUE,
    launch_date  TEXT NOT NULL
);
CREATE TABLE fish_types (
    fish_id   INTEGER PRIMARY KEY,
    fish_name TEXT NOT NULL UNIQUE
);
CREATE TABLE wagering_transactions (
    bet_id          INTEGER PRIMARY KEY,
    player_id       INTEGER NOT NULL REFERENCES players(player_id),
    channel_id      INTEGER NOT NULL REFERENCES channels(channel_id),
    fish_id         INTEGER NOT NULL REFERENCES fish_types(fish_id),
    bet_datetime    TEXT NOT NULL,
    wagering_amount INTEGER NOT NULL CHECK (wagering_amount > 0),
    payout_amount   INTEGER NOT NULL CHECK (payout_amount >= 0)
);
CREATE TABLE dataset_metadata (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE INDEX idx_bets_datetime ON wagering_transactions(bet_datetime);
CREATE INDEX idx_bets_player ON wagering_transactions(player_id);
CREATE INDEX idx_players_vip ON players(vip_id);
"""

METADATA = {
    "data_source": "Fully synthetic data for PDDS coursework; no real player records.",
    "version": "v2 (cleaned by data_prep/build_database.py from v1)",
    "date_start": "2026-06-04",
    "date_end": "2026-11-30",
    "amount_unit": "fictional game credits (integer, not real currency)",
    "row_grain": "wagering_transactions: one row per bet.",
    "gaming_revenue": "GGR = SUM(wagering_amount) - SUM(payout_amount).",
    "active_players": "COUNT(DISTINCT player_id) with at least one bet in the selected scope.",
    "vip_status": "Fixed VIP segment for the whole period.",
    "festival_launch": "2026-11-15 (channel_id 5).",
    "scenario": "Weekend peaks; Festival channel draws play from Main after 15 Nov; "
                "VIP2-VIP4 activity falls from 20 Nov. Simulated, not causal evidence.",
    "v2_changes": "Removed random wash label and pre-built views; evening-peak bet hours; "
                  "payouts re-drawn with constant RTP per fish type.",
}


def main() -> None:
    rng = np.random.default_rng(SEED)
    src = sqlite3.connect(f"file:{SOURCE}?mode=ro", uri=True)
    if TARGET.exists():
        TARGET.unlink()
    dst = sqlite3.connect(TARGET)
    dst.executescript(SCHEMA)

    dst.executemany("INSERT INTO vip_segments VALUES (?, ?)",
                    src.execute("SELECT vip_id, vip_name FROM vip_segments"))
    dst.executemany("INSERT INTO players VALUES (?, ?, ?)",
                    src.execute("SELECT player_id, vip_id, registration_date FROM players"))
    dst.executemany("INSERT INTO channels VALUES (?, ?, ?)",
                    src.execute("SELECT channel_id, channel_name, launch_date FROM channels"))
    dst.executemany("INSERT INTO fish_types VALUES (?, ?)",
                    src.execute("SELECT fish_id, fish_name FROM fish_types"))

    bets = src.execute(
        "SELECT bet_id, player_id, channel_id, fish_id, bet_datetime, wagering_amount "
        "FROM wagering_transactions ORDER BY bet_id"
    ).fetchall()
    n = len(bets)

    hours = rng.choice(24, size=n, p=HOUR_WEIGHTS / HOUR_WEIGHTS.sum())
    wins = rng.random(n) < WIN_PROBABILITY
    # Multiplier of a winning bet: gamma with mean 1, scaled so E[payout/wager] = RTP.
    multipliers = rng.gamma(shape=12.0, scale=1 / 12, size=n)

    rows = []
    for i, (bet_id, player_id, channel_id, fish_id, dt, wager) in enumerate(bets):
        new_dt = f"{dt[:10]} {hours[i]:02d}{dt[13:]}"
        payout = 0
        if wins[i]:
            payout = int(round(wager * FISH_RTP[fish_id] / WIN_PROBABILITY * multipliers[i]))
        rows.append((bet_id, player_id, channel_id, fish_id, new_dt, wager, payout))
    dst.executemany("INSERT INTO wagering_transactions VALUES (?, ?, ?, ?, ?, ?, ?)", rows)

    dst.executemany("INSERT INTO dataset_metadata VALUES (?, ?)", METADATA.items())
    dst.commit()

    # Sanity checks: nothing lost, dates unchanged.
    assert dst.execute("SELECT COUNT(*) FROM wagering_transactions").fetchone()[0] == n
    src_days = src.execute("SELECT date(bet_datetime), COUNT(*) FROM wagering_transactions "
                           "GROUP BY 1").fetchall()
    dst_days = dst.execute("SELECT date(bet_datetime), COUNT(*) FROM wagering_transactions "
                           "GROUP BY 1").fetchall()
    assert src_days == dst_days, "daily bet counts changed"
    dst.execute("VACUUM")
    dst.close()
    src.close()
    print(f"Wrote {TARGET} with {n:,} bets.")


if __name__ == "__main__":
    main()
