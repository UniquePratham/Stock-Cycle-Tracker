"""Excel ingestion and analytical export.

Two jobs, so two columns on desktop and one on a phone: import on the left with
a preview of what was parsed, export on the right with the column contract. The
preview is the point of the screen — it shows exactly which rows will be
imported before anything is written.
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Callable, Optional

import pandas as pd
import rio

from stock_cycle_tracker.services.excel_service import ExcelImportResult
from stock_cycle_tracker.ui.design import (
    rail_width,
    SIZE_BODY,
    SIZE_H3,
    SIZE_LABEL,
    SIZE_SMALL,
    badge,
    content_width,
    divider,
    empty_state,
    helper_text,
    mono,
    notice,
    section_heading,
    surface_card,
    table_header,
    table_row,
)
from stock_cycle_tracker.ui.shell import page_header
from stock_cycle_tracker.ui.state import ServiceContainer
from stock_cycle_tracker.ui.theme import Tokens, tokens

_PREVIEW_COLUMNS = [0.5, 1.6, 1.4, 1.0]


class ExcelView(rio.Component):
    """Bulk import from a spreadsheet, and export of the calculated analysis."""

    on_navigate: Callable[[str, Optional[str]], None]

    url_input: str = ""
    uploaded_file_name: str = ""
    validation_result: Optional[ExcelImportResult] = None
    status_message: str = ""
    status_is_error: bool = False
    export_message: str = ""
    export_is_error: bool = False
    is_exporting: bool = False

    # ── Behaviour ──────────────────────────────────────────────────────────

    async def _on_pick_file(self) -> None:
        try:
            file_info = await self.session.pick_file(file_types=[".xlsx", ".xls"])
            if not file_info:
                return

            raw_bytes = file_info.read_bytes()
            self.uploaded_file_name = file_info.name
            container = ServiceContainer.get()
            self.validation_result = container.excel_service.validate_and_parse_upload(raw_bytes)
            result = self.validation_result
            self.status_is_error = not result.valid_rows
            self.status_message = (
                f"Read {result.total_rows} rows from {file_info.name}: "
                f"{len(result.valid_rows)} ready, {len(result.invalid_rows)} with errors."
            )
        except Exception as error:
            self.status_is_error = True
            self.status_message = f"Upload failed: {error}"

    def _on_import_from_url(self) -> None:
        url = self.url_input.strip()
        if not url:
            self.status_is_error = True
            self.status_message = "Paste a Google Sheets share link or an .xlsx URL."
            return

        container = ServiceContainer.get()
        self.validation_result = container.excel_service.validate_and_parse_url(url)
        result = self.validation_result
        if result.warnings and not result.valid_rows:
            self.status_is_error = True
            self.status_message = result.warnings[0]
            return

        self.uploaded_file_name = "Google_Sheets_Import.xlsx"
        self.status_is_error = not result.valid_rows
        self.status_message = (
            f"Fetched from the link: {result.total_rows} rows, "
            f"{len(result.valid_rows)} ready, {len(result.invalid_rows)} with errors."
        )

    def _on_use_sample(self) -> None:
        path = Path("sample_stocks.xlsx")
        if not path.exists():
            self.status_is_error = True
            self.status_message = "sample_stocks.xlsx is not available in this deployment."
            return

        container = ServiceContainer.get()
        self.uploaded_file_name = "sample_stocks.xlsx"
        self.validation_result = container.excel_service.validate_and_parse_upload(path)
        result = self.validation_result
        self.status_is_error = not result.valid_rows
        self.status_message = (
            f"Loaded the built-in sample: {result.total_rows} rows, "
            f"{len(result.valid_rows)} ready, {len(result.invalid_rows)} with errors."
        )

    async def _on_download_template(self) -> None:
        df = pd.DataFrame(
            [
                {"Stock Name": "RELIANCE", "Reference Date": "10-Jan-2014"},
                {"Stock Name": "TCS", "Reference Date": "30-Jan-2016"},
                {"Stock Name": "INFY", "Reference Date": "15-Jul-2019"},
            ]
        )
        buffer = io.BytesIO()
        with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Stock_Cycles")

        await self.session.save_file(
            file_contents=buffer.getvalue(),
            file_name="Stock_Cycle_Template.xlsx",
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        self.status_is_error = False
        self.status_message = "Template downloaded."

    def _on_confirm_import(self) -> None:
        if not self.validation_result or not self.validation_result.valid_rows:
            self.status_is_error = True
            self.status_message = "There are no valid rows to import."
            return

        container = ServiceContainer.get()
        imported, _ = container.excel_service.import_validated_rows(
            container.cycle_service,
            self.validation_result.valid_rows,
        )
        self.status_is_error = False
        self.status_message = f"Imported {imported} research cycles."
        self.validation_result = None
        self.uploaded_file_name = ""
        self.url_input = ""

    async def _on_export(self) -> None:
        self.is_exporting = True
        self.export_message = ""

        container = ServiceContainer.get()
        analyses = container.cycle_service.get_dashboard_analyses()
        if not analyses:
            self.export_is_error = True
            self.export_message = "There are no cycles to export yet."
            self.is_exporting = False
            return

        try:
            content = container.excel_service.export_analyses_to_excel(analyses)
            await self.session.save_file(
                file_contents=content,
                file_name="Stock_Cycle_Analysis_Export.xlsx",
                media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            self.export_is_error = False
            self.export_message = f"Exported {len(analyses)} cycles."
        except Exception as error:
            self.export_is_error = True
            self.export_message = f"Export failed: {error}"
        finally:
            self.is_exporting = False

    # ── Pieces ─────────────────────────────────────────────────────────────

    def _import_card(self, t: Tokens, width: float, is_mobile: bool) -> rio.Component:
        actions = rio.FlowContainer(
            rio.Button(
                "Upload .xlsx",
                icon="material/upload_file",
                shape="rounded",
                style="major",
                color="primary",
                min_height=2.4,
                on_press=self._on_pick_file,
            ),
            rio.Button(
                "Download template",
                icon="material/description",
                shape="rounded",
                style="minor",
                color="primary",
                min_height=2.4,
                on_press=self._on_download_template,
            ),
            rio.Button(
                "Load sample",
                icon="material/table_view",
                shape="rounded",
                style="plain-text",
                color="neutral",
                min_height=2.4,
                on_press=self._on_use_sample,
            ),
            spacing=0.4,
            row_spacing=0.3,
            column_spacing=0.4,
            justify="left",
            align_y=0.5,
            grow_x=True,
        )

        url_row = rio.FlowContainer(
            rio.TextInput(
                label="Google Sheets link or .xlsx URL",
                text=self.bind().url_input,
                min_width=0.0,
                grow_x=True,
            ),
            rio.Button(
                "Import",
                icon="material/download",
                shape="rounded",
                style="minor",
                color="primary",
                min_height=2.4,
                on_press=self._on_import_from_url,
            ),
            spacing=0.4,
            row_spacing=0.3,
            column_spacing=0.4,
            justify="left",
            align_y=0.5,
            grow_x=True,
        )

        return surface_card(
            rio.Column(
                rio.Text(
                    "Import research dates",
                    font_size=SIZE_H3,
                    font_weight="bold",
                    fill=t.text,
                    overflow="wrap",
                    min_width=0.0,
                ),
                rio.Text(
                    "The sheet needs a 'Stock Name' and a 'Reference Date' column. "
                    "Common header variations are detected automatically.",
                    font_size=SIZE_SMALL,
                    fill=t.text_muted,
                    overflow="wrap",
                    min_width=0.0,
                ),
                divider(t),
                actions,
                url_row,
                rio.Row(
                    rio.Icon(
                        "material/description" if self.uploaded_file_name else "material/inbox",
                        fill=t.text_dim,
                        min_width=0.85,
                        min_height=0.85,
                    ),
                    rio.Text(
                        self.uploaded_file_name or "No file selected",
                        font_size=SIZE_SMALL,
                        fill=t.text if self.uploaded_file_name else t.text_dim,
                        overflow="wrap",
                        min_width=0.0,
                        grow_x=True,
                    ),
                    spacing=0.35,
                    align_y=0.5,
                    grow_x=True,
                ),
                notice(self.status_message, t, tone="error" if self.status_is_error else "info")
                if self.status_message
                else rio.Column(min_height=0.0, grow_x=True),
                spacing=0.7,
                grow_x=True,
            ),
            t,
            padding=1.1,
        )

    def _preview_card(self, t: Tokens, width: float, is_mobile: bool) -> rio.Component:
        result = self.validation_result

        if result is None:
            body: rio.Component = empty_state(
                "material/preview",
                "Nothing to preview yet",
                "Upload a spreadsheet or load the sample to see the first rows before importing.",
                t,
                width=max(8.0, width - 4.0),
            )
        elif not result.valid_rows:
            body = notice(
                "Every row had a formatting or ticker error. Check the diagnostics below.",
                t,
                tone="error",
                width=0.0,
            )
        else:
            rows: list[rio.Component] = []
            if is_mobile:
                for index, row in enumerate(result.valid_rows[:5], start=1):
                    rows.append(
                        rio.Row(
                            mono(f"{index}", font_size=SIZE_LABEL, fill=t.text_dim, min_width=1.5),
                            rio.Column(
                                rio.Text(
                                    row.stock_name,
                                    font_size=SIZE_SMALL,
                                    font_weight="bold",
                                    fill=t.text,
                                    overflow="wrap",
                                    min_width=0.0,
                                ),
                                mono(
                                    row.reference_date.strftime("%d-%b-%Y"),
                                    font_size=SIZE_LABEL,
                                    fill=t.text_muted,
                                ),
                                spacing=0.03,
                                align_x=0.0,
                                grow_x=True,
                            ),
                            badge("Ready", t.up, t),
                            spacing=0.4,
                            align_y=0.5,
                            margin_y=0.3,
                            grow_x=True,
                        )
                    )
            else:
                rows.append(
                    rio.Rectangle(
                        content=table_header(["#", "Stock", "Reference date", "Status"], _PREVIEW_COLUMNS, t),
                        fill=t.surface_raised,
                        corner_radius=0.25,
                        grow_x=True,
                    )
                )
                for index, row in enumerate(result.valid_rows[:5], start=1):
                    rows.append(
                        table_row(
                            [
                                mono(f"{index}", font_size=SIZE_LABEL, fill=t.text_dim),
                                rio.Text(
                                    row.stock_name,
                                    font_size=SIZE_SMALL,
                                    font_weight="bold",
                                    fill=t.text,
                                    overflow="wrap",
                                    min_width=0.0,
                                ),
                                mono(
                                    row.reference_date.strftime("%d-%b-%Y"),
                                    font_size=SIZE_SMALL,
                                    fill=t.text_muted,
                                ),
                                badge("Ready", t.up, t),
                            ],
                            _PREVIEW_COLUMNS,
                            t,
                        )
                    )

            body = rio.Column(
                *rows,
                rio.Row(
                    rio.Text(
                        f"Showing {min(5, len(result.valid_rows))} of {len(result.valid_rows)} valid rows",
                        font_size=SIZE_LABEL,
                        fill=t.text_dim,
                        grow_x=True,
                    ),
                    rio.Button(
                        f"Import {len(result.valid_rows)} rows",
                        icon="material/check",
                        shape="rounded",
                        style="major",
                        color="primary",
                        min_height=2.3,
                        on_press=self._on_confirm_import,
                    ),
                    spacing=0.4,
                    align_y=0.5,
                    margin_top=0.4,
                    grow_x=True,
                ),
                spacing=0.25,
                grow_x=True,
            )

        return surface_card(
            rio.Column(
                rio.Text(
                    "Preview",
                    font_size=SIZE_H3,
                    font_weight="bold",
                    fill=t.text,
                    overflow="wrap",
                    min_width=0.0,
                ),
                rio.Text(
                    "The first rows of the file, before anything is written to the database.",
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

    def _export_card(self, t: Tokens, width: float, is_mobile: bool) -> rio.Component:
        container = ServiceContainer.get()
        all_cycles = container.repository.list_all_cycles()
        stocks = len({stock.symbol for stock, _ in all_cycles})

        return surface_card(
            rio.Column(
                rio.Text(
                    "Export the analysis",
                    font_size=SIZE_H3,
                    font_weight="bold",
                    fill=t.text,
                    overflow="wrap",
                    min_width=0.0,
                ),
                rio.Text(
                    "A workbook with every calculated column: prices, price mode, cycle "
                    "boundaries, percentage change and bucket.",
                    font_size=SIZE_SMALL,
                    fill=t.text_muted,
                    overflow="wrap",
                    min_width=0.0,
                ),
                divider(t),
                rio.Row(
                    rio.Column(
                        rio.Text("Stocks", font_size=SIZE_LABEL, fill=t.text_dim),
                        mono(str(stocks), font_size=1.3, font_weight="bold", fill=t.text),
                        spacing=0.05,
                        align_x=0.0,
                        grow_x=True,
                    ),
                    rio.Column(
                        rio.Text("Cycles", font_size=SIZE_LABEL, fill=t.text_dim),
                        mono(str(len(all_cycles)), font_size=1.3, font_weight="bold", fill=t.text),
                        spacing=0.05,
                        align_x=0.0,
                        grow_x=True,
                    ),
                    rio.Column(
                        rio.Text("Format", font_size=SIZE_LABEL, fill=t.text_dim),
                        mono(".xlsx", font_size=1.3, font_weight="bold", fill=t.text),
                        spacing=0.05,
                        align_x=0.0,
                        grow_x=True,
                    ),
                    spacing=0.8,
                    grow_x=True,
                ),
                rio.Button(
                    "Download report",
                    icon="material/download",
                    shape="rounded",
                    style="major",
                    color="primary",
                    min_height=2.5,
                    is_loading=self.is_exporting,
                    grow_x=is_mobile,
                    on_press=self._on_export,
                ),
                notice(self.export_message, t, tone="error" if self.export_is_error else "success")
                if self.export_message
                else rio.Column(min_height=0.0, grow_x=True),
                spacing=0.7,
                grow_x=True,
            ),
            t,
            padding=1.1,
        )

    def _spec_card(self, t: Tokens, width: float) -> rio.Component:
        specs = [
            ("Stock columns", "Stock Name, Symbol, Ticker, Company, Script"),
            ("Date columns", "Reference Date, Anchor Date, Research Date, LD, Date"),
            ("Accepted formats", "10-Jan-2014, 2014-01-10, 10/01/2014, 10.01.2014"),
        ]

        return surface_card(
            rio.Column(
                rio.Text(
                    "Column contract",
                    font_size=SIZE_H3,
                    font_weight="bold",
                    fill=t.text,
                    overflow="wrap",
                    min_width=0.0,
                ),
                divider(t),
                *[
                    rio.Column(
                        rio.Text(
                            label,
                            font_size=SIZE_LABEL,
                            font_weight="bold",
                            fill=t.text_muted,
                            all_caps=True,
                        ),
                        rio.Text(
                            description,
                            font_size=SIZE_SMALL,
                            fill=t.text,
                            overflow="wrap",
                            min_width=0.0,
                        ),
                        spacing=0.1,
                        align_x=0.0,
                        grow_x=True,
                    )
                    for label, description in specs
                ],
                spacing=0.6,
                grow_x=True,
                min_width=0,
            ),
            t,
            padding=1.1,
        )

    # ── Build ──────────────────────────────────────────────────────────────

    def build(self) -> rio.Component:
        t = tokens(self.session)
        is_mobile = self.session.window_width < 55.0
        # The page column already carries a 0.7 margin on each side on a phone,
        # and each card adds its own padding. Both are subtracted here so the
        # card's text wraps inside the viewport instead of widening the page.
        width = content_width(
            self.session,
            rail=0.0 if is_mobile else rail_width(self.session),
            gutter=96 if is_mobile else 128,
        )
        column = max(8.0, width - 3.0) if is_mobile else max(14.0, (width - 1.2) / 2.0)
        # Two columns need roughly 60 font-heights of content width. Below that
        # the rail is still visible but the columns would each be narrower than
        # their own minimum, so the page stacks instead.
        stack = is_mobile or width < 62.0
        # When stacked, each card gets the full content width minus its own
        # padding. Passing the page width makes the card wider than the page.
        card_width = max(8.0, width - 3.0) if stack else column

        header = page_header(
            "Excel",
            "Import research dates in bulk, or export the calculated analysis.",
            t,
            width=width,
            is_mobile=is_mobile,
        )

        left = rio.Column(
            self._import_card(t, card_width, is_mobile),
            self._preview_card(t, card_width, is_mobile),
            spacing=0.8,
            grow_x=True,
            min_width=0,
        )
        right = rio.Column(
            self._export_card(t, card_width, is_mobile),
            self._spec_card(t, card_width),
            spacing=0.8,
            grow_x=True,
            min_width=0,
        )

        body: rio.Component = (
            rio.Column(left, right, spacing=0.8, grow_x=True)
            if stack
            else rio.Row(left, right, proportions=[1, 1], spacing=1.2, align_y=0.0, grow_x=True)
        )

        return rio.Column(
            header,
            body,
            spacing=0.9,
            grow_x=True,
            align_y=0.0,
            # No `min_width` on the page column. A wrapped `Text` reports its
            # unwrapped width as its minimum, so pinning the page to a computed
            # width makes it wider than the viewport once margins are added.
            align_x=0.0,
            min_width=0,
        )
