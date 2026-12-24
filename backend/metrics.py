"""Dashboard use cases: streaming filtering, aggregation, and trend detection."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta


def build_dashboard(records, service: str = "", start: str = "", end: str = "", search: str = "") -> dict:
    """Consume any record iterator once; retain only service/day aggregates."""
    selected_service = service.strip().lower()
    query = search.strip().lower()
    daily: dict[tuple[str, str], dict] = defaultdict(lambda: {"requests": 0, "errors": 0, "spend": 0.0, "p95_sum": 0, "p95_count": 0})
    trend_by_day: dict[tuple[str, str], list[int]] = defaultdict(lambda: [0, 0])
    services: set[str] = set()
    first_day = None
    latest_day = None
    for row in records:
        name, day = row["service"], row["date"]
        services.add(name)
        if first_day is None or day < first_day:
            first_day = day
        if latest_day is None or day > latest_day:
            latest_day = day
        trend_values = trend_by_day[(name, day)]
        trend_values[0] += row["errors"]
        trend_values[1] += row["requests"]
        if ((selected_service and name != selected_service) or
                (start and day < start) or (end and day > end) or
                (query and query not in name and query not in row.get("region", "").lower())):
            continue
        item = daily[(name, day)]
        item["requests"] += row["requests"]
        item["errors"] += row["errors"]
        item["spend"] += row["cost_usd"]
        if row["p95_ms"] is not None:
            item["p95_sum"] += row["p95_ms"]
            item["p95_count"] += 1
    requests = sum(item["requests"] for item in daily.values())
    errors = sum(item["errors"] for item in daily.values())
    spend = sum(item["spend"] for item in daily.values())
    rows = []
    for (name, day), item in sorted(daily.items(), key=lambda pair: (pair[0][0], pair[0][1]), reverse=True):
        rows.append({"service": name, "date": day, "requests": item["requests"], "errors": item["errors"],
                     "error_rate": item["errors"] / item["requests"] if item["requests"] else 0,
                     "spend": round(item["spend"], 2),
                     "p95_ms": round(item["p95_sum"] / item["p95_count"]) if item["p95_count"] else None})
    trend = defaultdict(lambda: [0, 0])
    if latest_day:
        latest = date.fromisoformat(latest_day)
        for (name, day), values in trend_by_day.items():
            row_day = date.fromisoformat(day)
            if latest - timedelta(days=13) <= row_day <= latest:
                window = "current" if row_day > latest - timedelta(days=7) else "previous"
                trend[(name, window)][0] += values[0]
                trend[(name, window)][1] += values[1]
    alert = _worsening_service(trend)
    return {"summary": {"requests": requests, "errors": errors,
                        "error_rate": errors / requests if requests else 0, "spend": round(spend, 2)},
            "services": sorted(services), "rows": rows, "alert": alert}


def _worsening_service(totals: dict) -> dict | None:
    changes = []
    for name in sorted({key[0] for key in totals}):
        previous = totals[(name, "previous")]
        current = totals[(name, "current")]
        if previous[1] and current[1]:
            old_rate = previous[0] / previous[1]
            new_rate = current[0] / current[1]
            changes.append((new_rate - old_rate, name, new_rate, old_rate))
    if not changes:
        return None
    delta, name, current, previous = max(changes)
    return {"service": name, "change": delta, "current_error_rate": current,
            "previous_error_rate": previous} if delta > 0 else None
