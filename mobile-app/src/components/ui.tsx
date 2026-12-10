import { Pressable, StyleSheet, Text, View, type ViewStyle } from "react-native";
import { useTheme } from "../theme";
import { radius, space, tabular, type } from "../tokens";

/** A button. One primary style, one quiet style, never a third. */
export function Button({
  label,
  onPress,
  variant = "primary",
  disabled,
  style,
}: {
  label: string;
  onPress: () => void;
  variant?: "primary" | "quiet";
  disabled?: boolean;
  style?: ViewStyle;
}) {
  const { theme } = useTheme();
  const primary = variant === "primary";
  return (
    <Pressable
      onPress={onPress}
      disabled={disabled}
      accessibilityRole="button"
      accessibilityLabel={label}
      style={({ pressed }) => [
        styles.button,
        {
          backgroundColor: primary ? theme.accent : "transparent",
          borderColor: primary ? theme.accent : theme.rule,
          opacity: disabled ? 0.5 : pressed ? 0.85 : 1,
        },
        style,
      ]}
    >
      <Text
        style={[
          type.body,
          { fontWeight: "600", color: primary ? theme.accentInk : theme.ink },
        ]}
      >
        {label}
      </Text>
    </Pressable>
  );
}

/** A status is a word plus a dot, never a coloured pill alone. */
export function StatusMark({ status }: { status: "approved" | "pending" | "rejected" }) {
  const { theme } = useTheme();
  const colour =
    status === "approved" ? theme.accent : status === "pending" ? theme.apricot : theme.muted;
  const word = status === "approved" ? "Approved" : status === "pending" ? "Pending" : "Rejected";
  return (
    <View style={styles.status}>
      <View style={[styles.dot, { backgroundColor: colour }]} />
      <Text style={[type.small, { color: colour }]}>{word}</Text>
    </View>
  );
}

/** A ruled tally: figures in a row, never a grid of tiles. */
export function Tally({ items }: { items: { label: string; value: string; tone?: string }[] }) {
  const { theme } = useTheme();
  return (
    <View style={[styles.tally, { borderColor: theme.rule }]}>
      {items.map((item) => (
        <View key={item.label} style={styles.tallyItem}>
          <Text style={[type.label, { color: theme.muted }]}>{item.label}</Text>
          <Text style={[type.figure, tabular, { color: item.tone ?? theme.ink }]}>{item.value}</Text>
        </View>
      ))}
    </View>
  );
}

/** A row in a list. The same grid the web app uses, stacked for a phone. */
export function Row({
  title,
  subtitle,
  value,
  tone,
  onPress,
}: {
  title: string;
  subtitle?: string;
  value?: string;
  tone?: string;
  onPress?: () => void;
}) {
  const { theme } = useTheme();
  const body = (
    <View style={[styles.row, { borderColor: theme.rule }]}>
      <View style={styles.rowText}>
        <Text style={[type.body, { color: theme.ink, fontWeight: "600" }]} numberOfLines={1}>
          {title}
        </Text>
        {subtitle ? (
          <Text style={[type.small, { color: theme.muted }]} numberOfLines={1}>
            {subtitle}
          </Text>
        ) : null}
      </View>
      {value ? (
        <Text style={[type.body, tabular, { color: tone ?? theme.ink }]}>{value}</Text>
      ) : null}
    </View>
  );
  if (!onPress) return body;
  return (
    <Pressable onPress={onPress} accessibilityRole="button" accessibilityLabel={title}>
      {body}
    </Pressable>
  );
}

/** An empty state names what is missing and what to do next. */
export function Empty({ title, body }: { title: string; body: string }) {
  const { theme } = useTheme();
  return (
    <View style={styles.empty}>
      <Text style={[type.heading, { color: theme.ink }]}>{title}</Text>
      <Text style={[type.small, { color: theme.muted, textAlign: "center" }]}>{body}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  button: {
    minHeight: 48,
    paddingHorizontal: space.lg,
    borderRadius: radius.pill,
    borderWidth: 1,
    alignItems: "center",
    justifyContent: "center",
  },
  status: { flexDirection: "row", alignItems: "center", gap: space.xs + 2 },
  dot: { width: 7, height: 7, borderRadius: 4 },
  tally: {
    flexDirection: "row",
    flexWrap: "wrap",
    gap: space.lg,
    paddingVertical: space.md,
    borderTopWidth: 1,
    borderBottomWidth: 1,
  },
  tallyItem: { gap: 2 },
  row: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    gap: space.md,
    paddingVertical: 14,
    borderBottomWidth: 1,
  },
  rowText: { flex: 1, minWidth: 0, gap: 1 },
  empty: { alignItems: "center", gap: space.md, paddingVertical: space.xxl, paddingHorizontal: space.lg },
});
