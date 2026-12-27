from __future__ import annotations

import pytest

import fixtures as FX


def test_builds_departure_request_in_api_shape(core):
    from custom_components.chery_connect.core import departure_schedule

    params = departure_schedule.build_params(
        main_switcher=1,
        travel_time=445,
        switcher=True,
        travel_weekday=[1, 3, 5],
    )

    assert params == {
        "mainSwitcher": 1,
        "appointmentTravelAOS": [{
            "travelTime": 445,
            "switcher": 1,
            "travelWeekday": [1, 3, 5],
        }],
    }


def test_reuses_current_plan_values_but_not_generated_id(core):
    from custom_components.chery_connect.core import departure_schedule

    params = departure_schedule.params_from_realtime({
        "mainSwitcher": "1",
        "appointmentTravelSetVOS": [{
            "travelTime": "385",
            "switcher": "1",
            "travelDate": [1, 2, 3, 4, 5],
            "id": 987654,
        }],
        "appointmentTravelAOS": None,
    })

    assert params["mainSwitcher"] == 1
    assert params["appointmentTravelAOS"] == [{
        "travelTime": 385, "switcher": 1, "travelWeekday": [1, 2, 3, 4, 5]
    }]


def test_reuses_weekday_mask_from_current_plan(core):
    from custom_components.chery_connect.core import departure_schedule

    params = departure_schedule.params_from_realtime({
        "mainSwitcher": 0,
        "appointmentTravelSetVOS": [{
            "travelTime": "60",
            "switcher": 0,
            "travelWeekday": [1, 2, 3, 4, 5],
            "travelDate": [1, 0, 0, 0, 0, 0, 0],
        }],
    })

    assert params["appointmentTravelAOS"][0]["travelWeekday"] == [1]


def test_send_uses_appointment_travel_endpoint_and_signed_system_fields(core, cloud, ctx):
    from custom_components.chery_connect.core import departure_schedule

    params = departure_schedule.build_params(
        main_switcher=1, travel_time=385, switcher=1, travel_weekday=[1, 2, 3, 4, 5]
    )
    cloud.on("/asc/vehicleControl/appointmentTravel", {"code": "A00079"})

    core["commands"].send(ctx, "departure_schedule_set", params=params)

    call = cloud.calls_to("/asc/vehicleControl/appointmentTravel")[0]
    assert call["body"]["mainSwitcher"] == 1
    assert call["body"]["appointmentTravelAOS"] == [{
        "travelTime": 385,
        "switcher": 1,
        "travelWeekday": [1, 2, 3, 4, 5],
    }]
    assert call["body"]["vin"] == FX.VIN
    assert call["body"]["taskId"] == FX.TASKID


@pytest.mark.parametrize("params", [
    {"main_switcher": 2, "travel_time": 385, "switcher": 1, "travel_weekday": [1]},
    {"main_switcher": 1, "travel_time": 1440, "switcher": 1, "travel_weekday": [1]},
    {"main_switcher": 1, "travel_time": 385, "switcher": 1, "travel_weekday": [1, 1]},
    {"main_switcher": 1, "travel_time": 385, "switcher": 1, "travel_weekday": []},
])
def test_rejects_invalid_departure_values(core, params):
    from custom_components.chery_connect.core import departure_schedule

    with pytest.raises(ValueError):
        departure_schedule.build_params(**params)


def test_realtime_snapshot_without_main_switcher_is_not_sent(core):
    from custom_components.chery_connect.core import departure_schedule

    with pytest.raises(ValueError, match="mainSwitcher"):
        departure_schedule.params_from_realtime({
            "appointmentTravelSetVOS": [{
                "travelTime": 385,
                "switcher": 1,
                "travelDate": [1, 2, 3, 4, 5],
            }],
        })


async def test_service_builds_confirmed_schedule_payload(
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
            "Set scheduled departure: HTTP 200 A00079 — "
            "comando accettato ✅"
        )

    monkeypatch.setattr(coordinator, "async_send_command", send)
    monkeypatch.setattr(time_conversion, "current_utc_offset_minutes", lambda: 60)
    hass.config.language = "pl-PL"
    device = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)[0]
    response = await hass.services.async_call(
        DOMAIN,
        "set_departure_schedule",
        {
            "device_id": device.id,
            "main_switcher": 1,
            "travel_time": "00:30:00",
            "switcher": 1,
            "travel_weekday": ["1"],
        },
        blocking=True,
        return_response=True,
    )

    assert response == {
        "result": "Ustaw harmonogram odjazdu: HTTP 200 A00079 — "
        "polecenie przyjęte ✅"
    }
    assert sent == [("departure_schedule_set", {
        "mainSwitcher": 1,
        "appointmentTravelAOS": [{
            "travelTime": 1410,
            "switcher": 1,
            "travelWeekday": [7],
        }],
    })]


