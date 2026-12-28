"""A command the manufacturer refuses is remembered, and its controls become unavailable.

On an Omoda 5 EV rear defrost and start charging answer A00084 ("not authorised") every time,
and the official app does not offer them. A script that turns on seat, steering wheel,
windshield, rear defrost and climate in a row failed on the rear defrost at every launch. Once
the refusal is remembered the switch is unavailable, and Home Assistant skips an unavailable
entity in a service call instead of failing on it.
"""
from __future__ import annotations

import pytest

from custom_components.chery_connect.refusals import REFUSAL_TTL_S, RefusalMemory

REAR_DEFROST_SWITCH = "switch.chery_connect_rear_window_heating"
REAR_DEFROST_COMMAND = "defrost_lunotto"
CHARGING_SWITCH = "switch.chery_connect_charging"
DRIVER_SEAT_SWITCH = "switch.chery_connect_driver_seat_heating"
PERMISSIONS_SENSOR = "sensor.chery_connect_functions_not_authorised"
RETRY_BUTTON = "button.chery_connect_retry_functions_not_authorised"

# The permission list of the owner's Omoda 5 EV, for the entries these tests touch: rear defrost
# (232, and its two other routes 20411 and 20910) and start charging (220) denied, climate (204)
# and the rest allowed. A refusal counts only while a list like this is known, so the tests that
# expect one to be remembered set it.
OWNER_CAR_PERMISSIONS = {232: 0, 2321: 0, 20411: 0, 20910: 0, 220: 0, 2201: 0, 204: 1, 215: 1, 2151: 1}

# An arbitrary instant (Unix seconds) the unit tests measure the 90 days from.
_REFUSED_AT_S = 1_800_000_000.0


def _coordinator(hass, entry):
    """Return the coordinator of the running integration.

    Args:
        hass: The Home Assistant test instance.
        entry: The config entry the `integrazione_avviata` fixture set up.
    """
    from custom_components.chery_connect.const import DOMAIN
    return hass.data[DOMAIN][entry.entry_id]


def _button_entity_id(hass, coordinator, command_key: str) -> str:
    """Return the entity id of the catalogue button that sends one command.

    Args:
        hass: The Home Assistant test instance.
        coordinator: The coordinator returned by `_coordinator`.
        command_key: Key of the command in the catalogue.
    """
    from homeassistant.helpers import entity_registry

    from custom_components.chery_connect.const import DOMAIN
    return entity_registry.async_get(hass).async_get_entity_id("button", DOMAIN, f"{coordinator.vin}_cmd_{command_key}")


def test_a_refusal_is_believed_for_ninety_days():
    memory = RefusalMemory("2.0.0")
    memory.remember(REAR_DEFROST_COMMAND, _REFUSED_AT_S)

    assert memory.is_refused(REAR_DEFROST_COMMAND, _REFUSED_AT_S + 1)
    assert memory.is_refused(REAR_DEFROST_COMMAND, _REFUSED_AT_S + REFUSAL_TTL_S - 1)
    assert not memory.is_refused(REAR_DEFROST_COMMAND, _REFUSED_AT_S + REFUSAL_TTL_S)
    assert REFUSAL_TTL_S == 90 * 24 * 3600


def test_a_refusal_survives_an_update_of_the_integration():
    """An owner who updates often must not meet the same refusal again after every update."""
    saved = RefusalMemory("2.0.0")
    saved.remember(REAR_DEFROST_COMMAND, _REFUSED_AT_S)

    assert RefusalMemory("2.0.1", saved.as_dict()).is_refused(REAR_DEFROST_COMMAND, _REFUSED_AT_S + 1)


def test_not_knowing_never_disables_a_function():
    memory = RefusalMemory("2.0.0", {"broken": "not a record", "also_broken": {"version": "2.0.0"}})

    assert memory.records == {}
    assert not memory.is_refused(REAR_DEFROST_COMMAND, _REFUSED_AT_S)
    assert memory.forget(REAR_DEFROST_COMMAND) is False


