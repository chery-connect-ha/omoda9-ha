"""Build and validate requests for the vehicle's scheduled-departure endpoint."""
from __future__ import annotations

from collections.abc import Mapping

from ..time_conversion import (
    api_minutes_to_local,
    local_minutes_to_api,
    normalize_weekdays,
    shift_weekdays,
)


def _state(value: object, field: str) -> int:
    if isinstance(value, bool):
        return int(value)
    try:
        state = int(value)
    except (TypeError, ValueError) as err:
        raise ValueError(f"{field} must be 0 or 1") from err
    if state not in (0, 1) or str(value).strip() not in (str(state), f"{state}.0"):
        raise ValueError(f"{field} must be 0 or 1")
    return state


def _minute(value: object) -> int:
    if isinstance(value, bool):
        raise ValueError("travel_time must be an integer from 0 to 1439")
    try:
        minute = int(value)
    except (TypeError, ValueError) as err:
        raise ValueError("travel_time must be an integer from 0 to 1439") from err
    if isinstance(value, float):
        is_integer = value.is_integer()
    else:
        is_integer = str(value).strip() == str(minute)
    if not is_integer or not 0 <= minute <= 1439:
        raise ValueError("travel_time must be an integer from 0 to 1439")
    return minute


def _weekdays(value: object) -> list[int]:
    if not isinstance(value, list) or not value:
        raise ValueError("travel_weekday must contain at least one weekday")
    days = []
    for day in value:
        if isinstance(day, bool):
            raise ValueError("weekdays must be unique integers from 1 to 7")
        try:
            number = int(day)
        except (TypeError, ValueError) as err:
            raise ValueError("weekdays must be unique integers from 1 to 7") from err
        if str(day).strip() != str(number) or number not in range(1, 8):
            raise ValueError("weekdays must be unique integers from 1 to 7")
        days.append(number)
    if len(set(days)) != len(days):
        raise ValueError("weekdays must be unique integers from 1 to 7")
    return days


def build_params(
    *,
    main_switcher: object,
    travel_time: object,
    switcher: object,
    travel_weekday: object,
) -> dict:
    """Create the API-specific body; VIN and taskId are added by `commands.send`."""
    return {
        "mainSwitcher": _state(main_switcher, "main_switcher"),
        "appointmentTravelAOS": [{
            "travelTime": _minute(travel_time),
            "switcher": _state(switcher, "switcher"),
            "travelWeekday": _weekdays(travel_weekday),
        }],
    }


def build_local_params(
    *,
    main_switcher: object,
    travel_time: object,
    switcher: object,
    travel_weekday: object,
) -> dict:
    """Convert local departure settings to the API clock and weekday numbering."""
    local_time = _minute(travel_time)
    local_days = _weekdays(travel_weekday)
    api_time, day_shift = local_minutes_to_api(local_time)
    api_days = shift_weekdays(sorted(local_days), day_shift)
    return build_params(
        main_switcher=main_switcher,
        travel_time=api_time,
        switcher=switcher,
        travel_weekday=api_days,
    )


def params_from_realtime(realtime: Mapping) -> dict:
    """Rebuild a plan from a fresh realtime snapshot without changing its settings."""
    if "mainSwitcher" not in realtime:
        raise ValueError("the realtime snapshot has no mainSwitcher value")
    plans = realtime.get("appointmentTravelSetVOS")
    if not isinstance(plans, list) or len(plans) != 1 or not isinstance(plans[0], Mapping):
        raise ValueError("the realtime snapshot must contain exactly one departure plan")

    plan = plans[0]
    weekdays = normalize_weekdays(
        plan.get("travelDate", plan.get("travelWeekday"))
    )

    return build_params(
        main_switcher=realtime["mainSwitcher"],
        travel_time=plan.get("travelTime"),
        switcher=plan.get("switcher"),
        travel_weekday=weekdays,
    )


def plan_from_realtime(realtime: object) -> Mapping | None:
    """Return the first departure plan in a realtime snapshot, if available."""
    if not isinstance(realtime, Mapping):
        return None
    plans = realtime.get("appointmentTravelSetVOS")
    if not isinstance(plans, list) or not plans or not isinstance(plans[0], Mapping):
        return None
    return plans[0]


def local_settings_from_realtime(realtime: object) -> tuple[int, list[int]] | None:
    """Convert the first valid API plan to local minutes and Monday-based weekdays."""
    plan = plan_from_realtime(realtime)
    if plan is None:
        return None

    try:
        api_minutes = _minute(plan.get("travelTime"))
        api_days = _weekdays(
            normalize_weekdays(plan.get("travelDate", plan.get("travelWeekday")))
        )
    except ValueError:
        return None

    local_minutes, day_shift = api_minutes_to_local(api_minutes)
    return local_minutes, shift_weekdays(api_days, day_shift)


def main_switcher_from_realtime(realtime: object) -> int | None:
    """Read the overall schedule switch without treating malformed data as a state."""
    if not isinstance(realtime, Mapping) or "mainSwitcher" not in realtime:
        return None
    try:
        return _state(realtime["mainSwitcher"], "mainSwitcher")
    except ValueError:
        return None
