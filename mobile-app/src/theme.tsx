import { createContext, useContext } from "react";
import { dark, light, type Theme } from "./tokens";

export type ThemeMode = "dark" | "light";

export const ThemeContext = createContext<{ theme: Theme; mode: ThemeMode }>({
  theme: dark,
  mode: "dark",
});

export function useTheme() {
  return useContext(ThemeContext);
}

export const themes = { dark, light };
