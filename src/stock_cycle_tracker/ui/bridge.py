"""The bridge between the React bundle and the existing services.

The React app runs inside a `rio.Webview`. It calls `rioSendMessage` with
`{id, action, payload}`; this module dispatches on `action`, calls the same
service objects the Rio UI used, and returns a JSON-safe reply.

Nothing here re-implements business logic. Every handler is a thin adapter over
`ServiceContainer`, so the calculations, ownership checks and session handling
are the ones already covered by the test suite.
"""

from __future__ import annotations

import base64
import io
import logging
from datetime import date
from typing import Any, Callable, Optional

import rio

from stock_cycle_tracker.domain.models import CycleAnalysis, PriceType
from stock_cycle_tracker.ui.session_auth import current_user
from stock_cycle_tracker.ui.state import ServiceContainer

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Serialisation
# ---------------------------------------------------------------------------


def _money(value: float) -> str:
    return f"{value:,.2f}"


def _analysis_to_dict(analysis: CycleAnalysis) -> dict[str, Any]:
    """One cycle analysis, in the shape the React table expects."""
    return {
        "symbol": analysis.stock_symbol,
        "company": analysis.company_name,
        "cycleNumber": analysis.cycle_number,
        "researchDate": analysis.original_reference_date.strftime("%d %b %Y"),
        "resolvedDate": analysis.actual_reference_trading_date.strftime("%d %b %Y"),
        "recurringDate": analysis.recurring_reference_date.strftime("%d %b"),
        "referenceHigh": _money(analysis.reference_high),
        "referenceLow": _money(analysis.reference_low),
        "currentPrice": _money(analysis.current_price),
        "priceType": analysis.price_type.value,
        "change": round(analysis.percentage_change, 2),
        "bucket": analysis.bucket,
        "exchange": analysis.exchange,
        "cycleStart": analysis.cycle_start_date.strftime("%d %b %Y"),
        "cycleEnd": analysis.cycle_end_date.strftime("%d %b %Y"),
        "status": analysis.cycle_status.value,
    }


def _user_to_dict(user) -> dict[str, Any]:
    avatar = user.avatar
    return {
        "id": user.id,
        "username": user.username,
        "displayName": user.display_name,
        "email": user.email,
        "avatarId": avatar.id,
        "avatarName": avatar.name,
        "avatarRole": avatar.role,
        "avatarColor": avatar.color_hex,
    }


def _parse_date(raw: str) -> Optional[date]:
    container = ServiceContainer.get()
    return container.excel_service._parse_date(raw)


# ---------------------------------------------------------------------------
# Handlers
# ---------------------------------------------------------------------------


