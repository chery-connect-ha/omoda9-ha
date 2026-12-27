"""Buttons for car commands, wake/probe actions, and explicit schedule refresh."""
from __future__ import annotations

import logging

from homeassistant.components.button import ENTITY_ID_FORMAT, ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import COMMANDS_AS_RICH_ENTITY, DOMAIN
from .entity import Omoda9Entity
from .naming import ID_PREFIX

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    coord = hass.data[DOMAIN][entry.entry_id]
    from .core import commands as CMD

    ents: list[ButtonEntity] = []
    for key, spec in CMD.COMMANDS:
        # i comandi che ora hanno un lock/switch/cover dedicato NON diventano pulsanti
        if key in COMMANDS_AS_RICH_ENTITY or spec.get("service_only"):
            continue
        ents.append(Omoda9CommandButton(coord, key, spec))
    ents.append(Omoda9ActionButton(coord, "Omoda9 Sveglia auto", "wake", coord.async_wake))
    ents.append(Omoda9ActionButton(coord, "Omoda9 Aggiorna posizione", "refresh_pos", coord.async_probe))
    ents.append(Omoda9ActionButton(
        coord, "Omoda9 Refresh charge schedule", "refresh_charge_schedule",
        coord.async_refresh_charge_schedule, translation_key="refresh_charge_schedule",
        object_id=f"{ID_PREFIX}_refresh_charge_schedule"))
    # Aggiorna stato completo: forza odometro/batteria/tensione REALI accendendo brevemente il
    # clima (unico modo per accendere l'alta tensione, da cui dipendono i dati freschi).
    ents.append(Omoda9ActionButton(coord, "Omoda9 Aggiorna stato completo", "refresh_full",
                                    coord.async_refresh_full_status))
    # recupero sessione: azioni "di servizio" → categoria diagnostica (fuori dai controlli)
    ents.append(Omoda9ActionButton(coord, "Omoda9 Richiedi codice OTP", "otp_request",
                                    coord.async_request_otp, category=EntityCategory.DIAGNOSTIC))
    ents.append(Omoda9ActionButton(coord, "Omoda9 Conferma OTP", "otp_confirm",
                                    coord.async_confirm_otp, category=EntityCategory.DIAGNOSTIC))
    ents.append(RetryRefusedFunctionsButton(coord))
    add(ents)


class Omoda9CommandButton(Omoda9Entity, ButtonEntity):
    """Un pulsante per comando del catalogo. Il tap = consenso esplicito all'attuazione."""

    def __init__(self, coord, key: str, spec: dict) -> None:
        # entity_id = button.omoda9_<key> (come il bridge), NON derivato dal nome lungo.
        super().__init__(coord, f"Omoda9 {spec['name']}", f"cmd_{key}",
                         object_id=f"omoda9_{key}", entity_id_format=ENTITY_ID_FORMAT)
        self._key = key
        self._refusal_command_keys = (key,)
        if spec.get("icon"):
            self._attr_icon = spec["icon"]

    async def async_press(self) -> None:
        # [LOW] l'esito (anche di errore) è già pubblicato nei sensori diagnostici
        # (cmd_status) dal coordinator: qui logghiamo senza propagare un'eccezione grezza.
        try:
            await self.coordinator.async_send_command(self._key)
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Omoda9: command '%s' failed", self._key)


class RetryRefusedFunctionsButton(Omoda9Entity, ButtonEntity):
    """Forgets the remembered refusals, so the refused controls can be tried again.

    It exists because a refusal is otherwise believed for 90 days or until the integration is
    updated, and an owner whose permissions have just changed has no other way to say so.
    Pressing it sends nothing to the car.
    """

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:shield-refresh"

    def __init__(self, coord) -> None:
        """Create the button.

        Args:
            coord: The coordinator of the vehicle whose refusals the button forgets.
        """
        super().__init__(coord, "Omoda9 Retry functions not authorised", "retry_refused_functions",
                         object_id=f"{ID_PREFIX}_retry_functions_not_authorised", entity_id_format=ENTITY_ID_FORMAT,
                         translation_key="retry_functions_not_authorised")

    async def async_press(self) -> None:
        """Forget the refusals; the controls come back and the next press of each is a real attempt."""
        await self.coordinator.async_retry_refused_functions()


class Omoda9ActionButton(Omoda9Entity, ButtonEntity):
    """Button for a coordinator action such as wake, probe, or schedule refresh."""

    _ICONS = {
        "wake": "mdi:car-connected",
        "refresh_pos": "mdi:crosshairs-gps",
        "refresh_charge_schedule": "mdi:calendar-refresh",
        "refresh_full": "mdi:car-info",
        "otp_request": "mdi:email-fast",
        "otp_confirm": "mdi:check-decagram",
    }

    def __init__(
        self, coord, name: str, suffix: str, action, category=None,
        translation_key: str | None = None,
        object_id: str | None = None,
    ) -> None:
        super().__init__(coord, name, suffix, object_id=object_id,
                         entity_id_format=ENTITY_ID_FORMAT,
                         translation_key=translation_key)
        self._action = action
        self._suffix = suffix
        self._attr_icon = self._ICONS.get(suffix, "mdi:gesture-tap-button")
        # Il codice arriva via SMS se l'account è registrato con un numero: mostrare comunque
        # una busta significherebbe promettere una mail che non arriverà mai.
        if suffix == "otp_request" and (getattr(coord, "phone", "") or ""):
            self._attr_icon = "mdi:message-text-fast"
        if category is not None:
            self._attr_entity_category = category

    async def async_press(self) -> None:
        # Le azioni esistenti riportano l'esito nei sensori diagnostici; il refresh
        # dell'orario invece propaga un errore leggibile, senza nascondere il fallimento.
        try:
            await self._action()
        except Exception as err:  # noqa: BLE001
            _LOGGER.exception("Omoda9: action '%s' failed", self._raw_name)
            if self._suffix == "refresh_charge_schedule":
                raise HomeAssistantError(
                    "Could not read the scheduled charging plan; check the integration log."
                ) from err
