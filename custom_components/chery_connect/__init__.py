"""Custom component Omoda 9 / Jaecoo — bootstrap.

Sostituisce il bridge standalone (`ha_bridge.py`): la logica MQTT/REST vive in
`coordinator.py`, le entità sono native (niente più MQTT Discovery). Il "cuore di
protocollo" (auth, firma, comandi, sonda) è riusato da `core/` senza riscrivere
la logica già verificata sul campo.

⚠️ SCAFFOLD in costruzione: il config flow (OTP) è attivo; coordinator e platform
entità sono in via di completamento (vedi SHARING_TODO.md → roadmap component).
"""
from __future__ import annotations

import hashlib
import logging
import os

from homeassistant.config_entries import ConfigEntry, ConfigEntryState
from homeassistant.core import HomeAssistant, SupportsResponse
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
import voluptuous as vol

from .const import DOMAIN, PLATFORMS

_LOGGER = logging.getLogger(__name__)

# Custom Lovelace card: static-served from this package and auto-loaded on the frontend so it
# appears in the card picker without the user adding a dashboard resource by hand. Il percorso
# URL è legato al DOMINIO (`/chery_connect_card`), non al marchio: così non collide con la card di
# un'altra integrazione della piattaforma (es. `omoda_jaecoo`) installata sulla stessa macchina.
# L'elemento invece è `chery-card` (marchio), distinto da `omoda-card`.
_CARD_PATH = f"/{DOMAIN}_card"
_TRANSLATIONS_CARD_URL = f"{_CARD_PATH}/card-translations.js"
_CARD_URL = f"{_CARD_PATH}/chery-card.js"
_TEMPERATURE_CARD_URL = f"{_CARD_PATH}/omoda-temperature-card.js"
_TYRE_CARD_URL = f"{_CARD_PATH}/omoda-tyre-card.js"
_VEHICLE_STATUS_CARD_URL = f"{_CARD_PATH}/omoda-vehicle-status-card.js"


def _card_fingerprint(path: str) -> str:
    with open(path, "rb") as card_file:
        return hashlib.sha256(card_file.read()).hexdigest()[:12]


async def _async_register_card(hass: HomeAssistant) -> None:
    """Serve e auto-carica la card Lovelace, UNA volta per istanza di Home Assistant.

    Guardato con `hass.data[f"{DOMAIN}_card"]` perché con due veicoli configurati
    `async_setup_entry` gira due volte, e registrare lo stesso static path / URL JS due volte
    fa rumore (o errore). Se il frontend non è caricato (headless) la card resta comunque
    usabile aggiungendo la risorsa a mano — quindi il fallimento non deve rompere il setup."""
    if getattr(hass, "http", None) is None or hass.data.get(f"{DOMAIN}_card"):
        return
    from homeassistant.components.http import StaticPathConfig

    lovelace_dir = os.path.join(os.path.dirname(__file__), "lovelace")
    await hass.http.async_register_static_paths(
        [StaticPathConfig(_CARD_PATH, lovelace_dir, False)]
    )
    try:
        from homeassistant.components.frontend import add_extra_js_url
        from homeassistant.loader import async_get_integration

        # Fingerprint each script so its URL changes whenever its contents change,
        # including changes made without an integration version bump.
        try:
            version = (await async_get_integration(hass, DOMAIN)).version
        except Exception:  # noqa: BLE001
            version = ""
        try:
            card_fingerprint = await hass.async_add_executor_job(
                _card_fingerprint, os.path.join(lovelace_dir, "chery-card.js"))
        except OSError as err:
            _LOGGER.warning("Unable to fingerprint the Chery card: %s", err)
            card_fingerprint = ""
        try:
            translations_fingerprint = await hass.async_add_executor_job(
                _card_fingerprint, os.path.join(lovelace_dir, "card-translations.js"))
        except OSError as err:
            _LOGGER.warning("Unable to fingerprint the card translations: %s", err)
            translations_fingerprint = ""
        try:
            fingerprint = await hass.async_add_executor_job(
                _card_fingerprint, os.path.join(lovelace_dir, "omoda-temperature-card.js"))
        except OSError as err:
            _LOGGER.warning("Unable to fingerprint the OMODA temperature card: %s", err)
            fingerprint = ""
        try:
            tyre_fingerprint = await hass.async_add_executor_job(
                _card_fingerprint, os.path.join(lovelace_dir, "omoda-tyre-card.js"))
        except OSError as err:
            _LOGGER.warning("Unable to fingerprint the OMODA tyre card: %s", err)
            tyre_fingerprint = ""
        try:
            vehicle_status_fingerprint = await hass.async_add_executor_job(
                _card_fingerprint, os.path.join(lovelace_dir, "omoda-vehicle-status-card.js"))
        except OSError as err:
            _LOGGER.warning("Unable to fingerprint the OMODA vehicle status card: %s", err)
            vehicle_status_fingerprint = ""
        translations_url = _TRANSLATIONS_CARD_URL
        query = []
        if version:
            query.append(f"v={version}")
        if translations_fingerprint:
            query.append(f"sha={translations_fingerprint}")
        if query:
            translations_url += "?" + "&".join(query)
        card_url = _CARD_URL
        query = []
        if version:
            query.append(f"v={version}")
        if card_fingerprint:
            query.append(f"sha={card_fingerprint}")
        if query:
            card_url += "?" + "&".join(query)
        temperature_url = _TEMPERATURE_CARD_URL
        query = []
        if version:
            query.append(f"v={version}")
        if fingerprint:
            query.append(f"sha={fingerprint}")
        if query:
            temperature_url += "?" + "&".join(query)
        tyre_url = _TYRE_CARD_URL
        query = []
        if version:
            query.append(f"v={version}")
        if tyre_fingerprint:
            query.append(f"sha={tyre_fingerprint}")
        if query:
            tyre_url += "?" + "&".join(query)
        vehicle_status_url = _VEHICLE_STATUS_CARD_URL
        query = []
        if version:
            query.append(f"v={version}")
        if vehicle_status_fingerprint:
            query.append(f"sha={vehicle_status_fingerprint}")
        if query:
            vehicle_status_url += "?" + "&".join(query)
        versioned_urls = (
            translations_url,
            card_url,
            temperature_url,
            tyre_url,
            vehicle_status_url,
        )
        for url in versioned_urls:
            add_extra_js_url(hass, url)
    except Exception:  # noqa: BLE001 — frontend non caricato (headless) → card usabile a mano
        pass
    hass.data[f"{DOMAIN}_card"] = True

