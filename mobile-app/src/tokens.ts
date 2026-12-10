/**
 * The design tokens, ported from `web-app/src/styles.css`.
 *
 * Both apps read the same values, so a change to the palette or the spacing
 * scale is made once and the two stay one product. React Native has no CSS
 * custom properties, so the tokens are a plain object and the theme is a
 * second object that re-points the same names.
 */

export type Theme = {
  paper: string;
  paper2: string;
  paper3: string;
  ink: string;
  ink2: string;
  muted: string;
  rule: string;
  accent: string;
  accentInk: string;
  accentSoft: string;
  apricot: string;
  positive: string;
  overlay1: string;
  overlay2: string;
  overlay3: string;
  scrim: string;
};

export const dark: Theme = {
  paper: "#0e1017",
  paper2: "#151820",
  paper3: "#1e212a",
  ink: "#f4f1ed",
  ink2: "#caced4",
  muted: "#999fa9",
  rule: "#2a2e36",
  accent: "#a0b0f4",
  accentInk: "#0f1223",
  accentSoft: "#d9e0fb",
  apricot: "#f4ba87",
  positive: "#34d399",
  overlay1: "rgba(255,255,255,0.03)",
  overlay2: "rgba(255,255,255,0.05)",
  overlay3: "rgba(255,255,255,0.08)",
  scrim: "rgba(2,3,9,0.72)",
};

export const light: Theme = {
  paper: "#f7f7f4",
  paper2: "#ffffff",
  paper3: "#f0f1ed",
  ink: "#1c1f26",
  ink2: "#3a3f49",
  muted: "#6f7480",
  rule: "#e4e5e8",
  accent: "#3e4999",
  accentInk: "#ffffff",
  accentSoft: "#e6e9f8",
  apricot: "#b4762f",
  positive: "#047857",
  overlay1: "rgba(32,40,32,0.03)",
  overlay2: "rgba(32,40,32,0.05)",
  overlay3: "rgba(32,40,32,0.08)",
  scrim: "rgba(32,40,32,0.55)",
};

/** The spacing scale. Every gap and pad comes from here, never a raw number. */
export const space = {
  xs: 4,
  sm: 8,
  md: 16,
  lg: 24,
  xl: 40,
  xxl: 64,
} as const;

export const radius = {
  inner: 10,
  card: 18,
  pill: 999,
} as const;

/** Type scale. Two weights only: 400 for body, 600 for emphasis. */
export const type = {
  display: { fontSize: 30, fontWeight: "600" as const, letterSpacing: -0.6 },
  title: { fontSize: 22, fontWeight: "600" as const, letterSpacing: -0.4 },
  heading: { fontSize: 17, fontWeight: "600" as const, letterSpacing: -0.2 },
  body: { fontSize: 15, fontWeight: "400" as const, lineHeight: 22 },
  small: { fontSize: 13, fontWeight: "400" as const, lineHeight: 18 },
  label: { fontSize: 12, fontWeight: "400" as const },
  figure: { fontSize: 26, fontWeight: "500" as const, letterSpacing: -0.5 },
} as const;

/** Figures line up in a column, which is what makes a money table scannable. */
export const tabular: { fontVariant: "tabular-nums"[] } = { fontVariant: ["tabular-nums"] };
