"""Dashboard: what am I tracking, how is it performing, what needs attention.

The page answers those three questions in order:

1. A summary strip — tracked stocks, cycles, upside/downside split, and the
   distribution of buckets.
2. A filter bar that actually filters.
3. The cycle table, with a mobile card representation rather than a squeezed
   table.

Every figure is derived from the analyses the service returns. Nothing is
hardcoded, and a metric that cannot be computed from the data is not shown.
"""

from __future__ import annotations

import asyncio
from datetime import date, datetime, timedelta, timezone
from typing import Callable, List, Optional

import rio

from stock_cycle_tracker.domain.models import CycleAnalysis, PriceType
from stock_cycle_tracker.ui.design import (
    rail_width,
    HAIRLINE,
    SIZE_BODY,
    SIZE_H3,
    SIZE_LABEL,
    SIZE_SMALL,
    TRANSITION_BASE,
    badge,
    content_width,
    divider,
    empty_state,
    metric,
    mono,
    notice,
    section_heading,
    surface_card,
    table_header,
    table_row,
)
from stock_cycle_tracker.ui.shell import page_header
from stock_cycle_tracker.ui.state import ServiceContainer
from stock_cycle_tracker.ui.theme import (
    Tokens,
    change_arrow,
    get_bucket_color,
    get_change_color,
    tokens,
)

# Column shares for the desktop table. Proportional, so the table divides
# whatever width it is given instead of overflowing.
_COLUMNS = [1.7, 0.6, 1.0, 1.0, 0.9, 0.9, 0.6, 0.9, 1.1, 0.7]

_BUCKET_OPTIONS = [
    "ALL",
    "All Upside (≥0%)",
    "All Downside (<0%)",
    "Upside >20%",
    "Upside 15–20%",
    "Upside 10–15%",
    "Upside 5–10%",
    "Upside 0–5%",
    "Downside 0–5%",
    "Downside 5–10%",
    "Downside 10–15%",
    "Downside 15–20%",
    "Downside >20%",
]


def _normalise_bucket(value: str) -> str:
    return value.replace("–", "-").replace("—", "-").replace(" ", "").upper()


