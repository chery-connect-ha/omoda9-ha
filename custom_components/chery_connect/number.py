"""Number: local configuration parameters, not direct vehicle commands.

These sliders send nothing to the vehicle by themselves. They store preferences
used by the other controls when a command is sent.
  - Climate duration (min): `times` for the climate entity's airControl command.
  - Scheduled charging duration (hours): used with the start-time entity when
    the scheduled-charging switch is turned on or off.

The scheduled-charging duration is synchronized from the first plan returned by
the cloud refresh button. A new cloud snapshot replaces the local value; manual
changes remain until another new snapshot arrives. RestoreNumber restores the
last value after a Home Assistant restart and writes it to the coordinator.
The climate duration range follows the vehicle's declared air-duration
capabilities when available; without that declaration it keeps the historic
5-30 minute range.
"""
from __future__ import annotations

import math

from homeassistant.components.number import (
    ENTITY_ID_FORMAT,
    NumberMode,
    RestoreNumber,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import Omoda9Entity
from .schedule_sync import cloud_charge_duration_hours

# (nome, suffix, attributo sul coordinator, min, max, step, default, unità, icona)
NUMBERS = [
    ("Omoda9 Durata clima", "clima_durata", "clima_duration",
     5, 30, 5, 15, UnitOfTime.MINUTES, "mdi:timer-cog"),
    # L'ORA di inizio è ora un'entità `time` (HH:MM, vedi time.py): più precisa del
    # vecchio cursore 0–23 perché l'auto accetta i minuti. Qui resta solo la DURATA.
    ("Omoda9 Ricarica · durata", "ricarica_durata_ore", "charge_duration_hours",
     1, 12, 1, 6, UnitOfTime.HOURS, "mdi:battery-clock"),
]


def _climate_duration_limits(durations: list[int]) -> tuple[float, float, float] | None:
    supported = sorted({duration for duration in durations if duration > 0})
    if not supported:
        return None
    differences = [right - left for left, right in zip(supported, supported[1:])]
    step = math.gcd(*differences) if differences else 1
    return float(supported[0]), float(supported[-1]), float(step)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    coord = hass.data[DOMAIN][entry.entry_id]
    add([Omoda9ConfigNumber(coord, *spec) for spec in NUMBERS])


class Omoda9ConfigNumber(Omoda9Entity, RestoreNumber):
    """Cursore di configurazione locale: scrive il proprio valore sul coordinator."""

    _attr_mode = NumberMode.BOX
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coord, name, suffix, attr, vmin, vmax, step, default, unit, icon) -> None:
        super().__init__(coord, name, suffix, entity_id_format=ENTITY_ID_FORMAT)
        self._attr = attr
        self._attr_native_min_value = vmin
        self._attr_native_max_value = vmax
        self._attr_native_step = step
        if attr == "clima_duration":
            limits = _climate_duration_limits(coord.air_durations())
            if limits is not None:
                (
                    self._attr_native_min_value,
                    self._attr_native_max_value,
                    self._attr_native_step,
                ) = limits
        self._attr_native_unit_of_measurement = unit
        self._attr_icon = icon
        self._value = float(default)
        self._cloud_schedule = None
        setattr(coord, attr, default)   # default subito disponibile ai consumatori

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_number_data()
        if last is not None and last.native_value is not None:
            self._value = float(last.native_value)
        self._push()
        self._sync_from_cloud_schedule()
        self.async_write_ha_state()

    def _sync_from_cloud_schedule(self) -> None:
        if self._attr != "charge_duration_hours":
            return
        schedule = self.coordinator.data.get("charge_schedule")
        if schedule is self._cloud_schedule:
            return
        self._cloud_schedule = schedule
        hours = cloud_charge_duration_hours(schedule)
        if hours is None:
            return
        self._value = float(hours)
        self._push()

    def _handle_coordinator_update(self) -> None:
        self._sync_from_cloud_schedule()
        super()._handle_coordinator_update()

    def _push(self) -> None:
        # Keep whole numbers as integers so command bodies do not contain "8.0"
        # where the app expects an integer.
        v = int(self._value) if float(self._value).is_integer() else self._value
        setattr(self.coordinator, self._attr, v)

    @property
    def native_value(self) -> float:
        return self._value

    async def async_set_native_value(self, value: float) -> None:
        self._value = float(value)
        self._push()
        self.async_write_ha_state()
