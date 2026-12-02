# Stock Cycle Tracker

A research-driven stock cycle analysis application built in Python using the **Rio UI** framework, **Pandas**, **Plotly**, and **SQLite**.

---

## 1. Overview & Core Concept

**Stock Cycle Tracker** tracks and evaluates recurring annual market cycles anchored to user-defined historical research dates (Last Dates / LD).

### How the Calculation Works:
1. **User Research Date (LD)**: The researcher inputs a stock symbol (e.g. `RELIANCE`) and a historically significant date (e.g. `10-Jan-2014`).
2. **Annual Recurrence**: The day and month (`10 January`) define the recurring annual reference date. The original year (`2014`) is preserved for context.
3. **Non-Trading Day Resolution**: If `10 January` falls on a weekend or market holiday, the engine automatically resolves to the **next available trading day** (e.g. `12-Jan-2026`).
4. **Reference High**: The reference point is strictly the **High price of that resolved trading day**.
5. **Cycle Boundaries**: The cycle runs from the current annual reference date until the day before the next annual reference date (`10-Jan-2026` → `09-Jan-2027`).
6. **Price Modes**:
   - **LIVE**: Current market price during open market hours (09:15–15:30 IST).
   - **CLOSE**: Latest closing price after market hours.
7. **Percentage Change**:
   $$\text{Percentage Change} = \left(\frac{\text{Current Price} - \text{Reference High}}{\text{Reference High}}\right) \times 100$$
8. **Predefined Buckets**:
   - **Upside**: `+5–10%`, `+10–15%`, `+15–20%`, `>+20%`
   - **Downside**: `-5–10%`, `-10–15%`, `-15–20%`, `<-20%`
   - **Neutral**: `Within ±5% / Unclassified`

---

## 2. Key Features

- **Multiple Stocks & Multiple Independent Cycles**: Track `RELIANCE Cycle 1 (10-Jan-2014)`, `Cycle 2 (30-Jan-2016)`, etc., simultaneously.
- **Exchange Preference**: Resolves via **NSE** first, **BSE** second, and fallback third.
- **Rio Web UI**: A light-first research workstation with a sidebar rail, a summary strip, a proportional cycle table, and a mobile card layout.
- **Plotly Visualizations**: Interactive price charts displaying historical prices, reference High dashed lines, and reference date markers.
- **Bulk Excel Ingestion & Export**: Upload spreadsheets with `Stock Name` and `Reference Date`, and export full 18-column analytical reports.
- **Rule-Based Alerts**: Set triggers on percentage thresholds, bucket transitions, or reference High crossovers.
- **Relational Persistence**: Uses SQLite for fast, robust local storage (never uses Excel as a database).

---

## 3. Project Directory Structure

