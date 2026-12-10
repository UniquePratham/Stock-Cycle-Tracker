"""Alert rules and the events they have triggered.

An alert is a rule plus a live evaluation. The screen shows both: the rules you
have configured, and which of them are firing against the current analyses. A
rule that is enabled but not firing is a normal state, so it is shown as quiet
rather than as an error.
"""

from __future__ import annotations

from typing import Callable, Optional

import rio

from stock_cycle_tracker.services.alert_service import AlertConditionType
from stock_cycle_tracker.ui.components.stock_autocomplete import StockAutocompleteInput
from stock_cycle_tracker.ui.design import (
    rail_width,
    SIZE_H3,
    SIZE_LABEL,
    SIZE_SMALL,
    badge,
    content_width,
    divider,
    empty_state,
    field_label,
    helper_text,
    mono,
    notice,
    section_heading,
    surface_card,
)
from stock_cycle_tracker.ui.shell import page_header
from stock_cycle_tracker.ui.state import ServiceContainer
from stock_cycle_tracker.ui.theme import Tokens, tokens

_CONDITIONS = [
    ("PERCENTAGE_BELOW", "Falls below a percentage"),
    ("PERCENTAGE_ABOVE", "Rises above a percentage"),
    ("BUCKET_MATCH", "Enters a bucket"),
    ("REF_HIGH_CROSSED", "Crosses the reference high"),
]

_PRESETS = [
    ("Downside −5%", "PERCENTAGE_BELOW", "-5.0"),
    ("Downside −10%", "PERCENTAGE_BELOW", "-10.0"),
    ("Upside +10%", "PERCENTAGE_ABOVE", "10.0"),
    ("Upside +15%", "PERCENTAGE_ABOVE", "15.0"),
]


