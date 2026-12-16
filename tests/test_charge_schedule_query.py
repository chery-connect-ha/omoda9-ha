from __future__ import annotations

import pytest


def test_query_returns_only_schedule_fields(core, monkeypatch):
    from custom_components.chery_connect.core import charge_schedule, wake
    from custom_components.chery_connect.core.context import CoreCtx

    calls = []
    monkeypatch.setattr(wake, "_bff_login", lambda ctx: ("user-token", "user-id"))

    def signed_post(ctx, token, path, params):
        calls.append((path, params))
        return 200, {"code": "000000", "body": {
            "vin": "private", "id": 123, "mainSwitch": 1,
            "chargeAppointPlans": [{
                "startTime": 1260, "timeConsuming": 480,
                "cycleData": [1, 2, 3, 4, 5, 6, 7], "switchStatus": 2,
                "id": 456, "createTime": 789,
            }],
        }}

    monkeypatch.setattr(wake, "_signed_post", signed_post)
    schedule = charge_schedule.query(CoreCtx(vin="test-vin"))

    assert calls == [(charge_schedule.QUERY_PATH, {"vin": "test-vin"})]
    assert schedule == {
        "mainSwitch": 1,
        "chargeAppointPlans": [{
            "startTime": 1260, "timeConsuming": 480,
            "cycleData": [1, 2, 3, 4, 5, 6, 7], "switchStatus": 2,
        }],
    }


def test_query_does_not_send_request_without_user_token(core, monkeypatch):
    from custom_components.chery_connect.core import charge_schedule, wake
    from custom_components.chery_connect.core.context import CoreCtx

    monkeypatch.setattr(wake, "_bff_login", lambda ctx: (None, None))
    monkeypatch.setattr(
        wake, "_signed_post",
        lambda *args: pytest.fail("query must not run without an API user token"),
    )

    with pytest.raises(charge_schedule.ChargeScheduleError, match="user token"):
        charge_schedule.query(CoreCtx(vin="test-vin"))


@pytest.mark.parametrize("response", [
    (401, {"code": "A00001"}),
    (200, {"code": "A00001"}),
    (200, {"code": "000000", "body": {"mainSwitch": 1}}),
    (200, {"code": "000000", "body": {
        "mainSwitch": 2, "chargeAppointPlans": [],
    }}),
])
def test_query_rejects_unsuccessful_or_malformed_response(core, monkeypatch, response):
    from custom_components.chery_connect.core import charge_schedule, wake
    from custom_components.chery_connect.core.context import CoreCtx

    monkeypatch.setattr(wake, "_bff_login", lambda ctx: ("user-token", "user-id"))
    monkeypatch.setattr(wake, "_signed_post", lambda *args: response)

    with pytest.raises(charge_schedule.ChargeScheduleError):
        charge_schedule.query(CoreCtx(vin="test-vin"))
