"""Time: local configuration times, not direct vehicle commands.

Like the configuration numbers, these entities send nothing to the vehicle by
themselves. They store a preference used by another control when a command is sent.
  - Scheduled charging start time: the local HH:MM from which charging begins.
    The scheduled-charging switch uses this value when building a plan.

The entities are `time` rather than 0–23 numbers because the selectors also support
minutes. Values are local; the integration converts the current Home Assistant UTC
offset when reading or sending a plan.

The vehicle's plan has no timezone. The integration uses the current local offset;
after a daylight-saving change, resend the plan to realign the local time.

The scheduled-charging start time is synchronized from the first plan returned by
the cloud refresh button. A new cloud snapshot replaces the local value; manual
changes remain until another new snapshot arrives. RestoreEntity restores the last
time after a Home Assistant restart and writes it to the coordinator.
"""
from __future__ import annotations

from datetime import time

from homeassistant.components.time import ENTITY_ID_FORMAT, TimeEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from .core.departure_schedule import local_settings_from_realtime
from .const import DOMAIN
from .entity import Omoda9Entity
from .schedule_sync import cloud_charge_start_minutes

# (nome, suffix, attributo-minuti sul coordinator, default HH, default MM, icona)
TIMES = [
    ("Omoda9 Ricarica · orario di inizio", "ricarica_orario_inizio",
     "charge_start_minutes", 8, 0, "mdi:clock-start"),
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    coord = hass.data[DOMAIN][entry.entry_id]
    add([
        *(Omoda9ConfigTime(coord, *spec) for spec in TIMES),
        Omoda9DepartureTime(coord),
    ])


class Omoda9ConfigTime(Omoda9Entity, TimeEntity, RestoreEntity):
    """Selettore orario di configurazione locale: pubblica i minuti-da-mezzanotte sul coordinator."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coord, name, suffix, attr, def_h, def_m, icon) -> None:
        super().__init__(coord, name, suffix, entity_id_format=ENTITY_ID_FORMAT)
        self._attr = attr
        self._attr_icon = icon
        self._value = time(hour=def_h, minute=def_m)
        self._cloud_schedule = None
        self._service_preferences = None
        setattr(coord, attr, def_h * 60 + def_m)   # default subito disponibile allo switch

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state not in (None, "", "unknown", "unavailable"):
            try:
                hh, mm, *_ = (int(p) for p in last.state.split(":"))
                self._value = time(hour=hh, minute=mm)
            except (ValueError, TypeError):
                pass
        self._push()
        self._sync_from_service_preferences()
        self._sync_from_cloud_schedule()
        self.async_write_ha_state()

    def _sync_from_service_preferences(self) -> None:
        if self._attr != "charge_start_minutes":
            return
        preferences = self.coordinator.data.get("charge_schedule_preferences")
        if preferences is self._service_preferences:
            return
        self._service_preferences = preferences
        if not isinstance(preferences, dict):
            return
        minutes = preferences.get("start_minutes")
        if not isinstance(minutes, int) or not 0 <= minutes < 1440:
            return
        self._value = time(hour=minutes // 60, minute=minutes % 60)
        self._push()

    def _sync_from_cloud_schedule(self) -> None:
        schedule = self.coordinator.data.get("charge_schedule")
        if schedule is self._cloud_schedule:
            return
        self._cloud_schedule = schedule
        minutes = cloud_charge_start_minutes(schedule)
        if minutes is None:
            return
        self._value = time(hour=minutes // 60, minute=minutes % 60)
        self._push()

    def _handle_coordinator_update(self) -> None:
        self._sync_from_service_preferences()
        self._sync_from_cloud_schedule()
        super()._handle_coordinator_update()

    def _push(self) -> None:
        setattr(self.coordinator, self._attr, self._value.hour * 60 + self._value.minute)

    @property
    def native_value(self) -> time:
        return self._value

    async def async_set_value(self, value: time) -> None:
        # Seconds are not needed; the vehicle works in minutes.
        self._value = value.replace(second=0, microsecond=0)
        self._push()
        self.async_write_ha_state()


class Omoda9DepartureTime(Omoda9Entity, TimeEntity, RestoreEntity):
    """Local departure time preference, synchronized from realtime vehicle plans."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:clock-time-four-outline"

    def __init__(self, coord) -> None:
        super().__init__(
            coord,
            "Chery Connect Departure time",
            "departure_time",
            object_id="chery_connect_departure_time",
            entity_id_format=ENTITY_ID_FORMAT,
            translation_key="departure_start_time",
        )
        self._value: time | None = None
        self._realtime_snapshot = None

    @property
    def native_value(self) -> time | None:
        return self._value

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state not in ("", "unknown", "unavailable"):
            try:
                self._value = time.fromisoformat(last.state)
            except ValueError:
                pass
        self._push()
        self._sync_from_realtime()
        self.async_write_ha_state()

    async def async_set_value(self, value: time) -> None:
        self._value = value.replace(second=0, microsecond=0)
        self._push()
        self.async_write_ha_state()

    def _push(self) -> None:
        self.coordinator.departure_start_minutes = (
            None if self._value is None else self._value.hour * 60 + self._value.minute
        )

    def _sync_from_realtime(self) -> None:
        realtime = self.coordinator.data.get("realtime")
        if realtime is self._realtime_snapshot:
            return
        self._realtime_snapshot = realtime
        settings = local_settings_from_realtime(realtime)
        if settings is None:
            return
        minutes, _ = settings
        self._value = time(hour=minutes // 60, minute=minutes % 60)
        self._push()

    def _handle_coordinator_update(self) -> None:
        self._sync_from_realtime()
        super()._handle_coordinator_update()
