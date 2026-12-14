# Trade Journal

A Flask and SQLite journal for closed, long-only stock trades (one user).

## Setup
1. Install Python 3.9 or newer.
2. In this folder, create a virtual environment:
   - Windows: `python -m venv venv` then `venv\Scripts\activate`
   - Mac/Linux: `python3 -m venv venv` then `source venv/bin/activate`
3. `pip install -r requirements.txt`
4. Get a free key at https://www.alphavantage.co/support/#api-key and set it:
   - Windows (PowerShell): `$env:ALPHAVANTAGE_API_KEY="your_key"`
   - Windows (Command Prompt): `set ALPHAVANTAGE_API_KEY=your_key`
   - Mac/Linux: `export ALPHAVANTAGE_API_KEY=your_key`
5. `python app.py`, then open http://127.0.0.1:5000

The app runs without a key; only Market Lookup needs it. Bootstrap loads from a
CDN, so styling needs an internet connection.

`journal.db` is included with sample data. `python init_db.py` resets it and
**erases your saved trades**.

## Rules
- Profit or loss = (exit price - entry price) x quantity. Fees are excluded.
  Flask/SQL calculates it; it is not stored or typed by the user.
- Win rate = trades with profit above zero / all closed trades.
  Break-even is not a win. With no trades it shows N/A.
- Screenshots are not saved in this version.

## Pages
Home, New Trade (and Edit Trade), Journal, Dashboard, Market Lookup.

## Database
See `er_diagram.drawio` (open at https://app.diagrams.net/).
`strategy_id` and `account_id` in `trades` together reference `strategies`,
so a trade cannot use another account's strategy.

## API
Alpha Vantage `GLOBAL_QUOTE` (https://www.alphavantage.co/documentation/),
with parameters `symbol` and `apikey`. The free tier has a daily request limit
(25 per day when this was written).

## Deferred to a later version
Login with password hashing, multiple demo accounts, screenshot uploads, other
asset classes, advanced metrics.
