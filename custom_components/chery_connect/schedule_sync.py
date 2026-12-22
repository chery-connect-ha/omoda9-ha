"""Extract local charge configuration from a cloud schedule snapshot."""
from __future__ import annotations

from .time_conversion import api_minutes_to_local


def _first_plan(schedule: object) -> dict | None:
    if not isinstance(schedule, dict):
        return None
    plans = schedule.get("chargeAppointPlans")
    if not isinstance(plans, list) or not plans or not isinstance(plans[0], dict):
        return None
    return plans[0]


def cloud_charge_duration_hours(schedule: object) -> int | None:
    """Return a whole-hour duration accepted by the charge-duration entity."""
    plan = _first_plan(schedule)
    if plan is None:
        return None
    try:
        minutes = int(plan["timeConsuming"])
    except (KeyError, TypeError, ValueError):
        return None
    if minutes <= 0 or minutes % 60 != 0:
        return None
    hours = minutes // 60
    return hours if 1 <= hours <= 12 else None


def cloud_charge_start_minutes(schedule: object) -> int | None:
    """Return the plan's local minutes since midnight."""
    plan = _first_plan(schedule)
    if plan is None:
        return None
    try:
        api_minutes = int(plan["startTime"])
    except (KeyError, TypeError, ValueError):
        return None
    if not 0 <= api_minutes < 1440:
        return None
    local_minutes, _ = api_minutes_to_local(
        api_minutes, preserve_midnight=True)
    return local_minutes
