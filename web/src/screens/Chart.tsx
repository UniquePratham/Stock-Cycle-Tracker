import { useEffect, useMemo, useState } from "react";
import { call } from "../bridge";
import type { ChartData } from "../types";
import { IconArrowDown, IconArrowUp, IconChevronLeft } from "../icons";

const TIMEFRAMES = ["1M", "6M", "1Yr", "3Yr", "5Yr", "10Yr", "Max"];

/**
 * One stock's chart.
 *
 * Drawn as an inline SVG rather than a charting library: the bundle is inlined
 * into a single HTML file, and a chart library would add more weight than the
 * whole app. The reference high is a dashed rule, the current price a marker,
 * and the axis is fitted to the visible window.
 */
export function Chart({ symbol, onBack }: { symbol: string; onBack: () => void }) {
  const [data, setData] = useState<ChartData | null>(null);
  const [timeframe, setTimeframe] = useState("1Yr");
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState(0);

  useEffect(() => {
    setData(null);
    call<ChartData>("chart", { symbol, timeframe })
      .then((result) => {
        setData(result);
        setSelected(0);
      })
      .catch((caught: { message: string }) => setError(caught.message));
  }, [symbol, timeframe]);

  const geometry = useMemo(() => {
    if (!data || data.series.length === 0) return null;

    const width = 900;
    const height = 320;
    const padLeft = 56;
    const padRight = 16;
    const padTop = 16;
    const padBottom = 28;

    // A bar with a zero close is a data gap, not a price. Dropping it keeps the
    // axis honest and stops the line diving to the floor at the right edge.
    const bars = data.series.filter((bar) => bar.close > 0);
    if (bars.length === 0) return null;

    const closes = bars.map((bar) => bar.close);
    const active = data.analyses[selected];
    const reference = active ? Number(active.referenceHigh.replace(/,/g, "")) : null;

    const values = reference ? [...closes, reference] : closes;
    const min = Math.min(...values);
    const max = Math.max(...values);
    const span = max - min || 1;
    // Fit the axis to the visible window. Padding is proportional to the range,
    // not to the absolute price, so a narrow band is not squashed.
    const low = min - span * 0.12;
    const high = max + span * 0.12;

    const x = (index: number) =>
      padLeft + (index / Math.max(1, bars.length - 1)) * (width - padLeft - padRight);
    const y = (value: number) =>
      padTop + (1 - (value - low) / (high - low)) * (height - padTop - padBottom);

    const path = bars
      .map((bar, index) => `${index === 0 ? "M" : "L"}${x(index).toFixed(1)},${y(bar.close).toFixed(1)}`)
      .join(" ");

    const area = `${path} L${x(bars.length - 1).toFixed(1)},${height - padBottom} L${padLeft},${height - padBottom} Z`;

    const ticks = [0, 0.25, 0.5, 0.75, 1].map((fraction) => {
      const value = low + (high - low) * fraction;
      return { value, y: y(value) };
    });

    return { width, height, padLeft, padRight, padBottom, path, area, ticks, reference, y, x };
  }, [data, selected]);

  if (error) {
    return (
      <div className="empty">
        <h3>Could not load the chart</h3>
        <p>{error}</p>
        <button className="btn btn-ghost" onClick={onBack}>
          Back to the dashboard
        </button>
      </div>
    );
  }

  if (!data) return <div className="empty">Loading…</div>;

  const active = data.analyses[selected];

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <button className="btn btn-quiet" onClick={onBack} style={{ marginBottom: 8 }}>
            <IconChevronLeft size={15} />
            Back
          </button>
          <h1>
            {data.symbol}
            <span className="unit" style={{ fontSize: 14, marginLeft: 10 }}>
              {data.exchange}
            </span>
          </h1>
          <p>{data.company}</p>
        </div>
        <div style={{ textAlign: "right" }}>
          <div className="num" style={{ fontFamily: "var(--font-display)", fontSize: 26 }}>
            ₹{data.currentPrice}
          </div>
          <div className="tally-label">{data.priceType}</div>
        </div>
      </div>

      <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 16 }}>
        {TIMEFRAMES.map((item) => (
          <button
            key={item}
            className={item === timeframe ? "btn" : "btn btn-quiet"}
            onClick={() => setTimeframe(item)}
          >
            {item}
          </button>
        ))}
      </div>

      {data.analyses.length > 1 && (
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 16 }}>
          {data.analyses.map((analysis, index) => (
            <button
              key={analysis.cycleNumber}
              className={index === selected ? "btn" : "btn btn-ghost"}
              onClick={() => setSelected(index)}
            >
              Cycle {analysis.cycleNumber} · {analysis.researchDate}
            </button>
          ))}
        </div>
      )}

      <div className="panel" style={{ padding: 16 }}>
        {geometry ? (
          <svg
            viewBox={`0 0 ${geometry.width} ${geometry.height}`}
            style={{ width: "100%", height: "auto", display: "block" }}
            role="img"
            aria-label={`${data.symbol} price history`}
          >
            <defs>
              <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="var(--accent)" stopOpacity="0.22" />
                <stop offset="100%" stopColor="var(--accent)" stopOpacity="0" />
              </linearGradient>
            </defs>

            {geometry.ticks.map((tick) => (
              <g key={tick.value}>
                <line
                  x1={geometry.padLeft}
                  x2={geometry.width - geometry.padRight}
                  y1={tick.y}
                  y2={tick.y}
                  stroke="var(--rule)"
                  strokeWidth="1"
                />
                <text
                  x={geometry.padLeft - 8}
                  y={tick.y + 4}
                  textAnchor="end"
                  fill="var(--muted)"
                  fontSize="11"
                >
                  {Math.round(tick.value).toLocaleString("en-IN")}
                </text>
              </g>
            ))}

            <path d={geometry.area} fill="url(#fill)" />
            <path
              d={geometry.path}
              fill="none"
              stroke="var(--accent)"
              strokeWidth="1.8"
              strokeLinejoin="round"
            />

            {geometry.reference !== null && (
              <>
                <line
                  x1={geometry.padLeft}
                  x2={geometry.width - geometry.padRight}
                  y1={geometry.y(geometry.reference)}
                  y2={geometry.y(geometry.reference)}
                  stroke="var(--apricot)"
                  strokeWidth="1.2"
                  strokeDasharray="5 4"
                />
                <text
                  x={geometry.width - geometry.padRight}
                  y={geometry.y(geometry.reference) - 6}
                  textAnchor="end"
                  fill="var(--apricot)"
                  fontSize="11"
                >
                  Reference high ₹{active.referenceHigh}
                </text>
              </>
            )}
          </svg>
        ) : (
          <div className="empty">No price history for this period.</div>
        )}
      </div>

      {active && (
        <div className="tally" style={{ marginTop: 24 }}>
          <div className="tally-item">
            <span className="tally-label">Reference high</span>
            <span className="tally-value num">₹{active.referenceHigh}</span>
          </div>
          <div className="tally-item">
            <span className="tally-label">Reference low</span>
            <span className="tally-value num">₹{active.referenceLow}</span>
          </div>
          <div className="tally-item">
            <span className="tally-label">Change</span>
            <span
              className={`tally-value num signal ${active.change >= 0 ? "signal-up" : "signal-down"}`}
            >
              {active.change >= 0 ? <IconArrowUp size={16} /> : <IconArrowDown size={16} />}
              {active.change >= 0 ? "+" : ""}
              {active.change.toFixed(2)}%
            </span>
          </div>
          <div className="tally-item">
            <span className="tally-label">Bucket</span>
            <span className="tally-value" style={{ fontSize: 18 }}>
              {active.bucket}
            </span>
          </div>
        </div>
      )}

      <h2 style={{ marginTop: 40, marginBottom: 8 }}>Cycle records</h2>
      <div className="list">
        <div className="row row-head" style={{ gridTemplateColumns: "0.6fr 1fr 1fr 1fr 0.8fr 1fr" }}>
          <span>Cycle</span>
          <span>Research date</span>
          <span>Resolved</span>
          <span>Ref high</span>
          <span>Change</span>
          <span>Bucket</span>
        </div>
        {data.analyses.map((analysis, index) => (
          <button
            key={analysis.cycleNumber}
            type="button"
            className="row row-button"
            aria-pressed={index === selected}
            style={{
              gridTemplateColumns: "0.6fr 1fr 1fr 1fr 0.8fr 1fr",
              background: index === selected ? "rgba(255,255,255,0.03)" : undefined,
            }}
            onClick={() => setSelected(index)}
          >
            <span className="num">#{analysis.cycleNumber}</span>
            <span className="num">{analysis.researchDate}</span>
            <span className="num" style={{ color: "var(--muted)" }}>
              {analysis.resolvedDate}
            </span>
            <span className="num">₹{analysis.referenceHigh}</span>
            <span className={`signal ${analysis.change >= 0 ? "signal-up" : "signal-down"}`}>
              {analysis.change >= 0 ? "+" : ""}
              {analysis.change.toFixed(2)}%
            </span>
            <span>{analysis.bucket}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
