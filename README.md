# mmm-audit-dashboard

`index.html` is a self-contained dashboard of market forecasts: the chance and the likely date of the next bear or bull market for the S&P 500, 11 other markets and 16 shares. Open it in any browser; it needs no internet.

- **The 16 shares at a glance** shows every share's line, the chance within a week and by the next month end.
- **The menu at the top** opens one market or share, with dates, what-if moves and the sign of a new bull market.
- **Written down in December 2026** keeps the first forecasts unchanged, so that they can be checked against what came.

A bear market starts at a close 20% below the highest close, a bull market at a close 20% above the lowest close.

## Newer prices

`python update_page.py` fetches the latest closes from Yahoo Finance and writes them into `index.html`. It needs Python 3.8 or newer and nothing else. The formulas and the written-down forecasts do not change. Option prices and report days are not refreshed by it.

Forecasts on paper only, not investment advice. Nothing here places orders or reads an account.
