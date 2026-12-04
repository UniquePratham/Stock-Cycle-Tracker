Dr. Unslopovich's diagnosis
Verdict: The screens are designed; the plumbing underneath them was not — a phone lost the entire stock list, and every account could read every other account's alert rules.
Stack: React 19 + Vite (single-file bundle) inside a Rio Webview; Python 3.12 / SQLite backend
Reviewed: landing, auth, dashboard, cycles, excel, alerts, chart — from the running app at 1440/1024/768/390, light and dark
Score: 17/24 Outpatient  Task path 3 · Truth 2 · Native fit 3 · States 3 · Access 2 · Specificity 4
Performance: Not profiled. Static leads: the bundle is 285 kB (85 kB gzip) inlined into one HTML file, so it is parsed on every load; the chart redraws its whole SVG path on each timeframe change.

Critical
- src/stock_cycle_tracker/services/alert_service.py:80 `list_alerts()` had no owner filter, so every account saw every other account's rules and could toggle or delete them. A brand-new account opened Alerts to four rules it did not create. -> Filter on `user_id` in the read and in the write; backfill orphan rows to the database owner once on startup.
- web/src/styles.css:1010 At 390px the fixed frame left `.scroll-area` zero height (`clientHeight: 0`), so the stock list was clipped away entirely and only the footer count showed. -> Below 900px the page scrolls as one column and the list keeps its natural height.
- web/src/styles.css:1010 The 8-column row grid cannot fit 390px: cells overlapped and the price clipped. -> Below 900px a row becomes a labelled two-line block.

Noticeable
- web/src/styles.css:171 `html[data-theme="light"] .rail-item:hover` outranked `.rail-item[data-active="true"]`, so hovering the active nav item in light mode repainted its background near-white while the label stayed white — the label vanished. -> `:not([data-active="true"])` on the hover rule.
- web/src/screens/Landing.tsx:31 The header repeated both account actions, giving four buttons for two destinations. -> Header keeps only "How it works"; the hero carries the two actions.
- web/src/screens/AuthDialog.tsx:98 The backdrop and panel were clickable divs with no dialog semantics, no Escape, and no focus containment. -> `role="dialog"`, `aria-modal`, Escape to close, Tab trapped inside.
- web/src/screens/Chart.tsx:259 A cycle row was a div with `onClick`, unreachable by keyboard. -> A real `<button>` with `aria-pressed` and a focus ring.
- web/vite.config.ts `npm run build` wrote `web/dist/index.html` but the app serves `ui/assets/app.html`, so a build never changed what the app served. -> A `closeBundle` plugin copies the bundle to the served path.

Minor
- web/src/screens/AuthDialog.tsx:73 "Welcome back" spent the dialog's prime line on a greeting. -> "Sign in".
- web/src/screens/AuthDialog.tsx:165 The avatar picker used a 10px colour dot and carried selection by colour alone. -> A labelled swatch, `role="radio"`, and a thicker border plus bolder label for the selection.
- web/src/screens/Alerts.tsx:236 Triggered events were keyed on `alertId-symbol`, which collides when one rule fires for two cycles. -> Include `cycleNumber` in the key.

Waived
- `status-dot` on the landing example card, kept because the dot sits beside a text label, recorded in the chart
- `clickable-div` on the auth backdrop, kept because it is a presentation layer and the panel is a real dialog, recorded in the chart

Worth keeping
- The ruled tally and the two-signal vocabulary. The dashboard reads as an instrument, not a template.
- The hand-drawn SVG chart with the dashed reference-high rule. It is the product's signature and it costs no dependency.
- The resolved-session preview on Cycles, which shows the weekend roll-forward before anything is written.
- The honest empty states and the "Illustrative record" label on the landing example.

Not checked
- Performance was not profiled.
- The Excel import was not exercised with a real workbook.
- Screen-reader output was not verified with a real assistive technology; labels and roles were checked in the DOM only.
- The Render deployment was not re-verified after these changes.