class DashboardView(rio.Component):
    """Cycle overview with summary metrics, filters and the cycle table."""

    on_navigate: Callable[[str, Optional[str]], None]

    search_query: str = ""
    bucket_filter: str = "ALL"
    exchange_filter: str = "ALL"
    is_refreshing: bool = False

    toast_message: str = ""
    toast_is_error: bool = False
    _toast_id: int = 0

    # Quick-add dialog state
    quick_add_stock_symbol: Optional[str] = None
    quick_add_company_name: str = ""
    quick_add_date_str: str = ""
    is_submitting_cycle: bool = False
    quick_add_error: str = ""

    # ── Data ───────────────────────────────────────────────────────────────

    def _all_analyses(self) -> List[CycleAnalysis]:
        container = ServiceContainer.get()
        return container.cycle_service.get_dashboard_analyses(force_refresh=self.is_refreshing)

    def _filtered(self, analyses: List[CycleAnalysis]) -> List[CycleAnalysis]:
        if self.search_query.strip():
            query = self.search_query.strip().upper()
            analyses = [
                a
                for a in analyses
                if query in a.stock_symbol.upper() or query in a.company_name.upper()
            ]

        if self.bucket_filter != "ALL":
            if self.bucket_filter in ("All Upside (≥0%)", "UPSIDE"):
                analyses = [a for a in analyses if a.percentage_change >= 0.0]
            elif self.bucket_filter in ("All Downside (<0%)", "DOWNSIDE"):
                analyses = [a for a in analyses if a.percentage_change < 0.0]
            else:
                target = _normalise_bucket(self.bucket_filter)
                analyses = [a for a in analyses if _normalise_bucket(a.bucket) == target]

        if self.exchange_filter != "ALL":
            analyses = [a for a in analyses if a.exchange == self.exchange_filter]

        return analyses

    # ── Behaviour ──────────────────────────────────────────────────────────

    async def _show_toast(self, message: str, is_error: bool = False) -> None:
        self.toast_message = message
        self.toast_is_error = is_error
        self._toast_id += 1
        current_id = self._toast_id

        await asyncio.sleep(8.0)
        if current_id == self._toast_id:
            self.toast_message = ""

    async def _on_refresh(self) -> None:
        self.is_refreshing = True
        container = ServiceContainer.get()
        container.cycle_service.get_dashboard_analyses(force_refresh=True)
        self.is_refreshing = False
        await self._show_toast("Market prices refreshed.")

    def _open_quick_add(self, symbol: str, company: str) -> None:
        self.quick_add_stock_symbol = symbol
        self.quick_add_company_name = company
        self.quick_add_date_str = ""
        self.quick_add_error = ""

    def _close_quick_add(self) -> None:
        self.quick_add_stock_symbol = None
        self.quick_add_company_name = ""
        self.quick_add_date_str = ""
        self.quick_add_error = ""

    async def _on_confirm_quick_add(self) -> None:
        raw_date = self.quick_add_date_str.strip()
        if not raw_date:
            self.quick_add_error = "Enter a research date, for example 10-Jan-2018."
            return

        container = ServiceContainer.get()
        parsed = container.excel_service._parse_date(raw_date)
        if not parsed:
            self.quick_add_error = f"Could not read '{raw_date}'. Use DD-Mon-YYYY or YYYY-MM-DD."
            return
        if parsed > date.today():
            self.quick_add_error = f"{parsed.strftime('%d-%b-%Y')} is in the future."
            return

        self.is_submitting_cycle = True
        self.quick_add_error = ""
        symbol = self.quick_add_stock_symbol
        try:
            stock, cycle, _ = container.cycle_service.add_stock_cycle(
                query=symbol,
                reference_date=parsed,
            )
            self._close_quick_add()
            await self._show_toast(
                f"Cycle {cycle.cycle_number} added to {stock.symbol} "
                f"(reference {cycle.reference_date.strftime('%d-%b-%Y')})."
            )
        except Exception as error:
            self.quick_add_error = f"Could not add the cycle: {error}"
        finally:
            self.is_submitting_cycle = False

    # ── Pieces ─────────────────────────────────────────────────────────────

    def _market_status(self, t: Tokens, is_mobile: bool) -> rio.Component:
        """A live/closed indicator with the reason, not a bare label."""
        now_ist = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
        is_weekday = now_ist.weekday() in (0, 1, 2, 3, 4)
        minute = now_ist.hour * 60 + now_ist.minute
        is_open = is_weekday and (9 * 60 + 15) <= minute < (15 * 60 + 30)

        if is_open:
            label, color = "Market open", t.up
        elif not is_weekday:
            label, color = "Market closed · weekend", t.text_muted
        else:
            label, color = "Market closed · previous close", t.text_muted

        return rio.Row(
            rio.Rectangle(
                fill=color,
                min_width=0.45,
                min_height=0.45,
                corner_radius=0.25,
            ),
            rio.Text(
                label,
                font_size=SIZE_LABEL,
                font_weight="bold",
                fill=color,
                overflow="wrap",
                min_width=0.0 if is_mobile else 9.0,
                grow_x=is_mobile,
            ),
            spacing=0.35,
            align_y=0.5,
            grow_x=is_mobile,
        )

    def _summary(self, analyses: List[CycleAnalysis], t: Tokens, width: float) -> rio.Component:
        """The summary strip: counts on the left, the bucket split on the right."""
        total_stocks = len({a.stock_symbol for a in analyses})
        total_cycles = len(analyses)
        upside = sum(1 for a in analyses if a.percentage_change >= 0.0)
        downside = total_cycles - upside
        analysed = max(1, total_cycles)
        downside_share = round(100.0 * downside / analysed)

        # No fixed widths here: `proportions` divides whatever the row is given,
        # so the strip cannot push the page wider than the viewport.
        counts = rio.Row(
            metric("Tracked stocks", str(total_stocks), t),
            metric("Active cycles", str(total_cycles), t),
            metric("In upside", str(upside), t, color=t.up),
            metric("In downside", str(downside), t, color=t.down),
            proportions=[1, 1, 1, 1],
            spacing=1.0,
            align_y=0.0,
            grow_x=True,
        )

        # The split bar makes the ratio visible without reading two numbers.
        split = rio.Column(
            rio.Row(
                rio.Text(
                    "PERFORMANCE SPLIT",
                    font_size=SIZE_LABEL,
                    font_weight="bold",
                    fill=t.text_muted,
                    grow_x=True,
                ),
                mono(f"{downside_share}% downside", font_size=SIZE_LABEL, fill=t.text_muted),
                spacing=0.4,
                align_y=0.5,
                grow_x=True,
            ),
            rio.Row(
                rio.Rectangle(
                    fill=t.down,
                    min_height=0.3,
                    corner_radius=0.15,
                    grow_x=downside > 0,
                    min_width=0.0,
                ),
                rio.Rectangle(
                    fill=t.up,
                    min_height=0.3,
                    corner_radius=0.15,
                    grow_x=upside > 0,
                    min_width=0.0,
                ),
                spacing=0.1,
                grow_x=True,
            ),
            rio.Row(
                rio.Text(
                    f"{downside} below reference high",
                    font_size=SIZE_LABEL,
                    fill=t.text_dim,
                    grow_x=True,
                ),
                rio.Text(
                    f"{upside} at or above",
                    font_size=SIZE_LABEL,
                    fill=t.text_dim,
                ),
                spacing=0.4,
                grow_x=True,
            ),
            spacing=0.35,
            grow_x=True,
        )

        if width < 40.0:
            body: rio.Component = rio.Column(counts, divider(t), split, spacing=0.8, grow_x=True)
        else:
            body = rio.Row(
                counts,
                split,
                proportions=[2.4, 1.0],
                spacing=1.2,
                align_y=0.0,
                grow_x=True,
            )

        return surface_card(body, t, padding=1.1)

    def _toolbar(self, t: Tokens, is_mobile: bool) -> rio.Component:
        """Filters and actions. A `FlowContainer` wraps instead of overflowing."""
        return rio.FlowContainer(
            rio.TextInput(
                label="Search",
                text=self.bind().search_query,
                min_width=0.0 if is_mobile else 16.0,
                grow_x=True,
            ),
            rio.Dropdown(
                options=_BUCKET_OPTIONS,
                selected_value=self.bind().bucket_filter,
                label="Bucket",
                min_width=0.0 if is_mobile else 11.0,
            ),
            rio.Dropdown(
                options=["ALL", "NSE", "BSE"],
                selected_value=self.bind().exchange_filter,
                label="Exchange",
                min_width=0.0 if is_mobile else 8.0,
            ),
            rio.Button(
                "Refresh",
                icon="material/refresh",
                shape="rounded",
                style="minor",
                color="primary",
                min_height=2.4,
                is_loading=self.is_refreshing,
                on_press=self._on_refresh,
            ),
            rio.Button(
                "Add cycle",
                icon="material/add",
                shape="rounded",
                style="major",
                color="primary",
                min_height=2.4,
                on_press=lambda: self.on_navigate("manage_cycles", None),
            ),
            spacing=0.5,
            row_spacing=0.4,
            column_spacing=0.5,
            justify="left",
            align_y=0.5,
            grow_x=True,
        )

    def _mobile_card(self, item: CycleAnalysis, t: Tokens, width: float) -> rio.Component:
        change_color = get_change_color(item.percentage_change, t)
        bucket_color = get_bucket_color(item.bucket, t)
        symbol = item.stock_symbol
        company = item.company_name

        return surface_card(
            rio.Column(
                rio.Row(
                    rio.Column(
                        rio.Row(
                            rio.Text(
                                item.stock_symbol,
                                font_size=1.05,
                                font_weight="bold",
                                fill=t.text,
                            ),
                            badge(item.exchange, t.text_muted, t),
                            spacing=0.3,
                            align_y=0.5,
                        ),
                        rio.Text(
                            item.company_name,
                            font_size=SIZE_SMALL,
                            fill=t.text_muted,
                            overflow="wrap",
                            min_width=0.0,
                        ),
                        spacing=0.05,
                        align_x=0.0,
                        grow_x=True,
                    ),
                    rio.Column(
                        mono(
                            f"₹{item.current_price:,.2f}",
                            font_size=1.05,
                            font_weight="bold",
                            fill=t.text,
                        ),
                        rio.Row(
                            rio.Icon(
                                change_arrow(item.percentage_change),
                                fill=change_color,
                                min_width=0.7,
                                min_height=0.7,
                            ),
                            mono(
                                f"{item.percentage_change:+.2f}%",
                                font_size=SIZE_SMALL,
                                font_weight="bold",
                                fill=change_color,
                            ),
                            spacing=0.15,
                            align_y=0.5,
                        ),
                        spacing=0.05,
                        align_x=1.0,
                    ),
                    spacing=0.5,
                    align_y=0.0,
                    grow_x=True,
                ),
                divider(t),
                rio.Row(
                    rio.Column(
                        rio.Text("Research date", font_size=SIZE_LABEL, fill=t.text_dim),
                        mono(
                            item.original_reference_date.strftime("%d-%b-%Y"),
                            font_size=SIZE_SMALL,
                            fill=t.text,
                        ),
                        spacing=0.05,
                        align_x=0.0,
                        grow_x=True,
                    ),
                    rio.Column(
                        rio.Text("Resolved session", font_size=SIZE_LABEL, fill=t.text_dim),
                        mono(
                            item.actual_reference_trading_date.strftime("%d-%b-%Y"),
                            font_size=SIZE_SMALL,
                            fill=t.text,
                        ),
                        spacing=0.05,
                        align_x=0.0,
                        grow_x=True,
                    ),
                    spacing=0.5,
                    grow_x=True,
                ),
                rio.Row(
                    rio.Column(
                        rio.Text("Reference high", font_size=SIZE_LABEL, fill=t.text_dim),
                        mono(
                            f"₹{item.reference_high:,.2f}",
                            font_size=SIZE_SMALL,
                            font_weight="bold",
                            fill=t.text,
                        ),
                        spacing=0.05,
                        align_x=0.0,
                        grow_x=True,
                    ),
                    rio.Column(
                        rio.Text("Reference low", font_size=SIZE_LABEL, fill=t.text_dim),
                        mono(
                            f"₹{item.reference_low:,.2f}",
                            font_size=SIZE_SMALL,
                            fill=t.text_muted,
                        ),
                        spacing=0.05,
                        align_x=0.0,
                        grow_x=True,
                    ),
                    spacing=0.5,
                    grow_x=True,
                ),
                rio.FlowContainer(
                    badge(item.bucket, bucket_color, t),
                    rio.Button(
                        "Chart",
                        icon="material/show_chart",
                        shape="rounded",
                        style="minor",
                        color="primary",
                        min_height=2.0,
                        on_press=lambda s=symbol: self.on_navigate("stock_detail", s),
                    ),
                    rio.Button(
                        "Add cycle",
                        icon="material/add",
                        shape="rounded",
                        style="plain-text",
                        color="neutral",
                        min_height=2.0,
                        on_press=lambda s=symbol, c=company: self._open_quick_add(s, c),
                    ),
                    spacing=0.3,
                    row_spacing=0.3,
                    column_spacing=0.3,
                    justify="left",
                    align_y=0.5,
                    grow_x=True,
                ),
                spacing=0.6,
                grow_x=True,
            ),
            t,
            padding=0.9,
        )

    def _desktop_table(self, analyses: List[CycleAnalysis], t: Tokens) -> rio.Component:
        def cell(
            text: str,
            *,
            bold: bool = False,
            color: Optional[rio.Color] = None,
            size: float = SIZE_SMALL,
            tabular: bool = False,
        ) -> rio.Component:
            if tabular:
                return mono(
                    text,
                    font_size=size,
                    font_weight="bold" if bold else "normal",
                    fill=color or t.text,
                    overflow="wrap",
                    min_width=0.0,
                )
            return rio.Text(
                text,
                font_size=size,
                font_weight="bold" if bold else "normal",
                fill=color or t.text,
                overflow="wrap",
                min_width=0.0,
            )

        rows: list[rio.Component] = [
            rio.Rectangle(
                content=table_header(
                    [
                        "Stock",
                        "Cycle",
                        "Research date",
                        "Resolved",
                        "Ref high",
                        "Ref low",
                        "Mode",
                        "% change",
                        "Bucket",
                        "",
                    ],
                    _COLUMNS,
                    t,
                ),
                fill=t.surface_raised,
                corner_radius=0.3,
                grow_x=True,
            )
        ]

        for item in analyses:
            change_color = get_change_color(item.percentage_change, t)
            bucket_color = get_bucket_color(item.bucket, t)
            symbol = item.stock_symbol

            rows.append(
                table_row(
                    [
                        rio.Column(
                            cell(item.stock_symbol, bold=True, size=SIZE_BODY),
                            cell(item.company_name, color=t.text_dim, size=SIZE_LABEL),
                            spacing=0.0,
                            align_x=0.0,
                            grow_x=True,
                        ),
                        cell(f"#{item.cycle_number}", color=t.text_muted, tabular=True),
                        cell(
                            item.original_reference_date.strftime("%d-%b-%Y"),
                            tabular=True,
                        ),
                        cell(
                            item.actual_reference_trading_date.strftime("%d-%b-%Y"),
                            color=t.text_muted,
                            tabular=True,
                        ),
                        cell(f"₹{item.reference_high:,.2f}", bold=True, tabular=True),
                        cell(f"₹{item.reference_low:,.2f}", color=t.text_muted, tabular=True),
                        cell(
                            item.price_type.value,
                            color=t.up if item.price_type == PriceType.LIVE else t.text_dim,
                            size=SIZE_LABEL,
                        ),
                        rio.Row(
                            rio.Icon(
                                change_arrow(item.percentage_change),
                                fill=change_color,
                                min_width=0.7,
                                min_height=0.7,
                            ),
                            mono(
                                f"{item.percentage_change:+.2f}%",
                                font_size=SIZE_SMALL,
                                font_weight="bold",
                                fill=change_color,
                            ),
                            spacing=0.15,
                            align_y=0.5,
                        ),
                        badge(item.bucket, bucket_color, t),
                        rio.Row(
                            rio.IconButton(
                                icon="material/add",
                                style="plain-text",
                                color="neutral",
                                min_size=1.6,
                                on_press=lambda s=symbol, c=item.company_name: self._open_quick_add(s, c),
                                accessibility_label=f"Add a cycle to {symbol}",
                            ),
                            rio.IconButton(
                                icon="material/show_chart",
                                style="plain-text",
                                color="primary",
                                min_size=1.6,
                                on_press=lambda s=symbol: self.on_navigate("stock_detail", s),
                                accessibility_label=f"Open the {symbol} chart",
                            ),
                            spacing=0.1,
                            align_y=0.5,
                        ),
                    ],
                    _COLUMNS,
                    t,
                )
            )

        return rio.Column(*rows, spacing=0.25, grow_x=True)

    def _quick_add_dialog(self, t: Tokens, is_mobile: bool) -> rio.Component:
        return rio.Overlay(
            rio.Column(
                rio.Rectangle(
                    fill=rio.Color.from_hex("#0B1220B8"),
                    grow_x=True,
                    grow_y=True,
                ),
                rio.Column(
                    surface_card(
                        rio.Column(
                            rio.Row(
                                rio.Column(
                                    rio.Text(
                                        "Add a research cycle",
                                        font_size=SIZE_H3,
                                        font_weight="bold",
                                        fill=t.text,
                                        overflow="wrap",
                                        min_width=12.0,
                                    ),
                                    rio.Text(
                                        f"{self.quick_add_stock_symbol} · {self.quick_add_company_name}",
                                        font_size=SIZE_SMALL,
                                        fill=t.text_muted,
                                        overflow="wrap",
                                        min_width=12.0,
                                    ),
                                    spacing=0.1,
                                    align_x=0.0,
                                    grow_x=True,
                                ),
                                rio.IconButton(
                                    icon="material/close",
                                    style="plain-text",
                                    color="neutral",
                                    min_size=1.8,
                                    on_press=self._close_quick_add,
                                    accessibility_label="Close",
                                ),
                                spacing=0.5,
                                align_y=0.0,
                                grow_x=True,
                            ),
                            divider(t),
                            rio.TextInput(
                                label="Research date",
                                text=self.bind().quick_add_date_str,
                                min_width=0.0 if is_mobile else 22.0,
                                grow_x=True,
                            ),
                            rio.Text(
                                "The day and month become the annual anchor. A weekend or holiday "
                                "resolves to the next trading session.",
                                font_size=SIZE_LABEL,
                                fill=t.text_dim,
                                overflow="wrap",
                                min_width=0.0 if is_mobile else 22.0,
                            ),
                            notice(self.quick_add_error, t, tone="error")
                            if self.quick_add_error
                            else rio.Column(min_height=0.0, grow_x=True),
                            rio.Row(
                                rio.Button(
                                    "Cancel",
                                    shape="rounded",
                                    style="plain-text",
                                    color="neutral",
                                    min_height=2.3,
                                    on_press=self._close_quick_add,
                                ),
                                rio.Spacer(),
                                rio.Button(
                                    "Add cycle",
                                    icon="material/check",
                                    shape="rounded",
                                    style="major",
                                    color="primary",
                                    min_height=2.3,
                                    is_loading=self.is_submitting_cycle,
                                    on_press=self._on_confirm_quick_add,
                                ),
                                spacing=0.4,
                                align_y=0.5,
                                grow_x=True,
                            ),
                            spacing=0.7,
                            grow_x=True,
                        ),
                        t,
                        padding=1.2,
                    ),
                    align_x=0.5,
                    align_y=0.5,
                    margin_x=0.5 if is_mobile else 2.0,
                    grow_x=True,
                    grow_y=True,
                ),
                spacing=0.0,
                grow_x=True,
                grow_y=True,
            )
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

        all_analyses = self._all_analyses()
        analyses = self._filtered(all_analyses)

        header = page_header(
            "Cycle overview",
            "Annual research-date cycles benchmarked against the historical reference high and low.",
            t,
            actions=[self._market_status(t, is_mobile)],
            width=width,
            is_mobile=is_mobile,
        )

        summary = self._summary(all_analyses, t, width)

        toolbar = surface_card(self._toolbar(t, is_mobile), t, padding=0.8)

        if not analyses:
            if all_analyses:
                body: rio.Component = surface_card(
                    empty_state(
                        "material/filter_alt_off",
                        "No cycles match these filters",
                        "Clear the search or pick a different bucket to see your tracked cycles.",
                        t,
                        rio.Button(
                            "Clear filters",
                            shape="rounded",
                            style="minor",
                            color="primary",
                            min_height=2.3,
                            on_press=self._clear_filters,
                        ),
                        width=0.0,
                    ),
                    t,
                )
            else:
                body = surface_card(
                    empty_state(
                        "material/add_chart",
                        "No cycles tracked yet",
                        "Add a stock and a historical reference date to start tracking its annual cycle.",
                        t,
                        rio.Button(
                            "Add your first cycle",
                            icon="material/add",
                            shape="rounded",
                            style="major",
                            color="primary",
                            min_height=2.4,
                            on_press=lambda: self.on_navigate("manage_cycles", None),
                        ),
                        width=0.0,
                    ),
                    t,
                )
        elif is_mobile:
            body = rio.Column(
                *[self._mobile_card(item, t, width) for item in analyses],
                spacing=0.5,
                grow_x=True,
            )
        else:
            body = self._desktop_table(analyses, t)

        table_heading = section_heading(
            "Tracked cycles",
            t,
            f"{len(analyses)} of {len(all_analyses)} shown",
            width=width,
        )

        page = rio.Column(
            header,
            summary,
            toolbar,
            table_heading,
            body,
            spacing=0.9,
            grow_x=True,
            align_y=0.0,
            min_width=width,
            align_x=0.0,
        )

        components: list[rio.Component] = [page]

        if self.toast_message:
            components.append(
                rio.Overlay(
                    rio.Row(
                        notice(
                            self.toast_message,
                            t,
                            tone="error" if self.toast_is_error else "success",
                        ),
                        align_x=0.5,
                        margin_top=1.0,
                        margin_x=0.5 if is_mobile else 1.5,
                        grow_x=False,
                    )
                )
            )

        if self.quick_add_stock_symbol is not None:
            components.append(self._quick_add_dialog(t, is_mobile))

        return rio.Column(*components, grow_x=True, align_x=0.0)

    def _clear_filters(self) -> None:
        self.search_query = ""
        self.bucket_filter = "ALL"
        self.exchange_filter = "ALL"
