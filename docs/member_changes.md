# Ideas for each member's own meaningful change

The brief requires every member to **personally** make a meaningful (non-cosmetic) change to
their view, run it, and check it (journal Section 1 and Appendix A). These are options that
are **not** implemented yet. Pick one, make it yourself (AI help is allowed but must be
disclosed), re-run `python -m pytest -q`, and re-check your value in `docs/value_checks.md`.

| Member | View file | Possible change | Type |
|---|---|---|---|
| Gary | `src/views/weekly_trend.py` | Add a control to choose the reference length (8 / 12 / 16 weeks) and explain how it changes which weeks are flagged | callback / metric |
| Gary | same | Add a second line for the selected VIP segment's share of total revenue | metric / encoding |
| Jenny | `src/views/vip_comparison.py` | Add a radio button to compare active players (`player_id.nunique()`) instead of revenue | metric / control |
| Jenny | same | Show revenue per active player, so a segment that shrank in size is separated from one that plays less | metric |
| Manh | `src/views/vip_channel_heatmap.py` | Add a radio button to show % change instead of credits, with "n/a" for Festival (no previous value) | encoding / empty handling |
| Manh | same | Add hover text with previous and review revenue, not only the change | encoding |
| Lucas | `src/views/channel_shift.py` | Add a "7-day rolling average" option to reduce day-to-day noise | grouping / control |
| Lucas | same | Add a channel checklist so the user can compare only Main and Festival | filter / callback |

Keep a short work log: date, what changed, why, what you checked, help received or given.