async def test_a_not_authorised_command_makes_its_switch_unavailable(hass, integrazione_avviata, cloud):
    coordinator = _coordinator(hass, integrazione_avviata)
    coordinator.ctx.permessi = dict(OWNER_CAR_PERMISSIONS)
    assert hass.states.get(REAR_DEFROST_SWITCH).state != "unavailable"
    cloud.on("/asc/vehicleControl/", code="A00084")

    with pytest.raises(Exception):
        await coordinator.async_send_command(REAR_DEFROST_COMMAND)
    await hass.async_block_till_done()

    assert coordinator.is_command_refused(REAR_DEFROST_COMMAND)
    assert hass.states.get(REAR_DEFROST_SWITCH).state == "unavailable"


async def test_a_not_authorised_command_makes_its_button_unavailable(hass, integrazione_avviata, cloud):
    """Commands without a switch of their own are sent by a catalogue button."""
    coordinator = _coordinator(hass, integrazione_avviata)
    coordinator.ctx.permessi = dict(OWNER_CAR_PERMISSIONS)
    button = _button_entity_id(hass, coordinator, "trova_auto")
    assert hass.states.get(button).state != "unavailable"
    cloud.on("/asc/vehicleControl/", code="A00084")

    with pytest.raises(Exception):
        await coordinator.async_send_command("trova_auto")
    await hass.async_block_till_done()

    assert hass.states.get(button).state == "unavailable"


async def test_the_next_launch_does_not_send_the_refused_command(hass, integrazione_avviata, cloud):
    """The owner's case: the second launch of the same script must not ask again."""
    coordinator = _coordinator(hass, integrazione_avviata)
    coordinator.ctx.permessi = dict(OWNER_CAR_PERMISSIONS)
    cloud.on("/asc/vehicleControl/", code="A00084")
    with pytest.raises(Exception):
        await coordinator.async_send_command(REAR_DEFROST_COMMAND)
    await hass.async_block_till_done()

    sent: list[str] = []
    original_send = coordinator.async_send_command

    async def _recording_send(command_key, params=None):
        sent.append(command_key)
        return await original_send(command_key, params)

    coordinator.async_send_command = _recording_send
    await hass.services.async_call("switch", "turn_on", {"entity_id": REAR_DEFROST_SWITCH}, blocking=True)

    assert sent == []


async def test_another_refusal_is_not_remembered(hass, integrazione_avviata):
    """Busy, asleep, PIN: they are about the moment, not about the car."""
    from custom_components.chery_connect.core.commands import CommandError

    coordinator = _coordinator(hass, integrazione_avviata)

    async def _refused_as_malformed(command_key, params):
        raise CommandError("request refused as malformed", code="A00757", reason="config")

    coordinator._send_retrying_busy = _refused_as_malformed

    with pytest.raises(Exception):
        await coordinator.async_send_command(REAR_DEFROST_COMMAND)
    await hass.async_block_till_done()

    assert not coordinator.is_command_refused(REAR_DEFROST_COMMAND)
    assert hass.states.get(REAR_DEFROST_SWITCH).state != "unavailable"


async def test_a_refusal_with_parameters_is_not_remembered(hass, integrazione_avviata, cloud):
    """With parameters the refusal can be about the values, not about the function."""
    coordinator = _coordinator(hass, integrazione_avviata)
    cloud.on("/asc/vehicleControl/", code="A00084")

    with pytest.raises(Exception):
        await coordinator.async_send_command("clima_on", {"times": "15"})
    await hass.async_block_till_done()

    assert not coordinator.is_command_refused("clima_on")


