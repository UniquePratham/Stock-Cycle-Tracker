/** The API the mobile app talks to. The same bridge the web bundle uses. */
export const API_BASE = process.env.EXPO_PUBLIC_API_BASE ?? "http://127.0.0.1:8000";

export type Analysis = {
  symbol: string;
  company: string;
  cycleNumber: number;
  researchDate: string;
  resolvedDate: string;
  referenceHigh: string;
  referenceLow: string;
  currentPrice: string;
  priceType: string;
  change: number;
  bucket: string;
  exchange: string;
};

export type Stock = {
  id: number;
  symbol: string;
  company: string;
  exchange: string;
  cycles: { id: number; number: number; referenceDate: string; recurring: string }[];
};

export type User = {
  id: number;
  username: string;
  displayName: string;
  email: string;
  avatarColor: string;
  avatarRole: string;
};

export type Bootstrap = {
  user: User | null;
  demoEnabled: boolean;
  googleEnabled: boolean;
};

/**
 * One request to the bridge.
 *
 * The web bundle posts to `/rio/...`; the mobile app posts to the same JSON-RPC
 * shape over HTTP, so the backend needs no second endpoint.
 */
export async function call<T>(method: string, params: Record<string, unknown> = {}): Promise<T> {
  const response = await fetch(`${API_BASE}/api/bridge`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ method, params }),
  });
  const data = await response.json();
  if (!response.ok || data.error) {
    throw new Error(data.error || `Request failed (${response.status})`);
  }
  return data.result as T;
}
