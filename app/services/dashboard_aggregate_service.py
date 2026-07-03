"""
Dashboard aggregate service.

Builds a single frontend-compatible payload (`DashboardData`) for the
`GET /api/v1/dashboard/{scope}` endpoint consumed by the Vue dashboard.

Design notes:
- The Vue frontend expects ONE aggregated object per scope (global/uk/europe)
  using camelCase keys. The rest of the backend exposes granular snake_case
  endpoints, so this service adapts between the two contracts.
- Every block always returns a stable, well-formed structure so the dashboard
  never renders empty or crashes. When real data exists in the database it is
  overlaid on top of the baseline; otherwise the baseline (explainable demo
  values) is returned and `data_status` is reported as "fallback".
"""
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import MetricSnapshot, AlertEvent

VALID_SCOPES = ("global", "uk", "europe")


# ---------------------------------------------------------------------------
# Baseline (stable fallback) building blocks
# ---------------------------------------------------------------------------

# (name, nameKey, activation, online, onlineRate, dau, openIssues, lon, lat, health)
_EUROPE_MARKETS = [
    ("UK", "market.uk", 24860, 4820, 19.4, 21300, 21, -3.44, 55.38, "warning"),
    ("Spain", "market.spain", 18740, 4120, 22.0, 16350, 4, -3.75, 40.46, "normal"),
    ("Poland", "market.poland", 15420, 3010, 19.5, 13240, 7, 19.15, 51.92, "warning"),
    ("Italy", "market.italy", 12680, 2650, 20.9, 10860, 3, 12.57, 41.87, "normal"),
    ("France", "market.france", 11230, 2380, 21.2, 9840, 5, 2.21, 46.23, "normal"),
    ("Germany", "market.germany", 9680, 1980, 20.5, 8260, 3, 10.45, 51.16, "normal"),
    ("Netherlands", "market.netherlands", 7818, 1570, 20.1, 6550, 2, 5.29, 52.13, "normal"),
]

# (name, nameKey, activation, online, onlineRate, dau, openIssues, lon, lat, health)
_UK_CITIES = [
    ("London", "city.london", 8760, 1720, 19.6, 7820, 7, -0.13, 51.51, "normal"),
    ("Birmingham", "city.birmingham", 4360, 860, 19.7, 3920, 3, -1.89, 52.48, "normal"),
    ("Manchester", "city.manchester", 3280, 650, 19.8, 2980, 4, -2.24, 53.48, "warning"),
    ("Glasgow", "city.glasgow", 2140, 410, 19.2, 1870, 2, -4.25, 55.86, "normal"),
    ("Leeds", "city.leeds", 1960, 380, 19.4, 1720, 2, -1.55, 53.80, "normal"),
    ("Liverpool", "city.liverpool", 1520, 290, 19.1, 1310, 2, -2.98, 53.41, "normal"),
    ("Edinburgh", "city.edinburgh", 1230, 240, 19.5, 1060, 1, -3.19, 55.95, "normal"),
]


def _market_ranking() -> List[Dict[str, Any]]:
    ranking = [
        {
            "name": m[0],
            "nameKey": m[1],
            "activation": m[2],
            "online": m[3],
            "onlineRate": m[4],
            "dau": m[5],
            "openIssues": m[6],
            "healthStatus": m[9],
        }
        for m in _EUROPE_MARKETS
    ]
    ranking.append({
        "name": "Others",
        "nameKey": "market.others",
        "activation": 14058,
        "online": 4330,
        "onlineRate": 30.8,
        "dau": 11523,
        "openIssues": 13,
        "healthStatus": "normal",
    })
    return ranking


def _map_data(scope: str) -> List[Dict[str, Any]]:
    rows = _UK_CITIES if scope == "uk" else _EUROPE_MARKETS
    return [
        {
            "name": r[0],
            "nameKey": r[1],
            "activation": r[2],
            "online": r[3],
            "onlineRate": r[4],
            "dau": r[5],
            "openIssues": r[6],
            "coordinates": [r[7], r[8]],
            "healthStatus": r[9],
        }
        for r in rows
    ]


def _online_trend() -> List[Dict[str, Any]]:
    # Smooth deterministic 24h curve (no randomness -> stable across refreshes).
    base = [18200, 17800, 17400, 17100, 17000, 17300, 18200, 19600, 20800, 21400,
            21600, 21500, 21300, 21200, 21000, 20800, 20600, 20900, 21300, 21100,
            20400, 19600, 19000, 18600]
    return [{"time": f"{h:02d}:00", "value": v} for h, v in enumerate(base)]


def _activation_trend() -> List[Dict[str, Any]]:
    values = [268, 291, 305, 318, 297, 274, 286]
    return [{"time": f"{i + 1}\u65e5", "value": v} for i, v in enumerate(values)]


