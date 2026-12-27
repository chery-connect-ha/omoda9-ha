"""The snapshot the cloud serves after the car goes to sleep is not a reading.

Shortly after an Omoda 5 EV goes to sleep, the realtime endpoint stops returning the last real
data set and returns a reduced one: an older snapshot (odometer, tyres and plug state of a
previous stop) with the high-voltage values replaced by zeros. The two frames below are the
relevant fields of two consecutive responses recorded on 2026-12-25, three minutes apart: the
last real reading at 13:18 and the reduced snapshot at 13:21. Without the fix the odometer went
from 8049 back to 8027 km and the average consumption to 0, and stayed there for three hours.
"""
from __future__ import annotations

import pytest

from custom_components.chery_connect.coordinator import is_reduced_snapshot

# Last real reading before sleep: the selectors (`rangeUnit`, `tirePressureUnit`,
# `averageFuelUnit`) and `chargeState` are present, as in every full response.
_LAST_REAL_READING = {
    "odometer": "8049", "dumpEnergy": "73", "dynamicPureElectricRange": "268",
    "wltcPureElectricRange": "311", "totalVoltage": "378.3", "totalCurrent": "0.9",
    "avgHkPower": "16.9", "avgHkPowerMikwh": "3.6", "avgHkPowerUnit": 1,
    "chargeState": "0", "chargeGunState": "1", "chargingCutOffSOC": "100",
    "rangeUnit": 1, "tirePressureUnit": 1, "averageFuelUnit": 2,
    "lFrontTyreKpa": "273", "onlineStatus": "1", "vehicleSpeed": "0.0",
}

# Reduced snapshot after sleep: the selectors and `chargeState` are gone, the high-voltage
# values are zero, and odometer, tyres and plug state are those of the previous stop.
_REDUCED_SNAPSHOT = {
    "odometer": "8027", "dumpEnergy": "0", "dynamicPureElectricRange": "0",
    "wltcPureElectricRange": "0", "totalVoltage": "0.0", "totalCurrent": "0.0",
    "avgHkPower": "0.0", "chargeGunState": "0", "chargingCutOffSOC": "0",
    "remainChargeTime": "0", "lFrontTyreKpa": "259", "onlineStatus": "0",
    "vehicleSpeed": "0.0",
}


def _coordinator(hass, entry):
    """Return the coordinator of the running integration.

    Args:
        hass: The Home Assistant test instance.
        entry: The config entry the `integrazione_avviata` fixture set up.
    """
    from custom_components.chery_connect.const import DOMAIN
    return hass.data[DOMAIN][entry.entry_id]


async def _push_realtime(hass, coordinator, realtime_frame: dict) -> None:
    """Feed one realtime response to the coordinator, as the probe channel does.

    Args:
        hass: The Home Assistant test instance.
        coordinator: The coordinator returned by `_coordinator`.
        realtime_frame: Body of the realtime response (field name to raw value).
    """
    coordinator._on_probe_data(realtime_frame)
    await hass.async_block_till_done()


def _sensor_entity(hass, entity_id: str):
    """Return the sensor entity object, to set the value it restored at startup.

    Args:
        hass: The Home Assistant test instance.
        entity_id: Full entity id, for example `sensor.chery_connect_odometer`.
    """
    component = hass.data["entity_components"]["sensor"]
    return next(entity for entity in component.entities if entity.entity_id == entity_id)


def test_the_two_recorded_frames_are_told_apart():
    assert is_reduced_snapshot(_LAST_REAL_READING) is False
    assert is_reduced_snapshot(_REDUCED_SNAPSHOT) is True


@pytest.mark.parametrize(
    "realtime_frame",
    [
        # a partial frame with a real charge: the selectors are missing but it is a reading
        {"odometer": "4062", "dumpEnergy": "62"},
        # high voltage off on a full frame: the zero is a placeholder, the rest is current
        {"odometer": "4062", "dumpEnergy": "0", "rangeUnit": 1},
        # no battery level at all: nothing says it is the snapshot after sleep
        {"odometer": "4062"},
        {},
        None,
    ],
)
def test_the_shape_check_does_not_fire_on_other_frames(realtime_frame):
    """The risk of this protection is freezing every sensor on a model that sends less."""
    assert is_reduced_snapshot(realtime_frame) is False


async def test_sensors_keep_the_last_reading_through_the_reduced_snapshot(hass, integrazione_avviata):
    coordinator = _coordinator(hass, integrazione_avviata)

    await _push_realtime(hass, coordinator, _LAST_REAL_READING)
    await _push_realtime(hass, coordinator, _REDUCED_SNAPSHOT)

    assert hass.states.get("sensor.chery_connect_odometer").state == "8049.0"
    assert hass.states.get("sensor.chery_connect_average_energy_consumption").state == "16.9"
    assert hass.states.get("sensor.chery_connect_battery").state == "73.0"
    assert hass.states.get("sensor.chery_connect_electric_range").state == "268.0"


async def test_the_reduced_snapshot_does_not_unplug_the_car(hass, integrazione_avviata):
    """Its plug state is the one of a previous stop, and the polling interval depends on it."""
    coordinator = _coordinator(hass, integrazione_avviata)

    await _push_realtime(hass, coordinator, _LAST_REAL_READING)
    assert coordinator._is_plugged() is True

    await _push_realtime(hass, coordinator, _REDUCED_SNAPSHOT)
    assert coordinator._is_plugged() is True


async def test_the_reduced_snapshot_is_not_fresh_data(hass, integrazione_avviata):
    coordinator = _coordinator(hass, integrazione_avviata)

    await _push_realtime(hass, coordinator, _LAST_REAL_READING)
    data_timestamp = coordinator.data.get("car_data_ts")

    await _push_realtime(hass, coordinator, _REDUCED_SNAPSHOT)
    assert coordinator.data.get("car_data_ts") == data_timestamp


async def test_the_car_still_reads_as_offline(hass, integrazione_avviata):
    """The snapshot is kept as it came: that the car is asleep is the one true thing in it."""
    coordinator = _coordinator(hass, integrazione_avviata)

    await _push_realtime(hass, coordinator, _LAST_REAL_READING)
    await _push_realtime(hass, coordinator, _REDUCED_SNAPSHOT)

    assert coordinator.data["realtime"]["onlineStatus"] == "0"


async def test_the_odometer_never_goes_down(hass, integrazione_avviata):
    """A snapshot not recognised by shape (here: a full frame) still cannot lower the counter."""
    coordinator = _coordinator(hass, integrazione_avviata)

    await _push_realtime(hass, coordinator, _LAST_REAL_READING)
    await _push_realtime(hass, coordinator, {**_LAST_REAL_READING, "odometer": "8027"})
    assert hass.states.get("sensor.chery_connect_odometer").state == "8049.0"

    await _push_realtime(hass, coordinator, {**_LAST_REAL_READING, "odometer": "8070"})
    assert hass.states.get("sensor.chery_connect_odometer").state == "8070.0"


async def test_the_odometer_does_not_go_below_the_value_restored_at_startup(hass, integrazione_avviata):
    """Home Assistant restarted while the car sleeps: the first frame is the old snapshot."""
    coordinator = _coordinator(hass, integrazione_avviata)
    _sensor_entity(hass, "sensor.chery_connect_odometer")._restored = 8049.0

    await _push_realtime(hass, coordinator, {**_LAST_REAL_READING, "odometer": "8027"})
    assert hass.states.get("sensor.chery_connect_odometer").state == "8049.0"
