# Stock Cycle Tracker — standing context

## Platforms
Web app, served by Rio inside a `rio.Webview` iframe. The React bundle is built
by Vite into one self-contained HTML file and published to
`src/stock_cycle_tracker/ui/assets/app.html`. Ships to desktop and phone
browsers; no native build.

## Stack
React 19 + TypeScript, Vite 6, `vite-plugin-singlefile`. No CSS framework: one
hand-written `styles.css` with a token layer. Python 3.12 backend (Rio 0.12,
SQLite, pandas, yfinance). Charts are hand-drawn SVG, not a chart library.

## Top tasks
1. See which tracked cycles are above or below their historical reference high.
2. Register a new reference date and confirm the resolved trading session.
3. Read one stock's price history against its reference high.
4. Import or export the analysis as a workbook.

## Brand decisions
- Palette is the Hallmark **Dusk** theme, converted from oklch to hex because
  the bundle is inlined and older WebViews handle oklch unevenly.
- Two signals only: periwinkle (`--accent`) is at-or-above reference, apricot
  (`--apricot`) is below. Never a third signal colour, never a red debit.
- Figures live in rows, a ruled tally and lists. Never a grid of stat tiles.
- No tracked capitals, no monospace.
- The product's own artwork (`hero_bg.jpg`, `favicon.png`) is the brand image.
- Typeface is Wix Madefor Display / Text, self-hosted in `ui/assets/fonts`.

## Accepted exceptions
- **`status-dot` on the landing example card.** The dot sits beside a text
  label ("−10.00%", "Downside 5–10%"), so colour is never the only signal. It
  is the product's own two-signal vocabulary, not decoration.
- **`clickable-div` on the auth backdrop.** The backdrop is a presentation
  layer that closes the dialog on a click outside it; the panel itself is a
  real `role="dialog"` with Escape, focus trapping and a labelled close button.
  A keyboard user has a real control for the same action.

## Off limits
- The approval/cycle business logic and the SQLite schema beyond additive
  migrations.
- The Rio host and the reply bridge (`outbox-<channel>.json`).

## Visits
on
