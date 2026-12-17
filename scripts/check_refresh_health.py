"""Check the public Atlas health JSON on stdin. Exit nonzero to alert via Actions."""
from datetime import datetime, timedelta, timezone
import json
import sys


class RefreshAlert(ValueError):
    """Controlled diagnostics safe to show in public Actions logs."""


def check(payload, now):
    if not isinstance(payload, dict) or payload.get("status") != "ok" or payload.get("atlas_database") != "ok":
        raise RefreshAlert("Atlas unavailable or unhealthy")
    report = payload.get("monthly_refresh")
    if not isinstance(report, dict):
        raise RefreshAlert("Missing refresh report")
    now = now.astimezone(timezone.utc)
    deadline = now.replace(day=2, hour=10, minute=0, second=0, microsecond=0)
    expected = (now if now >= deadline else deadline - timedelta(days=2)).strftime("%Y-%m")
    state = report.get("last_run_status")
    if state == "failed":
        sources = report.get("sources")
        failed = [name for name in ("ember", "wholesale_prices", "eurostat_core", "eurostat_supplement")
                  if isinstance(sources, dict) and sources.get(name) == "failed_critical"]
        raise RefreshAlert("Monthly update failed. Check Railway logs for " + (", ".join(failed) or "the refresh worker"))
    month = report.get("target_month")
    if month not in (expected, now.strftime("%Y-%m")):
        raise RefreshAlert(f"No update for {expected}. Check the scheduler and latest report")
    if state == "running":
        started = datetime.fromisoformat(str(report.get("started_at")).replace("Z", "+00:00"))
        if started.tzinfo is None or not timedelta() <= now - started < timedelta(hours=6):
            raise RefreshAlert("Refresh stalled or invalid start time")
        return "Refresh in progress within the allowed time"
    if state != "success" or report.get("publication") != "published":
        raise RefreshAlert("No successful publication in the monthly report")
    completed = datetime.fromisoformat(str(report.get("completed_at")).replace("Z", "+00:00"))
    if (completed.tzinfo is None or completed > now
            or completed.astimezone(timezone.utc).strftime("%Y-%m") < month):
        raise RefreshAlert("Publication timestamp inconsistent with the reported month")
    return f"Published {month}"


if __name__ == "__main__":
    try:
        print(check(json.load(sys.stdin), datetime.now(timezone.utc)))
    except RefreshAlert as exc:
        print(f"{exc}. See https://ee-atlas.eu/api/health", file=sys.stderr)
        sys.exit(1)
    except (ValueError, OverflowError):
        # Never echo untrusted JSON or arbitrary provider messages into Actions logs.
        print("Refresh check failed. Inspect https://ee-atlas.eu/api/health and Railway logs.", file=sys.stderr)
        sys.exit(1)