# P2-2: il "cuore di protocollo" è ora il sotto-pacchetto `.core`, importato normalmente
# (`from .core import commands`). Sono spariti — e con loro un'intera classe di problemi:
#
#   * `sys.path.insert(core/)`: inquinava il path dell'intero processo Home Assistant,
#     esponendo nomi generici (`commands`, `session`, `wake`) alle collisioni con altre
#     integrazioni;
#   * la cancellazione del `__pycache__` a ogni import e il ricaricamento da disco a ogni
#     setup: servivano solo perché i nomi nudi rendevano ambiguo QUALE modulo si stesse
#     caricando. Con gli import di pacchetto è Python a garantirlo, e l'aggiornamento
#     HACS invalida la cache da sé (i .pyc sono indicizzati per percorso completo).
#
# Effetto collaterale utile: i logger dei moduli core/ ora rispondono a `manifest.loggers`.


async def _async_register_adoption_service(hass: HomeAssistant) -> None:
    """Registra il servizio di adozione delle entita' della linea `omoda_jaecoo`.

    E' un SERVIZIO e non un passo automatico del setup, di proposito. Un'integrazione che
    si prende le entita' di un'altra senza che nessuno l'abbia chiesto e' inaccettabile
    anche quando ha ragione, e questa gira su un'API che nessuna delle 1401 integrazioni di
    serie usa. Lo deve chiedere una persona, sapendo cosa comporta.
    """
    from .legacy import LEGACY_DOMAIN, adotta, recupera_storico

    if hass.services.has_service(DOMAIN, "adopt_legacy_entities"):
        return

    async def _esegui(call) -> None:
        dry = call.data.get("dry_run", True)
        # L'integrazione vecchia deve essere SCARICATA: Home Assistant rifiuta di spostare
        # un'entita' gia' montata ("Only entities that haven't been loaded can be migrated").
        # Meglio dirlo prima che fallire cinquanta volte di fila.
        caricate = [e for e in hass.config_entries.async_entries(LEGACY_DOMAIN)
                    if e.state == ConfigEntryState.LOADED]
        if caricate:
            raise HomeAssistantError(
                f"L'integrazione {LEGACY_DOMAIN} e' ancora attiva. Disattivala "
                "(Impostazioni, Dispositivi e servizi, menu della vecchia, Disattiva), "
                "poi rilancia questo servizio.")

        for entry in hass.config_entries.async_entries(DOMAIN):
            rapporto = await hass.async_add_executor_job(adotta, hass, entry, dry)
            _LOGGER.warning(
                "Omoda9 adoption%s: %d adopted, %d replaced, %d not movable, %d skipped",
                " (dry run)" if dry else "",
                len(rapporto["adottate"]), rapporto["sostituite"],
                len(rapporto["non_migrabili"]), len(rapporto["saltate"]))
            for vecchio, motivo in rapporto["non_migrabili"]:
                _LOGGER.warning("Omoda9 adoption: %s not movable - %s", vecchio, motivo)
            for vecchio, motivo in rapporto["saltate"]:
                _LOGGER.warning("Omoda9 adoption: %s skipped - %s", vecchio, motivo)

    hass.services.async_register(DOMAIN, "adopt_legacy_entities", _esegui)

    async def _recupera(call) -> None:
        """Il caso di chi ha gia' disinstallato la vecchia: le entita' non ci sono piu', i
        dati si'. Non serve che l'integrazione vecchia esista, ne' che sia spenta."""
        dry = call.data.get("dry_run", True)
        for entry in hass.config_entries.async_entries(DOMAIN):
            r = await recupera_storico(hass, entry, dry_run=dry)
            _LOGGER.warning(
                "Omoda9 history recovery%s: %d statistics series, %d state histories, "
                "%d not movable, %d skipped",
                " (dry run)" if dry else "",
                len(r["statistiche"]), len(r["cronologia"]),
                len(r["non_migrabili"]), len(r["saltate"]))
            for vecchio, nuovo in r["statistiche"]:
                _LOGGER.warning("Omoda9 history recovery: statistics %s -> %s", vecchio, nuovo)
            for vecchio, motivo in r["non_migrabili"] + r["saltate"]:
                _LOGGER.warning("Omoda9 history recovery: %s not recovered - %s", vecchio, motivo)

    hass.services.async_register(DOMAIN, "recover_legacy_history", _recupera)


