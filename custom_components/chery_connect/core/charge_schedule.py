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
