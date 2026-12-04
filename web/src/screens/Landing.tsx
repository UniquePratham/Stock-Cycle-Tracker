import { HERO, Logo } from "../brand";
import { IconArrowRight, IconChart, IconHistory, IconLock, IconShield } from "../icons";

/**
 * The landing page.
 *
 * It opens with the claim, then shows a worked example built from the same
 * primitives the dashboard uses. The example is labelled illustrative, because
 * inventing a live quote would be a lie.
 */
export function Landing({
  demoEnabled,
  onSignIn,
  onSignUp,
  onDemo,
}: {
  demoEnabled: boolean;
  onSignIn: () => void;
  onSignUp: () => void;
  onDemo: () => void;
}) {
  return (
    <div className="landing">
      <header className="landing-nav">
        <div className="rail-brand">
          <Logo size={32} />
          <div className="rail-name">Stock Cycle Tracker</div>
        </div>
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <a className="btn btn-quiet" href="#method">
            How it works
          </a>
          {/* The hero carries the two account actions. Repeating them here
              gave the page four buttons for two destinations, and the pair in
              the header competed with the pair that matters. */}
        </div>
      </header>

      <section className="hero">
        {/* The product's own chart artwork, dimmed behind the copy. It is the
            brand's own image, not a stock photograph. */}
        <div className="hero-art" aria-hidden="true">
          <img src={HERO} alt="" />
        </div>

        <div className="hero-copy">
          <h1>Discover how stocks behave around the same date, every year.</h1>
          <p>
            Track recurring annual market cycles by comparing today's price against the high of a
            historical reference day. Weekends and market holidays resolve to the next trading
            session automatically.
          </p>

          <div className="hero-actions">
            <button className="btn" onClick={demoEnabled ? onDemo : onSignUp}>
              {demoEnabled ? "Explore the demo" : "Create an account"}
              <IconArrowRight size={16} />
            </button>
            <button className="btn btn-ghost" onClick={demoEnabled ? onSignUp : onSignIn}>
              {demoEnabled ? "Create account" : "Sign in"}
            </button>
          </div>
          <div className="hero-facts">
            <span className="hero-fact">
              <IconHistory size={15} /> Annual recurrence
            </span>
            <span className="hero-fact">
              <IconChart size={15} /> Multi-timeframe charts
            </span>
            <span className="hero-fact">
              <IconLock size={15} /> Local SQLite storage
            </span>
          </div>
        </div>

        <div className="glass example">
          <div className="example-head">
            <span className="example-label">Illustrative record</span>
            <span className="example-label">NSE</span>
          </div>

          <div className="example-head">
            <div className="example-symbol">
              <strong>RELIANCE</strong>
            </div>
            <div className="example-price">
              <strong className="num">₹1,170.00</strong>
              <div className="signal signal-down">
                <span className="signal-dot" />
                −10.00%
              </div>
            </div>
          </div>

          <hr className="rule" />

          <div className="example-rows">
            <div className="example-row">
              <span>Research date</span>
              <span className="num">10 Jan 2014</span>
            </div>
            <div className="example-row">
              <span>Resolved session</span>
              <span className="num">12 Jan 2026</span>
            </div>
            <div className="example-row">
              <span>Reference high</span>
              <span className="num">₹1,300.00</span>
            </div>
          </div>

          <hr className="rule" style={{ marginTop: 16 }} />

          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
              marginTop: 16,
            }}
          >
            <span className="signal signal-down">
              <span className="signal-dot" />
              Downside 5–10%
            </span>
            <span className="example-label">vs reference high</span>
          </div>
        </div>
      </section>

      <section className="method" id="method">
        <h2>Three steps, no black box</h2>
        <div className="method-grid">
          <div className="method-step">
            <span className="method-num">01</span>
            <h3>Choose a reference date</h3>
            <p>
              Pick a stock and a historically significant date. Its day and month become the annual
              anchor.
            </p>
          </div>
          <div className="method-step">
            <span className="method-num">02</span>
            <h3>The session resolves</h3>
            <p>
              A weekend or market holiday rolls forward to the next trading session, and that day's
              high becomes the reference.
            </p>
          </div>
          <div className="method-step">
            <span className="method-num">03</span>
            <h3>Track the cycle</h3>
            <p>
              Compare the current price against the reference high and read the move in the existing
              percentage buckets.
            </p>
          </div>
        </div>
      </section>

      <div className="trust">
        <IconShield size={16} />
        Your stocks, cycles and alerts are stored in a local SQLite file and are visible only to
        your account. No telemetry is collected.
      </div>
    </div>
  );
}
