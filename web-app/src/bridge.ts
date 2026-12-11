/**
 * The bridge to the server.
 *
 * One POST, one JSON reply. There is no websocket, no outbox file and no poll
 * loop: a request either gets its answer or fails, and the caller sees which.
 *
 * This replaced a Rio Webview transport that pushed replies through a
 * per-session file the bundle had to poll. A reply written after the poll loop
 * stopped was never read, and the screen sat on "Loading…" forever. A normal
 * HTTP request cannot lose its reply.
 */

export type ApiError = { message: string };

type Envelope<T> = { ok?: boolean; data?: T; error?: string };

/** Where the API lives. Same origin by default; the native app overrides it. */
const BASE = "";

/**
 * Send one request and wait for its reply.
 *
 * `action` names the handler; `payload` is whatever that handler expects.
 */
export async function call<T>(
  action: string,
  payload: Record<string, unknown> = {},
  timeoutMs = 30_000,
): Promise<T> {
  // A request with no timeout looks identical to a hang. The first dashboard
  // load against a cold database can take fifteen seconds, and without a bound
  // the screen sits on "Loading…" with no way to tell slow from broken.
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  let response: Response;
  try {
    response = await fetch(`${BASE}/api/bridge`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "same-origin",
      body: JSON.stringify({ action, payload }),
      signal: controller.signal,
    });
  } catch (error) {
    if ((error as { name?: string }).name === "AbortError") {
      throw { message: "The server took too long to answer. Try again." } as ApiError;
    }
    throw { message: "Could not reach the server. Check your connection." } as ApiError;
  } finally {
    clearTimeout(timer);
  }

  // Read the body as text first: a host that answers with an HTML error page
  // would make `response.json()` throw before the status could be checked.
  const text = await response.text();
  let body: Envelope<T>;
  try {
    body = JSON.parse(text) as Envelope<T>;
  } catch {
    throw { message: `The server returned an unexpected response (${response.status}).` } as ApiError;
  }

  if (!response.ok || body.ok === false) {
    throw { message: body.error || `The request failed (${response.status}).` } as ApiError;
  }
  return body.data as T;
}