async def _async_register_departure_service(hass: HomeAssistant) -> None:
    """Register a device-targeted service for scheduled-departure writes."""
    if hass.services.has_service(DOMAIN, "set_departure_schedule"):
        return

    from homeassistant.helpers import config_validation as cv
    schema = vol.Schema({
        vol.Required("device_id"): cv.string,
        vol.Required("main_switcher"): vol.Any(bool, int, str),
        vol.Required("travel_time"): cv.time,
        vol.Required("switcher"): vol.Any(bool, int, str),
        vol.Required("travel_weekday"): vol.All(cv.ensure_list, [vol.Any(int, str)]),
    })

    async def _set_departure(call) -> dict:
        from .core import commands as CMD
        from .core import departure_schedule

        coordinator = _coordinator_for_device(hass, call.data["device_id"])
        departure_time = call.data["travel_time"]
        if departure_time.second or departure_time.microsecond:
            raise HomeAssistantError("travel_time must use whole minutes.")
        local_minutes = departure_time.hour * 60 + departure_time.minute

        try:
            payload = departure_schedule.build_local_params(
                main_switcher=call.data["main_switcher"],
                travel_time=local_minutes,
                switcher=call.data["switcher"],
                travel_weekday=call.data["travel_weekday"],
            )
        except ValueError as err:
            raise HomeAssistantError(
                f"Invalid scheduled-departure request: {err}"
            ) from err

        try:
            result = await coordinator.async_send_command(
                "departure_schedule_set", params=payload
            )
        except CMD.CommandError as err:
            raise HomeAssistantError(str(err)) from err
        from .status_translation import translate_status

        return {"result": translate_status(result, hass.config.language)}

    hass.services.async_register(
        DOMAIN,
        "set_departure_schedule",
        _set_departure,
        schema=schema,
        supports_response=SupportsResponse.ONLY,
    )


def _coordinator_for_device(hass: HomeAssistant, device_id: str):
    """Resolve a device selector to exactly one loaded vehicle coordinator."""
    from homeassistant.helpers import device_registry as dr

    registry = dr.async_get(hass)
    matches = [
        coordinator
        for entry_id, coordinator in hass.data.get(DOMAIN, {}).items()
        if any(
            device.id == device_id
            for device in dr.async_entries_for_config_entry(registry, entry_id)
        )
    ]
    if len(matches) != 1:
        raise HomeAssistantError(
            "The selected device must identify exactly one loaded Chery Connect vehicle."
        )
    return matches[0]


