"""Cloud schedule values synchronize the local charge configuration entities."""
from __future__ import annotations

from datetime import time
from types import SimpleNamespace

import pytest


def _schedule(start: object = 1260, duration: object = 480) -> dict:
    return {
        "mainSwitch": 1,
        "chargeAppointPlans": [{
            "startTime": start,
            "timeConsuming": duration,
        }],
    }


def test_charge_duration_syncs_from_cloud_and_only_on_new_snapshot(core):
    from custom_components.chery_connect.number import Omoda9ConfigNumber

    coord = SimpleNamespace(data={"charge_schedule": _schedule()})
    entity = Omoda9ConfigNumber.__new__(Omoda9ConfigNumber)
    entity.coordinator = coord
    entity._attr = "charge_duration_hours"
    entity._value = 6.0
    entity._cloud_schedule = None

    entity._sync_from_cloud_schedule()
    assert entity._value == 8.0
    assert coord.charge_duration_hours == 8

    entity._value = 6.0
    entity._push()
    entity._sync_from_cloud_schedule()
    assert entity._value == 6.0
    assert coord.charge_duration_hours == 6

    coord.data["charge_schedule"] = _schedule(duration=540)
    entity._sync_from_cloud_schedule()
    assert entity._value == 9.0
    assert coord.charge_duration_hours == 9


def test_charge_schedule_does_not_overwrite_climate_duration(core):
    from custom_components.chery_connect.number import Omoda9ConfigNumber

    coord = SimpleNamespace(data={"charge_schedule": _schedule()})
    entity = Omoda9ConfigNumber.__new__(Omoda9ConfigNumber)
    entity.coordinator = coord
    entity._attr = "clima_duration"
    entity._value = 10.0
    entity._cloud_schedule = None
    coord.clima_duration = 10

    entity._sync_from_cloud_schedule()

    assert entity._value == 10.0
    assert coord.clima_duration == 10


@pytest.mark.parametrize("duration", [450, 780, "bad", None])
def test_invalid_cloud_duration_does_not_overwrite(core, duration):
    from custom_components.chery_connect.number import Omoda9ConfigNumber

    coord = SimpleNamespace(data={"charge_schedule": _schedule(duration=duration)})
    entity = Omoda9ConfigNumber.__new__(Omoda9ConfigNumber)
    entity.coordinator = coord
    entity._attr = "charge_duration_hours"
    entity._value = 6.0
    entity._cloud_schedule = None

    entity._sync_from_cloud_schedule()
    assert entity._value == 6.0
    assert not hasattr(coord, "charge_duration_hours")


def test_charge_start_syncs_local_time(core, monkeypatch):
    from custom_components.chery_connect import time_conversion
    from custom_components.chery_connect.time import Omoda9ConfigTime

    monkeypatch.setattr(time_conversion, "current_utc_offset_minutes", lambda: 60)
    coord = SimpleNamespace(data={"charge_schedule": _schedule(start=1260)})
    entity = Omoda9ConfigTime.__new__(Omoda9ConfigTime)
    entity.coordinator = coord
    entity._attr = "charge_start_minutes"
    entity._value = time(hour=8)
    entity._cloud_schedule = None

    entity._sync_from_cloud_schedule()
    assert entity._value == time(hour=22)
    assert coord.charge_start_minutes == 22 * 60


def test_charge_start_preserves_midnight(core):
    from custom_components.chery_connect.time import Omoda9ConfigTime

    coord = SimpleNamespace(data={"charge_schedule": _schedule(start=0)})
    entity = Omoda9ConfigTime.__new__(Omoda9ConfigTime)
    entity.coordinator = coord
    entity._attr = "charge_start_minutes"
    entity._value = time(hour=8)
    entity._cloud_schedule = None

    entity._sync_from_cloud_schedule()
    assert entity._value == time(hour=0)
    assert coord.charge_start_minutes == 0


@pytest.mark.parametrize("start", [-1, 1440, "bad", None])
def test_invalid_cloud_start_does_not_overwrite(core, start):
    from custom_components.chery_connect.time import Omoda9ConfigTime

    coord = SimpleNamespace(data={"charge_schedule": _schedule(start=start)})
    entity = Omoda9ConfigTime.__new__(Omoda9ConfigTime)
    entity.coordinator = coord
    entity._attr = "charge_start_minutes"
    entity._value = time(hour=8)
    entity._cloud_schedule = None

    entity._sync_from_cloud_schedule()
    assert entity._value == time(hour=8)
    assert not hasattr(coord, "charge_start_minutes")
