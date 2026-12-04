import { useEffect, useState } from "react";
import { call } from "../bridge";
import type { AlertsData } from "../types";
import { IconAlerts, IconPlus, IconTrash, IconWarning } from "../icons";

const CONDITIONS = [
  { value: "PERCENTAGE_BELOW", label: "Falls below a percentage" },
  { value: "PERCENTAGE_ABOVE", label: "Rises above a percentage" },
  { value: "BUCKET_MATCH", label: "Enters a bucket" },
  { value: "REF_HIGH_CROSSED", label: "Crosses the reference high" },
];

const PRESETS = [
  { label: "Downside −5%", condition: "PERCENTAGE_BELOW", threshold: "-5" },
  { label: "Downside −10%", condition: "PERCENTAGE_BELOW", threshold: "-10" },
  { label: "Upside +10%", condition: "PERCENTAGE_ABOVE", threshold: "10" },
  { label: "Upside +15%", condition: "PERCENTAGE_ABOVE", threshold: "15" },
];

/** Alert rules and the events they produce. */
export function Alerts() {
  const [data, setData] = useState<AlertsData | null>(null);
  const [symbol, setSymbol] = useState("");
  const [cycleNumber, setCycleNumber] = useState("1");
  const [condition, setCondition] = useState("PERCENTAGE_BELOW");
  const [threshold, setThreshold] = useState("-10");
  const [message, setMessage] = useState<{ tone: "error" | "success"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  const load = async () => {
    try {
      setData(await call<AlertsData>("alerts"));
    } catch (caught) {
      setMessage({ tone: "error", text: (caught as { message: string }).message });
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setMessage(null);
    if (!symbol.trim()) {
      setMessage({ tone: "error", text: "Enter a stock symbol." });
      return;
    }
    setBusy(true);
    try {
      await call("addAlert", {
        symbol,
        cycleNumber: Number(cycleNumber) || 1,
        condition,
        threshold: Number(threshold) || 0,
      });
      setSymbol("");
      setMessage({ tone: "success", text: "Alert saved." });
      await load();
    } catch (caught) {
      setMessage({ tone: "error", text: (caught as { message: string }).message });
    } finally {
      setBusy(false);
    }
  };

  const toggle = async (id: number, enabled: boolean) => {
    await call("toggleAlert", { id, enabled });
    await load();
  };

  const remove = async (id: number) => {
    await call("deleteAlert", { id });
    await load();
  };

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Alerts</h1>
          <p>Rules that fire when a cycle crosses a percentage move or changes bucket.</p>
        </div>
      </div>

      <form className="panel" style={{ padding: 24 }} onSubmit={submit}>
        <h3>Create an alert rule</h3>
        <p style={{ color: "var(--muted)", fontSize: 14, marginTop: 4 }}>
          Rules are evaluated against the current cycle analyses each time this page loads.
        </p>

        <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginTop: 16 }}>
          {PRESETS.map((preset) => (
            <button
              key={preset.label}
              type="button"
              className="btn btn-quiet"
              onClick={() => {
                setCondition(preset.condition);
                setThreshold(preset.threshold);
              }}
            >
              {preset.label}
            </button>
          ))}
        </div>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "1.4fr 0.6fr 1.4fr 0.8fr auto",
            gap: 12,
            alignItems: "end",
            marginTop: 16,
          }}
        >
          <div className="field">
            <label htmlFor="alertSymbol">Stock symbol</label>
            <input
              id="alertSymbol"
              value={symbol}
              onChange={(event) => setSymbol(event.target.value)}
              placeholder="RELIANCE"
            />
          </div>
          <div className="field">
            <label htmlFor="alertCycle">Cycle</label>
            <input
              id="alertCycle"
              value={cycleNumber}
              onChange={(event) => setCycleNumber(event.target.value)}
            />
          </div>
          <div className="field">
            <label htmlFor="alertCondition">Condition</label>
            <select
              id="alertCondition"
              value={condition}
              onChange={(event) => setCondition(event.target.value)}
            >
              {CONDITIONS.map((item) => (
                <option key={item.value} value={item.value}>
                  {item.label}
                </option>
              ))}
            </select>
          </div>
          <div className="field">
            <label htmlFor="alertThreshold">Threshold %</label>
            <input
              id="alertThreshold"
              value={threshold}
              onChange={(event) => setThreshold(event.target.value)}
            />
          </div>
          <button className="btn" type="submit" disabled={busy}>
            <IconPlus size={16} />
            Save
          </button>
        </div>

        {message && (
          <div className="notice" data-tone={message.tone} style={{ marginTop: 16 }}>
            {message.tone === "error" && <IconWarning size={16} />}
            <span>{message.text}</span>
          </div>
        )}
      </form>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24, marginTop: 24 }}>
        <section className="panel" style={{ padding: 24 }}>
          <h3>Firing now</h3>
          <hr className="rule" style={{ margin: "12px 0" }} />
          {!data ? (
            <p style={{ color: "var(--muted)" }}>Loading…</p>
          ) : data.triggered.length === 0 ? (
            <p style={{ color: "var(--muted)", fontSize: 14 }}>
              {data.rules.length
                ? "No rule is firing against the current analyses."
                : "Add a rule above and it will be evaluated here."}
            </p>
          ) : (
            <div className="list">
              {data.triggered.map((event) => (
                <div
                  key={`${event.alertId}-${event.symbol}-${event.cycleNumber}`}
                  className="row"
                  style={{ gridTemplateColumns: "1fr auto", paddingInline: 0 }}
                >
                  <div className="row-stock">
                    <span className="row-symbol">
                      {event.symbol} · cycle {event.cycleNumber}
                    </span>
                    <span className="row-company">{event.summary}</span>
                  </div>
                  <span className="num" style={{ color: "var(--accent)" }}>
                    {event.value}
                  </span>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="panel" style={{ padding: 24 }}>
          <h3>Your rules</h3>
          <hr className="rule" style={{ margin: "12px 0" }} />
          {!data ? (
            <p style={{ color: "var(--muted)" }}>Loading…</p>
          ) : data.rules.length === 0 ? (
            <div className="empty" style={{ padding: "24px 0" }}>
              <IconAlerts size={22} />
              <p style={{ fontSize: 14 }}>
                A rule watches one stock cycle and fires when it crosses the condition you set.
              </p>
            </div>
          ) : (
            <div className="list">
              {data.rules.map((rule) => (
                <div
                  key={rule.id}
                  className="row"
                  style={{ gridTemplateColumns: "1fr auto auto", paddingInline: 0 }}
                >
                  <div className="row-stock">
                    <span className="row-symbol">
                      {rule.symbol} · cycle {rule.cycleNumber}
                    </span>
                    <span className="row-company">
                      {rule.condition.replaceAll("_", " ").toLowerCase()} at {rule.threshold}%
                    </span>
                  </div>
                  <button className="btn btn-quiet" onClick={() => void toggle(rule.id, !rule.enabled)}>
                    {rule.enabled ? "Disable" : "Enable"}
                  </button>
                  <button
                    className="icon-btn"
                    onClick={() => void remove(rule.id)}
                    aria-label="Delete alert"
                  >
                    <IconTrash size={15} />
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
