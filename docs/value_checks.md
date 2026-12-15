# Displayed-value checks (one per view)

Each check compares the value the dashboard displays with an **independent SQL query**
run directly on `data/fishing_game.db` (for example in DB Browser for SQLite).
All checks use the default selection: review period **16-29 Nov 2026**, previous period
**2-15 Nov 2026**, all VIP segments unless stated. Revenue = wagering - payout. Results recorded on 11 Dec 2026 with
database v2. The same comparisons are automated in `tests/test_dashboard.py`.

Each member should **re-run their own check** (open the dashboard, read the value,
run the SQL) and keep a screenshot for journal Appendix A.

## Gary - View 1, weekly trend

Selection: point "Week of 23 Nov" (hover).

```sql
SELECT SUM(wagering_amount) - SUM(payout_amount) AS revenue
FROM wagering_transactions
WHERE date(bet_datetime) BETWEEN '2026-11-23' AND '2026-11-29';
```

| Expected (SQL) | Actual (dashboard hover) | Result |
|---|---|---|
| 115,897 credits | 115,897 credits | Pass |

## Jenny - View 2, VIP comparison

Selection: VIP3 bars (hover) and the % label.

```sql
SELECT SUM(w.wagering_amount - w.payout_amount) AS revenue
FROM wagering_transactions AS w
JOIN players      AS p ON p.player_id = w.player_id
JOIN vip_segments AS v ON v.vip_id    = p.vip_id
WHERE v.vip_name = 'VIP3'
  AND date(w.bet_datetime) BETWEEN '2026-11-02' AND '2026-11-15';   -- then '2026-11-16'..'2026-11-29'
```

| Expected (SQL) | Actual (dashboard) | Result |
|---|---|---|
| Previous 80,232; review 63,156; change = 63,156 - 80,232 = -17,076, i.e. 100 x -17,076 / 80,232 = -21.3% | Hover 80,232 / 63,156; label -21.3%; headline "-17.1k credits (-21.3%)" | Pass |

## Manh - View 3, VIP x channel heatmap

Selection: cell VIP3 x Main.

```sql
SELECT SUM(w.wagering_amount - w.payout_amount) AS revenue
FROM wagering_transactions AS w
JOIN players      AS p ON p.player_id  = w.player_id
JOIN vip_segments AS v ON v.vip_id     = p.vip_id
JOIN channels     AS c ON c.channel_id = w.channel_id
WHERE v.vip_name = 'VIP3' AND c.channel_name = 'Main'
  AND date(w.bet_datetime) BETWEEN '2026-11-02' AND '2026-11-15';   -- then '2026-11-16'..'2026-11-29'
```

| Expected (SQL) | Actual (dashboard) | Result |
|---|---|---|
| Previous 27,334; review 13,322; change = 13,322 - 27,334 = -14,012 (-51.3%) | Cell "-14.0k"; hover -14,012 | Pass |

Extra consistency check: the 25 cells add up to the change in the Revenue card (-24.1k).

## Lucas - View 4, channel lines

Selection: all VIP segments, Festival line on Fri 20 Nov (hover).

```sql
SELECT COUNT(*) AS bets
FROM wagering_transactions AS w
JOIN channels AS c ON c.channel_id = w.channel_id
WHERE c.channel_name = 'Festival' AND date(w.bet_datetime) = '2026-11-20';
```

| Expected (SQL) | Actual (dashboard hover) | Result |
|---|---|---|
| 262 bets | Hover "Festival, 20 Nov: 262 bets" | Pass |

Edge case: on 14 Nov (before launch) the Festival line has no point, not a zero.
