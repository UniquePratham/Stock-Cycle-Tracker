/**
 * The bridge to Rio.
 *
 * Rio renders this bundle inside a `rio.Webview`, which exposes
 * `window.rioSendMessage(payload)` to call back into Python. A Webview message
 * is one-way, and Rio rebuilds the iframe whenever the Webview's `content`
 * changes — so a reply cannot be pushed in as a script without destroying the
 * React tree.
 *
 * Replies therefore travel over HTTP. Rio serves `assets_dir` at
 * `/rio/assets/user/...`, so the server writes each reply to `outbox.json`
 * there and this module fetches it. Nothing in the Webview's content changes.
 */

export type ApiError = { message: string };

type Reply = { id?: string; ok?: boolean; data?: unknown; error?: string };

declare global {
  interface Window {
    rioSendMessage?: (payload: unknown) => void;
  }
}

/** Where the server writes replies. Relative to the iframe's own origin.
 *
 * The channel name is baked into the HTML by the Python host, so two sessions
 * never share an outbox file. */
const CHANNEL =
  (document.querySelector('meta[name="rio-channel"]') as HTMLMetaElement | null)?.content ?? "";
const OUTBOX = `/rio/assets/user/outbox-${CHANNEL}.json`;

const inbox = new Map<string, Reply>();
/** Ids sent but not yet answered. The loop runs while this is non-empty. */
const pending = new Set<string>();
let nextId = 1;

function send(payload: unknown): boolean {
  if (typeof window.rioSendMessage !== "function") return false;
  window.rioSendMessage(payload);
  return true;
}

/** Fetch the outbox and file every reply it holds. Returns the ids taken. */
async function drain(): Promise<string[]> {
  try {
    const response = await fetch(`${OUTBOX}?t=${Date.now()}`, { cache: "no-store" });
    if (!response.ok) return [];
    const body = (await response.json()) as { replies?: Reply[] };
    const taken: string[] = [];
    for (const reply of body.replies ?? []) {
      if (reply && typeof reply.id === "string") {
        inbox.set(reply.id, reply);
        taken.push(reply.id);
      }
    }
    return taken;
  } catch {
    // A missing outbox is normal before the first request, and a transient
    // fetch failure must not stop the loop: the next pass retries.
    return [];
  }
}

/**
 * Tell the server which replies have been taken.
 *
 * The server appends replies so two in-flight requests cannot overwrite each
 * other. Naming the ids keeps the file from growing without risking a reply
 * that arrived between the fetch and this acknowledgement.
 */
function acknowledge(ids: string[]): void {
  if (ids.length === 0) return;
  try {
    if (typeof window.rioSendMessage === "function") {
      window.rioSendMessage({ id: `ack-${nextId++}`, action: "ack", payload: { ids } });
    }
  } catch {
    // An ack is housekeeping. If the transport is momentarily unavailable the
    // reply stays in the outbox and is re-read on the next pass, which is
    // harmless. Letting this throw would kill the poller and strand every
    // later request.
  }
}

/** Expose the inbox for diagnostics. Harmless in production. */
(window as unknown as { __rioInbox?: Map<string, Reply> }).__rioInbox = inbox;

/**
 * Poll while any request is outstanding.
 *
 * The loop runs for as long as a request is unanswered, not for a fixed grace
 * period. A fixed window was the bug: the server writes the outbox after the
 * handler returns, and a slow handler (a first dashboard load against a cold
 * database) outlived the window, so the reply landed after the loop had already
 * stopped and the screen sat on "Loading…" forever.
 *
/**
 * The poller.
 *
 * One loop, started once, that never stops. An earlier version started and
 * stopped a loop around each request, and a request that arrived while the loop
 * was exiting could be stranded: the loop had already passed its last check, so
 * the reply was written and never read, and the screen sat on "Loading…".
 *
 * A loop that never stops cannot strand anything. It idles at a slow tick when
 * nothing is pending and speeds up while a request is in flight, so the cost is
 * one small fetch every 400ms on an idle page.
 */
/**
 * The poller is keyed on `window`, not on a module variable.
 *
 * Rio rebuilds the Webview when its content changes, which re-evaluates this
 * module. A module-level `started` flag resets with it, so a second poller
 * starts while the first is dead, and the new one's `pending` set is empty —
 * every later request is sent and never read. A flag on `window` survives the
 * re-evaluation, so exactly one poller ever runs.
 */
const POLLER_KEY = "__rioPollerStarted";

function startPoller() {
  const w = window as unknown as Record<string, unknown>;
  if (w[POLLER_KEY]) return;
  w[POLLER_KEY] = true;
  void (async () => {
    while (true) {
      try {
        const busy = pending.size > 0;
        const taken = await drain();
        if (taken.length > 0) acknowledge(taken);
        await new Promise((resolve) => window.setTimeout(resolve, busy ? 60 : 400));
      } catch {
        // Nothing in the loop may end it. A single failed pass is retried on
        // the next tick; a loop that dies leaves every later request stranded.
        await new Promise((resolve) => window.setTimeout(resolve, 400));
      }
    }
  })();
}

/**
 * Send one request to Python and wait for its reply.
 *
 * `action` names the handler; `payload` is whatever that handler expects.
 */
export function call<T>(action: string, payload: Record<string, unknown> = {}): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    if (typeof window.rioSendMessage !== "function") {
      reject({ message: "This page is not connected to the server yet." });
      return;
    }

    const id = String(nextId++);
    pending.add(id);

    const timer = window.setTimeout(() => {
      window.clearInterval(check);
      pending.delete(id);
      inbox.delete(id);
      reject({ message: "The server did not answer in time." });
    }, 20_000);

    const check = window.setInterval(() => {
      const reply = inbox.get(id);
      if (!reply) return;
      window.clearInterval(check);
      window.clearTimeout(timer);
      inbox.delete(id);
      pending.delete(id);
      if (reply.ok) resolve(reply.data as T);
      else reject({ message: reply.error || "The request failed." });
    }, 40);

    send({ id, action, payload });
    startPoller();
  });
}