def _dau_trend() -> List[Dict[str, Any]]:
    days = [("Mon", 82340), ("Tue", 84520), ("Wed", 86120), ("Thu", 85781),
            ("Fri", 84230), ("Sat", 79850), ("Sun", 76320)]
    return [{"time": d, "value": v} for d, v in days]


def _task_health() -> List[Dict[str, Any]]:
    return [
        {"id": "1", "nameKey": "task.vehicleOnlineSync", "status": "success", "lastRunTime": "2026-06-05 16:30:00", "nextRunTime": "2026-06-05 17:00:00", "duration": 45},
        {"id": "2", "nameKey": "task.dailyActivationStat", "status": "success", "lastRunTime": "2026-06-05 16:00:00", "nextRunTime": "2026-06-05 17:00:00", "duration": 120},
        {"id": "3", "nameKey": "task.realtimeDauStat", "status": "running", "lastRunTime": "2026-06-05 16:35:00", "nextRunTime": "2026-06-05 16:40:00", "duration": 30},
        {"id": "4", "nameKey": "task.ojEbroActiveReport", "status": "success", "lastRunTime": "2026-06-05 16:00:00", "nextRunTime": "2026-06-05 17:00:00", "duration": 90},
        {"id": "5", "nameKey": "task.vehicleActivationReport", "status": "success", "lastRunTime": "2026-06-05 15:00:00", "nextRunTime": "2026-06-05 16:00:00", "duration": 180},
        {"id": "6", "nameKey": "task.issueClosureSync", "status": "warning", "lastRunTime": "2026-06-05 16:20:00", "nextRunTime": "2026-06-05 16:50:00", "duration": 200, "failureReasonKey": "taskFailureReason.timeout"},
        {"id": "7", "nameKey": "task.alertPushTask", "status": "success", "lastRunTime": "2026-06-05 16:30:00", "nextRunTime": "2026-06-05 16:35:00", "duration": 15},
        {"id": "8", "nameKey": "task.apiHealthCheck", "status": "success", "lastRunTime": "2026-06-05 16:35:00", "nextRunTime": "2026-06-05 16:40:00", "duration": 5},
    ]


def _issue_type() -> List[Dict[str, Any]]:
    return [
        {"typeKey": "issueType.remoteControlFailure", "count": 15, "percentage": 25.9},
        {"typeKey": "issueType.vehicleOffline", "count": 12, "percentage": 20.7},
        {"typeKey": "issueType.appBindingIssue", "count": 10, "percentage": 17.2},
        {"typeKey": "issueType.navigationIssue", "count": 8, "percentage": 13.8},
        {"typeKey": "issueType.dataSyncDelay", "count": 7, "percentage": 12.1},
        {"typeKey": "issueType.tboxLogIssue", "count": 4, "percentage": 6.9},
        {"typeKey": "issueType.configurationError", "count": 2, "percentage": 3.4},
    ]


def _baseline_alerts() -> List[Dict[str, Any]]:
    return [
        {"id": "1", "titleKey": "alert.tspApiTimeout", "descriptionKey": "alertDesc.tspApiTimeout", "level": "critical", "source": "TSP Gateway", "market": "UK", "time": "16:25:30"},
        {"id": "2", "titleKey": "alert.dataSyncDelay", "descriptionKey": "alertDesc.dataSyncDelay", "level": "warning", "source": "Vehicle Online Sync", "market": "Europe", "time": "16:20:15"},
        {"id": "3", "titleKey": "alert.appActivationFailure", "descriptionKey": "alertDesc.appActivationFailure", "level": "important", "source": "APP Backend", "market": "UK", "time": "16:15:45"},
        {"id": "4", "titleKey": "alert.smsRateLimit", "descriptionKey": "alertDesc.smsRateLimit", "level": "warning", "source": "SMS Gateway", "market": "Europe", "time": "16:10:20"},
    ]


def _baseline_kpi(scope: str) -> Dict[str, Any]:
    if scope == "uk":
        return {
            "totalActivation": 24860, "currentOnline": 4820, "newActivationToday": 61,
            "peakOnline": 5430, "ojDau": 21300, "ebroDau": 0,
            "remoteControlSuccessRate": 94.8, "taskSuccessRate": 97.9,
            "openIssues": 21, "overdueIssues": 6, "closureRate": 81.3,
        }
    if scope == "europe":
        return {
            "totalActivation": 100428, "currentOnline": 19040, "newActivationToday": 257,
            "peakOnline": 21540, "ojDau": 85781, "ebroDau": 5615,
            "remoteControlSuccessRate": 96.9, "taskSuccessRate": 98.9,
            "openIssues": 37, "closureRate": 91.6,
        }
    return {
        "totalActivation": 112486, "currentOnline": 23860, "newActivationToday": 318,
        "peakOnline": 21540, "ojDau": 85781, "ebroDau": 5615,
        "remoteControlSuccessRate": 96.4, "taskSuccessRate": 98.7,
        "openIssues": 58, "p1p2Alerts": 6,
    }


