/** The shapes the Python bridge returns. Kept in one place so a field rename
 * on either side is a compile error rather than a blank panel. */

export type User = {
  id: number;
  username: string;
  displayName: string;
  email: string;
  avatarId: string;
  avatarName: string;
  avatarRole: string;
  avatarColor: string;
};

export type Avatar = {
  id: string;
  name: string;
  role: string;
  color: string;
};

export type Analysis = {
  symbol: string;
  company: string;
  cycleNumber: number;
  researchDate: string;
  resolvedDate: string;
  recurringDate: string;
  referenceHigh: string;
  referenceLow: string;
  currentPrice: string;
  priceType: "LIVE" | "CLOSE";
  change: number;
  bucket: string;
  exchange: string;
  cycleStart: string;
  cycleEnd: string;
  status: string;
};

export type Bootstrap = {
  user: User | null;
  demoEnabled: boolean;
  avatars: Avatar[];
  analyses?: Analysis[];
};

export type Cycle = {
  id: number;
  number: number;
  referenceDate: string;
  recurring: string;
};

export type Stock = {
  id: number;
  symbol: string;
  company: string;
  exchange: string;
  cycles: Cycle[];
};

export type ResolvedDate = {
  valid: boolean;
  error?: string;
  selected?: string;
  anchor?: string;
  resolved?: string;
  rolled?: boolean;
};

export type Bar = {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
};

export type ChartData = {
  symbol: string;
  company: string;
  exchange: string;
  currentPrice: string;
  priceType: "LIVE" | "CLOSE";
  analyses: Analysis[];
  series: Bar[];
};

export type AlertRule = {
  id: number;
  symbol: string;
  cycleNumber: number;
  condition: string;
  threshold: number;
  targetBucket: string | null;
  enabled: boolean;
};

export type AlertEvent = {
  alertId: number;
  symbol: string;
  cycleNumber: number;
  summary: string;
  value: string;
};

export type AlertsData = {
  rules: AlertRule[];
  triggered: AlertEvent[];
};

export type ImportPreview = {
  total: number;
  valid: { stock: string; referenceDate: string }[];
  validCount: number;
  invalidCount: number;
  errors: string[];
};

export type SearchResult = { symbol: string; company: string; exchange: string };

export type Page = "dashboard" | "cycles" | "excel" | "alerts" | "chart";