```text
Stock Cycle Tracker/
├── run_app.py                 # Turnkey launcher with automated demo data seeding
├── requirements.txt           # Dependency requirements
├── pyproject.toml             # Package metadata and build configuration
├── sample_stocks.xlsx         # Sample Excel file for import testing
├── src/
│   └── stock_cycle_tracker/
│       ├── domain/            # Pure calculation engine, models, calendar & bucket rules
│       │   ├── models.py      # Typed dataclasses (Stock, Cycle, CycleAnalysis, etc.)
│       │   ├── buckets.py     # Deterministic bucket classifier
│       │   ├── calendar.py    # Indian equity trading calendar & holiday resolver
│       │   └── engine.py      # CycleEngine computing reference High & % changes
│       ├── providers/         # Market data providers & caching
│       │   ├── base.py        # MarketDataProvider abstract interface
│       │   ├── nse.py         # NSE provider adapter
│       │   ├── bse.py         # BSE provider adapter
│       │   ├── fallback.py    # Yahoo Finance adapter (.NS / .BO)
│       │   ├── composite.py   # Strict hierarchy orchestrator (NSE -> BSE -> Fallback)
│       │   ├── cached_provider.py # In-memory & SQLite cache
│       │   ├── session.py     # Market trading hours inspector (09:15-15:30 IST)
│       │   └── mock.py        # Hermetic mock provider for offline testing
│       ├── storage/           # SQLite database & repository
│       │   ├── db.py          # Relational schema management
│       │   └── repository.py  # Stock & Cycle CRUD repository
│       ├── services/          # Application services
│       │   ├── cycle_service.py # Orchestrates calculations and data feeds
│       │   ├── excel_service.py # OpenPyXL parser, validator & 18-col exporter
│       │   └── alert_service.py # Rule-based alert trigger engine
│       ├── ui/                # Rio Web UI
│       │   ├── app.py         # App shell and page routing
│       │   ├── state.py       # Service locator container
│       │   ├── theme.py       # Color palettes and badge styling
│       │   ├── components/    # Reusable components (Plotly chart, badges)
│       │   └── views/         # Dashboard, StockDetail, ManageCycles, Excel, Alerts
│       └── main.py            # CLI entry point and server runner
└── tests/                     # Comprehensive test suite (29 tests)
    ├── domain/                # Tests for buckets, calendar, and engine
    ├── providers/             # Tests for providers and caching
    ├── storage/               # Tests for SQLite repository
    ├── services/              # Tests for cycle, excel, and alert services
    └── test_e2e.py            # End-to-end tests verifying all 7 acceptance scenarios
```

---

## 4. Installation & Setup

### Prerequisites
- Python 3.10 or higher
- `pip`

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Install Package in Editable Mode
```bash
pip install -e .
```

---

## 5. How to Run the Application

