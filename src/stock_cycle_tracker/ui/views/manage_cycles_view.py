"""Reference-date workflow and tracked-cycle management.

The form is the product's core action, so it explains itself: the selected date,
the annual anchor it becomes, and whether the session will roll forward. The
resolution preview is computed from the same `TradingCalendar` the engine uses,
so what the form promises is what the engine will do.

Below the form, each stock is a card with its cycles listed. Deleting is a
confirmation dialog, never a one-click destructive action.
"""

from __future__ import annotations

import asyncio
from datetime import date
from typing import Callable, Optional

import rio

from stock_cycle_tracker.domain.calendar import TradingCalendar
from stock_cycle_tracker.ui.components.stock_autocomplete import StockAutocompleteInput
from stock_cycle_tracker.ui.design import (
    rail_width,
    HAIRLINE,
    SIZE_BODY,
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
from stock_cycle_tracker.ui.session_auth import current_user
from stock_cycle_tracker.ui.shell import page_header
from stock_cycle_tracker.ui.state import ServiceContainer
from stock_cycle_tracker.ui.theme import Tokens, tokens


class ManageCyclesView(rio.Component):
    """Register reference dates and manage the tracked stocks and cycles."""

    on_navigate: Callable[[str, Optional[str]], None]

    stock_input: str = ""
    date_input_str: str = ""
    is_submitting: bool = False

    toast_message: str = ""
    toast_is_error: bool = False
    _toast_id: int = 0

    pending_delete_type: Optional[str] = None
    pending_delete_id: Optional[int] = None
    pending_delete_name: str = ""
    pending_delete_details: str = ""

    quick_add_stock_id: Optional[int] = None
    quick_add_stock_symbol: str = ""
    quick_add_stock_name: str = ""
    quick_add_date_str: str = ""
    quick_add_error: str = ""

    # ── Behaviour ──────────────────────────────────────────────────────────

    async def _show_toast(self, message: str, is_error: bool = False) -> None:
        self.toast_message = message
        self.toast_is_error = is_error
        self._toast_id += 1
        current_id = self._toast_id
        await asyncio.sleep(8.0)
        if current_id == self._toast_id:
            self.toast_message = ""

    def _on_stock_input_change(self, text: str) -> None:
        self.stock_input = text

    def _on_stock_selected(self, symbol: str, name: str) -> None:
        self.stock_input = symbol

    def _parse_date(self, raw: str) -> Optional[date]:
        container = ServiceContainer.get()
        return container.excel_service._parse_date(raw)

    async def _on_add_cycle(self) -> None:
        symbol = self.stock_input.strip()
        if not symbol:
            await self._show_toast("Enter a stock symbol or company name.", is_error=True)
            return

        raw_date = self.date_input_str.strip()
        if not raw_date:
            await self._show_toast("Enter a reference date, for example 10-Jan-2014.", is_error=True)
            return

        parsed = self._parse_date(raw_date)
        if not parsed:
            await self._show_toast(f"Could not read '{raw_date}'. Use DD-Mon-YYYY or YYYY-MM-DD.", is_error=True)
            return
        if parsed > date.today():
            await self._show_toast(f"{parsed.strftime('%d-%b-%Y')} is in the future.", is_error=True)
            return
        if parsed.year < 1990:
            await self._show_toast(f"{parsed.strftime('%d-%b-%Y')} is before 1990.", is_error=True)
            return

        self.is_submitting = True
        container = ServiceContainer.get()
        try:
            stock, cycle, _ = container.cycle_service.add_stock_cycle(
                query=symbol,
                reference_date=parsed,
            )
            self.stock_input = ""
            self.date_input_str = ""
            await self._show_toast(
                f"{stock.symbol} cycle {cycle.cycle_number} registered "
                f"(reference {cycle.reference_date.strftime('%d-%b-%Y')})."
            )
        except Exception as error:
            await self._show_toast(f"Could not add the cycle: {error}", is_error=True)
        finally:
            self.is_submitting = False

    def _open_quick_add(self, stock_id: int, symbol: str, name: str) -> None:
        self.quick_add_stock_id = stock_id
        self.quick_add_stock_symbol = symbol
        self.quick_add_stock_name = name
        self.quick_add_date_str = ""
        self.quick_add_error = ""

    def _close_quick_add(self) -> None:
        self.quick_add_stock_id = None
        self.quick_add_stock_symbol = ""
        self.quick_add_stock_name = ""
        self.quick_add_date_str = ""
        self.quick_add_error = ""

    async def _on_confirm_quick_add(self) -> None:
        raw_date = self.quick_add_date_str.strip()
        if not raw_date:
            self.quick_add_error = "Enter a research date for the new cycle."
            return

        parsed = self._parse_date(raw_date)
        if not parsed:
            self.quick_add_error = f"Could not read '{raw_date}'. Use DD-Mon-YYYY or YYYY-MM-DD."
            return
        if parsed > date.today():
            self.quick_add_error = f"{parsed.strftime('%d-%b-%Y')} is in the future."
            return

        self.is_submitting = True
        self.quick_add_error = ""
        symbol = self.quick_add_stock_symbol
        container = ServiceContainer.get()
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
            self.is_submitting = False

    def _prompt_delete_cycle(self, cycle_id: int, cycle_num: int, symbol: str, ref: str) -> None:
        self.pending_delete_type = "cycle"
        self.pending_delete_id = cycle_id
        self.pending_delete_name = f"Cycle {cycle_num} of {symbol}"
        self.pending_delete_details = f"Reference date {ref}. This cannot be undone."

    def _prompt_delete_stock(self, stock_id: int, symbol: str, company: str, count: int) -> None:
        self.pending_delete_type = "stock"
        self.pending_delete_id = stock_id
        self.pending_delete_name = f"{symbol} ({company})"
        self.pending_delete_details = (
            f"This removes the stock and all {count} of its research cycles. This cannot be undone."
        )

    def _cancel_delete(self) -> None:
        self.pending_delete_type = None
        self.pending_delete_id = None
        self.pending_delete_name = ""
        self.pending_delete_details = ""

    async def _confirm_delete(self) -> None:
        container = ServiceContainer.get()
        name = self.pending_delete_name
        delete_type = self.pending_delete_type
        delete_id = self.pending_delete_id
        self._cancel_delete()

        # Scope the delete to the signed-in user, so a guessed id cannot remove
        # another account's data.
        user = current_user(self.session)
        user_id = user.id if user else None

        if delete_type == "cycle" and delete_id is not None:
            container.cycle_service.delete_cycle(delete_id, user_id=user_id)
            await self._show_toast(f"{name} deleted.")
        elif delete_type == "stock" and delete_id is not None:
            container.cycle_service.delete_stock(delete_id, user_id=user_id)
            await self._show_toast(f"{name} and its cycles deleted.")

    # ── Pieces ─────────────────────────────────────────────────────────────

    def _resolution_preview(self, t: Tokens, width: float) -> Optional[rio.Component]:
        """Shows what the engine will do with the date currently typed.

        This is the part of the workflow that was previously invisible: a
        weekend date silently became a different trading day.
        """
        raw = self.date_input_str.strip()
        if not raw:
            return None

        parsed = self._parse_date(raw)
        if not parsed:
            return notice(
                f"'{raw}' is not a date this form understands. Try 10-Jan-2014 or 2014-01-10.",
                t,
                tone="error",
                width=width,
            )

        calendar = TradingCalendar()
        recurring = calendar.resolve_annual_occurrence(parsed, date.today().year)
        resolved = calendar.resolve_next_trading_day(recurring)
        rolled = resolved != recurring

        rows = [
            ("Selected date", parsed.strftime("%d %b %Y"), t.text),
            ("Annual anchor", recurring.strftime("%d %B"), t.text),
            ("Resolved session", resolved.strftime("%d %b %Y"), t.text),
        ]

        return rio.Rectangle(
            content=rio.Column(
                rio.Row(
                    rio.Icon(
                        "material/event_available" if not rolled else "material/event_repeat",
                        fill=t.accent,
                        min_width=0.9,
                        min_height=0.9,
                    ),
                    rio.Text(
                        "This year's session resolves to the next trading day"
                        if rolled
                        else "This date is a trading day this year",
                        font_size=SIZE_SMALL,
                        font_weight="bold",
                        fill=t.text,
                        overflow="wrap",
                        min_width=0.0,
                        grow_x=True,
                    ),
                    spacing=0.4,
                    align_y=0.5,
                    grow_x=True,
                ),
                *[
                    rio.Row(
                        rio.Text(
                            label,
                            font_size=SIZE_LABEL,
                            fill=t.text_muted,
                            overflow="wrap",
                            min_width=0.0,
                            grow_x=True,
                        ),
                        mono(value, font_size=SIZE_SMALL, font_weight="bold", fill=color),
                        spacing=0.4,
                        align_y=0.5,
                        grow_x=True,
                    )
                    for label, value, color in rows
                ],
                spacing=0.3,
                margin=0.7,
                grow_x=True,
            ),
            fill=t.accent_soft,
            stroke_width=HAIRLINE,
            stroke_color=t.border,
            corner_radius=0.35,
            grow_x=True,
        )

    def _form(self, t: Tokens, width: float, is_mobile: bool) -> rio.Component:
        field_width = max(8.0, width - 3.0) if is_mobile else max(14.0, (width - 3.0) / 2.0)

        inputs: rio.Component
        if is_mobile:
            inputs = rio.Column(
                StockAutocompleteInput(
                    key="manage_cycles_stock_input_mobile",
                    label="Stock symbol or company name",
                    text=self.bind().stock_input,
                    on_text_change=self._on_stock_input_change,
                    on_select=self._on_stock_selected,
                    grow_x=True,
                ),
                rio.Column(
                    field_label("Reference date", t),
                    rio.TextInput(
                        key="manage_cycles_date_input_mobile",
                        text=self.bind().date_input_str,
                        min_width=field_width,
                        grow_x=True,
                    ),
                    helper_text("For example 10-Jan-2014 or 2014-01-10.", t, width=field_width),
                    spacing=0.22,
                    align_x=0.0,
                    grow_x=True,
                ),
                spacing=0.7,
                grow_x=True,
            )
        else:
            inputs = rio.Row(
                StockAutocompleteInput(
                    key="manage_cycles_stock_input_desktop",
                    label="Stock symbol or company name",
                    text=self.bind().stock_input,
                    on_text_change=self._on_stock_input_change,
                    on_select=self._on_stock_selected,
                    align_y=0.0,
                    grow_x=True,
                ),
                rio.Column(
                    field_label("Reference date", t),
                    rio.TextInput(
                        key="manage_cycles_date_input_desktop",
                        text=self.bind().date_input_str,
                        min_width=field_width,
                        grow_x=True,
                    ),
                    helper_text("For example 10-Jan-2014 or 2014-01-10.", t, width=field_width),
                    spacing=0.22,
                    align_x=0.0,
                    grow_x=True,
                ),
                spacing=0.7,
                align_y=0.0,
                grow_x=True,
            )

        return surface_card(
            rio.Column(
                rio.Column(
                    rio.Text(
                        "Add a reference date",
                        font_size=SIZE_H3,
                        font_weight="bold",
                        fill=t.text,
                        overflow="wrap",
                        min_width=max(8.0, width - 4.0),
                    ),
                    rio.Text(
                        "The day and month become the annual anchor. Weekends and market "
                        "holidays resolve to the next trading session.",
                        font_size=SIZE_SMALL,
                        fill=t.text_muted,
                        overflow="wrap",
                        min_width=max(8.0, width - 4.0),
                    ),
                    spacing=0.1,
                    align_x=0.0,
                    grow_x=True,
                ),
                divider(t),
                inputs,
                self._resolution_preview(t, width) or rio.Column(min_height=0.0, grow_x=True),
                rio.Button(
                    "Register cycle",
                    icon="material/add",
                    shape="rounded",
                    style="major",
                    color="primary",
                    min_height=2.5,
                    is_loading=self.is_submitting,
                    grow_x=is_mobile,
                    on_press=self._on_add_cycle,
                ),
                spacing=0.8,
                grow_x=True,
            ),
            t,
            padding=1.2,
        )

    def _cycle_row(self, cycle, symbol: str, t: Tokens, width: float, is_mobile: bool) -> rio.Component:
        cycle_id = cycle.id
        number = cycle.cycle_number
        ref = cycle.reference_date.strftime("%d-%b-%Y")

        if is_mobile:
            return rio.Row(
                rio.Column(
                    rio.Text(
                        f"Cycle {number}",
                        font_size=SIZE_SMALL,
                        font_weight="bold",
                        fill=t.text,
                    ),
                    rio.Text(
                        f"Reference {ref} · recurs {cycle.recurring_formatted}",
                        font_size=SIZE_LABEL,
                        fill=t.text_muted,
                        overflow="wrap",
                        min_width=0.0,
                    ),
                    spacing=0.05,
                    align_x=0.0,
                    grow_x=True,
                ),
                rio.IconButton(
                    icon="material/delete",
                    style="plain-text",
                    color="danger",
                    min_size=1.7,
                    on_press=lambda cid=cycle_id, n=number, s=symbol, r=ref: self._prompt_delete_cycle(cid, n, s, r),
                    accessibility_label=f"Delete cycle {number}",
                ),
                spacing=0.4,
                align_y=0.5,
                margin_y=0.3,
                grow_x=True,
            )

        return rio.Row(
            mono(f"#{number}", font_size=SIZE_SMALL, font_weight="bold", fill=t.text, min_width=3.0),
            rio.Column(
                rio.Text("Reference date", font_size=SIZE_LABEL, fill=t.text_dim),
                mono(ref, font_size=SIZE_SMALL, fill=t.text),
                spacing=0.03,
                min_width=10.0,
            ),
            rio.Column(
                rio.Text("Annual recurrence", font_size=SIZE_LABEL, fill=t.text_dim),
                mono(cycle.recurring_formatted, font_size=SIZE_SMALL, fill=t.text),
                spacing=0.03,
                min_width=9.0,
            ),
            rio.Spacer(),
            rio.Button(
                "Delete",
                icon="material/delete",
                shape="rounded",
                style="plain-text",
                color="danger",
                min_height=2.0,
                on_press=lambda cid=cycle_id, n=number, s=symbol, r=ref: self._prompt_delete_cycle(cid, n, s, r),
            ),
            spacing=0.6,
            align_y=0.5,
            margin_y=0.25,
            grow_x=True,
        )

    def _stock_card(self, stock, cycles, t: Tokens, width: float, is_mobile: bool) -> rio.Component:
        stock_id = stock.id
        symbol = stock.symbol
        company = stock.company_name
        count = len(cycles)

        header = rio.FlowContainer(
            rio.Column(
                rio.Row(
                    rio.Text(
                        stock.symbol,
                        font_size=1.15,
                        font_weight="bold",
                        fill=t.text,
                    ),
                    badge(stock.preferred_exchange.value, t.text_muted, t),
                    spacing=0.35,
                    align_y=0.5,
                ),
                rio.Text(
                    stock.company_name,
                    font_size=SIZE_SMALL,
                    fill=t.text_muted,
                    overflow="wrap",
                    min_width=0.0,
                ),
                spacing=0.05,
                align_x=0.0,
                grow_x=True,
            ),
            rio.Button(
                "Chart",
                icon="material/show_chart",
                shape="rounded",
                style="minor",
                color="primary",
                min_height=2.1,
                on_press=lambda s=symbol: self.on_navigate("stock_detail", s),
            ),
            rio.Button(
                "Add cycle",
                icon="material/add",
                shape="rounded",
                style="plain-text",
                color="neutral",
                min_height=2.1,
                on_press=lambda sid=stock_id, s=symbol, n=company: self._open_quick_add(sid, s, n),
            ),
            rio.IconButton(
                icon="material/delete_forever",
                style="plain-text",
                color="danger",
                min_size=1.9,
                on_press=lambda sid=stock_id, s=symbol, n=company, c=count: self._prompt_delete_stock(sid, s, n, c),
                accessibility_label=f"Remove {symbol}",
            ),
            spacing=0.35,
            row_spacing=0.3,
            column_spacing=0.35,
            justify="justify",
            align_y=0.5,
            grow_x=True,
        )

        rows: list[rio.Component] = []
        for index, cycle in enumerate(cycles):
            if index:
                rows.append(divider(t))
            rows.append(self._cycle_row(cycle, symbol, t, width, is_mobile))

        return surface_card(
            rio.Column(
                header,
                divider(t),
                *rows,
                spacing=0.0,
                grow_x=True,
            ),
            t,
            padding=1.0,
        )

    def _dialog(
        self,
        title: str,
        subtitle: str,
        body: rio.Component,
        actions: list[rio.Component],
        t: Tokens,
        is_mobile: bool,
        on_close: Callable[[], None],
    ) -> rio.Component:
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
                                        title,
                                        font_size=SIZE_H3,
                                        font_weight="bold",
                                        fill=t.text,
                                        overflow="wrap",
                                        min_width=12.0,
                                    ),
                                    rio.Text(
                                        subtitle,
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
                                    on_press=on_close,
                                    accessibility_label="Close",
                                ),
                                spacing=0.5,
                                align_y=0.0,
                                grow_x=True,
                            ),
                            divider(t),
                            body,
                            rio.Row(*actions, spacing=0.4, align_y=0.5, grow_x=True),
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

        container = ServiceContainer.get()
        user = current_user(self.session)
        all_cycles = container.repository.list_all_cycles(user_id=user.id if user else None)

        stocks: dict[int, tuple[object, list]] = {}
        for stock, cycle in all_cycles:
            stocks.setdefault(stock.id, (stock, []))[1].append(cycle)

        header = page_header(
            "Cycles",
            "Register a historical reference date, or manage the cycles you already track.",
            t,
            width=width,
            is_mobile=is_mobile,
        )

        form = self._form(t, width, is_mobile)

        if stocks:
            cards: list[rio.Component] = [
                section_heading(
                    "Tracked stocks",
                    t,
                    f"{len(stocks)} stocks · {len(all_cycles)} cycles",
                    width=width,
                )
            ]
            for stock, cycles in stocks.values():
                cards.append(self._stock_card(stock, cycles, t, width, is_mobile))
            tracked: rio.Component = rio.Column(*cards, spacing=0.7, grow_x=True)
        else:
            tracked = surface_card(
                empty_state(
                    "material/inbox",
                    "Nothing tracked yet",
                    "Add a stock and a reference date above, and its annual cycle will appear here.",
                    t,
                    width=0.0,
                ),
                t,
            )

        page = rio.Column(
            header,
            form,
            tracked,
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

        if self.pending_delete_type and self.pending_delete_id is not None:
            components.append(
                self._dialog(
                    "Delete this?",
                    self.pending_delete_name,
                    rio.Column(
                        rio.Text(
                            self.pending_delete_details,
                            font_size=SIZE_SMALL,
                            fill=t.text_muted,
                            overflow="wrap",
                            min_width=0.0 if is_mobile else 22.0,
                        ),
                        spacing=0.3,
                        grow_x=True,
                    ),
                    [
                        rio.Button(
                            "Cancel",
                            shape="rounded",
                            style="plain-text",
                            color="neutral",
                            min_height=2.3,
                            on_press=self._cancel_delete,
                        ),
                        rio.Spacer(),
                        rio.Button(
                            "Delete",
                            icon="material/delete_forever",
                            shape="rounded",
                            style="major",
                            color="danger",
                            min_height=2.3,
                            on_press=self._confirm_delete,
                        ),
                    ],
                    t,
                    is_mobile,
                    self._cancel_delete,
                )
            )

        if self.quick_add_stock_id is not None:
            components.append(
                self._dialog(
                    "Add a research cycle",
                    f"{self.quick_add_stock_symbol} · {self.quick_add_stock_name}",
                    rio.Column(
                        rio.TextInput(
                            label="Research date",
                            text=self.bind().quick_add_date_str,
                            min_width=0.0 if is_mobile else 22.0,
                            grow_x=True,
                        ),
                        helper_text(
                            "The day and month become the annual anchor.",
                            t,
                            width=16.0 if is_mobile else 22.0,
                        ),
                        notice(self.quick_add_error, t, tone="error")
                        if self.quick_add_error
                        else rio.Column(min_height=0.0, grow_x=True),
                        spacing=0.5,
                        grow_x=True,
                    ),
                    [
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
                            is_loading=self.is_submitting,
                            on_press=self._on_confirm_quick_add,
                        ),
                    ],
                    t,
                    is_mobile,
                    self._close_quick_add,
                )
            )

        return rio.Column(*components, grow_x=True, align_x=0.0)
