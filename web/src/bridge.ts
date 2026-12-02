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

/** Where the server writes replies. Relative to the iframe's own origin. */
const OUTBOX = "/rio/assets/user/outbox.json";

const inbox = new Map<string, Reply>();
let nextId = 1;
let outstanding = 0;
let pumping = false;

function send(payload: unknown): boolean {
  if (typeof window.rioSendMessage !== "function") return false;
  window.rioSendMessage(payload);
  return true;
}

/** Fetch the outbox and file every reply it holds. */
async function drain(): Promise<void> {
  try {
    const response = await fetch(`${OUTBOX}?t=${Date.now()}`, { cache: "no-store" });
    if (!response.ok) return;
    const body = (await response.json()) as { replies?: Reply[] };
    for (const reply of body.replies ?? []) {
      if (reply && typeof reply.id === "string") inbox.set(reply.id, reply);
    }
  } catch {
    // A missing outbox is normal before the first request.
  }
}

/**
 * Poll while any request is outstanding.
 *
 * The loop must keep running for a moment after the last reply lands: the
 * server writes the outbox asynchronously, so a request sent just before the
 * loop exits would never be read. It idles for a short grace period instead of
 * stopping the instant `outstanding` reaches zero.
 */
async function pump() {
  if (pumping) return;
  pumping = true;
  let idleTicks = 0;
  try {
    while (true) {
      if (outstanding === 0) {
        idleTicks += 1;
        // ~600ms of grace, then stop.
        if (idleTicks > 10) break;
      } else {
        idleTicks = 0;
      }
      await drain();
      await new Promise((resolve) => window.setTimeout(resolve, 60));
    }
  } finally {
    pumping = false;
  }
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
    outstanding += 1;

    const timer = window.setTimeout(() => {
      window.clearInterval(check);
      outstanding -= 1;
      inbox.delete(id);
      reject({ message: "The server did not answer in time." });
    }, 20_000);

    const check = window.setInterval(() => {
      const reply = inbox.get(id);
      if (!reply) return;
      window.clearInterval(check);
      window.clearTimeout(timer);
      inbox.delete(id);
      outstanding -= 1;
      if (reply.ok) resolve(reply.data as T);
      else reject({ message: reply.error || "The request failed." });
    }, 40);

    send({ id, action, payload });
    void pump();
  });
}
