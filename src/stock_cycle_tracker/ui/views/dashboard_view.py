"""Polished, modern Dashboard view component with Reference High/Low, compact '+' icon button, 10s auto-dismissing toast notifications, and strict 0>=Up / <0 Down counting."""

from __future__ import annotations

import asyncio
from datetime import date, datetime, timedelta, timezone
from typing import Callable, List, Optional

import rio

from stock_cycle_tracker.domain.models import CycleAnalysis, PriceType
from stock_cycle_tracker.ui.state import ServiceContainer
from stock_cycle_tracker.ui.design import SIZE_LABEL, surface_card
from stock_cycle_tracker.ui.theme import (
    COLOR_ACCENT,
    COLOR_BORDER,
    COLOR_DOWN_STRONG,
    COLOR_SURFACE_CARD,
    COLOR_SURFACE_HOVER,
    COLOR_SURFACE_RAISED,
    COLOR_TEXT_DIM,
    COLOR_TEXT_MUTED,
    COLOR_TEXT_PRIMARY,
    COLOR_UP_STRONG,
    get_bucket_color,
    get_change_color,
)


class DashboardView(rio.Component):
    """Main Cycle Analysis Dashboard with Reference High/Low, compact '+' button, and 10s auto-dismissing toast notifications."""

    on_navigate: Callable[[str, Optional[str]], None]
    search_query: str = ""
    bucket_filter: str = "ALL"
    exchange_filter: str = "ALL"
    is_refreshing: bool = False
    status_message: str = ""
    show_market_status: bool = True

    # 10s Toast Notification State
    toast_message: str = ""
    toast_is_error: bool = False
    _toast_id: int = 0

    # Quick Add Cycle Modal State (via '+' button on dashboard)
    quick_add_stock_symbol: Optional[str] = None
    quick_add_company_name: str = ""
    quick_add_date_str: str = ""
    is_submitting_cycle: bool = False
    quick_add_error: str = ""

    async def _show_toast(self, message: str, is_error: bool = False) -> None:
        self.toast_message = message
        self.toast_is_error = is_error
        self._toast_id += 1
        current_id = self._toast_id

        # Automatically dismiss toast after 10 seconds
        await asyncio.sleep(10.0)
        if current_id == self._toast_id:
            self.toast_message = ""

    def _toggle_market_status(self) -> None:
        self.show_market_status = not self.show_market_status

    def _get_analyses(self) -> List[CycleAnalysis]:
        container = ServiceContainer.get()
        analyses = container.cycle_service.get_dashboard_analyses(force_refresh=self.is_refreshing)

        # Apply search filter
        if self.search_query.strip():
            q = self.search_query.strip().upper()
            analyses = [a for a in analyses if q in a.stock_symbol.upper() or q in a.company_name.upper()]

        # Apply bucket filter
        if self.bucket_filter != "ALL":
            if self.bucket_filter in ("All Upside (≥0%)", "UPSIDE"):
                analyses = [a for a in analyses if a.percentage_change >= 0.0]
            elif self.bucket_filter in ("All Downside (<0%)", "DOWNSIDE"):
                analyses = [a for a in analyses if a.percentage_change < 0.0]
            else:
                def norm_b(s: str) -> str:
                    return s.replace("–", "-").replace("—", "-").replace(" ", "").upper()
                target_b = norm_b(self.bucket_filter)
                analyses = [a for a in analyses if norm_b(a.bucket) == target_b]

        # Apply exchange filter
        if self.exchange_filter != "ALL":
            analyses = [a for a in analyses if a.exchange == self.exchange_filter]

        return analyses

    async def _on_refresh(self) -> None:
        self.is_refreshing = True
        self.status_message = "Updating market prices..."
        container = ServiceContainer.get()
        container.cycle_service.get_dashboard_analyses(force_refresh=True)
        self.is_refreshing = False
        self.status_message = ""
        await self._show_toast("Market data prices successfully refreshed.", is_error=False)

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
            self.quick_add_error = "Please enter a research date (e.g. 10-Jan-2018)."
            return

        container = ServiceContainer.get()
        parsed_dt = container.excel_service._parse_date(raw_date)
        if not parsed_dt:
            self.quick_add_error = f"Could not parse date '{raw_date}'. Please use DD-Mon-YYYY or YYYY-MM-DD."
            return

        if parsed_dt > date.today():
            self.quick_add_error = f"Research date ({parsed_dt.strftime('%d-%b-%Y')}) cannot be in the future."
            return

        self.is_submitting_cycle = True
        self.quick_add_error = ""

        sym = self.quick_add_stock_symbol
        try:
            stock, cycle, analysis = container.cycle_service.add_stock_cycle(
                query=sym,
                reference_date=parsed_dt,
            )
            self._close_quick_add()
            await self._show_toast(
                f"Cycle Added: Successfully registered Cycle {cycle.cycle_number} for {stock.symbol} (Ref: {cycle.reference_date.strftime('%d-%b-%Y')})!",
                is_error=False,
            )
        except Exception as e:
            self.quick_add_error = f"Error adding cycle: {e}"
        finally:
            self.is_submitting_cycle = False

    def build(self) -> rio.Component:
        is_mobile = self.session.window_width < 55.0

        # A `Text` with `overflow="wrap"` shrinks to its longest word unless it
        # is given a width. `window_width` is in font-height units, so it is
        # converted to pixels before being used as a width. The sidebar takes
        # 15.5 units on desktop.
        px_per_unit = self.session.pixels_per_font_height or 16.0
        viewport_px = self.session.window_width * px_per_unit
        rail_px = 0.0 if is_mobile else 15.5 * px_per_unit
        content_width = max(
            12.0,
            (viewport_px - rail_px - (48 if is_mobile else 128)) / px_per_unit,
        )

        container = ServiceContainer.get()
        market_status = container.provider.get_market_status()
        analyses = self._get_analyses()

        total_stocks = len(set(a.stock_symbol for a in analyses))
        total_cycles = len(analyses)

        # 0 and above = In Upside; Below 0 = In Downside
        upside_count = sum(1 for a in analyses if a.percentage_change >= 0.0)
        downside_count = sum(1 for a in analyses if a.percentage_change < 0.0)

        # Accurate Indian Market Open / Close Timings (Mon-Fri 09:15-15:30 IST)
        now_utc = datetime.now(timezone.utc)
        ist_time = now_utc + timedelta(hours=5, minutes=30)
        is_weekday = ist_time.weekday() in (0, 1, 2, 3, 4)
        current_minute = ist_time.hour * 60 + ist_time.minute
        is_market_live = is_weekday and ((9 * 60 + 15) <= current_minute < (15 * 60 + 30))

        market_status_text = (
            "MARKET OPEN (09:15–15:30 IST)"
            if is_market_live
            else f"MARKET CLOSED ({'WEEKEND' if not is_weekday else 'PREV CLOSE'})"
        )
        market_status_color = COLOR_UP_STRONG if is_market_live else COLOR_TEXT_MUTED
        market_status_dot = COLOR_UP_STRONG if is_market_live else COLOR_TEXT_DIM

        # Market Status Component with Eye Toggle
        market_status_widget: rio.Component
        if self.show_market_status:
            market_status_widget = rio.Card(
                rio.Row(
                    rio.Icon(
                        "material/fiber-manual-record",
                        fill=market_status_dot,
                        min_width=1.0 if is_mobile else 1.3,
                        min_height=1.0 if is_mobile else 1.3,
                    ),
                    rio.Text(
                        market_status_text if not is_mobile else ("OPEN" if is_market_live else "CLOSED"),
                        font_size=0.7 if is_mobile else 0.85,
                        font_weight="bold",
                        fill=market_status_color,
                        overflow="wrap",
                        min_width=9.0 if not is_mobile else 0,
                    ),
                    rio.IconButton(
                        icon="material/visibility",
                        style="plain-text",
                        color="neutral",
                        min_size=1.6 if is_mobile else 1.8,
                        on_press=self._toggle_market_status,
                    ),
                    spacing=0.25,
                    align_y=0.5,
                    margin_x=0.4 if is_mobile else 0.6,
                    margin_y=0.15,
                ),
                corner_radius=0.4,
                color="hud",
            )
        else:
            market_status_widget = rio.IconButton(
                icon="material/visibility-off",
                style="minor",
                color="neutral",
                min_size=1.8 if is_mobile else 2.2,
                on_press=self._toggle_market_status,
            )

        # Header Title Bar. The sidebar carries the product name, so the page
        # header only needs the title, the one-line explanation and the market
        # status.
        header_content: rio.Component
        if is_mobile:
            header_content = rio.Column(
                rio.Row(
                    rio.Text(
                        "Cycle Analytics",
                        font_size=1.3,
                        font_weight="bold",
                        overflow="wrap",
                        min_width=content_width - 8.0,
                    ),
                    rio.Spacer(),
                    market_status_widget,
                    align_y=0.5,
                    grow_x=True,
                ),
                rio.Text(
                    "Annual research-date cycle benchmark vs Ref High / Low",
                    font_size=0.75,
                    fill=COLOR_TEXT_MUTED,
                    overflow="wrap",
                    min_width=content_width,
                ),
                spacing=0.08,
                margin_x=0.4,
                margin_top=0.2,
                grow_x=True,
            )
        else:
            header_content = rio.Row(
                rio.Column(
                    rio.Text(
                        "Cycle Overview",
                        font_size=1.75,
                        font_weight="bold",
                        overflow="wrap",
                        min_width=content_width - 20.0,
                    ),
                    rio.Text(
                        "Annual research-date cycle boundaries benchmarked against historical Reference High & Low",
                        font_size=0.9,
                        fill=COLOR_TEXT_MUTED,
                        overflow="wrap",
                        min_width=content_width - 20.0,
                    ),
                    spacing=0.08,
                    align_x=0.0,
                    grow_x=True,
                ),
                market_status_widget,
                spacing=1.0,
                align_y=0.5,
                grow_x=True,
            )

        # Sticky Floating 10-Second Auto-Dismissing Toast Notification Overlay
        toast_overlay: Optional[rio.Component] = None
        if self.toast_message:
            toast_overlay = rio.Overlay(
                rio.Card(
                    rio.Row(
                        rio.Icon(
                            "material/error" if self.toast_is_error else "material/check-circle",
                            fill=COLOR_DOWN_STRONG if self.toast_is_error else COLOR_UP_STRONG,
                            min_width=1.4,
                            min_height=1.4,
                        ),
                        rio.Text(
                            self.toast_message,
                            font_size=0.95,
                            font_weight="bold",
                            fill=COLOR_DOWN_STRONG if self.toast_is_error else COLOR_UP_STRONG,
                        ),
                        rio.Spacer(),
                        rio.IconButton(
                            icon="material/close",
                            style="plain-text",
                            color="neutral",
                            min_size=1.6,
                            on_press=lambda: setattr(self, "toast_message", ""),
                        ),
                        spacing=0.4,
                        align_y=0.5,
                        margin_x=0.8,
                        margin_y=0.35,
                        grow_x=True,
                    ),
                    corner_radius=0.5,
                    color="hud",
                    elevate_on_hover=True,
                    align_x=0.5,
                    align_y=0.0,
                    margin_top=1.0,
                    margin_x=0.5 if is_mobile else 1.5,
                    grow_x=False,
                    grow_y=False,
                )
            )

        # ── Hero panel + stat strip ────────────────────────────────────────
        # Four equal tiles is the most generic shape a dashboard can take. One
        # wide panel carries the number that matters (how many cycles are in
        # downside) with its share of the book, and the remaining counts sit in
        # a compact strip beside it.
        total_analysed = max(1, upside_count + downside_count)
        downside_share = round(100.0 * downside_count / total_analysed)

        hero_panel = surface_card(
            rio.Column(
                rio.Row(
                    rio.Text(
                        "CYCLES IN DOWNSIDE",
                        font_size=SIZE_LABEL,
                        font_weight="bold",
                        fill=COLOR_TEXT_MUTED,
                        all_caps=True,
                        grow_x=True,
                    ),
                    rio.Icon("material/trending-down", fill=COLOR_DOWN_STRONG, min_width=1.0, min_height=1.0),
                    spacing=0.4,
                    align_y=0.5,
                    grow_x=True,
                ),
                rio.Row(
                    rio.Text(
                        str(downside_count),
                        font_size=4.2,
                        font_weight="bold",
                        fill=COLOR_DOWN_STRONG,
                        font=rio.Font.from_google_fonts("JetBrains Mono"),
                    ),
                    rio.Column(
                        rio.Text(
                            f"{downside_share}%",
                            font_size=1.15,
                            font_weight="bold",
                            fill=COLOR_TEXT_PRIMARY,
                            font=rio.Font.from_google_fonts("JetBrains Mono"),
                        ),
                        rio.Text(
                            "of analysed cycles",
                            font_size=SIZE_LABEL,
                            fill=COLOR_TEXT_DIM,
                            overflow="wrap",
                            min_width=6.0,
                        ),
                        spacing=0.0,
                        align_x=0.0,
                    ),
                    spacing=0.7,
                    align_y=1.0,
                    grow_x=True,
                ),
                # A single bar showing the split, so the ratio is visible
                # without reading two numbers.
                rio.Row(
                    rio.Rectangle(
                        fill=COLOR_DOWN_STRONG,
                        min_height=0.22,
                        corner_radius=0.11,
                        grow_x=downside_count > 0,
                        min_width=0.0 if downside_count > 0 else 0.0,
                    ),
                    rio.Rectangle(
                        fill=COLOR_UP_STRONG,
                        min_height=0.22,
                        corner_radius=0.11,
                        grow_x=upside_count > 0,
                        min_width=0.0 if upside_count > 0 else 0.0,
                    ),
                    spacing=0.12,
                    grow_x=True,
                ),
                spacing=0.5,
                align_x=0.0,
                grow_x=True,
            ),
            grow_x=True,
            padding=1.1,
        )

        def _mini_stat(label: str, value: str, color: rio.Color) -> rio.Component:
            return rio.Column(
                rio.Text(
                    label.upper(),
                    font_size=SIZE_LABEL,
                    font_weight="bold",
                    fill=COLOR_TEXT_MUTED,
                    all_caps=True,
                    overflow="wrap",
                    min_width=5.0,
                ),
                rio.Text(
                    value,
                    font_size=1.5,
                    font_weight="bold",
                    fill=color,
                    font=rio.Font.from_google_fonts("JetBrains Mono"),
                ),
                spacing=0.15,
                align_x=0.0,
                grow_x=True,
            )

        stat_strip = surface_card(
            rio.Column(
                _mini_stat("Tracked stocks", str(total_stocks), COLOR_TEXT_PRIMARY),
                rio.Rectangle(fill=COLOR_BORDER, min_height=0.06, grow_x=True),
                _mini_stat("Active cycles", str(total_cycles), COLOR_TEXT_PRIMARY),
                rio.Rectangle(fill=COLOR_BORDER, min_height=0.06, grow_x=True),
                _mini_stat("In upside", str(upside_count), COLOR_UP_STRONG),
                spacing=0.55,
                align_x=0.0,
                grow_x=True,
            ),
            grow_x=True,
            padding=1.0,
        )

        metrics_layout: rio.Component
        if is_mobile:
            metrics_layout = rio.Column(
                hero_panel,
                stat_strip,
                spacing=0.5,
                grow_x=True,
            )
        else:
            # `proportions` divides the row's width between the two panels. A
            # fixed `min_width` on the strip lost the argument to the hero's
            # `grow_x`, which claimed everything and clipped the strip.
            metrics_layout = rio.Row(
                hero_panel,
                stat_strip,
                proportions=[2.6, 1.0],
                spacing=0.7,
                align_y=0.0,
                grow_x=True,
            )

        # Toolbar Filter Bar
        toolbar_elements: list[rio.Component] = [
            rio.TextInput(
                label="Search Symbol or Company",
                text=self.bind().search_query,
                min_width=10.0 if is_mobile else 14.0,
                grow_x=True,
            ),
            rio.Dropdown(
                options=[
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
                ],
                selected_value=self.bind().bucket_filter,
                label="Bucket Filter",
            ),
            rio.Dropdown(
                options=["ALL", "NSE", "BSE"],
                selected_value=self.bind().exchange_filter,
                label="Exchange",
            ),
            rio.Button(
                "Refresh",
                icon="material/refresh",
                shape="rounded",
                style="major",
                color="secondary",
                min_height=2.2 if is_mobile else 2.6,
                on_press=self._on_refresh,
                is_loading=self.is_refreshing,
            ),
            rio.Button(
                "Add Cycle",
                icon="material/add",
                shape="rounded",
                style="major",
                color="primary",
                min_height=2.2 if is_mobile else 2.6,
                on_press=lambda: self.on_navigate("manage_cycles", None),
            ),
        ]

        toolbar_card = rio.Card(
            rio.FlowContainer(
                *toolbar_elements,
                spacing=0.4 if is_mobile else 0.6,
                row_spacing=0.3 if is_mobile else 0.4,
                column_spacing=0.4 if is_mobile else 0.6,
                justify="left",
                align_y=0.5,
                margin_x=0.6 if is_mobile else 0.9,
                margin_y=0.4 if is_mobile else 0.6,
                grow_x=True,
            ),
            corner_radius=0.5,
            color="neutral",
            margin_x=0.0,
            grow_x=True,
        )

        # Data Display Section (Zero-scroll Mobile Cards vs Compact Desktop Table)
        data_content: rio.Component

        if not analyses:
            data_content = rio.Card(
                rio.Column(
                    rio.Icon("material/search-off", min_width=2.4, min_height=2.4, fill=COLOR_TEXT_DIM),
                    rio.Text("No stock cycles found matching the filters.", font_size=1.0 if is_mobile else 1.15, fill=COLOR_TEXT_MUTED),
                    rio.Button(
                        "Add a Stock Research Cycle",
                        icon="material/add",
                        shape="rounded",
                        style="major",
                        color="primary",
                        min_height=2.4,
                        on_press=lambda: self.on_navigate("manage_cycles", None),
                    ),
                    spacing=0.6,
                    align_x=0.5,
                    align_y=0.5,
                    margin=1.5,
                ),
                corner_radius=0.5,
                color="neutral",
                margin_x=0.0,
                grow_x=True,
            )
        elif is_mobile:
            mobile_cards: list[rio.Component] = []
            for item in analyses:
                chg_col = get_change_color(item.percentage_change)
                bucket_col = get_bucket_color(item.bucket)
                price_badge_col = COLOR_UP_STRONG if item.price_type == PriceType.LIVE else COLOR_TEXT_MUTED
                sym = item.stock_symbol
                comp = item.company_name

                mobile_card = rio.Card(
                    rio.Column(
                        # Top Row: Symbol, Exchange badge, Price, Price badge
                        rio.Row(
                            rio.Row(
                                rio.Text(item.stock_symbol, font_weight="bold", font_size=1.1),
                                rio.Card(
                                    rio.Text(
                                        item.exchange,
                                        font_size=0.68,
                                        font_weight="bold",
                                        fill=rio.Color.from_hex("#60A5FA"),
                                        margin_x=0.35,
                                        margin_y=0.1,
                                    ),
                                    corner_radius=0.25,
                                    color="hud",
                                    grow_x=False,
                                    grow_y=False,
                                    align_x=0.0,
                                    align_y=0.5,
                                ),
                                spacing=0.3,
                                align_y=0.5,
                                align_x=0.0,
                                grow_x=False,
                            ),
                            rio.Spacer(),
                            rio.Row(
                                rio.Text(f"₹{item.current_price:,.2f}", font_weight="bold", font_size=1.1),
                                rio.Card(
                                    rio.Text(
                                        item.price_type.value,
                                        font_size=0.65,
                                        font_weight="bold",
                                        fill=price_badge_col,
                                        margin_x=0.3,
                                        margin_y=0.1,
                                    ),
                                    corner_radius=0.2,
                                    color="hud",
                                    grow_x=False,
                                    grow_y=False,
                                    align_x=0.0,
                                    align_y=0.5,
                                ),
                                spacing=0.25,
                                align_y=0.5,
                            ),
                            align_y=0.5,
                            grow_x=True,
                        ),
                        rio.Text(item.company_name[:32], font_size=0.75, fill=COLOR_TEXT_MUTED),
                        rio.Separator(),
                        # Cycle & Metrics
                        rio.Row(
                            rio.Column(
                                rio.Text(f"Cycle {item.cycle_number}", font_size=0.78, font_weight="bold"),
                                rio.Text(f"Ref: {item.original_reference_date.strftime('%d-%b-%Y')}", font_size=0.7, fill=COLOR_TEXT_DIM),
                                spacing=0.02,
                            ),
                            rio.Spacer(),
                            rio.Column(
                                rio.Text(f"High: ₹{item.reference_high:,.2f} | Low: ₹{item.reference_low:,.2f}", font_size=0.75, fill=COLOR_TEXT_MUTED),
                                rio.Text(f"Recur: {item.recurring_reference_date.strftime('%d-%b')}", font_size=0.7, fill=COLOR_TEXT_DIM),
                                spacing=0.02,
                                align_x=1.0,
                            ),
                            align_y=0.5,
                            grow_x=True,
                        ),
                        # Bucket & % Change Row
                        rio.Row(
                            rio.Card(
                                rio.Text(
                                    item.bucket,
                                    font_size=0.72,
                                    font_weight="bold",
                                    fill=bucket_col,
                                    margin_x=0.4,
                                    margin_y=0.15,
                                ),
                                corner_radius=0.25,
                                color="hud",
                            ),
                            rio.Spacer(),
                            rio.Text(
                                f"{item.percentage_change:+.2f}%",
                                font_weight="bold",
                                font_size=1.1,
                                fill=chg_col,
                            ),
                            align_y=0.5,
                            grow_x=True,
                        ),
                        # Action Buttons Row
                        rio.Row(
                            rio.Button(
                                "+ Add Cycle",
                                icon="material/add",
                                shape="rounded",
                                style="minor",
                                color="success",
                                min_height=2.0,
                                grow_x=True,
                                on_press=lambda s=sym, c=comp: self._open_quick_add(s, c),
                            ),
                            rio.Button(
                                "View Chart",
                                icon="material/show-chart",
                                shape="rounded",
                                style="minor",
                                color="primary",
                                min_height=2.0,
                                grow_x=True,
                                on_press=lambda s=sym: self.on_navigate("stock_detail", s),
                            ),
                            spacing=0.3,
                            grow_x=True,
                        ),
                        spacing=0.3,
                        margin=0.5,
                        grow_x=True,
                    ),
                    corner_radius=0.4,
                    color="neutral",
                    margin_x=0.4,
                    grow_x=True,
                )
                mobile_cards.append(mobile_card)

            data_content = rio.Column(
                *mobile_cards,
                spacing=0.4,
                grow_x=True,
                margin_bottom=1.5,
            )
        else:
            # Desktop table. Eleven fixed-width columns totalled more than the
            # content column, so the page widened instead of the table fitting.
            # A `Grid` with proportional columns divides whatever width it is
            # given, which is what a data table should do.
            COLUMNS = [1.6, 0.7, 1.1, 1.0, 0.9, 0.9, 1.0, 0.6, 0.8, 1.2, 1.1]

            def _cell(text: str, *, bold: bool = False, color: rio.Color | None = None, size: float = 0.82) -> rio.Component:
                return rio.Text(
                    text,
                    font_size=size,
                    font_weight="bold" if bold else "normal",
                    fill=color or COLOR_TEXT_PRIMARY,
                    overflow="wrap",
                    min_width=0,
                )

            header_cells = [
                _cell("STOCK", bold=True, color=COLOR_TEXT_MUTED, size=0.68),
                _cell("CYCLE", bold=True, color=COLOR_TEXT_MUTED, size=0.68),
                _cell("RESEARCH DATE", bold=True, color=COLOR_TEXT_MUTED, size=0.68),
                _cell("TRADING DATE", bold=True, color=COLOR_TEXT_MUTED, size=0.68),
                _cell("REF HIGH", bold=True, color=COLOR_TEXT_MUTED, size=0.68),
                _cell("REF LOW", bold=True, color=COLOR_TEXT_MUTED, size=0.68),
                _cell("PRICE", bold=True, color=COLOR_TEXT_MUTED, size=0.68),
                _cell("MODE", bold=True, color=COLOR_TEXT_MUTED, size=0.68),
                _cell("% CHG", bold=True, color=COLOR_TEXT_MUTED, size=0.68),
                _cell("BUCKET", bold=True, color=COLOR_TEXT_MUTED, size=0.68),
                _cell("", bold=True, color=COLOR_TEXT_MUTED, size=0.68),
            ]

            table_rows: list[rio.Component] = [
                rio.Rectangle(
                    content=rio.Row(
                        *header_cells,
                        proportions=COLUMNS,
                        spacing=0.5,
                        margin_x=0.7,
                        margin_y=0.45,
                        grow_x=True,
                    ),
                    fill=COLOR_SURFACE_RAISED,
                    corner_radius=0.4,
                    grow_x=True,
                )
            ]

            for item in analyses:
                chg_col = get_change_color(item.percentage_change)
                bucket_col = get_bucket_color(item.bucket)
                price_badge_col = COLOR_UP_STRONG if item.price_type == PriceType.LIVE else COLOR_TEXT_MUTED
                sym = item.stock_symbol

                row_cells = [
                    rio.Column(
                        _cell(item.stock_symbol, bold=True, size=0.9),
                        _cell(item.company_name, color=COLOR_TEXT_DIM, size=0.66),
                        spacing=0.0,
                        align_x=0.0,
                        grow_x=True,
                    ),
                    _cell(f"Cycle {item.cycle_number}", color=COLOR_TEXT_MUTED),
                    _cell(item.original_reference_date.strftime("%d-%b-%Y")),
                    _cell(item.actual_reference_trading_date.strftime("%d-%b-%Y")),
                    _cell(f"₹{item.reference_high:,.2f}"),
                    _cell(f"₹{item.reference_low:,.2f}", color=COLOR_TEXT_MUTED),
                    rio.Column(
                        _cell(f"₹{item.current_price:,.2f}", bold=True, size=0.9),
                        _cell(item.price_type.value, color=price_badge_col, size=0.6),
                        spacing=0.0,
                        align_x=0.0,
                        grow_x=True,
                    ),
                    _cell(item.cycle_status.value if hasattr(item.cycle_status, "value") else str(item.cycle_status), color=COLOR_TEXT_MUTED),
                    _cell(f"{item.percentage_change:+.2f}%", bold=True, color=chg_col),
                    _cell(item.bucket, bold=True, color=bucket_col, size=0.72),
                    rio.Row(
                        rio.IconButton(
                            icon="material/add",
                            style="minor",
                            color="success",
                            min_size=1.6,
                            on_press=lambda s=sym: self._open_quick_add(s),
                        ),
                        rio.IconButton(
                            icon="material/show-chart",
                            style="minor",
                            color="primary",
                            min_size=1.6,
                            on_press=lambda s=sym: self.on_navigate("stock_detail", s),
                        ),
                        spacing=0.1,
                        align_y=0.5,
                        align_x=0.0,
                    ),
                ]

                table_rows.append(
                    rio.Rectangle(
                        content=rio.Row(
                            *row_cells,
                            proportions=COLUMNS,
                            spacing=0.5,
                            margin_x=0.7,
                            margin_y=0.22,
                            align_y=0.5,
                            grow_x=True,
                        ),
                        fill=COLOR_SURFACE_CARD,
                        stroke_width=1.0,
                        stroke_color=COLOR_BORDER,
                        corner_radius=0.4,
                        transition_time=0.15,
                        hover_fill=COLOR_SURFACE_HOVER,
                        hover_stroke_color=COLOR_ACCENT,
                        grow_x=True,
                    )
                )

            data_content = rio.Column(
                *table_rows,
                spacing=0.25,
                margin_bottom=1.5,
                grow_x=True,
            )

        page_layout = rio.Column(
            header_content,
            metrics_layout,
            toolbar_card,
            data_content,
            spacing=0.6 if is_mobile else 0.8,
            grow_x=True,
            # Without `align_y` Rio spreads the leftover viewport height across
            # every child, which stretched the stat tiles and the toolbar.
            align_y=0.0,
        )

        components: list[rio.Component] = [page_layout]

        # Sticky Floating Toast Overlay (floats on top regardless of scroll position)
        if toast_overlay is not None:
            components.append(toast_overlay)

        # Centered Quick Add Cycle Modal Dialog Box (Overlay)
        if self.quick_add_stock_symbol is not None:
            quick_add_dialog = rio.Overlay(
                rio.Card(
                    rio.Card(
                        rio.Column(
                            rio.Row(
                                rio.Icon("material/add-circle", fill=COLOR_UP_STRONG, min_width=1.8, min_height=1.8),
                                rio.Column(
                                    rio.Text(
                                        "Add New Research Cycle",
                                        font_size=1.2 if is_mobile else 1.4,
                                        font_weight="bold",
                                    ),
                                    rio.Text(f"{self.quick_add_stock_symbol} ({self.quick_add_company_name})", font_size=0.95, fill=COLOR_TEXT_MUTED),
                                    spacing=0.04,
                                ),
                                spacing=0.4,
                                align_y=0.5,
                            ),
                            rio.Separator(),
                            rio.TextInput(
                                label="Research Anchor Date (e.g. 10-Jan-2018, 2018-01-10)",
                                text=self.bind().quick_add_date_str,
                                min_width=16.0 if is_mobile else 22.0,
                                grow_x=True,
                            ),
                            rio.Text(self.quick_add_error, font_size=0.85, font_weight="bold", fill=COLOR_DOWN_STRONG) if self.quick_add_error else rio.Spacer(),
                            rio.Row(
                                rio.Button(
                                    "Cancel",
                                    icon="material/close",
                                    shape="rounded",
                                    style="minor",
                                    color="danger",
                                    min_height=2.4,
                                    min_width=6.5,
                                    grow_x=is_mobile,
                                    on_press=self._close_quick_add,
                                ),
                                rio.Spacer(),
                                rio.Button(
                                    "Register Cycle",
                                    icon="material/check",
                                    shape="rounded",
                                    style="major",
                                    color="success",
                                    min_height=2.4,
                                    grow_x=is_mobile,
                                    is_loading=self.is_submitting_cycle,
                                    on_press=self._on_confirm_quick_add,
                                ),
                                spacing=0.4,
                                align_y=0.5,
                                grow_x=True,
                            ),
                            spacing=0.6,
                            margin=1.0,
                            grow_x=True,
                        ),
                        corner_radius=0.6,
                        color="neutral",
                        min_width=22.0 if not is_mobile else 18.0,
                        align_x=0.5,
                        align_y=0.5,
                    ),
                    color="hud",
                    align_x=0.5,
                    align_y=0.5,
                    grow_x=True,
                    grow_y=True,
                )
            )
            components.append(quick_add_dialog)

        return rio.Column(*components, grow_x=True)
