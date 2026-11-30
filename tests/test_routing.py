"""Tests for URL routing.

The URL is the single source of truth for which view renders, so a reload, a
bookmark and a link all land in the same place. These tests pin the mapping in
both directions.
"""

from __future__ import annotations

import pytest

from stock_cycle_tracker.ui.app import _page_for_url, _url_for


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("/", ("home", None)),
        ("", ("home", None)),
        ("/dashboard", ("dashboard", None)),
        ("/cycles", ("manage_cycles", None)),
        ("/excel", ("excel", None)),
        ("/alerts", ("alerts", None)),
        ("/chart/RELIANCE", ("stock_detail", "RELIANCE")),
        ("/chart/reliance", ("stock_detail", "RELIANCE")),
        ("/chart/RELIANCE/", ("stock_detail", "RELIANCE")),
        ("/nonsense", ("home", None)),
    ],
)
def test_page_for_url(path: str, expected: tuple[str, str | None]) -> None:
    assert _page_for_url(path) == expected


@pytest.mark.parametrize(
    ("page", "symbol", "expected"),
    [
        ("home", None, "/"),
        ("dashboard", None, "/dashboard"),
        ("manage_cycles", None, "/cycles"),
        ("excel", None, "/excel"),
        ("alerts", None, "/alerts"),
        ("stock_detail", "RELIANCE", "/chart/RELIANCE"),
        # A stock page with no symbol has no URL of its own; the dashboard is
        # the safe fallback rather than a broken `/chart/None`.
        ("stock_detail", None, "/dashboard"),
    ],
)
def test_url_for(page: str, symbol: str | None, expected: str) -> None:
    assert _url_for(page, symbol) == expected


@pytest.mark.parametrize(
    "page",
    ["dashboard", "manage_cycles", "excel", "alerts"],
)
def test_url_round_trips(page: str) -> None:
    """Every page's URL resolves back to the same page."""
    assert _page_for_url(_url_for(page))[0] == page


def test_chart_url_round_trips() -> None:
    assert _page_for_url(_url_for("stock_detail", "TCS")) == ("stock_detail", "TCS")
