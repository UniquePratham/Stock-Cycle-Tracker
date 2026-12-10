import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { SafeAreaProvider, SafeAreaView } from "react-native-safe-area-context";
import { StatusBar } from "expo-status-bar";
import { ThemeContext, themes, type ThemeMode } from "./src/theme";
import { radius, space, type } from "./src/tokens";
import { Dashboard } from "./src/screens/Dashboard";
import { Cycles } from "./src/screens/Cycles";
import { Chart } from "./src/screens/Chart";
import { Alerts } from "./src/screens/Alerts";

type Tab = "dashboard" | "cycles" | "alerts";

const TABS: { id: Tab; label: string }[] = [
  { id: "dashboard", label: "Overview" },
  { id: "cycles", label: "Cycles" },
  { id: "alerts", label: "Alerts" },
];

/**
 * The app shell.
 *
 * The web app's rail becomes a bottom tab bar, which is where a phone puts
 * peer destinations. The theme toggle sits in the header, and the chart is a
 * pushed screen rather than a tab, because it is reached from a row.
 */
export default function App() {
  const [mode, setMode] = useState<ThemeMode>("dark");
  const [tab, setTab] = useState<Tab>("dashboard");
  const [symbol, setSymbol] = useState<string | null>(null);
  const theme = themes[mode];

  const openChart = (next: string) => setSymbol(next);

  return (
    <ThemeContext.Provider value={{ theme, mode }}>
      <SafeAreaProvider>
        <StatusBar style={mode === "dark" ? "light" : "dark"} />
        <SafeAreaView style={[styles.shell, { backgroundColor: theme.paper }]} edges={["top", "bottom"]}>
          <View style={[styles.header, { borderColor: theme.rule }]}>
            <View style={styles.brand}>
              <View style={[styles.mark, { backgroundColor: theme.accent }]} />
              <Text style={[type.heading, { color: theme.ink }]}>Cycle Tracker</Text>
            </View>
            <Pressable
              onPress={() => setMode(mode === "dark" ? "light" : "dark")}
              accessibilityRole="button"
              accessibilityLabel={mode === "dark" ? "Switch to the light theme" : "Switch to the dark theme"}
              style={[styles.themeBtn, { borderColor: theme.rule }]}
            >
              <Text style={[type.label, { color: theme.muted }]}>{mode === "dark" ? "Light" : "Dark"}</Text>
            </Pressable>
          </View>

          <View style={styles.body}>
            {symbol ? (
              <Chart symbol={symbol} onBack={() => setSymbol(null)} />
            ) : tab === "dashboard" ? (
              <Dashboard onOpenChart={openChart} />
            ) : tab === "cycles" ? (
              <Cycles onOpenChart={openChart} />
            ) : (
              <Alerts />
            )}
          </View>

          {symbol ? null : (
            <View style={[styles.tabs, { borderColor: theme.rule, backgroundColor: theme.paper2 }]}>
              {TABS.map((item) => {
                const active = tab === item.id;
                return (
                  <Pressable
                    key={item.id}
                    onPress={() => setTab(item.id)}
                    accessibilityRole="tab"
                    accessibilityState={{ selected: active }}
                    accessibilityLabel={item.label}
                    style={styles.tab}
                  >
                    <Text
                      style={[
                        type.small,
                        { color: active ? theme.accent : theme.muted, fontWeight: active ? "600" : "400" },
                      ]}
                    >
                      {item.label}
                    </Text>
                  </Pressable>
                );
              })}
            </View>
          )}
        </SafeAreaView>
      </SafeAreaProvider>
    </ThemeContext.Provider>
  );
}

const styles = StyleSheet.create({
  shell: { flex: 1 },
  header: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingHorizontal: space.lg,
    paddingVertical: space.md,
    borderBottomWidth: 1,
  },
  brand: { flexDirection: "row", alignItems: "center", gap: space.sm },
  mark: { width: 22, height: 22, borderRadius: 6 },
  themeBtn: {
    minHeight: 36,
    paddingHorizontal: space.md,
    borderRadius: radius.pill,
    borderWidth: 1,
    alignItems: "center",
    justifyContent: "center",
  },
  body: { flex: 1, minHeight: 0 },
  tabs: {
    flexDirection: "row",
    borderTopWidth: 1,
    paddingVertical: space.sm,
  },
  tab: { flex: 1, alignItems: "center", justifyContent: "center", minHeight: 44 },
});