### Option A: Turnkey Web Launcher (Recommended)
Run the turnkey script to launch the Rio UI and automatically seed sample research cycles (RELIANCE, TCS, INFY, HDFCBANK) if the database is empty:
```bash
python run_app.py
```
Open **[http://127.0.0.1:8000](http://127.0.0.1:8000)** in your browser.

Custom options:
```bash
python run_app.py --port 8080 --db my_stocks.db
```

---

### Option B: CLI Subcommands

#### 1. Calculate a Single Stock Cycle
```bash
python -m stock_cycle_tracker.main calculate --stock RELIANCE --date 2014-01-10
```
Output:
```text
============================================================
Stock:                  RELIANCE (Reliance Industries Limited)
Cycle:                  Cycle 1
Original Research Date: 10-Jan-2014
Recurring Date:         10-Jan
Actual Trading Date:    12-Jan-2026
Exchange:               NSE
Reference High:         INR 1,478.46
Current Price:          INR 1,310.00 (CLOSE)
Percentage Change:      -11.39%
Bucket:                 Downside 10–15%
Cycle Boundaries:       10-Jan-2026 -> 09-Jan-2027
============================================================
```

#### 2. Bulk Import from Excel
```bash
python -m stock_cycle_tracker.main import-excel --file sample_stocks.xlsx
```

#### 3. Export Full Calculated Analysis to Excel
```bash
python -m stock_cycle_tracker.main export-excel --output My_Stock_Cycle_Analysis.xlsx
```

#### 4. Launch the Web UI via Package Runner
```bash
python -m stock_cycle_tracker.main run --port 8000
```

---

## 6. Excel Specification

### Upload Schema (`.xlsx`)
Input files require two columns:
| Stock Name | Reference Date |
| :--- | :--- |
| `RELIANCE` | `10-Jan-2014` |
| `TCS` | `30-Jan-2016` |
| `INFY` | `2019-07-15` |

*Accepted date formats: `DD-Mon-YYYY`, `YYYY-MM-DD`, `DD/MM/YYYY`, and standard Excel date serials.*

### Export Schema (Complete 18-Column Report)
The generated export contains:
1. `S.No.`
2. `Stock Name`
3. `Company Name`
4. `Cycle` (e.g. `Cycle 1`)
5. `Original Reference Date` (e.g. `10-Jan-2014`)
6. `Recurring Reference Date` (e.g. `10-Jan`)
7. `Actual Reference Trading Date` (e.g. `12-Jan-2026`)
8. `Exchange` (`NSE` / `BSE`)
9. `Reference High` (Formatted currency)
10. `Current Price` (Formatted currency)
11. `Price Type` (`LIVE` / `CLOSE`)
12. `Calculation Date`
13. `% Change` (Formatted percentage)
14. `Bucket` (e.g. `Downside 10–15%`)
15. `Cycle Start`
16. `Cycle End`
17. `Data Source`
18. `Last Data Refresh`

---

## 7. Running Tests

Run the full pytest suite:
```bash
pytest
```
Expected output: **80 passed in ~6s (100% pass rate)**.

---

## 8. Interface

The UI is a light-first research workstation built entirely in Rio. There is no
separate frontend build step.

- **Design tokens** live in `ui/theme.py`. Colours are resolved per session with
  `tokens(session)`, so the light and dark themes are both real. The navigation
  rail stays dark in both, which is what gives the content column its document
  feel.
- **Primitives** live in `ui/design.py`: `surface_card`, `metric`,
  `section_heading`, `badge`, `notice`, `empty_state`, `table_header`,
  `table_row`. Every screen is assembled from these, so a card or a metric looks
  the same everywhere.
- **Shell** lives in `ui/shell.py`: a sidebar rail on desktop, a compact bar and
  drawer below 62 font-heights.
- **Motion** is hover-only and 120–200ms. Nothing autoplays, so a
  `prefers-reduced-motion` visitor loses nothing but the lift.

Two Rio details worth knowing before editing the UI:

- `stroke_width` is measured in **font-height units**, not pixels. `1.0` paints
  a 16px border; `HAIRLINE` (0.0625) is one device pixel.
- A `Text` with `overflow="wrap"` shrinks to its longest word unless it is given
  a `min_width`, and that min-content width propagates up through every ancestor.
  State widths on headings, and leave page columns at `min_width=0`.

---

## 9. URLs and Accounts

Every page has a real URL, so a link can be bookmarked or opened in a new tab.

| URL | Page | Sign-in required |
| :--- | :--- | :--- |
| `/` | Landing page | No |
| `/dashboard` | Cycle analysis dashboard | Yes |
| `/cycles` | Manage tracked stocks and cycles | Yes |
| `/excel` | Bulk import and export | Yes |
| `/alerts` | Rule-based alerts | Yes |
| `/chart/{symbol}` | One stock's chart, e.g. `/chart/RELIANCE` | Yes |

Visiting a protected URL while signed out redirects to `/` before the page is
built, so no protected content is ever rendered.

### Sessions

The login survives a reload and a new tab. The browser holds an **httponly**
cookie that page scripts cannot read; the server stores only a SHA-256 hash of
the token, so a leaked database row cannot be replayed as a login. Signing out
deletes the session row, which invalidates the cookie immediately.

### Per-user data

Stocks, cycles and alerts are scoped to their owner. Deletes check ownership in
the same SQL statement, so a guessed id cannot remove another account's data.

### Demo login

The "Launch Demo" button is **off by default**. It appears only when
`ENABLE_DEMO_LOGIN=1` is set:

```bash
ENABLE_DEMO_LOGIN=1 python run_app.py
```

The demo account has no known password — it is created with a random one that is
never stored, so the only way in is the button itself. The username `demo` is
reserved.

### Render

`render.yaml` sets `ENABLE_DEMO_LOGIN=1` so the button shows on the live site.
Remove that line to hide it. The service runs:

```bash
pip install -e .
python run_app.py --port 10000 --host 0.0.0.0
```

`PORT` and `HOST` are read from the environment, so the same command works on
Render, Railway or a local shell.
