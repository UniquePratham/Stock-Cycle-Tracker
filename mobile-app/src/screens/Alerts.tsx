import { useEffect, useState } from "react";
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from "react-native";
import { call } from "../api";
import { useTheme } from "../theme";
import { space, type } from "../tokens";
import { Button, Empty, Row } from "../components/ui";

type AlertRule = {
  id: number;
  symbol: string;
  cycleNumber: number;
  condition: string;
  threshold: number;
  enabled: boolean;
};

type Triggered = {
  alertId: number;
  symbol: string;
  cycleNumber: number;
  summary: string;
  value: string;
};

/** Alert rules and the events they produce. */
export function Alerts() {
  const { theme } = useTheme();
  const [data, setData] = useState<{ rules: AlertRule[]; triggered: Triggered[] } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setError(null);
    call<{ rules: AlertRule[]; triggered: Triggered[] }>("alerts")
      .then(setData)
      .catch((e: { message: string }) => setError(e.message));
  };

  useEffect(load, []);

  if (error) {
    return (
      <View style={styles.center}>
        <Empty title="Could not load your alerts" body={error} />
        <Button label="Try again" onPress={load} />
      </View>
    );
  }

  if (!data) {
    return (
      <View style={styles.center}>
        <ActivityIndicator color={theme.accent} />
      </View>
    );
  }

  return (
    <ScrollView contentContainerStyle={styles.page} showsVerticalScrollIndicator={false}>
      <Text style={[type.display, { color: theme.ink }]}>Alerts</Text>
      <Text style={[type.small, { color: theme.muted, marginTop: space.xs }]}>
        Rules that fire when a cycle crosses a percentage move or changes bucket.
      </Text>

      <Text style={[type.heading, { color: theme.ink, marginTop: space.xl }]}>Firing now</Text>
      {data.triggered.length === 0 ? (
        <Empty
          title="Nothing firing"
          body={
            data.rules.length
              ? "No rule is firing against the current analyses."
              : "Add a rule on the web app and it will be evaluated here."
          }
        />
      ) : (
        data.triggered.map((event) => (
          <Row
            key={`${event.alertId}-${event.symbol}-${event.cycleNumber}`}
            title={`${event.symbol} · cycle ${event.cycleNumber}`}
            subtitle={event.summary}
            value={event.value}
            tone={theme.accent}
          />
        ))
      )}

      <Text style={[type.heading, { color: theme.ink, marginTop: space.xl }]}>Your rules</Text>
      {data.rules.length === 0 ? (
        <Empty
          title="No rules yet"
          body="A rule watches one stock cycle and fires when it crosses the condition you set."
        />
      ) : (
        data.rules.map((rule) => (
          <Row
            key={rule.id}
            title={`${rule.symbol} · cycle ${rule.cycleNumber}`}
            subtitle={`${rule.condition.replace(/_/g, " ").toLowerCase()} at ${rule.threshold}%`}
            value={rule.enabled ? "On" : "Off"}
            tone={rule.enabled ? theme.accent : theme.muted}
          />
        ))
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: { padding: space.lg, paddingBottom: space.xxl },
  center: { flex: 1, alignItems: "center", justifyContent: "center", padding: space.lg, gap: space.md },
});
