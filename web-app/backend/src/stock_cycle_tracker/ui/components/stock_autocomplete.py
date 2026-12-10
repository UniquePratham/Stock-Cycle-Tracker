"""Stock search input with a debounced suggestion list.

The suggestions are a list under the field, not a floating popup: a popup that
overlaps the form hides the very field the user is typing into, and on a phone
it covers the keyboard. A list pushes the content down instead, which is
predictable.

The debounce is what protects the search service from a request per keystroke.
"""

from __future__ import annotations

import asyncio
from typing import Callable, List, Optional

import rio

from stock_cycle_tracker.services.stock_search_service import StockSearchResult
from stock_cycle_tracker.ui.design import (
    HAIRLINE,
    SIZE_LABEL,
    SIZE_SMALL,
    TRANSITION_BASE,
    badge,
    divider,
)
from stock_cycle_tracker.ui.state import ServiceContainer
from stock_cycle_tracker.ui.theme import tokens


class StockAutocompleteInput(rio.Component):
    """A text input that suggests Indian stocks as the user types."""

    label: str = "Stock symbol or company name"
    text: str = ""
    on_text_change: Optional[Callable[[str], None]] = None
    on_select: Optional[Callable[[str, str], None]] = None
    min_width: float = 14.0
    grow_x: bool = True

    suggestions: List[StockSearchResult] = []
    is_searching: bool = False
    _debounce_task_id: int = 0

    async def _on_input_change(self, event: rio.TextInputChangeEvent) -> None:
        query_text = event.text
        self.text = query_text

        if self.on_text_change:
            self.on_text_change(query_text)

        query = query_text.strip()
        if not query:
            self.suggestions = []
            self.is_searching = False
            return

        self._debounce_task_id += 1
        task_id = self._debounce_task_id

        # 300ms is long enough to swallow a burst of keystrokes and short enough
        # to feel immediate.
        await asyncio.sleep(0.3)
        if task_id != self._debounce_task_id:
            return

        self.is_searching = True
        container = ServiceContainer.get()
        self.suggestions = container.stock_search_service.search(query, limit=5)
        self.is_searching = False

    def _select_stock(self, symbol: str, name: str) -> None:
        self.text = symbol
        self.suggestions = []
        if self.on_text_change:
            self.on_text_change(symbol)
        if self.on_select:
            self.on_select(symbol, name)

    def _dismiss(self) -> None:
        self.suggestions = []

    def build(self) -> rio.Component:
        t = tokens(self.session)

        field = rio.TextInput(
            key="stock_autocomplete_text_input",
            label=self.label,
            text=self.bind().text,
            on_change=self._on_input_change,
            min_width=self.min_width,
            grow_x=self.grow_x,
        )

        if not (self.suggestions and self.text.strip()):
            return field

        rows: list[rio.Component] = []
        for item in self.suggestions:
            symbol = item.symbol
            name = item.company_name
            rows.append(
                rio.Card(
                    rio.Row(
                        rio.Text(
                            item.symbol,
                            font_size=SIZE_SMALL,
                            font_weight="bold",
                            fill=t.text,
                            min_width=6.0,
                        ),
                        badge(item.exchange, t.text_muted, t),
                        rio.Text(
                            item.company_name,
                            font_size=SIZE_SMALL,
                            fill=t.text_muted,
                            overflow="wrap",
                            min_width=0.0,
                            grow_x=True,
                        ),
                        rio.Icon(
                            "material/north_east",
                            fill=t.text_dim,
                            min_width=0.8,
                            min_height=0.8,
                        ),
                        spacing=0.4,
                        margin_x=0.5,
                        margin_y=0.35,
                        align_y=0.5,
                        grow_x=True,
                    ),
                    color=t.surface,
                    corner_radius=0.25,
                    ripple=True,
                    on_press=lambda s=symbol, n=name: self._select_stock(s, n),
                    grow_x=True,
                )
            )

        return rio.Column(
            field,
            rio.Rectangle(
                content=rio.Column(
                    *rows,
                    divider(t),
                    rio.Row(
                        rio.Text(
                            f"{len(self.suggestions)} matches",
                            font_size=SIZE_LABEL,
                            fill=t.text_dim,
                            grow_x=True,
                        ),
                        rio.Button(
                            "Dismiss",
                            style="plain-text",
                            color="neutral",
                            min_height=1.7,
                            on_press=self._dismiss,
                        ),
                        spacing=0.3,
                        align_y=0.5,
                        margin_x=0.5,
                        margin_y=0.2,
                        grow_x=True,
                    ),
                    spacing=0.1,
                    grow_x=True,
                ),
                fill=t.surface,
                stroke_width=HAIRLINE,
                stroke_color=t.border,
                corner_radius=0.35,
                grow_x=True,
            ),
            spacing=0.25,
            grow_x=self.grow_x,
        )