async def test_departure_entities_send_local_time_and_selected_days(
    hass, integrazione_avviata, monkeypatch
):
    from custom_components.chery_connect import time_conversion
    from custom_components.chery_connect.const import DOMAIN

    coordinator = hass.data[DOMAIN][integrazione_avviata.entry_id]
    sent = []

    async def send(key, params=None):
        sent.append((key, params))
        return "sent (test)"

    monkeypatch.setattr(coordinator, "async_send_command", send)
    monkeypatch.setattr(time_conversion, "current_utc_offset_minutes", lambda: 60)

    await hass.services.async_call(
        "time",
        "set_value",
        {
            "entity_id": "time.chery_connect_departure_time",
            "time": "01:30:00",
        },
        blocking=True,
    )
    await hass.services.async_call(
        "switch",
        "turn_on",
        {"entity_id": "switch.chery_connect_departure_monday"},
        blocking=True,
    )
    await hass.services.async_call(
        "switch",
        "turn_on",
        {"entity_id": "switch.chery_connect_scheduled_departure"},
        blocking=True,
    )

    assert sent == [("departure_schedule_set", {
        "mainSwitcher": 1,
        "appointmentTravelAOS": [{
            "travelTime": 30,
            "switcher": 1,
            "travelWeekday": [1],
        }],
    })]


def test_converts_realtime_plan_to_local_clock_and_weekdays(core, monkeypatch):
    from custom_components.chery_connect import time_conversion
    from custom_components.chery_connect.core import departure_schedule

    monkeypatch.setattr(time_conversion, "current_utc_offset_minutes", lambda: 60)
    local = departure_schedule.local_settings_from_realtime({
        "appointmentTravelSetVOS": [{
            "travelTime": 1410,
            "travelDate": [1],
        }],
    })

    assert local == (30, [2])


def test_builds_departure_entity_request_with_timezone_day_shift(core, monkeypatch):
    from types import SimpleNamespace

    from custom_components.chery_connect import time_conversion
    from custom_components.chery_connect.switch import Omoda9ScheduledDepartureSwitch

    monkeypatch.setattr(time_conversion, "current_utc_offset_minutes", lambda: 60)
    entity = Omoda9ScheduledDepartureSwitch.__new__(Omoda9ScheduledDepartureSwitch)
    entity.coordinator = SimpleNamespace(
        data={"realtime": None},
        departure_start_minutes=30,
        departure_weekdays={1},
        departure_weekdays_configured=True,
    )

    params = entity._build_plan(1)

    assert params == {
        "mainSwitcher": 1,
        "appointmentTravelAOS": [{
            "travelTime": 1410,
            "switcher": 1,
            "travelWeekday": [7],
        }],
    }


def test_retains_local_time_when_weekdays_come_from_vehicle(core, monkeypatch):
    from types import SimpleNamespace

    from custom_components.chery_connect import time_conversion
    from custom_components.chery_connect.switch import Omoda9ScheduledDepartureSwitch

    monkeypatch.setattr(time_conversion, "current_utc_offset_minutes", lambda: 0)
    entity = Omoda9ScheduledDepartureSwitch.__new__(Omoda9ScheduledDepartureSwitch)
    entity.coordinator = SimpleNamespace(
        data={"realtime": {
            "appointmentTravelSetVOS": [{
                "travelTime": 60,
                "travelDate": [1],
            }],
        }},
        departure_start_minutes=120,
        departure_weekdays=set(),
        departure_weekdays_configured=False,
    )

    params = entity._build_plan(1)

    assert params["appointmentTravelAOS"][0]["travelTime"] == 120
    assert params["appointmentTravelAOS"][0]["travelWeekday"] == [1]


def test_departure_entity_requires_time_and_weekdays(core):
    from types import SimpleNamespace

    from homeassistant.exceptions import HomeAssistantError

    from custom_components.chery_connect.switch import Omoda9ScheduledDepartureSwitch

    entity = Omoda9ScheduledDepartureSwitch.__new__(Omoda9ScheduledDepartureSwitch)
    entity.coordinator = SimpleNamespace(
        data={"realtime": None},
        departure_start_minutes=None,
        departure_weekdays=set(),
        departure_weekdays_configured=True,
    )

    with pytest.raises(HomeAssistantError, match="departure time"):
        entity._build_plan(1)