def _handle_bootstrap(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    """Everything the app needs on first paint: who is signed in, and the data."""
    user = current_user(session)
    container = ServiceContainer.get()

    from stock_cycle_tracker.ui.demo_flag import demo_login_enabled

    result: dict[str, Any] = {
        "user": _user_to_dict(user) if user else None,
        "demoEnabled": demo_login_enabled(),
        "avatars": [
            {
                "id": a.id,
                "name": a.name,
                "role": a.role,
                "color": a.color_hex,
            }
            for a in __import__(
                "stock_cycle_tracker.domain.user", fromlist=["AVAILABLE_AVATARS"]
            ).AVAILABLE_AVATARS
        ],
    }

    if user is not None:
        analyses = container.cycle_service.get_dashboard_analyses()
        result["analyses"] = [_analysis_to_dict(a) for a in analyses]

    return result


def _handle_signin(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    from stock_cycle_tracker.ui.session_auth import create_session, store_session_token

    container = ServiceContainer.get()
    user, error = container.auth_service.signin(
        identifier=str(payload.get("identifier", "")),
        password=str(payload.get("password", "")),
    )
    if error:
        raise ValueError(error)
    if user is None:
        raise ValueError("Those details did not match an account.")

    token = create_session(user)
    store_session_token(session, token)
    return {"user": _user_to_dict(user)}


def _handle_signup(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    from stock_cycle_tracker.ui.session_auth import create_session, store_session_token

    container = ServiceContainer.get()
    user, error = container.auth_service.signup(
        username=str(payload.get("username", "")),
        email=str(payload.get("email", "")),
        password=str(payload.get("password", "")),
        full_name=str(payload.get("fullName", "")),
        avatar_id=str(payload.get("avatarId", "bull_trader")),
    )
    if error:
        raise ValueError(error)
    if user is None:
        raise ValueError("The account could not be created.")

    token = create_session(user)
    store_session_token(session, token)
    return {"user": _user_to_dict(user)}


def _handle_demo_login(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    from stock_cycle_tracker.ui.demo_flag import demo_login_enabled
    from stock_cycle_tracker.ui.session_auth import create_session, store_session_token

    if not demo_login_enabled():
        raise ValueError("Demo login is disabled on this deployment.")

    container = ServiceContainer.get()
    user = container.auth_service.get_or_create_demo_user()
    if user is None:
        raise ValueError("The demo account could not be created.")

    token = create_session(user)
    store_session_token(session, token)
    return {"user": _user_to_dict(user)}


def _handle_signout(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    from stock_cycle_tracker.ui.session_auth import (
        clear_session_token,
        destroy_session,
        session_token,
    )

    destroy_session(session_token(session))
    clear_session_token(session)
    return {"ok": True}


def _handle_dashboard(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    container = ServiceContainer.get()
    force = bool(payload.get("refresh", False))
    analyses = container.cycle_service.get_dashboard_analyses(force_refresh=force)
    return {"analyses": [_analysis_to_dict(a) for a in analyses]}


def _handle_cycles(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    """The tracked stocks, each with its cycles."""
    container = ServiceContainer.get()
    user = current_user(session)
    rows = container.repository.list_all_cycles(user_id=user.id if user else None)

    stocks: dict[int, dict[str, Any]] = {}
    for stock, cycle in rows:
        entry = stocks.setdefault(
            stock.id,
            {
                "id": stock.id,
                "symbol": stock.symbol,
                "company": stock.company_name,
                "exchange": stock.preferred_exchange.value,
                "cycles": [],
            },
        )
        entry["cycles"].append(
            {
                "id": cycle.id,
                "number": cycle.cycle_number,
                "referenceDate": cycle.reference_date.strftime("%d %b %Y"),
                "recurring": cycle.recurring_formatted,
            }
        )

    return {"stocks": list(stocks.values())}


def _handle_add_cycle(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    symbol = str(payload.get("symbol", "")).strip()
    raw_date = str(payload.get("referenceDate", "")).strip()

    if not symbol:
        raise ValueError("Enter a stock symbol or company name.")
    if not raw_date:
        raise ValueError("Enter a reference date.")

    parsed = _parse_date(raw_date)
    if parsed is None:
        raise ValueError(f"Could not read '{raw_date}'. Use 10-Jan-2014 or 2014-01-10.")
    if parsed > date.today():
        raise ValueError(f"{parsed.strftime('%d %b %Y')} is in the future.")

    container = ServiceContainer.get()
    stock, cycle, _ = container.cycle_service.add_stock_cycle(
        query=symbol,
        reference_date=parsed,
    )
    return {
        "symbol": stock.symbol,
        "cycleNumber": cycle.cycle_number,
        "referenceDate": cycle.reference_date.strftime("%d %b %Y"),
    }


def _handle_resolve_date(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    """What the engine will do with a date, before anything is written.

    This is what makes the roll-forward visible instead of silent.
    """
    from stock_cycle_tracker.domain.calendar import TradingCalendar

    raw = str(payload.get("referenceDate", "")).strip()
    if not raw:
        return {"valid": False}

    parsed = _parse_date(raw)
    if parsed is None:
        return {"valid": False, "error": f"Could not read '{raw}'."}

    calendar = TradingCalendar()
    recurring = calendar.resolve_annual_occurrence(parsed, date.today().year)
    resolved = calendar.resolve_next_trading_day(recurring)

    return {
        "valid": True,
        "selected": parsed.strftime("%d %b %Y"),
        "anchor": recurring.strftime("%d %B"),
        "resolved": resolved.strftime("%d %b %Y"),
        "rolled": resolved != recurring,
    }


def _handle_delete_cycle(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    container = ServiceContainer.get()
    user = current_user(session)
    container.cycle_service.delete_cycle(
        int(payload["id"]),
        user_id=user.id if user else None,
    )
    return {"ok": True}


def _handle_delete_stock(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    container = ServiceContainer.get()
    user = current_user(session)
    container.cycle_service.delete_stock(
        int(payload["id"]),
        user_id=user.id if user else None,
    )
    return {"ok": True}


def _handle_chart(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    """One stock's cycles plus the OHLC series, for the chart."""
    symbol = str(payload.get("symbol", "")).strip().upper()
    timeframe = str(payload.get("timeframe", "1Yr"))

    lookback = {
        "1M": 30,
        "6M": 180,
        "1Yr": 365,
        "3Yr": 1095,
        "5Yr": 1825,
        "10Yr": 3650,
        "Max": 7300,
    }.get(timeframe, 365)

    container = ServiceContainer.get()
    detail = container.cycle_service.get_stock_detail(symbol, lookback_days=lookback)
    if not detail:
        raise ValueError(f"{symbol} is not in your tracked list.")

    stock = detail["stock"]
    analyses = detail.get("analyses", [])
    ohlc = detail.get("ohlc", [])

    return {
        "symbol": stock.symbol,
        "company": stock.company_name,
        "exchange": stock.preferred_exchange.value,
        "currentPrice": _money(detail.get("current_price", 0.0)),
        "priceType": detail.get("price_type", PriceType.CLOSE).value,
        "analyses": [_analysis_to_dict(a) for a in analyses],
        "series": [
            {
                "date": bar.date.isoformat(),
                "open": bar.open,
                "high": bar.high,
                "low": bar.low,
                "close": bar.close,
                "volume": bar.volume,
            }
            for bar in ohlc
        ],
    }


def _handle_alerts(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    container = ServiceContainer.get()
    user = current_user(session)
    user_id = user.id if user else None
    alerts = container.alert_service.list_alerts(user_id)
    analyses = container.cycle_service.get_dashboard_analyses()
    triggered = container.alert_service.evaluate_analyses(analyses, user_id)

    return {
        "rules": [
            {
                "id": a.id,
                "symbol": a.stock_symbol,
                "cycleNumber": a.cycle_number,
                "condition": a.condition_type.value,
                "threshold": a.threshold_value,
                "targetBucket": a.target_bucket,
                "enabled": a.is_enabled,
            }
            for a in alerts
        ],
        "triggered": [
            {
                "alertId": e.alert_id,
                "symbol": e.stock_symbol,
                "cycleNumber": e.cycle_number,
                "summary": e.condition_summary,
                "value": e.current_value,
            }
            for e in triggered
        ],
    }


def _handle_add_alert(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    from stock_cycle_tracker.services.alert_service import AlertConditionType

    container = ServiceContainer.get()
    user = current_user(session)
    container.alert_service.add_alert(
        stock_symbol=str(payload.get("symbol", "")).strip().upper(),
        cycle_number=int(payload.get("cycleNumber", 1)),
        condition_type=AlertConditionType(str(payload.get("condition", "PERCENTAGE_BELOW"))),
        threshold_value=float(payload.get("threshold", 0.0)),
        target_bucket=payload.get("targetBucket") or None,
        user_id=user.id if user else None,
    )
    return {"ok": True}


def _handle_toggle_alert(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    container = ServiceContainer.get()
    user = current_user(session)
    container.alert_service.toggle_alert(
        int(payload["id"]),
        bool(payload.get("enabled", True)),
        user.id if user else None,
    )
    return {"ok": True}


def _handle_delete_alert(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    container = ServiceContainer.get()
    user = current_user(session)
    container.alert_service.delete_alert(int(payload["id"]), user.id if user else None)
    return {"ok": True}


def _handle_export_excel(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    """Build the workbook and hand it back as base64.

    The Webview cannot trigger a browser download from Python, so the bytes
    travel to the client and it saves them with a Blob.
    """
    container = ServiceContainer.get()
    analyses = container.cycle_service.get_dashboard_analyses()
    if not analyses:
        raise ValueError("There are no cycles to export yet.")

    content = container.excel_service.export_analyses_to_excel(analyses)
    return {
        "filename": "Stock_Cycle_Analysis_Export.xlsx",
        "base64": base64.b64encode(content).decode("ascii"),
        "count": len(analyses),
    }


def _handle_import_excel(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    """Parse an uploaded workbook and report what would be imported."""
    raw = payload.get("base64")
    if not raw:
        raise ValueError("No file was received.")

    content = base64.b64decode(raw)
    container = ServiceContainer.get()
    result = container.excel_service.validate_and_parse_upload(io.BytesIO(content))

    return {
        "total": result.total_rows,
        "valid": [
            {
                "stock": row.stock_name,
                "referenceDate": row.reference_date.strftime("%d %b %Y"),
            }
            for row in result.valid_rows[:5]
        ],
        "validCount": len(result.valid_rows),
        "invalidCount": len(result.invalid_rows),
        "errors": [err.error_message for err in result.invalid_rows[:5]],
    }


def _handle_confirm_import(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    raw = payload.get("base64")
    if not raw:
        raise ValueError("No file was received.")

    content = base64.b64decode(raw)
    container = ServiceContainer.get()
    result = container.excel_service.validate_and_parse_upload(io.BytesIO(content))
    imported, _ = container.excel_service.import_validated_rows(
        container.cycle_service,
        result.valid_rows,
    )
    return {"imported": imported}


def _handle_search_stocks(session: rio.Session, payload: dict[str, Any]) -> dict[str, Any]:
    query = str(payload.get("query", "")).strip()
    if not query:
        return {"results": []}

    container = ServiceContainer.get()
    matches = container.stock_search_service.search(query, limit=6)
    return {
        "results": [
            {"symbol": m.symbol, "company": m.company_name, "exchange": m.exchange}
            for m in matches
        ]
    }


_HANDLERS: dict[str, Callable[[rio.Session, dict[str, Any]], dict[str, Any]]] = {
    "bootstrap": _handle_bootstrap,
    "signin": _handle_signin,
    "signup": _handle_signup,
    "demoLogin": _handle_demo_login,
    "signout": _handle_signout,
    "dashboard": _handle_dashboard,
    "cycles": _handle_cycles,
    "addCycle": _handle_add_cycle,
    "resolveDate": _handle_resolve_date,
    "deleteCycle": _handle_delete_cycle,
    "deleteStock": _handle_delete_stock,
    "chart": _handle_chart,
    "alerts": _handle_alerts,
    "addAlert": _handle_add_alert,
    "toggleAlert": _handle_toggle_alert,
    "deleteAlert": _handle_delete_alert,
    "exportExcel": _handle_export_excel,
    "importExcel": _handle_import_excel,
    "confirmImport": _handle_confirm_import,
    "searchStocks": _handle_search_stocks,
}


def dispatch(session: rio.Session, message: object) -> dict[str, Any]:
    """Run one request and build the reply envelope.

    A handler that raises becomes `{ok: false, error}` rather than a crash, so
    the React app can show the message instead of a blank screen.
    """
    if not isinstance(message, dict):
        return {"ok": False, "error": "Malformed request."}

    request_id = message.get("id")
    action = message.get("action")
    payload = message.get("payload") or {}

    if not isinstance(action, str) or action not in _HANDLERS:
        return {"id": request_id, "ok": False, "error": f"Unknown action {action!r}."}

    try:
        data = _HANDLERS[action](session, payload if isinstance(payload, dict) else {})
        return {"id": request_id, "ok": True, "data": data}
    except ValueError as error:
        return {"id": request_id, "ok": False, "error": str(error)}
    except Exception:
        logger.exception("Bridge action %s failed", action)
        return {
            "id": request_id,
            "ok": False,
            "error": "Something went wrong on the server. Please try again.",
        }