async def test_the_refusal_survives_a_restart(hass, integrazione_avviata, cloud):
    coordinator = _coordinator(hass, integrazione_avviata)
    coordinator.ctx.permessi = dict(OWNER_CAR_PERMISSIONS)
    cloud.on("/asc/vehicleControl/", code="A00084")
    with pytest.raises(Exception):
        await coordinator.async_send_command(REAR_DEFROST_COMMAND)
    await coordinator._refusal_store.async_save(coordinator.refusals.as_dict())

    await hass.config_entries.async_reload(integrazione_avviata.entry_id)
    await hass.async_block_till_done()

    assert _coordinator(hass, integrazione_avviata).is_command_refused(REAR_DEFROST_COMMAND)
    assert hass.states.get(REAR_DEFROST_SWITCH).state == "unavailable"


async def test_the_sensor_lists_what_is_refused_and_what_is_allowed(hass, integrazione_avviata, cloud):
    coordinator = _coordinator(hass, integrazione_avviata)
    assert hass.states.get(PERMISSIONS_SENSOR).state == "0"

    # the permission list of the owner's car, for the entries that matter here:
    # rear defrost (232) and start charging (220) denied, climate (204) allowed
    coordinator.ctx.permessi = dict(OWNER_CAR_PERMISSIONS)
    cloud.on("/asc/vehicleControl/", code="A00084")
    with pytest.raises(Exception):
        await coordinator.async_send_command(REAR_DEFROST_COMMAND)
    await hass.async_block_till_done()

    state = hass.states.get(PERMISSIONS_SENSOR)
    assert len(state.attributes["refused_by_the_car"]) == 1
    assert set(state.attributes["retried_after"]) == set(state.attributes["refused_by_the_car"])
    assert len(state.attributes["denied_by_the_permission_list"]) >= 1
    assert len(state.attributes["authorised"]) >= 1
    assert state.attributes["not_known_yet"] == []
    assert int(state.state) == 1 + len(state.attributes["denied_by_the_permission_list"])


def test_forgetting_everything_empties_the_memory():
    memory = RefusalMemory("2.0.0")
    memory.remember("defrost_lunotto", _REFUSED_AT_S)
    memory.remember("ricarica_start", _REFUSED_AT_S)

    assert memory.forget_all() == 2
    assert not memory.is_refused("defrost_lunotto", _REFUSED_AT_S + 60)
    assert memory.forget_all() == 0


async def test_the_retry_button_makes_the_refused_control_available_and_sends_nothing(hass, integrazione_avviata, cloud):
    coordinator = _coordinator(hass, integrazione_avviata)
    coordinator.ctx.permessi = dict(OWNER_CAR_PERMISSIONS)
    cloud.on("/asc/vehicleControl/", code="A00084")
    with pytest.raises(Exception):
        await coordinator.async_send_command(REAR_DEFROST_COMMAND)
    await hass.async_block_till_done()
    assert hass.states.get(REAR_DEFROST_SWITCH).state == "unavailable"
    sent: list[str] = []

    async def _recording_send(command_key, params=None):
        sent.append(command_key)

    coordinator.async_send_command = _recording_send

    await hass.services.async_call("button", "press", {"entity_id": RETRY_BUTTON}, blocking=True)
    await hass.async_block_till_done()

    assert not coordinator.is_command_refused(REAR_DEFROST_COMMAND)
    assert hass.states.get(REAR_DEFROST_SWITCH).state != "unavailable"
    assert sent == []


async def test_a_refusal_is_not_remembered_while_the_permission_list_is_not_known(hass, integrazione_avviata, cloud):
    """Measured on 2026-12-04: with the list read empty a macro goes out whole and is refused whole."""
    coordinator = _coordinator(hass, integrazione_avviata)
    coordinator.ctx.permessi = {}
    cloud.on("/asc/vehicleControl/", code="A00084")

    with pytest.raises(Exception):
        await coordinator.async_send_command(REAR_DEFROST_COMMAND)
    await hass.async_block_till_done()

    assert not coordinator.is_command_refused(REAR_DEFROST_COMMAND)
    assert hass.states.get(REAR_DEFROST_SWITCH).state != "unavailable"


async def _learn_the_permission_list(hass, coordinator):
    """Make the coordinator know the owner's permission list, as after the first command.

    Args:
        hass: The Home Assistant test instance.
        coordinator: The coordinator of the running integration.
    """
    coordinator.ctx.permessi = dict(OWNER_CAR_PERMISSIONS)
    coordinator.async_update_listeners()
    await hass.async_block_till_done()