async def _async_register_charge_service(hass: HomeAssistant) -> None:
    """Register a device-targeted action for writing a scheduled-charging plan."""
    if hass.services.has_service(DOMAIN, "set_charging_schedule"):
        return

    from homeassistant.helpers import config_validation as cv

    schema = vol.Schema({
        vol.Required("device_id"): cv.string,
        vol.Required("enabled"): cv.boolean,
        vol.Required("start_time"): cv.time,
        vol.Required("duration_minutes"): vol.Any(int, float, str),
    })

    async def _set_charge_schedule(call) -> dict:
        from .core import charge_schedule, commands as CMD
        from .time_conversion import local_minutes_to_api

        coordinator = _coordinator_for_device(hass, call.data["device_id"])
        start_time = call.data["start_time"]
        if start_time.second or start_time.microsecond:
            raise HomeAssistantError("start_time must use whole minutes.")

        local_minutes = start_time.hour * 60 + start_time.minute
        api_minutes, _ = local_minutes_to_api(
            local_minutes, preserve_midnight=True
        )
        enabled = call.data["enabled"]
        try:
            params = charge_schedule.build_params(
                main_switch=int(enabled),
                start_time=api_minutes,
                duration_minutes=call.data["duration_minutes"],
            )
        except charge_schedule.ChargeScheduleError as err:
            raise HomeAssistantError(
                f"Invalid scheduled-charging settings: {err}"
            ) from err

        key = "ricarica_prog_on" if enabled else "ricarica_prog_off"
        anchor = coordinator.data.get("last_seen")
        try:
            result = await coordinator.async_send_command(key, params=params)
        except CMD.CommandError as err:
            raise HomeAssistantError(str(err)) from err

        coordinator.record_charge_schedule_command(
            enabled=enabled,
            start_minutes=local_minutes,
            duration_minutes=int(call.data["duration_minutes"]),
            anchor=anchor,
        )
        from .status_translation import translate_status

        return {"result": translate_status(result, hass.config.language)}

    hass.services.async_register(
        DOMAIN,
        "set_charging_schedule",
        _set_charge_schedule,
        schema=schema,
        supports_response=SupportsResponse.ONLY,
    )


