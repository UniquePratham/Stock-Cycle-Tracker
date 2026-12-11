import { useEffect, useState } from "react";
import { call } from "../bridge";
import type { ResolvedDate, Stock } from "../types";
import { IconChart, IconInbox, IconPlus, IconTrash, IconWarning } from "../icons";
import { ConfirmDialog } from "../components/ConfirmDialog";

/**
 * The reference-date workflow and the tracked list.
 *
 * The form previews the resolved trading session before anything is written, so
 * a weekend roll-forward is never silent.
 */
export function Cycles({
  watchlistId,
  onOpenChart,
}: {
  watchlistId: number | null;
  onOpenChart: (symbol: string) => void;
}) {
  const [stocks, setStocks] = useState<Stock[] | null>(null);
  const [symbol, setSymbol] = useState("");
  const [referenceDate, setReferenceDate] = useState("");
  const [preview, setPreview] = useState<ResolvedDate | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const load = async () => {
    try {
      const result = await call<{ stocks: Stock[] }>("cycles", {
        watchlistId: watchlistId ?? undefined,
      });
      setStocks(result.stocks);
    } catch (caught) {
      setError((caught as { message: string }).message);
    }
  };

  useEffect(() => {
    void load();
  }, [watchlistId]);

  // Resolve the date as it is typed, so the roll-forward is visible up front.
  useEffect(() => {
    if (!referenceDate.trim()) {
      setPreview(null);
      return;
    }
    let cancelled = false;
    const timer = window.setTimeout(() => {
      call<ResolvedDate>("resolveDate", { referenceDate })
        .then((result) => {
          if (!cancelled) setPreview(result);
        })
        .catch(() => {
          if (!cancelled) setPreview(null);
        });
    }, 300);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [referenceDate]);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const result = await call<{ symbol: string; cycleNumber: number; referenceDate: string }>(
        "addCycle",
        { symbol, referenceDate },
      );
      setSymbol("");
      setReferenceDate("");
      setPreview(null);
      setToast(`Cycle ${result.cycleNumber} added to ${result.symbol} (${result.referenceDate}).`);
      await load();
      window.setTimeout(() => setToast(null), 6000);
    } catch (caught) {
      setError((caught as { message: string }).message);
    } finally {
      setBusy(false);
    }
  };

  // A pending delete is held here and confirmed in a real dialog. A browser
  // `confirm()` blocks the page and cannot be styled or dismissed with Escape.
  const [pending, setPending] = useState<
    { kind: "cycle" | "stock"; id: number; label: string } | null
  >(null);
  const [deleting, setDeleting] = useState(false);

  const confirmRemove = async () => {
    if (!pending) return;
    setDeleting(true);
    try {
      await call(pending.kind === "cycle" ? "deleteCycle" : "deleteStock", { id: pending.id });
      setPending(null);
      await load();
    } catch (caught) {
      setError((caught as { message: string }).message);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Cycles</h1>
          <p>Register a historical reference date, or manage the cycles you already track.</p>
        </div>
      </div>

      <form className="panel" style={{ padding: 24 }} onSubmit={submit}>
        <h3>Add a reference date</h3>
        <p style={{ color: "var(--muted)", fontSize: 14, marginTop: 4 }}>
          The day and month become the annual anchor. Weekends and market holidays resolve to the
          next trading session.
        </p>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "1.4fr 1fr auto",
            gap: 12,
            alignItems: "end",
            marginTop: 20,
          }}
        >
          <div className="field">
            <label htmlFor="symbol">Stock symbol or company name</label>
            <input
              id="symbol"
              value={symbol}
              onChange={(event) => setSymbol(event.target.value)}
              placeholder="RELIANCE"
            />
          </div>
          <div className="field">
            <label htmlFor="referenceDate">Reference date</label>
            <input
              id="referenceDate"
              value={referenceDate}
              onChange={(event) => setReferenceDate(event.target.value)}
              placeholder="10-Jan-2014"
            />
            <span className="hint">For example 10-Jan-2014 or 2014-01-10.</span>
          </div>
          <button className="btn" type="submit" disabled={busy}>
            <IconPlus size={16} />
            {busy ? "Adding…" : "Register cycle"}
          </button>
        </div>

        {preview && (
          <div
            className="notice"
            data-tone={preview.valid ? "success" : "error"}
            style={{ marginTop: 16 }}
          >
            {preview.valid ? (
              <div style={{ display: "flex", flexDirection: "column", gap: 6, width: "100%" }}>
                <strong style={{ color: "var(--ink)" }}>
                  {preview.rolled
                    ? "This year's session resolves to the next trading day"
                    : "This date is a trading day this year"}
                </strong>
                <div style={{ display: "flex", gap: 24, flexWrap: "wrap", color: "var(--muted)" }}>
                  <span>
                    Selected <span className="num">{preview.selected}</span>
                  </span>
                  <span>
                    Anchor <span className="num">{preview.anchor}</span>
                  </span>
                  <span>
                    Resolved <span className="num">{preview.resolved}</span>
                  </span>
                </div>
              </div>
            ) : (
              <>
                <IconWarning size={16} />
                <span>{preview.error ?? "That date could not be read."}</span>
              </>
            )}
          </div>
        )}

        {error && (
          <div className="notice" data-tone="error" style={{ marginTop: 16 }}>
            <IconWarning size={16} />
            <span>{error}</span>
          </div>
        )}

        {toast && (
          <div className="notice" data-tone="success" style={{ marginTop: 16 }}>
            <span>{toast}</span>
          </div>
        )}
      </form>

      <h2 style={{ marginTop: 40, marginBottom: 8 }}>Tracked stocks</h2>

      {!stocks ? (
        <div className="empty">Loading…</div>
      ) : stocks.length === 0 ? (
        <div className="empty">
          <IconInbox />
          <h3>Nothing tracked yet</h3>
          <p>Add a stock and a reference date above, and its annual cycle will appear here.</p>
        </div>
      ) : (
        <div className="list">
          {stocks.map((stock) => (
            <div key={stock.id} style={{ borderBottom: "1px solid var(--rule)", padding: "16px 0" }}>
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  gap: 16,
                  flexWrap: "wrap",
                }}
              >
                <div className="row-stock">
                  <span className="row-symbol" style={{ fontSize: 16 }}>
                    {stock.symbol}
                    <span className="unit" style={{ marginLeft: 8, fontSize: 12 }}>
                      {stock.exchange}
                    </span>
                  </span>
                  <span className="row-company">{stock.company}</span>
                </div>
                <div style={{ display: "flex", gap: 6 }}>
                  <button className="btn btn-ghost" onClick={() => onOpenChart(stock.symbol)}>
                    <IconChart size={15} />
                    Chart
                  </button>
                  <button
                    className="icon-btn"
                    onClick={() => setPending({ kind: "stock", id: stock.id, label: stock.symbol })}
                    aria-label={`Remove ${stock.symbol}`}
                  >
                    <IconTrash size={16} />
                  </button>
                </div>
              </div>

              <div style={{ marginTop: 12 }}>
                {stock.cycles.map((cycle) => (
                  <div
                    key={cycle.id}
                    style={{
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: 16,
                      padding: "8px 0",
                      borderTop: "1px solid var(--rule)",
                      fontSize: 14,
                    }}
                  >
                    <span className="num" style={{ color: "var(--muted)", minWidth: 60 }}>
                      #{cycle.number}
                    </span>
                    <span className="num" style={{ flex: 1 }}>
                      {cycle.referenceDate}
                    </span>
                    <span className="num" style={{ color: "var(--muted)", flex: 1 }}>
                      recurs {cycle.recurring}
                    </span>
                    <button
                      className="icon-btn"
                      onClick={() => setPending({ kind: "cycle", id: cycle.id, label: `cycle ${cycle.number}` })}
                      aria-label={`Delete cycle ${cycle.number}`}
                    >
                      <IconTrash size={15} />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}

      <ConfirmDialog
        open={pending !== null}
        title={pending?.kind === "stock" ? `Remove ${pending.label}?` : `Delete ${pending?.label}?`}
        body={
          pending?.kind === "stock"
            ? "The stock and every cycle recorded against it are removed. This cannot be undone."
            : "The cycle is removed from this stock. The stock itself stays. This cannot be undone."
        }
        confirmLabel={pending?.kind === "stock" ? "Remove stock" : "Delete cycle"}
        busy={deleting}
        onConfirm={() => void confirmRemove()}
        onCancel={() => setPending(null)}
      />
    </div>
  );
}