async def test_what_the_permission_list_denies_is_unavailable_without_sending_anything(hass, integrazione_avviata, cloud):
    coordinator = _coordinator(hass, integrazione_avviata)
    assert hass.states.get(REAR_DEFROST_SWITCH).state != "unavailable"

    await _learn_the_permission_list(hass, coordinator)

    assert hass.states.get(REAR_DEFROST_SWITCH).state == "unavailable"
    assert hass.states.get(CHARGING_SWITCH).state == "unavailable"
    assert hass.states.get(DRIVER_SEAT_SWITCH).state != "unavailable"
    assert not coordinator.is_command_refused(REAR_DEFROST_COMMAND)


async def test_the_permission_list_is_saved_and_blocks_from_the_start_of_the_next_run(hass, integrazione_avviata, cloud):
    coordinator = _coordinator(hass, integrazione_avviata)
    coordinator.ctx.permessi = dict(OWNER_CAR_PERMISSIONS)
    await coordinator.async_send_command("clima_on")
    await coordinator._refusal_store.async_save(coordinator._stored_state())

    await hass.config_entries.async_reload(integrazione_avviata.entry_id)
    await hass.async_block_till_done()

    restarted = _coordinator(hass, integrazione_avviata)
    assert restarted.ctx.permessi is None
    assert restarted.known_permissions == OWNER_CAR_PERMISSIONS
    assert hass.states.get(REAR_DEFROST_SWITCH).state == "unavailable"


async def test_the_retry_button_opens_what_the_list_denies_and_a_new_refusal_closes_it(hass, integrazione_avviata, cloud):
    coordinator = _coordinator(hass, integrazione_avviata)
    await _learn_the_permission_list(hass, coordinator)

    await hass.services.async_call("button", "press", {"entity_id": RETRY_BUTTON}, blocking=True)
    await hass.async_block_till_done()
    assert hass.states.get(REAR_DEFROST_SWITCH).state != "unavailable"

    cloud.on("/asc/vehicleControl/", code="A00084")
    with pytest.raises(Exception):
        await coordinator.async_send_command(REAR_DEFROST_COMMAND)
    await hass.async_block_till_done()

    assert coordinator.is_command_refused(REAR_DEFROST_COMMAND)
    assert hass.states.get(REAR_DEFROST_SWITCH).state == "unavailable"


async def test_a_command_the_car_accepts_in_spite_of_the_list_is_never_blocked_again(hass, integrazione_avviata, cloud):
    coordinator = _coordinator(hass, integrazione_avviata)
    await _learn_the_permission_list(hass, coordinator)
    await hass.services.async_call("button", "press", {"entity_id": RETRY_BUTTON}, blocking=True)

    await coordinator.async_send_command(REAR_DEFROST_COMMAND)
    await coordinator._refusal_store.async_save(coordinator._stored_state())
    await hass.config_entries.async_reload(integrazione_avviata.entry_id)
    await hass.async_block_till_done()

    restarted = _coordinator(hass, integrazione_avviata)
    assert restarted.is_command_denied(REAR_DEFROST_COMMAND)
    assert not restarted.is_command_blocked(REAR_DEFROST_COMMAND)
    assert hass.states.get(REAR_DEFROST_SWITCH).state != "unavailable"


async def test_the_records_saved_by_the_first_format_are_still_read(hass, integrazione_avviata, cloud):
    """The first format on disk was the refusal records alone, keyed by command."""
    coordinator = _coordinator(hass, integrazione_avviata)
    await coordinator._refusal_store.async_save({REAR_DEFROST_COMMAND: {"at": 4_000_000_000.0, "version": "2.0.0-beta.5"}})

    await coordinator.async_load_refusals()

    assert set(coordinator.refusals.records) == {REAR_DEFROST_COMMAND}
    assert coordinator.known_permissions == {}