class AlertsView(rio.Component):
    """Configure alert rules and inspect the events they produce."""

    on_navigate: Callable[[str, Optional[str]], None]

    stock_input: str = ""
    cycle_num_input: str = "1"
    condition_type_input: str = "PERCENTAGE_BELOW"
    threshold_input: str = "-10.0"
    target_bucket_input: str = ""
    status_message: str = ""
    status_is_error: bool = False

    def _on_stock_selected(self, symbol: str, name: str) -> None:
        self.stock_input = symbol

    def _apply_preset(self, condition: str, threshold: str) -> None:
        self.condition_type_input = condition
        self.threshold_input = threshold
        self.status_is_error = False
        self.status_message = f"Preset applied: {condition.replace('_', ' ').lower()} at {threshold}%."

    def _on_add_alert(self) -> None:
        symbol = self.stock_input.strip().upper().replace(" ", "")
        if not symbol:
            self.status_is_error = True
            self.status_message = "Enter a stock symbol."
            return

        try:
            cycle_number = int(self.cycle_num_input)
            threshold = float(self.threshold_input) if self.threshold_input else 0.0
            condition = AlertConditionType(self.condition_type_input)

            container = ServiceContainer.get()
            container.alert_service.add_alert(
                stock_symbol=symbol,
                cycle_number=cycle_number,
                condition_type=condition,
                threshold_value=threshold,
                target_bucket=self.target_bucket_input.strip() or None,
            )
            self.status_is_error = False
            self.status_message = f"Alert saved for {symbol} cycle {cycle_number}."
            self.stock_input = ""
        except Exception as error:
            self.status_is_error = True
            self.status_message = f"Could not create the alert: {error}"

    def _on_toggle_alert(self, alert_id: int, current: bool) -> None:
        container = ServiceContainer.get()
        container.alert_service.toggle_alert(alert_id, not current)
        self.status_is_error = False
        self.status_message = "Alert updated."

    def _on_delete_alert(self, alert_id: int) -> None:
        container = ServiceContainer.get()
        container.alert_service.delete_alert(alert_id)
        self.status_is_error = False
        self.status_message = "Alert removed."

    # ── Pieces ─────────────────────────────────────────────────────────────

    def _form(self, t: Tokens, width: float, is_mobile: bool) -> rio.Component:
        field_width = max(8.0, width - 3.0) if is_mobile else max(10.0, (width - 2.4) / 3.0)

        presets = rio.FlowContainer(
            rio.Text(
                "Presets",
                font_size=SIZE_LABEL,
                font_weight="bold",
                fill=t.text_muted,
                all_caps=True,
                align_y=0.5,
            ),
            *[
                rio.Button(
                    label,
                    shape="rounded",
                    style="plain-text",
                    color="neutral",
                    min_height=2.0,
                    on_press=lambda c=condition, v=value: self._apply_preset(c, v),
                )
                for label, condition, value in _PRESETS
            ],
            spacing=0.35,
            row_spacing=0.25,
            column_spacing=0.35,
            align_y=0.5,
            grow_x=True,
        )

        fields: rio.Component
        if is_mobile:
            fields = rio.Column(
                StockAutocompleteInput(
                    label="Stock symbol or company name",
                    text=self.bind().stock_input,
                    on_select=self._on_stock_selected,
                    grow_x=True,
                ),
                rio.Column(
                    field_label("Cycle number", t),
                    rio.TextInput(
                        text=self.bind().cycle_num_input,
                        min_width=field_width,
                        grow_x=True,
                    ),
                    spacing=0.22,
                    align_x=0.0,
                    grow_x=True,
                ),
                rio.Column(
                    field_label("Condition", t),
                    rio.Dropdown(
                        options=[label for _, label in _CONDITIONS],
                        selected_value=self._condition_label(),
                        on_change=self._on_condition_change,
                        min_width=field_width,
                        grow_x=True,
                    ),
                    spacing=0.22,
                    align_x=0.0,
                    grow_x=True,
                ),
                rio.Column(
                    field_label("Threshold (%)", t),
                    rio.TextInput(
                        text=self.bind().threshold_input,
                        min_width=field_width,
                        grow_x=True,
                    ),
                    helper_text("Used by the percentage conditions.", t, width=field_width),
                    spacing=0.22,
                    align_x=0.0,
                    grow_x=True,
                ),
                spacing=0.7,
                grow_x=True,
            )
        else:
            fields = rio.Row(
                StockAutocompleteInput(
                    label="Stock symbol or company name",
                    text=self.bind().stock_input,
                    on_select=self._on_stock_selected,
                    align_y=0.0,
                    grow_x=True,
                ),
                rio.Column(
                    field_label("Cycle", t),
                    rio.TextInput(
                        text=self.bind().cycle_num_input,
                        min_width=6.0,
                        grow_x=True,
                    ),
                    spacing=0.22,
                    align_x=0.0,
                    grow_x=True,
                ),
                rio.Column(
                    field_label("Condition", t),
                    rio.Dropdown(
                        options=[label for _, label in _CONDITIONS],
                        selected_value=self._condition_label(),
                        on_change=self._on_condition_change,
                        min_width=12.0,
                        grow_x=True,
                    ),
                    spacing=0.22,
                    align_x=0.0,
                    grow_x=True,
                ),
                rio.Column(
                    field_label("Threshold (%)", t),
                    rio.TextInput(
                        text=self.bind().threshold_input,
                        min_width=8.0,
                        grow_x=True,
                    ),
                    spacing=0.22,
                    align_x=0.0,
                    grow_x=True,
                ),
                spacing=0.6,
                align_y=0.0,
                grow_x=True,
            )

        return surface_card(
            rio.Column(
                rio.Text(
                    "Create an alert rule",
                    font_size=SIZE_H3,
                    font_weight="bold",
                    fill=t.text,
                    overflow="wrap",
                    min_width=0.0,
                ),
                rio.Text(
                    "Rules are evaluated against the current cycle analyses each time this page loads.",
                    font_size=SIZE_SMALL,
                    fill=t.text_muted,
                    overflow="wrap",
                    min_width=0.0,
                ),
                divider(t),
                presets,
                fields,
                notice(self.status_message, t, tone="error" if self.status_is_error else "success")
                if self.status_message
                else rio.Column(min_height=0.0, grow_x=True),
                rio.Button(
                    "Save alert",
                    icon="material/add_alert",
                    shape="rounded",
                    style="major",
                    color="primary",
                    min_height=2.5,
                    grow_x=is_mobile,
                    on_press=self._on_add_alert,
                ),
                spacing=0.7,
                grow_x=True,
            ),
            t,
            padding=1.1,
        )

    def _condition_label(self) -> str:
        for value, label in _CONDITIONS:
            if value == self.condition_type_input:
                return label
        return _CONDITIONS[0][1]

    def _on_condition_change(self, event: rio.DropdownChangeEvent) -> None:
        for value, label in _CONDITIONS:
            if label == event.value:
                self.condition_type_input = value
                return

    def _rule_row(self, alert, t: Tokens, width: float, is_mobile: bool) -> rio.Component:
        alert_id = alert.id
        is_enabled = alert.is_enabled
        condition = alert.condition_type.value.replace("_", " ").lower()

        detail = (
            f"{condition} at {alert.threshold_value:+.1f}%"
            if alert.condition_type
            in (AlertConditionType.PERCENTAGE_BELOW, AlertConditionType.PERCENTAGE_ABOVE)
            else f"{condition} {alert.target_bucket or ''}".strip()
        )

        return rio.Row(
            rio.Column(
                rio.Row(
                    rio.Text(
                        alert.stock_symbol,
                        font_size=SIZE_SMALL,
                        font_weight="bold",
                        fill=t.text,
                    ),
                    badge(f"Cycle {alert.cycle_number}", t.text_muted, t),
                    badge("On" if is_enabled else "Off", t.up if is_enabled else t.text_dim, t),
                    spacing=0.3,
                    align_y=0.5,
                ),
                rio.Text(
                    detail,
                    font_size=SIZE_LABEL,
                    fill=t.text_muted,
                    overflow="wrap",
                    min_width=0.0,
                ),
                spacing=0.05,
                align_x=0.0,
                grow_x=True,
            ),
            rio.Button(
                "Disable" if is_enabled else "Enable",
                shape="rounded",
                style="plain-text",
                color="neutral",
                min_height=1.9,
                on_press=lambda i=alert_id, c=is_enabled: self._on_toggle_alert(i, c),
            ),
            rio.IconButton(
                icon="material/delete",
                style="plain-text",
                color="danger",
                min_size=1.7,
                on_press=lambda i=alert_id: self._on_delete_alert(i),
                accessibility_label="Delete alert",
            ),
            spacing=0.3,
            align_y=0.5,
            margin_y=0.3,
            grow_x=True,
        )

    # ── Build ──────────────────────────────────────────────────────────────

    def build(self) -> rio.Component:
        t = tokens(self.session)
        is_mobile = self.session.window_width < 55.0
        width = content_width(
            self.session,
            rail=0.0 if is_mobile else rail_width(self.session),
            gutter=48 if is_mobile else 128,
        )

        container = ServiceContainer.get()
        alerts = container.alert_service.list_alerts()
        analyses = container.cycle_service.get_dashboard_analyses()
        triggered = container.alert_service.evaluate_analyses(analyses)

        header = page_header(
            "Alerts",
            "Rules that fire when a cycle crosses a percentage move or changes bucket.",
            t,
            width=width,
            is_mobile=is_mobile,
        )

        form = self._form(t, width, is_mobile)

        # ── Triggered events ──
        if triggered:
            event_rows: list[rio.Component] = []
            for event in triggered:
                event_rows.append(
                    rio.Row(
                        rio.Icon("material/notifications_active", fill=t.accent, min_width=0.9, min_height=0.9),
                        rio.Column(
                            rio.Text(
                                f"{event.stock_symbol} · cycle {event.cycle_number}",
                                font_size=SIZE_SMALL,
                                font_weight="bold",
                                fill=t.text,
                            ),
                            rio.Text(
                                event.condition_summary,
                                font_size=SIZE_LABEL,
                                fill=t.text_muted,
                                overflow="wrap",
                                min_width=0.0,
                            ),
                            spacing=0.05,
                            align_x=0.0,
                            grow_x=True,
                        ),
                        mono(event.current_value, font_size=SIZE_SMALL, font_weight="bold", fill=t.accent),
                        spacing=0.4,
                        align_y=0.5,
                        margin_y=0.3,
                        grow_x=True,
                    )
                )
            triggered_card: rio.Component = surface_card(
                rio.Column(
                    rio.Text(
                        "Firing now",
                        font_size=SIZE_H3,
                        font_weight="bold",
                        fill=t.text,
                        overflow="wrap",
                        min_width=0.0,
                    ),
                    divider(t),
                    *event_rows,
                    spacing=0.0,
                    grow_x=True,
                ),
                t,
                padding=1.1,
            )
        else:
            triggered_card = surface_card(
                rio.Column(
                    rio.Text(
                        "Firing now",
                        font_size=SIZE_H3,
                        font_weight="bold",
                        fill=t.text,
                        overflow="wrap",
                        min_width=0.0,
                    ),
                    divider(t),
                    rio.Text(
                        "No rule is firing against the current analyses."
                        if alerts
                        else "Add a rule above and it will be evaluated here.",
                        font_size=SIZE_SMALL,
                        fill=t.text_muted,
                        overflow="wrap",
                        min_width=0.0,
                    ),
                    spacing=0.6,
                    grow_x=True,
                ),
                t,
                padding=1.1,
            )

        # ── Rules ──
        if alerts:
            rules_card: rio.Component = surface_card(
                rio.Column(
                    rio.Text(
                        "Your rules",
                        font_size=SIZE_H3,
                        font_weight="bold",
                        fill=t.text,
                        overflow="wrap",
                        min_width=0.0,
                    ),
                    divider(t),
                    *[
                        self._rule_row(alert, t, width, is_mobile)
                        for alert in alerts
                    ],
                    spacing=0.0,
                    grow_x=True,
                ),
                t,
                padding=1.1,
            )
        else:
            rules_card = surface_card(
                empty_state(
                    "material/notifications_off",
                    "No alert rules yet",
                    "A rule watches one stock cycle and fires when it crosses the condition you set.",
                    t,
                    width=0.0,
                ),
                t,
            )

        body: rio.Component = (
            rio.Column(triggered_card, rules_card, spacing=0.8, grow_x=True)
            if is_mobile or width < 62.0
            else rio.Row(
                triggered_card,
                rules_card,
                proportions=[1, 1],
                spacing=1.2,
                align_y=0.0,
                grow_x=True,
            )
        )

        return rio.Column(
            header,
            form,
            body,
            spacing=0.9,
            grow_x=True,
            align_y=0.0,
            min_width=width,
            align_x=0.0,
        )
