from __future__ import annotations

import pytest


def test_builds_all_week_charge_schedule_request(core):
    from custom_components.chery_connect.core import charge_schedule

    assert charge_schedule.build_params(
        main_switch=True,
        start_time=450,
        duration_minutes=240,
    ) == {
        "mainSwitch": 1,
        "chargeAppointPlans": [{
            "cycleData": [1, 2, 3, 4, 5, 6, 7],
            "startTime": 450,
            "switchStatus": 1,
            "timeConsuming": 240,
        }],
    }


@pytest.mark.parametrize(
    ("start_time", "duration_minutes", "main_switch"),
    [
        (-1, 6, 1),
        (1440, 6, 1),
        (480, 0, 1),
        (480, 1440, 1),
        (480, 22, 1),
        (480, 360.5, 1),
        (480, 6, 2),
    ],
)
def test_rejects_invalid_charge_schedule_values(
    core, start_time, duration_minutes, main_switch
):
    from custom_components.chery_connect.core import charge_schedule

    with pytest.raises(charge_schedule.ChargeScheduleError):
        charge_schedule.build_params(
            main_switch=main_switch,
            start_time=start_time,
            duration_minutes=duration_minutes,
        )


def test_accepts_app_maximum_duration(core):
    from custom_components.chery_connect.core import charge_schedule

    params = charge_schedule.build_params(
        main_switch=True,
        start_time=22 * 60,
        duration_minutes=1425,
    )

    assert params["chargeAppointPlans"][0]["timeConsuming"] == 1425


async def test_service_sends_local_schedule_and_updates_preferences(
    hass, integrazione_avviata, monkeypatch
):
    from homeassistant.helpers import device_registry as dr

    from custom_components.chery_connect import time_conversion
    from custom_components.chery_connect.const import DOMAIN

    entry = integrazione_avviata
    coordinator = hass.data[DOMAIN][entry.entry_id]
    sent = []

    async def send(key, params=None):
        sent.append((key, params))
        return (
            "Set scheduled charging: HTTP 200 A00079 — "
            "comando accettato ✅"
        )

    monkeypatch.setattr(coordinator, "async_send_command", send)
    monkeypatch.setattr(time_conversion, "current_utc_offset_minutes", lambda: 60)
    hass.config.language = "en-US"
    device = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)[0]

    response = await hass.services.async_call(
        DOMAIN,
        "set_charging_schedule",
        {
            "device_id": device.id,
            "enabled": True,
            "start_time": "08:30:00",
            "duration_minutes": 1425,
        },
        blocking=True,
        return_response=True,
    )
    await hass.async_block_till_done()

    assert response == {
        "result": "Set scheduled charging: HTTP 200 A00079 — "
        "Command accepted ✅"
    }
    assert sent == [("ricarica_prog_on", {
        "mainSwitch": 1,
        "chargeAppointPlans": [{
            "cycleData": [1, 2, 3, 4, 5, 6, 7],
            "startTime": 450,
            "switchStatus": 1,
            "timeConsuming": 1425,
        }],
    })]
    assert coordinator.charge_start_minutes == 8 * 60 + 30
    assert coordinator.charge_duration_minutes == 1425
    assert hass.states.get("time.chery_connect_charge_start_time").state == "08:30:00"
    assert hass.states.get("number.chery_connect_charge_duration").state == "23.75"
    assert hass.states.get("switch.chery_connect_scheduled_charging").state == "on"
