import { useEffect, useState } from "react";
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from "react-native";
import { call, type Stock } from "../api";
import { useTheme } from "../theme";
import { space, tabular, type } from "../tokens";
import { Button, Empty, Row } from "../components/ui";

/**
 * The tracked list.
 *
 * The same rows as the web Cycles screen. The reference-date form is a
 * follow-up: the phone's job here is to read and open, not to type a date.
 */
export function Cycles({ onOpenChart }: { onOpenChart: (symbol: string) => void }) {
  const { theme } = useTheme();
  const [stocks, setStocks] = useState<Stock[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setError(null);
    call<{ stocks: Stock[] }>("cycles")
      .then((r) => setStocks(r.stocks))
      .catch((e: { message: string }) => setError(e.message));
  };

  useEffect(load, []);

  if (error) {
    return (
      <View style={styles.center}>
        <Empty title="Could not load your cycles" body={error} />
        <Button label="Try again" onPress={load} />
      </View>
    );
  }

  if (!stocks) {
    return (
      <View style={styles.center}>
        <ActivityIndicator color={theme.accent} />
      </View>
    );
  }

  return (
    <ScrollView contentContainerStyle={styles.page} showsVerticalScrollIndicator={false}>
      <Text style={[type.display, { color: theme.ink }]}>Cycles</Text>
      <Text style={[type.small, { color: theme.muted, marginTop: space.xs }]}>
        Every reference date you track, and the session it resolves to each year.
      </Text>

      {stocks.length === 0 ? (
        <Empty
          title="Nothing tracked yet"
          body="Add a stock and a reference date on the web app, and its annual cycle appears here."
        />
      ) : (
        stocks.map((stock) => (
          <View key={stock.id} style={{ marginTop: space.lg }}>
            <Row
              title={stock.symbol}
              subtitle={`${stock.company} · ${stock.exchange}`}
              onPress={() => onOpenChart(stock.symbol)}
            />
            {stock.cycles.map((cycle) => (
              <View key={cycle.id} style={[styles.cycle, { borderColor: theme.rule }]}>
                <Text style={[type.small, tabular, { color: theme.muted, minWidth: 32 }]}>
                  #{cycle.number}
                </Text>
                <Text style={[type.small, tabular, { color: theme.ink, flex: 1 }]}>
                  {cycle.referenceDate}
                </Text>
                <Text style={[type.label, { color: theme.muted }]}>recurs {cycle.recurring}</Text>
              </View>
            ))}
          </View>
        ))
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: { padding: space.lg, paddingBottom: space.xxl },
  center: { flex: 1, alignItems: "center", justifyContent: "center", padding: space.lg, gap: space.md },
  cycle: {
    flexDirection: "row",
    alignItems: "center",
    gap: space.md,
    paddingVertical: space.sm,
    borderTopWidth: 1,
  },
});
