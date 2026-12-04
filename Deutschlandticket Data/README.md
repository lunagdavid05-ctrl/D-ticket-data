# Deutschlandticket Data

How many people held the Deutschlandticket, May 2023 - June 2025, compiled by hand from VDV (Association of
German Transport Companies) and Deutsche Bahn reports. Used for background and the presentation, not in any
regression.

## Key numbers

- **Holders:** 9.1 million in the first month (May 2023), rising to about 14.2 million by late 2024 and
  13.0 million in June 2025.
- **Share of the population:** from about 14% to about 20%.
- **Price:** EUR 49 until December 2024, EUR 58 from January 2025 (EUR 63 from January 2026).
- **Price rises:** about 8% of holders cancelled after the rise to EUR 58, and 5.75% after the rise to EUR 63.
- **Ticket types (end of 2025):** 74% standard, 15% job ticket, 11% student (Semesterticket).
- **Reach:** 23.4 million people had held the ticket at some point by June 2025.

## Files

| File | Contents |
|---|---|
| `dticket_monthly_users_2023_2025.csv` | `month`, holders (millions), ownership rate (% of the survey population), price (EUR). May 2023 - June 2025 |
| `dticket_quarterly_users_2023_2025.csv` | Average monthly holders and ownership rate by quarter, 2023 Q2 - 2025 Q2 |
| `dticket_other_stats.csv` | Year-end holders, ticket-type shares, cancellations after price rises, people who ever held it. Each row lists its source and page |
| `graphs/dticket_monthly_users.png` | Monthly holders chart |
| `raw/` | Source PDFs: VDV press releases (21 Jun 2023, 1 Sep 2023, 27 Jan 2026, 14 Apr 2026, 30 Apr 2026) and the VDV/DB half-year evaluation report for H1 2025 |

## Notes

- Values were typed from the PDFs in `raw/`. Check them against the source before quoting.
- One row in `dticket_other_stats.csv` (average monthly tickets sold in 2025) comes from a news site, not an
  official report, and is marked "secondary, unverified".
- The chart was made by `plot_dticket_users.py` from the earlier project, which is not in this folder.

This folder is excluded from the git repository and kept locally only.
