# Stock Cycle Tracker

Track recurring annual market cycles: pick a historical reference date, and every
year the app resolves it to the next trading session and measures the current
price against that session's high.

Two clients share one backend and one design system:

| | |
|---|---|
| **`web-app/`** | React 19 + Vite, served by Rio inside a Webview |
| **`mobile-app/`** | React Native (Expo), same tokens, same screens |
| **`src/`** | Python 3.12 backend: Rio, SQLite or Postgres, pandas, yfinance |

---

## Screenshots

### Web

| Landing | How a cycle is built |
|---|---|
| ![Landing](docs/screenshots/web-01-landing.png) | ![How it works](docs/screenshots/web-02-how-it-works.png) |

| Sign in | Dashboard |
|---|---|
| ![Auth](docs/screenshots/web-03-auth.png) | ![Dashboard](docs/screenshots/web-04-dashboard.png) |

| Cycles | Alerts |
|---|---|
| ![Cycles](docs/screenshots/web-05-cycles.png) | ![Alerts](docs/screenshots/web-06-alerts.png) |

### Mobile

The mobile app is React Native (Expo) and reads the same design tokens as the
web app, so the palette, spacing scale and type scale are one source. Run it
with `cd mobile-app && npm start`.

---

## How a cycle is built

1. **You give a date, not a rule.** Enter `10 Jan 2014` for RELIANCE. Only the
   day and month are kept; the year is the historical evidence, not part of the
   anchor.
2. **The session resolves forward.** 10 January 2026 is a Saturday, so the
   anchor rolls to the next session that actually traded. A holiday rolls the
   same way. The high of that session becomes the reference.
3. **Every year is measured against it.** The reference high is fixed. Each year
   the current price is compared to it, and the move lands in a bucket.

A weekend or holiday never silently shifts the answer: the resolved session is
shown before anything is saved, and the original date is kept beside it.

---

## Running it

### Backend

```bash
python -m venv .venv
.venv/Scripts/activate          # Windows
pip install -e .

# SQLite (default)
python run_app.py --port 8000

# Postgres (Neon, Render, or local)
export DATABASE_URL="postgresql://user:pass@host/db?sslmode=require"
python run_app.py --port 8000
```

The schema is created on first start, and every migration is additive and
idempotent, so an existing database upgrades in place.

### Web app

```bash
cd web-app
npm install
npm run build      # writes dist/ and copies it to the Python asset path
```

`npm run build` publishes the bundle to
`src/stock_cycle_tracker/ui/assets/app.html`, which is the file the server
actually serves. A build that only writes `dist/` would never reach the browser.

### Mobile app

```bash
cd mobile-app
npm install
npm start          # Expo dev server; press a for Android, i for iOS
```

Point it at a running backend with `EXPO_PUBLIC_API_BASE`:

```bash
EXPO_PUBLIC_API_BASE=http://192.168.1.10:8000 npm start
```

The mobile app talks to `POST /api/bridge`, which exposes the same handler table
the web bundle uses over plain HTTP. A method added for the web is available to
the phone with no second implementation.

---

## Configuration

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Postgres connection string. Unset means SQLite. |
| `GOOGLE_CLIENT_ID` | Enables "Sign in with Google". |
| `GOOGLE_CLIENT_SECRET` | Required with the client id. |
| `APP_BASE_URL` | Public origin, used to build the OAuth redirect. |
| `ALLOWED_EMAILS` | Comma-separated allowlist for Google sign-in. |
| `ENABLE_DEMO_LOGIN` | `1` shows the demo button. |
| `EXPO_PUBLIC_API_BASE` | Backend origin for the mobile app. |

The Google redirect URI must be exactly
`<APP_BASE_URL>/auth/google/callback`.

---

## Design system

Both clients read one token set. On the web it is CSS custom properties in
`web-app/src/styles.css`; on mobile it is the same values in
`mobile-app/src/tokens.ts`. A change to the palette or the spacing scale is made
once and the two stay one product.

- Two signals only: periwinkle is at-or-above the reference, apricot is below.
- Figures live in a ruled tally and rows, never a grid of stat tiles.
- Status is a word plus a dot, never a coloured pill alone.
- Tabular numerals everywhere a figure can be compared.
- Every chart draws at its final size on the first frame.

---

## Tests

```bash
python -m pytest -q          # 82 tests
cd web-app && npm run build  # typecheck + bundle
cd mobile-app && npx tsc --noEmit
```

---

## Licence

MIT. See [LICENSE](LICENSE).
