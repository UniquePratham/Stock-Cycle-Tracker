import { useEffect, useState } from "react";

/**
 * The Indian market session, in IST.
 *
 * NSE and BSE trade 09:15 to 15:30 IST, Monday to Friday. The clock is computed
 * from the browser's own time converted to IST, so it is correct in any
 * timezone without a server round trip. Holidays are not modelled here: the
 * backend owns the trading calendar, and this is a session indicator, not a
 * trading-day oracle.
 */
const OPEN_MINUTES = 9 * 60 + 15;
const CLOSE_MINUTES = 15 * 60 + 30;

function istParts(now: Date) {
  // `toLocaleString` with a fixed timezone is the only reliable way to get IST
  // wall-clock values without shipping a timezone library.
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Kolkata",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    weekday: "short",
    hour12: false,
  }).formatToParts(now);
  const get = (type: string) => parts.find((p) => p.type === type)?.value ?? "0";
  return {
    hour: Number(get("hour")),
    minute: Number(get("minute")),
    second: Number(get("second")),
    weekday: get("weekday"),
  };
}

export function MarketClock() {
  const [now, setNow] = useState(() => new Date());

  useEffect(() => {
    const timer = window.setInterval(() => setNow(new Date()), 1000);
    return () => window.clearInterval(timer);
  }, []);

  const { hour, minute, second, weekday } = istParts(now);
  const minutes = hour * 60 + minute;
  const weekend = weekday === "Sat" || weekday === "Sun";
  const open = !weekend && minutes >= OPEN_MINUTES && minutes < CLOSE_MINUTES;

  const pad = (n: number) => String(n).padStart(2, "0");
  const clock = `${pad(hour)}:${pad(minute)}:${pad(second)}`;

  // Minutes until the next boundary, so the label says something useful rather
  // than only "closed".
  let detail = "";
  if (open) {
    const left = CLOSE_MINUTES - minutes;
    detail = `closes in ${Math.floor(left / 60)}h ${left % 60}m`;
  } else if (!weekend && minutes < OPEN_MINUTES) {
    const left = OPEN_MINUTES - minutes;
    detail = `opens in ${Math.floor(left / 60)}h ${left % 60}m`;
  } else {
    detail = weekend ? "weekend" : "closed";
  }

  return (
    <div className="market-clock" data-open={open}>
      <span className="market-dot" aria-hidden="true" />
      <div className="market-text">
        <span className="market-state">{open ? "Market open" : "Market closed"}</span>
        <span className="market-detail">
          <span className="num">{clock}</span> IST · {detail}
        </span>
      </div>
    </div>
  );
}
