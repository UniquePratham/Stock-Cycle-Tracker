import { useEffect, useState } from "react";
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from "react-native";
import Svg, { Line, Path, Text as SvgText } from "react-native-svg";
import { call, type Analysis } from "../api";
import { useTheme } from "../theme";
import { space, tabular, type } from "../tokens";
import { Button, Empty, Tally } from "../components/ui";

type ChartData = {
  symbol: string;
  company: string;
  exchange: string;
  currentPrice: string;
  priceType: string;
  analyses: Analysis[];
  series: { date: string; close: number }[];
};

const TIMEFRAMES = ["1M", "6M", "1Yr", "3Yr", "5Yr", "Max"];

/**
 * One stock's chart.
 *
 * Drawn as an inline SVG for the same reason the web app does: the reference
 * high is a dashed rule and the price a line, which is a few paths rather than
 * a charting dependency. The axis is fitted to the visible window.
 */
export function Chart({ symbol, onBack }: { symbol: string; onBack: () => void }) {
  const { theme } = useTheme();
  const [data, setData] = useState<ChartData | null>(null);
  const [timeframe, setTimeframe] = useState("1Yr");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setData(null);
    call<ChartData>("chart", { symbol, timeframe })
      .then(setData)
      .catch((e: { message: string }) => setError(e.message));
  }, [symbol, timeframe]);

  if (error) {
    return (
      <View style={styles.center}>
        <Empty title="Could not load the chart" body={error} />
        <Button label="Back" variant="quiet" onPress={onBack} />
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

  const bars = data.series.filter((b) => b.close > 0);
  const active = data.analyses[0];
  const reference = active ? Number(active.referenceHigh.replace(/,/g, "")) : null;

  const W = 320;
  const H = 180;
  const padL = 8;
  const padR = 8;
  const padT = 12;
  const padB = 12;

  let geometry: { path: string; refY: number | null } | null = null;
  if (bars.length > 1) {
    const closes = bars.map((b) => b.close);
    const values = reference ? [...closes, reference] : closes;
    const min = Math.min(...values);
    const max = Math.max(...values);
    const span = max - min || 1;
    const low = min - span * 0.12;
    const high = max + span * 0.12;
    const x = (i: number) => padL + (i / (bars.length - 1)) * (W - padL - padR);
    const y = (v: number) => padT + (1 - (v - low) / (high - low)) * (H - padT - padB);
    const path = bars
      .map((b, i) => `${i === 0 ? "M" : "L"}${x(i).toFixed(1)},${y(b.close).toFixed(1)}`)
      .join(" ");
    geometry = { path, refY: reference ? y(reference) : null };
  }

  return (
    <ScrollView contentContainerStyle={styles.page} showsVerticalScrollIndicator={false}>
      <Button label="Back" variant="quiet" onPress={onBack} style={{ alignSelf: "flex-start" }} />

      <Text style={[type.display, { color: theme.ink, marginTop: space.sm }]}>{data.symbol}</Text>
      <Text style={[type.small, { color: theme.muted }]}>{data.company}</Text>

      <View style={styles.priceRow}>
        <Text style={[type.figure, tabular, { color: theme.ink }]}>₹{data.currentPrice}</Text>
        <Text style={[type.label, { color: theme.muted }]}>{data.priceType}</Text>
      </View>

      <View style={styles.tabs}>
        {TIMEFRAMES.map((tf) => (
          <Button
            key={tf}
            label={tf}
            variant={tf === timeframe ? "primary" : "quiet"}
            onPress={() => setTimeframe(tf)}
            style={styles.tab}
          />
        ))}
      </View>

      <View style={[styles.chartBox, { borderColor: theme.rule }]}>
        {geometry ? (
          <Svg width="100%" height={H} viewBox={`0 0 ${W} ${H}`}>
            <Path d={geometry.path} fill="none" stroke={theme.accent} strokeWidth={1.8} />
            {geometry.refY !== null ? (
              <Line
                x1={padL}
                x2={W - padR}
                y1={geometry.refY}
                y2={geometry.refY}
                stroke={theme.apricot}
                strokeWidth={1.2}
                strokeDasharray="5 4"
              />
            ) : null}
            <SvgText x={padL} y={H - 2} fill={theme.muted} fontSize={9}>
              {bars[0]?.date ?? ""}
            </SvgText>
            <SvgText x={W - padR} y={H - 2} fill={theme.muted} fontSize={9} textAnchor="end">
              {bars[bars.length - 1]?.date ?? ""}
            </SvgText>
          </Svg>
        ) : (
          <Empty title="No price history" body="This period has no bars to draw." />
        )}
      </View>

      {active ? (
        <View style={{ marginTop: space.lg }}>
          <Tally
            items={[
              { label: "Reference high", value: `₹${active.referenceHigh}` },
              { label: "Reference low", value: `₹${active.referenceLow}` },
              {
                label: "Change",
                value: `${active.change >= 0 ? "+" : ""}${active.change.toFixed(2)}%`,
                tone: active.change >= 0 ? theme.accent : theme.apricot,
              },
            ]}
          />
        </View>
      ) : null}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  page: { padding: space.lg, paddingBottom: space.xxl },
  center: { flex: 1, alignItems: "center", justifyContent: "center", padding: space.lg, gap: space.md },
  priceRow: { flexDirection: "row", alignItems: "baseline", gap: space.sm, marginTop: space.md },
  tabs: { flexDirection: "row", flexWrap: "wrap", gap: space.xs + 2, marginTop: space.md },
  tab: { minHeight: 36, paddingHorizontal: space.md },
  chartBox: { marginTop: space.md, borderWidth: 1, borderRadius: 10, padding: space.sm },
});