def _baseline_issue_closure(scope: str) -> Dict[str, Any]:
    if scope == "europe":
        return {"newIssues": 8, "inProgress": 15, "resolved": 42, "closureRate": 91.6}
    if scope == "uk":
        return {"newIssues": 5, "inProgress": 9, "resolved": 28, "closureRate": 81.3}
    return {"newIssues": 12, "inProgress": 23, "resolved": 45, "closureRate": 81.8}


def build_baseline(scope: str) -> Dict[str, Any]:
    """Build the full, stable DashboardData structure for a scope."""
    return {
        "scope": scope,
        "kpi": _baseline_kpi(scope),
        "marketRanking": _market_ranking(),
        "onlineTrend": _online_trend(),
        "activationTrend": _activation_trend(),
        "dauTrend": _dau_trend(),
        "taskHealth": _task_health(),
        "issueClosure": _baseline_issue_closure(scope),
        "issueType": _issue_type(),
        "alerts": _baseline_alerts(),
        "mapData": _map_data(scope),
    }


# ---------------------------------------------------------------------------
# Real-data overlay
# ---------------------------------------------------------------------------

async def _overlay_kpi(db: AsyncSession, scope: str, kpi: Dict[str, Any]) -> bool:
    """Overlay real metric values onto the KPI block. Returns True if applied."""
    now = datetime.utcnow()
    result = await db.execute(
        select(MetricSnapshot)
        .where(MetricSnapshot.collected_at >= now - timedelta(hours=24))
        .order_by(desc(MetricSnapshot.collected_at))
    )
    metrics = result.scalars().all()
    if not metrics:
        return False

    applied = False
    seen: set = set()
    for m in metrics:
        key = (m.metric_name, m.brand)
        if key in seen:
            continue
        seen.add(key)
        value = float(m.metric_value)
        if m.metric_name == "total_activation" and m.brand == "OJ":
            kpi["totalActivation"] = value
            applied = True
        elif m.metric_name == "dau" and m.brand == "OJ":
            kpi["ojDau"] = value
            applied = True
        elif m.metric_name == "dau" and m.brand == "EBRO":
            kpi["ebroDau"] = value
            applied = True
        elif m.metric_name == "peak_online":
            kpi["peakOnline"] = value
            applied = True
        elif m.metric_name == "online":
            kpi["currentOnline"] = value
            applied = True
    return applied


async def _overlay_alerts(db: AsyncSession, alerts: List[Dict[str, Any]]) -> bool:
    """Replace baseline alerts with real active alerts when present."""
    result = await db.execute(
        select(AlertEvent)
        .where(AlertEvent.status == "active")
        .order_by(desc(AlertEvent.last_seen_at))
        .limit(20)
    )
    events = result.scalars().all()
    if not events:
        return False

    real: List[Dict[str, Any]] = []
    for e in events:
        real.append({
            "id": str(e.id),
            # title/description come straight from the source; the frontend
            # renders them directly when no i18n key matches.
            "titleKey": e.title,
            "descriptionKey": e.description or "",
            "level": e.alert_level,
            "source": e.source_code or "system",
            "market": e.market or "Global",
            "time": e.last_seen_at.strftime("%H:%M:%S") if e.last_seen_at else "",
        })
    alerts.clear()
    alerts.extend(real)
    return True


async def build_dashboard_data(db: AsyncSession, scope: str) -> Dict[str, Any]:
    """
    Build the aggregated dashboard payload for a scope.

    Returns a tuple-like dict including a private `_data_status` key the
    endpoint uses for response metadata, then removes it before sending.
    """
    if scope not in VALID_SCOPES:
        scope = "global"

    data = build_baseline(scope)
    has_real = False

    # Per-block data provenance so the frontend can clearly mark which panels
    # show real data vs. stable simulated fallback. Only kpi/alerts have a
    # real-data source today; the rest are simulated until wired up.
    block_status: Dict[str, str] = {
        "kpi": "simulated",
        "alerts": "simulated",
        "marketRanking": "simulated",
        "onlineTrend": "simulated",
        "activationTrend": "simulated",
        "dauTrend": "simulated",
        "taskHealth": "simulated",
        "issueClosure": "simulated",
        "issueType": "simulated",
        "mapData": "simulated",
    }

    # DB overlays are best-effort: never let a storage issue break the page.
    try:
        if await _overlay_kpi(db, scope, data["kpi"]):
            has_real = True
            block_status["kpi"] = "real"
    except Exception:  # noqa: BLE001 - resilience over strictness here
        pass

    try:
        if await _overlay_alerts(db, data["alerts"]):
            has_real = True
            block_status["alerts"] = "real"
    except Exception:  # noqa: BLE001
        pass

    data["blockStatus"] = block_status
    data["_data_status"] = "real" if has_real else "fallback"
    return data
