import { useEffect, useState } from "react";
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from "react-native";
import { call, type Analysis } from "../api";
import { useTheme } from "../theme";
import { space, tabular, type } from "../tokens";
import { Button, Empty, Row, Tally } from "../components/ui";

/**
 * The overview.
 *
 * The same ruled tally and the same rows as the web dashboard, stacked for a
 * phone: the figures keep their order, and each row carries its own label
 * because there is no header row to read across.
 */
export function Dashboard({ onOpenChart }: { onOpenChart: (symbol: string) => void }) {
  const { theme } = useTheme();
  const [analyses, setAnalyses] = useState<Analysis[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setError(null);
    call<{ analyses: Analysis[] }>("dashboard")
      .then((r) => setAnalyses(r.analyses))
      .catch((e: { message: string }) => setError(e.message));
  };

  useEffect(load, []);

  if (error) {
    return (
      <View style={styles.center}>
        <Empty title="Could not load the dashboard" body={error} />
        <Button label="Try again" onPress={load} />
      </View>
    );
  }

  if (!analyses) {
    return (
      <View style={styles.center}>
        <ActivityIndicator color={theme.accent} />
      </View>
    );
  }

  const stocks = new Set(analyses.map((a) => a.symbol)).size;
  const upside = analyses.filter((a) => a.change >= 0).length;
  const downside = analyses.length - upside;

  return (
    <ScrollView contentContainerStyle={styles.page} showsVerticalScrollIndicator={false}>
      <Text style={[type.display, { color: theme.ink }]}>Cycle overview</Text>
      <Text style={[type.small, { color: theme.muted, marginTop: space.xs }]}>
        Annual research-date cycles benchmarked against the historical reference high and low.
      </Text>

      <View style={{ marginTop: space.lg }}>
        <Tally
          items={[
            { label: "Tracked stocks", value: String(stocks) },
            { label: "Active cycles", value: String(analyses.length) },
            { label: "At or above", value: String(upside), tone: theme.accent },
            { label: "Below", value: String(downside), tone: theme.apricot },
          ]}
        />
      </View>

      <Text style={[type.heading, { color: theme.ink, marginTop: space.xl }]}>Cycles</Text>

      {analyses.length === 0 ? (
        <Empty
          title="No cycles tracked yet"
          body="Add a stock and a historical reference date to start tracking its annual cycle."
        />
      ) : (
        <View style={{ marginTop: space.sm }}>
          {analyses.map((row) => (
            <Row
              key={`${row.symbol}-${row.cycleNumber}`}
              title={`${row.symbol} · #${row.cycleNumber}`}
              subtitle={`${row.researchDate} → ${row.resolvedDate}`}
              value={`${row.change >= 0 ? "+" : ""}${row.change.toFixed(2)}%`}
              tone={row.change >= 0 ? theme.accent : theme.apricot}
              onPress={() => onOpenChart(row.symbol)}
            />
          ))}
        </View>
      )}

      <Text style={[type.label, { color: theme.muted, marginTop: space.md }]}>
        {analyses.length} cycles shown
      </Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: { padding: space.lg, paddingBottom: space.xxl },
  center: { flex: 1, alignItems: "center", justifyContent: "center", padding: space.lg, gap: space.md },
});
