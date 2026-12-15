# Late-November Revenue Review (PDDS 2026, Team 1)

Live dashboard: https://pdds-team1-revenue-review.onrender.com (free plan: the first visit
after a quiet period can take about a minute) · Code: https://github.com/manhducng66-svg/pdds-team1-dashboard

A Dash dashboard for the **operations team leader** of a fish-shooting game.
After looking at it, the leader can decide **which VIP segment and which channel to
investigate first** after revenue fell in late November 2026 (tactical decision,
reviewed over weeks).

| View | Question | Purpose | Owner | Code |
|---|---|---|---|---|
| KPI cards | How much did revenue, active players and bets change? | Inform | Team | `src/kpis.py` |
| 1. Weekly trend | Is weekly revenue lower than usual? | Monitor | Gary | `src/views/weekly_trend.py` |
| 2. VIP comparison | Which VIP segment lost the most revenue? | Compare | Jenny | `src/views/vip_comparison.py` |
| 3. VIP x channel heatmap | In which VIP segment and channel did revenue fall most? | Explore | Manh | `src/views/vip_channel_heatmap.py` |
| 4. Channel lines | Did players move to the new Festival channel? | Explore | Lucas | `src/views/channel_shift.py` |

**Interactions**
- When the **review period** changes, the app works out the previous period (same number of days,
  just before) and updates the short answer at the top, the KPI numbers and all four views,
  including each view's headline.
- When a **VIP segment** is chosen (dropdown, or a click on a bar in view 2 or a cell in view 3),
  views 1 and 4 show only that segment and views 2-3 highlight it. The "x" in the dropdown clears it.

Each view has its own small callback in `app.py` (`update_trend`, `update_vip_bars`,
`update_heatmap`, `update_channels`), so each member can point to the code for their view. The short answer at the top has its own callback (`update_lead`).

## Run it locally

```bash
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py                     # open http://127.0.0.1:8050
```

Run the technical tests (21 checks against independent SQL):

```bash
python -m pytest -q
```

## Put it on GitHub

This folder is already a git repository with a first commit. Create an empty repository on
GitHub (no README, no .gitignore), then from this folder:

```bash
git remote add origin https://github.com/<user>/<repo>.git
git push -u origin main
```

If the repository is private, add the TAs and the instructor as collaborators.

## Deploy on Render

Sign in to render.com with GitHub, then New > Blueprint > pick the repository.
Render reads `render.yaml`: build `pip install -r requirements.txt`, start `gunicorn app:server`.
The free plan sleeps when idle; the first request can take about a minute.
Keep the service running until grades are released.

## Data

`data/fishing_game.db` (SQLite) is **fully synthetic** coursework data in fictional game credits;
it contains no real player records. Period: 4 June - 30 November 2026, 200,000 bets, 5,000 players.

| Table | Key | Rows | Description |
|---|---|---|---|
| `vip_segments` | `vip_id` | 5 | VIP0 (lowest) to VIP4 (highest) |
| `players` | `player_id`, FK `vip_id` | 5,000 | Player and fixed VIP segment |
| `channels` | `channel_id` | 5 | Main, Event, Premium, Practice, Festival (opened 15 Nov 2026) |
| `fish_types` | `fish_id` | 8 | Target fish type |
| `wagering_transactions` | `bet_id`, FKs `player_id`, `channel_id`, `fish_id` | 200,000 | One row per bet: time, wagering, payout |

`src/data.py` joins the bets to `players`, `vip_segments` and `channels` in one SQL query.

**Metric definitions** (all in credits, both period ends included):
- Revenue (in the industry: gaming revenue, GGR) = `SUM(wagering_amount) - SUM(payout_amount)`
- Bets = `COUNT(*)` of bets (view 4: per day and channel)
- Active players = `COUNT(DISTINCT player_id)` with at least one bet in the scope
- % change = 100 x (review - previous) / previous; shown as "n/a" when previous is 0
- Previous period = the same number of days immediately before the review period

`data_prep/build_database.py` rebuilds `data/fishing_game.db` from the AI-generated v1 file
(`data/source/fishing_game_v1.db`, kept in the ZIP, not in Git). It documents four changes:
removed a random "wash player" label and two pre-built views, gave bet times an evening peak,
and re-drew payouts with a constant return rate per fish type so that payout luck does not
overlap the November VIP decline.

## Team documents (`docs/`)

| File | Use |
|---|---|
| `project_guide.html` -> `Project_Guide_DRAFT.pdf` | Draft project guide (4 pages). Fill the yellow placeholders, then print to PDF (open in Edge/Chrome, Print, Save as PDF, no headers). |
| `value_checks.md` | One displayed-value check per view, with SQL (journal Appendix A) |
| `user_testing.md` | Script, two tasks, success criteria and record tables for the two outside testers |
| `video_outline.md` | 7-minute video plan, one segment per member |
| `member_changes.md` | Options for each member's own meaningful change |

Create the submission ZIP (without the virtual environment): `python make_zip.py`.

## Folder structure

```
app.py                    layout and callbacks
src/data.py               SQLite loading (SQL join)
src/periods.py            review / previous period logic
src/kpis.py               KPI cards
src/style.py              shared chart colours, number formats, "No data" figure
assets/style.css          page look (soft-UI neumorphism panels, photo title band, sticky controls, fonts); Dash loads it automatically
assets/toolbar.js         makes the sticky control bar slimmer after you scroll (a few lines of JavaScript)
assets/fish.jpg           title-band photo "A school of fish swimming in unison" by krzhck,
                          Unsplash License (free to use):
                          https://unsplash.com/photos/a-school-of-fish-swimming-in-unison-rKqOfT69sL8
src/views/*.py            one module per member view
tests/test_dashboard.py   technical tests
data_prep/build_database.py
```
