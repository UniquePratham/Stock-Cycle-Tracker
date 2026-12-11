import { useEffect, useState } from "react";
import type { User } from "./types";
import { Logo } from "./brand";
import { Dashboard } from "./screens/Dashboard";
import { Cycles } from "./screens/Cycles";
import { Excel } from "./screens/Excel";
import { Alerts } from "./screens/Alerts";
import { Chart } from "./screens/Chart";
import { MarketClock } from "./components/MarketClock";
import { WatchlistBar } from "./components/WatchlistBar";
import {
  IconAlerts,
  IconChevronLeft,
  IconChevronRight,
  IconCycles,
  IconDashboard,
  IconExcel,
  IconLogout,
  IconMenu,
  IconMoon,
  IconSun,
} from "./icons";

type Page = "dashboard" | "cycles" | "excel" | "alerts" | "chart";

const NAV: { id: Page; label: string; Icon: typeof IconDashboard }[] = [
  { id: "dashboard", label: "Overview", Icon: IconDashboard },
  { id: "cycles", label: "Cycles", Icon: IconCycles },
  { id: "excel", label: "Workbook", Icon: IconExcel },
  { id: "alerts", label: "Alerts", Icon: IconAlerts },
];

/**
 * The signed-in frame.
 *
 * A rail for navigation, a top bar that carries the market clock and the
 * watchlist switcher, and the page below. The top bar is what makes the app
 * feel like a market tool rather than a settings panel: the session state and
 * the watchlist you are looking at are always visible.
 */
export function Shell({ user, onSignOut }: { user: User; onSignOut: () => void }) {
  const [page, setPage] = useState<Page>("dashboard");
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [symbol, setSymbol] = useState<string | null>(null);
  const [light, setLight] = useState(false);
  const [watchlistId, setWatchlistId] = useState<number | null>(null);

  useEffect(() => {
    document.documentElement.setAttribute("data-theme", light ? "light" : "dark");
  }, [light]);

  const go = (next: Page, nextSymbol?: string) => {
    setPage(next);
    if (nextSymbol) setSymbol(nextSymbol);
    setMobileOpen(false);
  };

  const title = symbol
    ? symbol
    : NAV.find((item) => item.id === page)?.label ?? "Overview";

  return (
    <div className="shell" data-theme={light ? "light" : "dark"}>
      <aside className="rail" data-collapsed={collapsed} data-open={mobileOpen}>
        <div className="rail-brand">
          <Logo size={32} />
          <div>
            <div className="rail-name">Cycle Tracker</div>
            <div className="rail-sub">Annual analysis</div>
          </div>
        </div>

        <button
          className="rail-item"
          onClick={() => setCollapsed((value) => !value)}
          aria-label={collapsed ? "Expand the navigation" : "Collapse the navigation"}
        >
          {collapsed ? <IconChevronRight /> : <IconChevronLeft />}
          <span className="rail-label">Collapse</span>
        </button>

        <nav className="rail-nav">
          {NAV.map(({ id, label, Icon }) => (
            <button
              key={id}
              className="rail-item"
              data-active={page === id && !symbol}
              onClick={() => {
                setSymbol(null);
                go(id);
              }}
              title={collapsed ? label : undefined}
            >
              <Icon />
              <span className="rail-label">{label}</span>
            </button>
          ))}
        </nav>

        <div className="rail-spacer" />

        <div className="rail-foot">
          <div className="rail-user">
            <span className="rail-mark" style={{ background: user.avatarColor, color: "#0f1223" }}>
              {user.displayName.slice(0, 1).toUpperCase()}
            </span>
            <div className="rail-user-text">
              <div className="rail-name">{user.displayName}</div>
              <div className="rail-sub">{user.avatarRole}</div>
            </div>
          </div>

          <div style={{ display: "flex", gap: 4 }}>
            <button
              className="icon-btn"
              onClick={() => setLight((value) => !value)}
              aria-label={light ? "Switch to the dark theme" : "Switch to the light theme"}
              title={light ? "Dark theme" : "Light theme"}
            >
              {light ? <IconMoon /> : <IconSun />}
            </button>
            <button className="icon-btn" onClick={onSignOut} aria-label="Sign out" title="Sign out">
              <IconLogout />
            </button>
          </div>
        </div>
      </aside>

      <div className="main-column">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="icon-btn topbar-menu"
              onClick={() => setMobileOpen((value) => !value)}
              aria-label="Toggle navigation"
            >
              <IconMenu />
            </button>
            <h1 className="topbar-title">{title}</h1>
          </div>
          <div className="topbar-right">
            <MarketClock />
          </div>
        </header>

        <WatchlistBar
          activeId={watchlistId}
          onSelect={(id) => {
            setWatchlistId(id);
            setSymbol(null);
            setPage("dashboard");
          }}
        />

        <main className="main">
          <div className="main-inner">
            {symbol ? (
              <Chart symbol={symbol} onBack={() => setSymbol(null)} />
            ) : page === "dashboard" ? (
              <Dashboard
                watchlistId={watchlistId}
                onOpenChart={(s) => go("chart", s)}
                onGo={go}
              />
            ) : page === "cycles" ? (
              <Cycles watchlistId={watchlistId} onOpenChart={(s) => go("chart", s)} />
            ) : page === "excel" ? (
              <Excel />
            ) : (
              <Alerts />
            )}
          </div>
        </main>
      </div>
    </div>
  );
}
