"""Read the scheduled charging plan from the manufacturer's cloud API."""
from __future__ import annotations

from . import wake

QUERY_PATH = "/asd/chargeAppointManage/chargeAppointQuery"
_PLAN_FIELDS = ("startTime", "timeConsuming", "cycleData", "switchStatus")


class ChargeScheduleError(RuntimeError):
    """The schedule endpoint did not return a usable plan."""


def _switch_value(value, field: str) -> int:
    try:
        result = int(value)
    except (TypeError, ValueError) as err:
        raise ChargeScheduleError(f"Invalid {field} in schedule response") from err
    if result not in (0, 1):
        raise ChargeScheduleError(f"Invalid {field} in schedule response")
    return result


def _plan_status(value) -> int:
    try:
        result = int(value)
    except (TypeError, ValueError) as err:
        raise ChargeScheduleError("Invalid switchStatus in schedule response") from err
    if result not in (0, 1, 2):
        raise ChargeScheduleError("Invalid switchStatus in schedule response")
    return result


def _api_minute(value, field: str = "startTime") -> int:
    if isinstance(value, bool):
        raise ChargeScheduleError(f"Invalid {field}; expected an integer from 0 to 1439")
    try:
        result = int(value)
    except (TypeError, ValueError) as err:
        raise ChargeScheduleError(
            f"Invalid {field}; expected an integer from 0 to 1439"
        ) from err
    if isinstance(value, float):
        is_integer = value.is_integer()
    else:
        is_integer = str(value).strip() == str(result)
    if not is_integer or not 0 <= result < 1440:
        raise ChargeScheduleError(f"Invalid {field}; expected an integer from 0 to 1439")
    return result


def _duration_minutes(value) -> int:
    if isinstance(value, bool):
        raise ChargeScheduleError(
            "Invalid duration_minutes; expected a multiple of 15 from 15 to 1425"
        )
    try:
        result = int(value)
    except (TypeError, ValueError) as err:
        raise ChargeScheduleError(
            "Invalid duration_minutes; expected a multiple of 15 from 15 to 1425"
        ) from err
    if isinstance(value, float):
        is_integer = value.is_integer()
    else:
        is_integer = str(value).strip() == str(result)
    if not is_integer or not 15 <= result <= 1425 or result % 15:
        raise ChargeScheduleError(
            "Invalid duration_minutes; expected a multiple of 15 from 15 to 1425"
        )
    return result


def build_plan(
    *, start_time: object, duration_minutes: object, switch_status: object
) -> dict:
    """Build one all-week charging plan using API minutes."""
    return {
        "cycleData": [1, 2, 3, 4, 5, 6, 7],
        "startTime": _api_minute(start_time),
        "switchStatus": _switch_value(switch_status, "switchStatus"),
        "timeConsuming": _duration_minutes(duration_minutes),
    }


def build_params(
    *, main_switch: object, start_time: object, duration_minutes: object
) -> dict:
    """Build the confirmed chargeAppointControl body for an all-week schedule."""
    enabled = _switch_value(main_switch, "mainSwitch")
    return {
        "mainSwitch": enabled,
        "chargeAppointPlans": [
            build_plan(
                start_time=start_time,
                duration_minutes=duration_minutes,
                switch_status=enabled,
            )
        ],
    }


def query(ctx) -> dict:
    """Fetch one schedule snapshot; this deliberately does not call any wake endpoint."""
    user_token, _ = wake._bff_login(ctx)
    if not user_token:
        raise ChargeScheduleError("No API user token")

    status, response = wake._signed_post(ctx, user_token, QUERY_PATH, {"vin": ctx.vin})
    code = wake._code_of(response)
    if status != 200 or str(code) != "000000":
        raise ChargeScheduleError(
            f"Schedule query rejected (HTTP {status}, code={code})")

    body = wake._payload(response)
    if not isinstance(body, dict):
        raise ChargeScheduleError("Schedule query returned no body")

    main_switch = _switch_value(body.get("mainSwitch"), "mainSwitch")
    plans = body.get("chargeAppointPlans")
    if not isinstance(plans, list):
        raise ChargeScheduleError("Schedule query returned an invalid plan list")

    safe_plans = []
    for plan in plans:
        if not isinstance(plan, dict):
            raise ChargeScheduleError("Schedule query returned an invalid plan")
        safe_plan = {key: plan[key] for key in _PLAN_FIELDS if key in plan}
        if "switchStatus" in safe_plan:
            safe_plan["switchStatus"] = _plan_status(safe_plan["switchStatus"])
        safe_plans.append(safe_plan)

    return {"mainSwitch": main_switch, "chargeAppointPlans": safe_plans}
