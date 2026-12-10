import { Logo } from "../brand";
import { IconArrowRight, IconChevronLeft } from "../icons";

/**
 * How it works.
 *
 * Its own page, not a section on the landing page. The landing page states the
 * claim; this page shows the mechanism, with the real dates the resolver
 * produces, so a reader can check the arithmetic against the app.
 */
export function HowItWorks({ onBack, onSignUp }: { onBack: () => void; onSignUp: () => void }) {
  return (
    <div className="landing">
      <header className="landing-nav">
        <div className="rail-brand">
          <Logo size={32} />
          <div className="rail-name">Stock Cycle Tracker</div>
        </div>
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <button className="btn btn-quiet" onClick={onBack}>
            <IconChevronLeft size={15} />
            Back
          </button>
          <button className="btn" onClick={onSignUp}>
            Create account
            <IconArrowRight size={16} />
          </button>
        </div>
      </header>

      <section className="method" id="method">
        <div className="method-head">
          <h1>How a cycle is built</h1>
          <p>
            One worked example, with the real dates. Nothing here is a summary of a summary. This is
            the same arithmetic the dashboard runs.
          </p>
        </div>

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
              <span className="method-figure-note">Sat to Mon</span>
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

        <section className="method-detail">
          <h2>What the numbers mean</h2>
          <dl className="method-terms">
            <div>
              <dt>Research date</dt>
              <dd>The historical date you entered. Its day and month become the annual anchor.</dd>
            </div>
            <div>
              <dt>Resolved session</dt>
              <dd>
                The trading day the anchor lands on this year. A weekend or holiday rolls forward to
                the next session that traded.
              </dd>
            </div>
            <div>
              <dt>Reference high</dt>
              <dd>The high price of the resolved session. Fixed for the year, and the line the chart
                draws dashed.</dd>
            </div>
            <div>
              <dt>Reference low</dt>
              <dd>The low of the same session, shown beside the high so the day's range is visible.</dd>
            </div>
            <div>
              <dt>Price type</dt>
              <dd>
                <strong>LIVE</strong> during market hours, <strong>CLOSE</strong> after the close.
                The label is always shown, so a figure is never ambiguous.
              </dd>
            </div>
            <div>
              <dt>Bucket</dt>
              <dd>
                The percentage move against the reference high, grouped into a band such as
                Upside 5-10% or Downside 0-5%.
              </dd>
            </div>
          </dl>
        </section>

        <div className="method-foot">
          <p>
            Your stocks, cycles and alerts are visible only to your account. No telemetry is
            collected.
          </p>
        </div>
      </section>
    </div>
  );
}
