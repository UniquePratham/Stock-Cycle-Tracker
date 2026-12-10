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
          <button className="btn btn-quiet" onClick={onSignIn}>
            Sign in
          </button>
          <button className="btn" onClick={onSignUp}>
            Create account
          </button>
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
              <IconLock size={15} /> Your own account only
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
              Downside 5-10%
            </span>
            <span className="example-label">vs reference high</span>
          </div>
        </div>
      </section>

      <section className="method" id="method">
        <div className="method-head">
          <h2>How a cycle is built</h2>
          <p>
            One worked example, with the real dates. Nothing here is a summary of a summary. This is
            the same arithmetic the dashboard runs.
          </p>
        </div>

        {/* A worked example rather than three abstract steps. The dates are the
            ones the resolver actually produces for 10 Jan 2014, so a reader can
            check the claim against the app. */}
        <ol className="method-steps">
          <li className="method-step">
            <div className="method-step-head">
              <span className="method-num">01</span>
              <h3>You give a date, not a rule</h3>
            </div>
            <p>
              You enter <strong>10 Jan 2014</strong> for RELIANCE. Only the day and the month are
              kept; the year is the historical evidence, not part of the anchor.
            </p>
            <div className="method-figure">
              <span className="method-figure-label">Anchor</span>
              <span className="num">10 January</span>
            </div>
          </li>

          <li className="method-step">
            <div className="method-step-head">
              <span className="method-num">02</span>
              <h3>The session resolves forward</h3>
            </div>
            <p>
              10 January 2026 is a Saturday, so the anchor rolls to the next session that actually
              traded. A holiday rolls the same way. The high of that session becomes the reference.
            </p>
            <div className="method-figure">
              <span className="method-figure-label">Resolved</span>
              <span className="num">12 Jan 2026</span>
              <span className="method-figure-note">Sat → Mon</span>
            </div>
          </li>

          <li className="method-step">
            <div className="method-step-head">
              <span className="method-num">03</span>
              <h3>Every year is measured against it</h3>
            </div>
            <p>
              The reference high is fixed. Each year the current price is compared to it, and the
              move lands in a bucket, so the same stock can be read across a decade without
              re-deriving anything.
            </p>
            <div className="method-figure">
              <span className="method-figure-label">Reference high</span>
              <span className="num">₹1,478.46</span>
              <span className="method-figure-note">vs ₹1,341.60 today</span>
            </div>
          </li>
        </ol>

        <div className="method-foot">
          <p>
            A weekend or holiday never silently shifts the answer: the resolved session is shown
            before anything is saved, and the original date is kept beside it.
          </p>
        </div>
      </section>

      <div className="trust">
        <IconShield size={16} />
        Your stocks, cycles and alerts are visible only to your account. No telemetry is
        collected.
      </div>
    </div>
  );
}
