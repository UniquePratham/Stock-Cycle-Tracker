"""A single stock's cycles and chart.

The chart is the subject of the page, so it gets the width and the height. The
controls sit directly above it in one row: timeframe on the left, series toggles
on the right. The cycle records below are the evidence for what the chart draws,
so each row can select itself into the chart.
"""

from __future__ import annotations

from typing import Callable, List, Optional

import rio

from stock_cycle_tracker.domain.models import CycleAnalysis, PriceType
from stock_cycle_tracker.ui.components.chart import create_cycle_plotly_figure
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
    mono,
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

_TIMEFRAMES = ["1M", "6M", "1Yr", "3Yr", "5Yr", "10Yr", "Max"]

_LOOKBACK_DAYS = {
    "1M": 30,
    "6M": 180,
    "1Yr": 365,
    "3Yr": 1095,
    "5Yr": 1825,
    "10Yr": 3650,
    "Max": 7300,
}

_BREAKDOWN_COLUMNS = [0.7, 1.2, 1.2, 1.0, 1.0, 0.9, 1.2, 0.7]


class StockDetailView(rio.Component):
    """Cycle inspection for one stock, with an interactive chart."""

    stock_symbol: str
    on_navigate: Callable[[str, Optional[str]], None]

    selected_cycle_index: int = 0
    overlay_all_cycles: bool = False
    selected_timeframe: str = "1Yr"
    show_price: bool = True
    show_50_dma: bool = True
    show_200_dma: bool = True
    show_volume: bool = True
    show_cycle_anchors: bool = True

    # ── Behaviour ──────────────────────────────────────────────────────────

    def _select_cycle(self, index: int) -> None:
        self.selected_cycle_index = index
        self.overlay_all_cycles = False

    def _toggle_overlay_all(self) -> None:
        self.overlay_all_cycles = not self.overlay_all_cycles

    def _set_timeframe(self, timeframe: str) -> None:
        self.selected_timeframe = timeframe

    def _toggle_price(self) -> None:
        self.show_price = not self.show_price

    def _toggle_50_dma(self) -> None:
        self.show_50_dma = not self.show_50_dma

    def _toggle_200_dma(self) -> None:
        self.show_200_dma = not self.show_200_dma

    def _toggle_volume(self) -> None:
        self.show_volume = not self.show_volume

    def _toggle_cycle_anchors(self) -> None:
        self.show_cycle_anchors = not self.show_cycle_anchors

    # ── Pieces ─────────────────────────────────────────────────────────────

    def _toggle(self, label: str, is_on: bool, on_press, t: Tokens) -> rio.Component:
        return rio.Button(
            label,
            shape="rounded",
            style="major" if is_on else "plain-text",
            color="primary" if is_on else "neutral",
            min_height=1.9,
            on_press=on_press,
        )

    def _controls(self, t: Tokens, is_mobile: bool) -> rio.Component:
        timeframes = rio.FlowContainer(
            *[
                rio.Button(
                    timeframe,
                    shape="rounded",
                    style="major" if self.selected_timeframe == timeframe else "plain-text",
                    color="primary" if self.selected_timeframe == timeframe else "neutral",
                    min_height=1.9,
                    on_press=lambda tf=timeframe: self._set_timeframe(tf),
                )
                for timeframe in _TIMEFRAMES
            ],
            spacing=0.15,
            row_spacing=0.15,
            column_spacing=0.15,
            justify="left",
            align_y=0.5,
            grow_x=True,
        )

        series = rio.FlowContainer(
            self._toggle("Price", self.show_price, self._toggle_price, t),
            self._toggle("50 DMA", self.show_50_dma, self._toggle_50_dma, t),
            self._toggle("200 DMA", self.show_200_dma, self._toggle_200_dma, t),
            self._toggle("Volume", self.show_volume, self._toggle_volume, t),
            self._toggle("Anchors", self.show_cycle_anchors, self._toggle_cycle_anchors, t),
            spacing=0.15,
            row_spacing=0.15,
            column_spacing=0.15,
            justify="left",
            align_y=0.5,
            grow_x=True,
        )

        if is_mobile:
            return rio.Column(timeframes, series, spacing=0.4, grow_x=True)

        return rio.Row(
            timeframes,
            rio.Spacer(),
            series,
            spacing=0.6,
            align_y=0.5,
            grow_x=True,
        )

    def _summary(self, analysis: CycleAnalysis, t: Tokens, width: float, is_mobile: bool) -> rio.Component:
        change_color = get_change_color(analysis.percentage_change, t)
        bucket_color = get_bucket_color(analysis.bucket, t)

        def stat(label: str, value: str, color: Optional[rio.Color] = None, tabular: bool = True) -> rio.Component:
            return rio.Column(
                rio.Text(
                    label.upper(),
                    font_size=SIZE_LABEL,
                    font_weight="bold",
                    fill=t.text_muted,
                    overflow="wrap",
                    min_width=0.0,
                ),
                mono(value, font_size=1.15, font_weight="bold", fill=color or t.text)
                if tabular
                else rio.Text(
                    value,
                    font_size=SIZE_BODY,
                    font_weight="bold",
                    fill=color or t.text,
                    overflow="wrap",
                    min_width=0.0,
                ),
                spacing=0.1,
                align_x=0.0,
                grow_x=True,
            )

        stats = [
            stat("Reference high", f"₹{analysis.reference_high:,.2f}"),
            stat("Reference low", f"₹{analysis.reference_low:,.2f}", t.text_muted),
            stat("Current price", f"₹{analysis.current_price:,.2f}"),
            stat("Change", f"{analysis.percentage_change:+.2f}%", change_color),
            stat("Bucket", analysis.bucket, bucket_color, tabular=False),
        ]

        if is_mobile:
            body: rio.Component = rio.Column(
                rio.Row(*stats[:2], spacing=0.8, grow_x=True),
                divider(t),
                rio.Row(*stats[2:4], spacing=0.8, grow_x=True),
                divider(t),
                stats[4],
                spacing=0.6,
                grow_x=True,
            )
        else:
            body = rio.Row(
                *[
                    item
                    for index, item in enumerate(stats)
                    for item in ((item,) if index == 0 else (divider(t), item))
                ],
                spacing=0.9,
                align_y=0.0,
                grow_x=True,
            )

        return surface_card(
            rio.Column(
                rio.Row(
                    rio.Text(
                        f"Cycle {analysis.cycle_number}",
                        font_size=SIZE_H3,
                        font_weight="bold",
                        fill=t.text,
                        grow_x=True,
                    ),
                    badge(
                        analysis.price_type.value,
                        t.up if analysis.price_type == PriceType.LIVE else t.text_muted,
                        t,
                    ),
                    spacing=0.4,
                    align_y=0.5,
                    grow_x=True,
                ),
                rio.Text(
                    f"Research date {analysis.original_reference_date.strftime('%d-%b-%Y')} · "
                    f"resolved to {analysis.actual_reference_trading_date.strftime('%d-%b-%Y')} · "
                    f"window {analysis.cycle_start_date.strftime('%d-%b')} → {analysis.cycle_end_date.strftime('%d-%b-%y')}",
                    font_size=SIZE_SMALL,
                    fill=t.text_muted,
                    overflow="wrap",
                    min_width=0.0,
                ),
                divider(t),
                body,
                spacing=0.7,
                grow_x=True,
            ),
            t,
            padding=1.1,
        )

    def _cycle_selector(self, analyses: List[CycleAnalysis], t: Tokens, is_mobile: bool) -> Optional[rio.Component]:
        if len(analyses) < 2:
            return None

        buttons: list[rio.Component] = []
        for index, analysis in enumerate(analyses):
            is_selected = index == self.selected_cycle_index and not self.overlay_all_cycles
            buttons.append(
                rio.Button(
                    f"Cycle {analysis.cycle_number} · {analysis.original_reference_date.strftime('%d-%b-%Y')}",
                    shape="rounded",
                    style="major" if is_selected else "plain-text",
                    color="primary" if is_selected else "neutral",
                    min_height=2.0,
                    on_press=lambda i=index: self._select_cycle(i),
                )
            )

        buttons.append(
            rio.Button(
                "Compare all",
                icon="material/stacked_line_chart",
                shape="rounded",
                style="major" if self.overlay_all_cycles else "plain-text",
                color="primary" if self.overlay_all_cycles else "neutral",
                min_height=2.0,
                on_press=self._toggle_overlay_all,
            )
        )

        return rio.FlowContainer(
            *buttons,
            spacing=0.3,
            row_spacing=0.25,
            column_spacing=0.3,
            justify="left",
            align_y=0.5,
            grow_x=True,
        )

    def _breakdown(self, analyses: List[CycleAnalysis], t: Tokens, width: float, is_mobile: bool) -> rio.Component:
        rows: list[rio.Component] = []

        if is_mobile:
            for index, analysis in enumerate(analyses):
                change_color = get_change_color(analysis.percentage_change, t)
                bucket_color = get_bucket_color(analysis.bucket, t)
                rows.append(
                    rio.Card(
                        rio.Column(
                            rio.Row(
                                rio.Text(
                                    f"Cycle {analysis.cycle_number}",
                                    font_size=SIZE_SMALL,
                                    font_weight="bold",
                                    fill=t.text,
                                    grow_x=True,
                                ),
                                rio.Row(
                                    rio.Icon(
                                        change_arrow(analysis.percentage_change),
                                        fill=change_color,
                                        min_width=0.7,
                                        min_height=0.7,
                                    ),
                                    mono(
                                        f"{analysis.percentage_change:+.2f}%",
                                        font_size=SIZE_SMALL,
                                        font_weight="bold",
                                        fill=change_color,
                                    ),
                                    spacing=0.15,
                                    align_y=0.5,
                                ),
                                spacing=0.4,
                                align_y=0.5,
                                grow_x=True,
                            ),
                            rio.Text(
                                f"Research {analysis.original_reference_date.strftime('%d-%b-%Y')} · "
                                f"resolved {analysis.actual_reference_trading_date.strftime('%d-%b-%Y')}",
                                font_size=SIZE_LABEL,
                                fill=t.text_muted,
                                overflow="wrap",
                                min_width=0.0,
                            ),
                            rio.Row(
                                mono(
                                    f"High ₹{analysis.reference_high:,.2f}",
                                    font_size=SIZE_LABEL,
                                    fill=t.text,
                                ),
                                badge(analysis.bucket, bucket_color, t),
                                spacing=0.4,
                                align_y=0.5,
                                grow_x=True,
                            ),
                            spacing=0.25,
                            margin=0.7,
                            grow_x=True,
                        ),
                        color=t.surface,
                        corner_radius=0.35,
                        ripple=True,
                        on_press=lambda i=index: self._select_cycle(i),
                        grow_x=True,
                    )
                )
        else:
            rows.append(
                rio.Rectangle(
                    content=table_header(
                        ["Cycle", "Research date", "Resolved", "Ref high", "Ref low", "% change", "Bucket", ""],
                        _BREAKDOWN_COLUMNS,
                        t,
                    ),
                    fill=t.surface_raised,
                    corner_radius=0.25,
                    grow_x=True,
                )
            )
            for index, analysis in enumerate(analyses):
                change_color = get_change_color(analysis.percentage_change, t)
                bucket_color = get_bucket_color(analysis.bucket, t)
                is_active = index == self.selected_cycle_index and not self.overlay_all_cycles
                rows.append(
                    table_row(
                        [
                            mono(f"#{analysis.cycle_number}", font_size=SIZE_SMALL, font_weight="bold", fill=t.text),
                            mono(
                                analysis.original_reference_date.strftime("%d-%b-%Y"),
                                font_size=SIZE_SMALL,
                                fill=t.text,
                            ),
                            mono(
                                analysis.actual_reference_trading_date.strftime("%d-%b-%Y"),
                                font_size=SIZE_SMALL,
                                fill=t.text_muted,
                            ),
                            mono(
                                f"₹{analysis.reference_high:,.2f}",
                                font_size=SIZE_SMALL,
                                font_weight="bold",
                                fill=t.text,
                            ),
                            mono(
                                f"₹{analysis.reference_low:,.2f}",
                                font_size=SIZE_SMALL,
                                fill=t.text_muted,
                            ),
                            mono(
                                f"{analysis.percentage_change:+.2f}%",
                                font_size=SIZE_SMALL,
                                font_weight="bold",
                                fill=change_color,
                            ),
                            badge(analysis.bucket, bucket_color, t),
                            rio.Button(
                                "Inspect",
                                shape="rounded",
                                style="major" if is_active else "plain-text",
                                color="primary" if is_active else "neutral",
                                min_height=1.9,
                                on_press=lambda i=index: self._select_cycle(i),
                            ),
                        ],
                        _BREAKDOWN_COLUMNS,
                        t,
                    )
                )

        return surface_card(
            rio.Column(
                rio.Text(
                    "Cycle records",
                    font_size=SIZE_H3,
                    font_weight="bold",
                    fill=t.text,
                    overflow="wrap",
                    min_width=0.0,
                ),
                rio.Text(
                    "Each row is one reference date. Selecting a row draws it on the chart.",
                    font_size=SIZE_SMALL,
                    fill=t.text_muted,
                    overflow="wrap",
                    min_width=0.0,
                ),
                divider(t),
                rio.Column(*rows, spacing=0.25, grow_x=True),
                spacing=0.7,
                grow_x=True,
            ),
            t,
            padding=1.1,
        )

    # ── Build ──────────────────────────────────────────────────────────────

    def build(self) -> rio.Component:
        t = tokens(self.session)
        is_mobile = self.session.window_width < 55.0
        is_portrait = self.session.window_height > self.session.window_width
        width = content_width(
            self.session,
            rail=0.0 if is_mobile else rail_width(self.session),
            gutter=48 if is_mobile else 128,
        )

        lookback = _LOOKBACK_DAYS.get(self.selected_timeframe, 365)
        container = ServiceContainer.get()
        detail = container.cycle_service.get_stock_detail(self.stock_symbol, lookback_days=lookback)

        if not detail:
            return rio.Column(
                page_header(
                    self.stock_symbol,
                    "This stock is not in your tracked list.",
                    t,
                    width=width,
                    is_mobile=is_mobile,
                ),
                surface_card(
                    empty_state(
                        "material/search_off",
                        "Stock not found",
                        "It may have been removed, or the link may be out of date.",
                        t,
                        rio.Button(
                            "Back to the dashboard",
                            icon="material/arrow_back",
                            shape="rounded",
                            style="major",
                            color="primary",
                            min_height=2.4,
                            on_press=lambda: self.on_navigate("dashboard", None),
                        ),
                        width=0.0,
                    ),
                    t,
                ),
                spacing=0.9,
                grow_x=True,
                align_y=0.0,
                min_width=width,
                align_x=0.0,
            )

        stock = detail["stock"]
        cycles = detail.get("cycles", [])
        analyses: List[CycleAnalysis] = detail.get("analyses", [])
        ohlc = detail.get("ohlc", [])
        current_price = detail.get("current_price", 0.0)
        price_type = detail.get("price_type", PriceType.CLOSE)

        if analyses:
            if self.selected_cycle_index >= len(analyses):
                self.selected_cycle_index = 0
            active = analyses[self.selected_cycle_index]
        else:
            active = None

        figure = create_cycle_plotly_figure(
            symbol=stock.symbol,
            ohlc_bars=ohlc,
            analysis=active,
            all_analyses=analyses,
            overlay_all=self.overlay_all_cycles,
            show_price=self.show_price,
            show_50_dma=self.show_50_dma,
            show_200_dma=self.show_200_dma,
            show_volume=self.show_volume,
            show_cycle_anchors=self.show_cycle_anchors,
            timeframe_label=self.selected_timeframe,
            is_mobile=is_mobile,
            is_portrait=is_portrait,
            is_dark_mode=t.is_dark,
        )

        header = page_header(
            stock.symbol,
            f"{stock.company_name} · {len(cycles)} research cycle{'s' if len(cycles) != 1 else ''}",
            t,
            actions=[
                rio.Button(
                    "Back",
                    icon="material/arrow_back",
                    shape="rounded",
                    style="plain-text",
                    color="neutral",
                    min_height=2.2,
                    on_press=lambda: self.on_navigate("dashboard", None),
                ),
                rio.Link(
                    rio.Row(
                        rio.Icon("material/open_in_new", min_width=0.85, min_height=0.85),
                        rio.Text("Open in new tab", font_size=SIZE_SMALL),
                        spacing=0.2,
                        align_y=0.5,
                    ),
                    f"/chart/{stock.symbol}",
                    open_in_new_tab=True,
                ),
            ],
            width=width,
            is_mobile=is_mobile,
        )

        price_line = rio.Row(
            mono(f"₹{current_price:,.2f}", font_size=1.6, font_weight="bold", fill=t.text),
            badge(
                price_type.value,
                t.up if price_type == PriceType.LIVE else t.text_muted,
                t,
            ),
            badge(stock.preferred_exchange.value, t.text_muted, t),
            spacing=0.4,
            align_y=0.5,
        )

        chart_card = surface_card(
            rio.Column(
                self._controls(t, is_mobile),
                divider(t),
                rio.Plot(
                    figure,
                    min_height=22.0 if not is_mobile else (30.0 if is_portrait else 18.0),
                    grow_x=True,
                ),
                spacing=0.5,
                grow_x=True,
            ),
            t,
            padding=0.9,
        )

        selector = self._cycle_selector(analyses, t, is_mobile)

        children: list[rio.Component] = [header, price_line]
        if selector is not None:
            children.append(selector)
        if active is not None:
            children.append(self._summary(active, t, width, is_mobile))
        children.append(chart_card)
        if analyses:
            children.append(self._breakdown(analyses, t, width, is_mobile))

        return rio.Column(
            *children,
            spacing=0.9,
            grow_x=True,
            align_y=0.0,
            min_width=width,
            align_x=0.0,
        )
