import { useEffect, useMemo, useState } from "react";
import { call } from "../bridge";
import type { Analysis } from "../types";
import { IconArrowDown, IconArrowUp, IconChart, IconInbox, IconPlus, IconRefresh, IconSearch } from "../icons";

type Page = "dashboard" | "cycles" | "excel" | "alerts" | "chart";

/**
 * The dashboard.
 *
 * Figures live in one ruled tally and one list, never a grid of tiles. The
 * split bar is the only chart here; the real chart is its own screen.
 */
export function Dashboard({
  watchlistId,
  onOpenChart,
  onGo,
}: {
  watchlistId: number | null;
  onOpenChart: (symbol: string) => void;
  onGo: (page: Page) => void;
}) {
  const [analyses, setAnalyses] = useState<Analysis[] | null>(null);
  const [loaded, setLoaded] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [query, setQuery] = useState("");
  const [bucket, setBucket] = useState("ALL");
  const [exchange, setExchange] = useState("ALL");

  const load = async (refresh = false) => {
    setRefreshing(refresh);
    try {
      const result = await call<{ analyses: Analysis[] }>("dashboard", {
        refresh,
        watchlistId: watchlistId ?? undefined,
      });
      setAnalyses(result.analyses ?? []);
      setLoaded(true);
      setError(null);
    } catch (caught) {
      setError((caught as { message: string }).message);
    } finally {
      setRefreshing(false);
    }
  };

  useEffect(() => {
    // The dashboard mounts in the same tick as the signup response that sets
    // the session cookie, so the first call waits one frame for the cookie to
    // be committed.
    //
    // The cleanup must not cancel an in-flight load: `watchlistId` can change
    // while a request is pending, and clearing the timer would leave the screen
    // on "Loading…" with the reply already discarded. The request is allowed to
    // finish and write its state; a newer one simply overwrites it.
    const start = window.setTimeout(() => void load(), 0);
    return () => window.clearTimeout(start);
  }, [watchlistId]);

  const filtered = useMemo(() => {
    if (!analyses) return [];
    let rows = analyses;
    if (query.trim()) {
      const needle = query.trim().toLowerCase();
      rows = rows.filter(
        (row) =>
          row.symbol.toLowerCase().includes(needle) || row.company.toLowerCase().includes(needle),
      );
    }
    if (bucket === "UPSIDE") rows = rows.filter((row) => row.change >= 0);
    else if (bucket === "DOWNSIDE") rows = rows.filter((row) => row.change < 0);
    else if (bucket !== "ALL") rows = rows.filter((row) => row.bucket === bucket);
    if (exchange !== "ALL") rows = rows.filter((row) => row.exchange === exchange);
    return rows;
  }, [analyses, query, bucket, exchange]);

  if (error) {
    return (
      <div className="empty">
        <h3>Could not load the dashboard</h3>
        <p>{error}</p>
        <button className="btn" onClick={() => void load()}>
          Try again
        </button>
      </div>
    );
  }

  if (!analyses) {
    // A load that has finished with no rows is an empty workspace, not a
    // pending request. Showing "Loading…" forever was the bug.
    if (loaded) {
      return (
        <div className="empty">
          <h3>No cycles tracked yet</h3>
          <p>Add a stock and a historical reference date to start tracking its annual cycle.</p>
          <button className="btn" onClick={() => onGo("cycles")}>
            Add your first cycle
          </button>
        </div>
      );
    }
    // A skeleton of the frame the page is about to paint. The first load
    // against a cold database takes a few seconds, and a bare "Loading…" reads
    // as broken; a skeleton holds the layout so nothing jumps when it arrives.
    return (
      <div className="skeleton" aria-busy="true" aria-live="polite">
        <span className="sr-only">Loading the overview</span>
        <div className="skeleton-tally">
          {[0, 1, 2, 3].map((i) => (
            <div key={i} className="skeleton-item">
              <div className="skeleton-line" style={{ width: 72 }} />
              <div className="skeleton-line skeleton-lg" style={{ width: 40 }} />
            </div>
          ))}
        </div>
        <div className="skeleton-rows">
          {[0, 1, 2, 3, 4].map((i) => (
            <div key={i} className="skeleton-row" />
          ))}
        </div>
      </div>
    );
  }

  const stocks = new Set(analyses.map((row) => row.symbol)).size;
  const upside = analyses.filter((row) => row.change >= 0).length;
  const downside = analyses.length - upside;
  const share = analyses.length ? Math.round((downside / analyses.length) * 100) : 0;

  const buckets = Array.from(new Set(analyses.map((row) => row.bucket))).sort();

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Cycle overview</h1>
          <p>
            Annual research-date cycles benchmarked against the historical reference high and low.
          </p>
        </div>
        <button className="btn btn-ghost" onClick={() => void load(true)} disabled={refreshing}>
          <IconRefresh size={16} />
          {refreshing ? "Refreshing…" : "Refresh"}
        </button>
      </div>

      <div className="tally">
        <div className="tally-item">
          <span className="tally-label">Tracked stocks</span>
          <span className="tally-value num">{stocks}</span>
        </div>
        <div className="tally-item">
          <span className="tally-label">Active cycles</span>
          <span className="tally-value num">{analyses.length}</span>
        </div>
        <div className="tally-item">
          <span className="tally-label">At or above reference</span>
          <span className="tally-value num" style={{ color: "var(--accent)" }}>
            {upside}
          </span>
        </div>
        <div className="tally-item">
          <span className="tally-label">Below reference</span>
          <span className="tally-value num" style={{ color: "var(--apricot)" }}>
            {downside}
          </span>
        </div>
        <div className="tally-item" style={{ flex: 1, minWidth: 220 }}>
          <span className="tally-label">Performance split</span>
          <div
            style={{
              display: "flex",
              height: 6,
              borderRadius: 999,
              overflow: "hidden",
              marginTop: 10,
              background: "var(--rule)",
            }}
          >
            <span style={{ width: `${share}%`, background: "var(--apricot)" }} />
            <span style={{ width: `${100 - share}%`, background: "var(--accent)" }} />
          </div>
          <span className="tally-label" style={{ marginTop: 6 }}>
            {share}% below reference high
          </span>
        </div>
      </div>

      <div
        style={{
          display: "flex",
          gap: 12,
          flexWrap: "wrap",
          alignItems: "flex-end",
          margin: "24px 0 8px",
        }}
      >
        <div className="field" style={{ flex: "1 1 220px" }}>
          <label htmlFor="search">Search</label>
          <input
            id="search"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Symbol or company"
          />
        </div>
        <div className="field" style={{ flex: "0 1 200px" }}>
          <label htmlFor="bucket">Bucket</label>
          <select id="bucket" value={bucket} onChange={(event) => setBucket(event.target.value)}>
            <option value="ALL">All buckets</option>
            <option value="UPSIDE">All upside</option>
            <option value="DOWNSIDE">All downside</option>
            {buckets.map((name) => (
              <option key={name} value={name}>
                {name}
              </option>
            ))}
          </select>
        </div>
        <div className="field" style={{ flex: "0 1 140px" }}>
          <label htmlFor="exchange">Exchange</label>
          <select
            id="exchange"
            value={exchange}
            onChange={(event) => setExchange(event.target.value)}
          >
            <option value="ALL">All</option>
            <option value="NSE">NSE</option>
            <option value="BSE">BSE</option>
          </select>
        </div>
        <button className="btn" onClick={() => onGo("cycles")}>
          <IconPlus size={16} />
          Add cycle
        </button>
      </div>

      {filtered.length === 0 ? (
        <div className="empty">
          <IconInbox />
          <h3>{analyses.length ? "No cycles match these filters" : "No cycles tracked yet"}</h3>
          <p>
            {analyses.length
              ? "Clear the search or pick a different bucket."
              : "Add a stock and a historical reference date to start tracking its annual cycle."}
          </p>
          {analyses.length ? (
            <button
              className="btn btn-ghost"
              onClick={() => {
                setQuery("");
                setBucket("ALL");
                setExchange("ALL");
              }}
            >
              Clear filters
            </button>
          ) : (
            <button className="btn" onClick={() => onGo("cycles")}>
              Add your first cycle
            </button>
          )}
        </div>
      ) : (
        <div className="scroll-area">
          <div className="list">
            <div
              className="row row-head"
              style={{ gridTemplateColumns: "1.5fr 0.5fr 1fr 1fr 0.9fr 1.1fr 0.8fr 0.5fr" }}
            >
              <span>Stock</span>
              <span>Cycle</span>
              <span>Research date</span>
              <span>Resolved</span>
              <span>Ref high</span>
              <span>Price</span>
              <span>Change</span>
              <span />
            </div>

            {filtered.map((row) => (
              <div
                key={`${row.symbol}-${row.cycleNumber}`}
                className="row"
                style={{ gridTemplateColumns: "1.5fr 0.5fr 1fr 1fr 0.9fr 1.1fr 0.8fr 0.5fr" }}
              >
                <div className="row-stock">
                  <span className="row-symbol">{row.symbol}</span>
                  <span className="row-company">{row.company}</span>
                </div>
                <span className="num" style={{ color: "var(--muted)" }}>
                  #{row.cycleNumber}
                </span>
                <span className="num" data-label="Research">
                  {row.researchDate}
                </span>
                <span className="num" data-label="Resolved" style={{ color: "var(--muted)" }}>
                  {row.resolvedDate}
                </span>
                <span className="num" data-label="Ref high">
                  ₹{row.referenceHigh}
                </span>
                <span className="num" data-label="Price" style={{ whiteSpace: "nowrap" }}>
                  ₹{row.currentPrice}
                  <span className="unit"> {row.priceType}</span>
                </span>
                <span className={`signal ${row.change >= 0 ? "signal-up" : "signal-down"}`}>
                  {row.change >= 0 ? <IconArrowUp /> : <IconArrowDown />}
                  {row.change >= 0 ? "+" : ""}
                  {row.change.toFixed(2)}%
                </span>
                <div className="row-actions">
                  <button
                    className="icon-btn"
                    onClick={() => onOpenChart(row.symbol)}
                    aria-label={`Open the ${row.symbol} chart`}
                  >
                    <IconChart size={16} />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      <p className="list-foot">
        <IconSearch size={13} /> {filtered.length} of {analyses.length} cycles shown
      </p>
    </div>
  );
}