async def _async_migrate_entity_ids(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Porta gli entity_id gia' registrati ai nomi inglesi, una volta sola e in silenzio.

    Perche' serve, e perche' il codice da solo non basta. Home Assistant ritrova un'entita'
    dal suo `unique_id` e riusa l'`entity_id` che ha gia' in registro: l'`entity_id` che il
    codice calcola vale solo alla PRIMA registrazione. Senza questa funzione chi e' gia'
    installato terrebbe `sensor.omoda9_batteria` per sempre e solo le installazioni nuove
    avrebbero i nomi inglesi - il peggiore dei due mondi, perche' una issue aperta da due
    utenti diversi parlerebbe di due entita' con nomi diversi.

    Cosa NON si perde: lo storico. Rinominando attraverso il registro, il recorder sposta da
    solo le statistiche a lungo termine e la cronologia degli stati (vedi
    `recorder/entity_registry.py`). Grafici e dashboard Energia continuano.

    Cosa si perde comunque, e nessuna migrazione puo' evitarlo: i riferimenti scritti a mano
    in automazioni, script e dashboard. Sono elencati nelle note di rilascio con la tabella
    vecchio -> nuovo.

    L'unico modo in cui il recorder fallisce e' silenzioso: se l'`entity_id` di destinazione
    esiste gia', logga "Cannot migrate history ... already in use" e lo storico resta
    indietro. Per questo qui si salta invece di sovrascrivere, e lo si dice a WARNING.
    """
    from homeassistant.helpers import entity_registry as er

    from .naming import ENGLISH_KEYS, ID_PREFIX, NAME_PREFIX

    reg = er.async_get(hass)
    esistenti = {e.entity_id for e in reg.entities.values()}
    fatti = 0
    for voce in er.async_entries_for_config_entry(reg, entry.entry_id):
        piattaforma, _, object_id = voce.entity_id.partition(".")
        if not object_id.startswith(f"{NAME_PREFIX}_"):
            continue
        inglese = ENGLISH_KEYS.get(object_id[len(NAME_PREFIX) + 1:])
        if inglese is None:
            continue
        nuovo = f"{piattaforma}.{ID_PREFIX}_{inglese}"
        if nuovo == voce.entity_id:
            continue
        if nuovo in esistenti:
            _LOGGER.warning(
                "Omoda9: %s not renamed to %s because that name is already in use. "
                "The history would stay behind, so nothing is touched.",
                voce.entity_id, nuovo)
            continue
        reg.async_update_entity(voce.entity_id, new_entity_id=nuovo)
        esistenti.discard(voce.entity_id)
        esistenti.add(nuovo)
        fatti += 1
    if not fatti:
        return
    _LOGGER.info(
        "Omoda9: %d entities renamed to the English names. History and statistics follow; "
        "references written by hand in automations and dashboards must be updated.", fatti)

    # Un elenco dentro un file del repository non lo apre nessuno, e la domanda che l'utente
    # si fa e' "quali sono le mie?". Home Assistant ha il posto giusto per rispondere: un
    # avviso di riparazione, che compare in Impostazioni e resta finche' non lo si chiude.
    # Non e' "fixabile" perche' non c'e' niente che possiamo riparare al posto suo: le sue
    # automazioni le conosce solo lui. Serve a dire COSA e' successo e DOVE guardare.
    from homeassistant.helpers import issue_registry as ir
    ir.async_create_issue(
        hass, DOMAIN, f"entity_ids_rinominati_{entry.entry_id}",
        is_fixable=False,
        severity=ir.IssueSeverity.WARNING,
        translation_key="entity_ids_renamed",
        translation_placeholders={
            "count": str(fatti),
            "url": ("https://github.com/chery-connect-ha/omoda9-ha/blob/master/"
                    "docs/entity-id-rename.md"),
        },
    )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Inizializza l'integrazione da un config entry."""
    from .coordinator import Omoda9Coordinator

    # A vehicle taken over from an older integration moves here, once, before anything else:
    # its entities must change integration while none of them is loaded.
    from .migration import async_complete_migration
    await async_complete_migration(hass, entry)

    # PRIMA di costruire qualunque entita': il rename tocca il registro, e il registro va
    # sistemato mentre nessuna entita' e' ancora montata.
    await _async_migrate_entity_ids(hass, entry)

    coordinator = Omoda9Coordinator(hass, entry)

    # FASE 3c: i cert mutual-TLS devono esserci PRIMA di connettere l'MQTT auto.
    ok, detail = await coordinator.async_provision_certs()
    if not ok:
        raise ConfigEntryNotReady(detail)

    # Before the platforms: an entity whose command this car refuses is created unavailable.
    await coordinator.async_load_refusals()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator

    # Card Lovelace: registrata una volta sola (no-op dal secondo veicolo in poi).
    await _async_register_card(hass)

    # Servizio di adozione: disponibile sempre, eseguito solo se qualcuno lo chiama.
    await _async_register_adoption_service(hass)
    await _async_register_departure_service(hass)
    await _async_register_charge_service(hass)

    # Il monitor diagnostico va armato PRIMA del primo controllo sessione. È quel
    # controllo a decidere se aprire la riautenticazione, ed è esattamente l'evento che si
    # vuole rileggere dopo un riavvio. Armandolo dopo (com'era) il controllo d'avvio non
    # veniva mai registrato: verificato su 5 riavvii consecutivi, nel file diagnostico
    # restava un buco proprio nel momento più interessante.
    await coordinator.async_setup_diag()
    await coordinator.async_setup_telemetry_log()

    # stato sessione iniziale + avvio connessione MQTT all'auto
    await coordinator.async_check_session()
    # [H4] se QUALSIASI passo dell'avvio fallisce (connect MQTT, avvio timer, forward
    #      delle piattaforme) ripuliamo TUTTE le risorse già avviate — client paho e
    #      timer keepalive/poll — e togliamo il coordinator da hass.data, così non
    #      restano thread/timer orfani; poi rilanciamo → HA ritenta il setup.
    try:
        await coordinator.async_start()
        # keep-alive: refresh sessione periodico per non far scadere il token da fermi
        coordinator.async_start_keepalive()
        # poll telemetria periodico (sveglia + lettura); intervalli dalle opzioni
        coordinator.async_start_telemetry_poll()
        # battito di rilevamento marcia (sola lettura): fa partire il refresh automatico durante un
        # viaggio. No-op se l'interruttore "Aggiornamento automatico" è spento (lo riavvia lo switch).
        coordinator.async_start_drive_watch()
        # ricarica l'entry quando l'utente cambia le opzioni (es. intervalli di poll): su Home
        # Assistant recente lo fa il flusso delle opzioni stesso, e il listener NON deve
        # esserci (vedi `config_flow.opzioni_con_ricarica`); qui resta per le versioni vecchie.
        from . import config_flow as _flusso
        if not _flusso.opzioni_con_ricarica():
            entry.async_on_unload(entry.add_update_listener(_async_options_updated))
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
        # backfill identità veicolo (nome device dinamico) per gli entry creati prima che il
        # config flow la salvasse: in background, così un eventuale reload avviene a setup finito.
        hass.async_create_background_task(
            coordinator.async_ensure_vehicle_identity(), "omoda9_vehicle_identity")
    except Exception:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
        await hass.async_add_executor_job(coordinator.async_stop)
        raise

    return True


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Ricarica l'entry SOLO se sono cambiate davvero le opzioni.

    Serve solo su Home Assistant senza `OptionsFlowWithReload`: altrove non è registrato e la
    ricarica la fa il flusso delle opzioni (vedi `config_flow.opzioni_con_ricarica`).

    `add_update_listener` scatta a ogni `async_update_entry`, anche quando a cambiare è
    `entry.data` e non le opzioni. Due conseguenze, entrambe reali:

    * il backfill dell'identità veicolo (task in background avviato dal setup) scrive in
      `entry.data` → l'entry appena avviata veniva **subito ricaricata**. Al primo avvio
      HA la caricava due volte, e se lo spegnimento arrivava mentre il reload era in volo
      il task restava appeso oltre la fase di chiusura (HA lo segnala: «Integrations
      should cancel non-critical tasks … to prevent delaying shutdown») lasciando l'entry
      in UNLOAD_IN_PROGRESS;
    * i percorsi che cambiano il PIN (Repair e riconfigura) si ricaricano **già da soli**
      in modo esplicito → il listener aggiungeva un secondo reload inutile.

    Chi ha davvero bisogno del reload è solo l'options flow (intervalli di poll, override
    del nome), che non ricarica per conto suo. Si confronta quindi con la fotografia delle
    opzioni applicate dal coordinator vivo. Se il coordinator non c'è (entry non ancora in
    `hass.data`) si ricarica, che è il comportamento prudente di prima.

    Si usa `async_schedule_reload` invece di attendere `async_reload`: il listener non
    resta appeso ad attendere il reload di se stesso, ed è HA a possedere e cancellare il
    task allo spegnimento.
    """
    coordinator = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if coordinator is not None and dict(entry.options or {}) == coordinator.applied_options:
        return
    hass.config_entries.async_schedule_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Scarica l'integrazione."""
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    # [MED] solo se l'unload delle piattaforme è riuscito smontiamo il coordinator: se
    #       una piattaforma rifiuta l'unload (ok=False) HA considera l'entry ancora
    #       caricato → non distruggiamo il coordinator sotto entità ancora vive (stato
    #       coerente; HA ritenterà l'unload).
    if ok:
        coordinator = hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
        if coordinator is not None:
            # async_stop è bloccante (loop_stop fa join del thread paho) → executor.
            await hass.async_add_executor_job(coordinator.async_stop)
        # P1-4/P2-6: qui si ripulivano `OMODA_PIN` e `OMODA_EMAIL` da `os.environ`, dove il
        # config flow li scriveva per passarli ai moduli core/. Non serve più — ed è la
        # garanzia più forte: con il contesto per-chiamata quei segreti nell'ambiente del
        # processo Home Assistant **non ci finiscono mai**, quindi non c'è nulla da
        # ripulire. (L'unico uso legittimo dell'ambiente resta quello EFFIMERO dei
        # sottoprocessi di login, che vive e muore con la singola chiamata.)
    return ok


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Delete what the integration saved for a vehicle that is being removed.

    Args:
        hass: The Home Assistant instance.
        entry: The config entry being removed.
    """
    from homeassistant.helpers.storage import Store

    from .coordinator import refusal_store_key

    await Store(hass, 1, refusal_store_key(entry.entry_id)).async_remove()
