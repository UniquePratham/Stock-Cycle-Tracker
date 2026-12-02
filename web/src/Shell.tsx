import { useEffect, useState } from "react";
import type { User } from "./types";
import { Logo } from "./brand";
import { Dashboard } from "./screens/Dashboard";
import { Cycles } from "./screens/Cycles";
import { Excel } from "./screens/Excel";
import { Alerts } from "./screens/Alerts";
import { Chart } from "./screens/Chart";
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
  { id: "dashboard", label: "Dashboard", Icon: IconDashboard },
  { id: "cycles", label: "Cycles", Icon: IconCycles },
  { id: "excel", label: "Excel", Icon: IconExcel },
  { id: "alerts", label: "Alerts", Icon: IconAlerts },
];

/**
 * The signed-in frame: a rail and the page.
 *
 * The rail collapses to an icon strip. The width transition is CSS, so it runs
 * on the compositor and does not re-render the page.
 */
export function Shell({ user, onSignOut }: { user: User; onSignOut: () => void }) {
  const [page, setPage] = useState<Page>("dashboard");
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [symbol, setSymbol] = useState<string | null>(null);
  const [light, setLight] = useState(false);

  // The theme attribute goes on `<html>`, not on the shell. `body` sits outside
  // the shell, so a token override scoped to `.shell` would leave the page
  // ground dark while the shell turned light.
  useEffect(() => {
    document.documentElement.setAttribute("data-theme", light ? "light" : "dark");
  }, [light]);

  const go = (next: Page, nextSymbol?: string) => {
    setPage(next);
    if (nextSymbol) setSymbol(nextSymbol);
    setMobileOpen(false);
  };

  return (
    <div className="shell" data-theme={light ? "light" : "dark"}>      <aside className="rail" data-collapsed={collapsed} data-open={mobileOpen}>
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
          title={collapsed ? "Expand the navigation" : undefined}
        >
          {collapsed ? <IconChevronRight /> : <IconChevronLeft />}
          <span className="rail-label">Collapse</span>
        </button>

        <nav className="rail-nav">
          {NAV.map(({ id, label, Icon }) => (
            <button
              key={id}
              className="rail-item"
              data-active={page === id}
              onClick={() => go(id)}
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
            <span
              className="rail-mark"
              style={{ background: user.avatarColor, color: "#0f1223" }}
            >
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
            <button
              className="icon-btn"
              onClick={onSignOut}
              aria-label="Sign out"
              title="Sign out"
            >
              <IconLogout />
            </button>
          </div>
        </div>
      </aside>

      <div style={{ display: "flex", flexDirection: "column", minWidth: 0 }}>
        <div className="mobile-bar">
          <div className="rail-brand">
            <Logo size={28} />
            <div className="rail-name">Cycle Tracker</div>
          </div>
          <button
            className="icon-btn"
            onClick={() => setMobileOpen((value) => !value)}
            aria-label="Toggle navigation"
          >
            <IconMenu />
          </button>
        </div>

        <main className="main">
          <div className="main-inner">
            {page === "dashboard" && <Dashboard onOpenChart={(s) => go("chart", s)} onGo={go} />}
            {page === "cycles" && <Cycles onOpenChart={(s) => go("chart", s)} />}
            {page === "excel" && <Excel />}
            {page === "alerts" && <Alerts />}
            {page === "chart" && symbol && (
              <Chart symbol={symbol} onBack={() => go("dashboard")} />
            )}
          </div>
        </main>
      </div>
    </div>
  );
}
