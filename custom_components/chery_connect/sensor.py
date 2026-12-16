"""Sensor: serratura (lock), livelli sedili (level) + batteria/velocità/sessione
+ sensori diagnostici del ponte (esiti comando/sveglia/sonda, timestamp).

Gli entity_id riproducono 1:1 quelli del bridge (omoda9_*) per continuità storico.
Tutti i sensori sono RestoreSensor: al riavvio di HA ripristinano l'ultimo valore
noto come fallback (parità col bridge, che persisteva via MQTT retained) finché non
arriva un dato live dall'auto.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime

from homeassistant.components.sensor import (
    ENTITY_ID_FORMAT,
    RestoreSensor,
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfLength,
    UnitOfPower,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .status_translation import translate_status

from .const import CHARGE_ENERGY_MAX_GAP, DOMAIN, FIELDS_AS_RICH_ENTITY
from .coordinator import SENSORS, is_reduced_snapshot
from .entity import Omoda9Entity, in_zona_casa
from .naming import ID_PREFIX
from .time_conversion import api_minutes_to_local, shift_weekdays


# ───────────────────────── sensori "realtime" (Round B) ─────────────────────────
# Campi del canale REST /asr/manager/realtime (in coordinator.data["realtime"]),
# aggiornati al RISVEGLIO dell'auto (probe read-only). A differenza del 5A02 (MQTT),
# qui i VALORI reali di autonomia/odometro/gomme/consumi/ricarica ci sono davvero
# (sul 5A02 erano solo flag di unità "1"). Validati 1:1 contro il bean ufficiale
# CVRealtimeResBean dell'SDK Chery. Una tabella di spec evita 20+ classi gemelle.
#
# Valori/unità CONFERMATI dal vivo ad auto sveglia (2026-06-21, 84 campi):
#   pureElectricRange=60 km · mileageSurplus=215 km (benzina) · cruiseRange=134 (=215 km in miglia)
#   lFrontTyreKpa=292 (=42 psi) → kPa · gomme temp 34-35 °C · *TyreCall/socLowCall=0=ok
#   oilSurplus=23 → LITRI (215−60=155 km a benzina /23 L ≈ 15 L/100km) · averageFuel=0.0
#   avgHkPowerKwh50km=20.6 → kWh/100km · totalVoltage=323.1 V · totalCurrent=0.0 A (HV reali!)
#   remainChargeTime ASSENTE ad auto non in carica (comparirà sotto carica).

C = UnitOfTemperature.CELSIUS
KM = UnitOfLength.KILOMETERS
MIGLIA = UnitOfLength.MILES   # unità NATIVA di cruiseRange (vedi _RT_SENSORS)
KPA = UnitOfPressure.KPA
BAR = UnitOfPressure.BAR
MIN = UnitOfTime.MINUTES
VOLT = UnitOfElectricPotential.VOLT
AMP = UnitOfElectricCurrent.AMPERE
DIST = SensorDeviceClass.DISTANCE
TEMP = SensorDeviceClass.TEMPERATURE
PRESS = SensorDeviceClass.PRESSURE
DUR = SensorDeviceClass.DURATION
VOLTAGE = SensorDeviceClass.VOLTAGE
CURRENT = SensorDeviceClass.CURRENT
KW = UnitOfPower.KILO_WATT
POWER = SensorDeviceClass.POWER
MEAS = SensorStateClass.MEASUREMENT
TOTAL = SensorStateClass.TOTAL_INCREASING


@dataclass(frozen=True)
class _RtSpec:
    """Spec di un sensore realtime. `numeric=False` → valore grezzo (stato/enum)."""

    suffix: str           # unique_id suffix (stabile): f"{vin}_rt_<suffix>"
    name: str             # nome → "Omoda9 <name>" → entity_id slugificato
    # chiave nel dict realtime. Una TUPLA elenca nomi alternativi per la stessa grandezza,
    # e vince il primo presente nel frame: modelli diversi la chiamano in modo diverso
    # (una BEV manda `dynamicPureElectricRange` dove la PHEV manda `pureElectricRange`).
    # Su Omoda 9 il primo nome è quello che arriva già oggi → nessun cambiamento.
    field: str | tuple[str, ...]
    device_class: SensorDeviceClass | None = None
    unit: str | None = None
    state_class: SensorStateClass | None = None
    icon: str | None = None
    diag: bool = False
    numeric: bool = True
    vmap: dict | None = None  # codice grezzo → testo leggibile (campi enum)
    invalid: tuple = ()       # valori (float) = segnaposto "nessuna lettura" (HV spenta) → tieni l'ultimo noto
    compute: Callable | None = None  # valore CALCOLATO da più campi realtime (ignora `field`)
    scale: float | None = None  # fattore moltiplicativo sul valore grezzo (es. kPa→bar = 0.01)
    precision: int | None = None  # cifre decimali suggerite per la UI
    # VOLATILE: campo che ha senso SOLO in una condizione precisa (es. remainChargeTime
    # esiste solo mentre l'auto carica). Assente = la condizione è finita → il valore va
    # a "sconosciuto", NON si tiene l'ultimo noto. Senza questo flag «Tempo di ricarica
    # residuo» restava a 120 min per ore ad auto scollegata (fuorviante).
    volatile: bool = False
    # A counter that can only grow (the odometer). A value below the last known one is an
    # older snapshot served again, not a reading: the last known value is kept.
    never_decreases: bool = False
    # Unit that depends on the model, for a field that means different things on different cars.
    # Pairs (lower-case prefix of the vehicle model, unit), first match wins; no match keeps
    # `unit`. Fails open: a model nobody has measured keeps the behaviour it always had.
    unit_by_model: tuple[tuple[str, str], ...] = ()


def _unit_for_model(spec: _RtSpec, vehicle_model: str | None) -> str | None:
    """Unit a sensor declares on this vehicle: the per-model override if one matches, else `spec.unit`.

    Why it exists: `oilSurplus` is litres on the Omoda 9 it was first read on and a percentage on
    the Jaecoo 7 PHEV (#3), under the same field name. One constant unit is wrong on one of them.

    Args:
        spec: the realtime sensor spec, with its default `unit` and its `unit_by_model` pairs.
        vehicle_model: the model as the backend names it (for example "Jaecoo 7"); None when the
            vehicle identity has not been read yet, which keeps the default unit.
    """
    model = (vehicle_model or "").strip().lower()
    for prefix, unit in spec.unit_by_model:
        if model.startswith(prefix):
            return unit
    return spec.unit


# ── Mappe codice→testo per i campi enum di ricarica ──
# I valori sono enum a 3 stati ("0"/"1"/"2", confermati dai confronti nel codice
# dell'app `rus_car_state_model.dart`). `0` = stato a riposo verificato dal vivo
# (auto parcheggiata non in carica). La semantica di 1/2 segue la convenzione EV;
# qualunque codice non previsto resta leggibile come "Sconosciuto (N)" (vedi
# Omoda9RealtimeSensor._live_value) → nessuna informazione persa, nessun valore inventato.
CHARGE_STATE_MAP = {"0": "Non in ricarica", "1": "In ricarica", "2": "Ricarica completata"}
APPT_CHARGE_STATE_MAP = {"0": "Disattivata", "1": "Attiva", "2": "In esecuzione"}
FAST_GUN_MAP = {"0": "Scollegata", "1": "Collegata", "2": "Collegata (ricarica rapida)"}
SUNROOF_MOVEMENT_MAP = {
    "1": "Tetto socchiuso",
    "2": "Tetto chiuso",
    "3": "Tetto in apertura",
    "4": "Tetto in chiusura",
    "8": "Tetto completamente aperto",
}


def _sunroof_movement_status(value) -> str:
    raw = str(value).strip()
    if raw in SUNROOF_MOVEMENT_MAP.values():
        return raw
    try:
        numeric = float(raw)
    except (TypeError, ValueError):
        return raw
    if not numeric.is_integer():
        return f"Sconosciuto ({raw})"
    code = str(int(numeric))
    return SUNROOF_MOVEMENT_MAP.get(code, f"Sconosciuto ({code})")


# Nomi alternativi dell'autonomia elettrica: la PHEV manda `pureElectricRange`, una BEV
# (Omoda E5) manda `dynamicPureElectricRange`. Un unico elenco, usato sia dalle spec sia
# dai calcoli qui sotto, così non si sfilano fra loro.
ELEC_RANGE_FIELDS = ("pureElectricRange", "dynamicPureElectricRange")


def _primo(rt: dict, *nomi: str):
    """Primo dei `nomi` presente nel frame, convertito a float. None se nessuno c'è."""
    for n in nomi:
        if n in rt:
            try:
                return float(rt[n])
            except (TypeError, ValueError):
                return None
    return None


def _frame_batteria_degradato(rt: dict) -> bool:
    """True se il frame realtime porta `pureElectricRange = 0`: NON è una lettura, è un
    segnaposto → in quel frame anche la percentuale batteria è da buttare.

    Trovato in campo il 2026-07-31. Alle 01:31 la ricarica si chiude a 100% (150 km); due
    minuti dopo, spenta l'alta tensione, il cloud serve un frame con `dumpEnergy` 97 e
    `pureElectricRange` 0 — e ci resta inchiodato **7 ore**, finché l'auto non si risveglia
    e torna a dire 100%. Non è un valore vecchio "quasi giusto": nello storico dei 10 giorni
    precedenti tutti e 5 i frame con 0 km sono degradati, e la percentuale che portavano era
    sbagliata in 3 casi su 5 (97% contro 82% reale il 26/07, 97% contro 47% il 29/07,
    34% contro 100% il 25/07). Il valore del segnaposto cambia nel tempo (34, poi 97),
    quindi non si può riconoscere dalla percentuale: l'unico indizio affidabile è lo 0 km.

    Perché lo 0 km si può usare come sentinella senza rischi: l'autonomia elettrica scala
    con la carica a ~1,5 km per punto (100% = 150 km, 45% = 69 km, 16% = 12 km), quindi uno
    zero VERO vorrebbe dire scendere sotto l'~8%. Questa vettura non è mai andata sotto il
    16% (minimo assoluto in 5 settimane di storico) perché tiene una riserva per l'ibrido.

    ⚠️ Quel ragionamento vale per QUESTA vettura (riserva per l'ibrido). Su una BEV uno zero
    potrebbe in teoria essere vero; l'effetto peggiore però è tenere l'ultimo valore noto per
    un frame, quindi la sentinella resta accettabile anche lì.
    """
    v = _primo(rt, *ELEC_RANGE_FIELDS)
    return v == 0.0


def _cruise_range_miglia(rt: dict):
    """`cruiseRange` espresso in MIGLIA — o niente, se l'auto non permette di deciderlo.

    ── Il fatto misurato ────────────────────────────────────────────────────────────────
    Il centralino manda ALCUNE grandezze due volte, in due unità, come campi fratelli.
    Frame reale di un'Omoda 9 PHEV, 2026-08-24:

        mileageSurplus     209 km   ↔  cruiseRange            130   (rapporto 1,6077)
        pureElectricRange  145 km   ↔  pureElectricRangeMile   90   (rapporto 1,6111)
        lFrontTyreKpa      283      ↔  lFrontTyrePsi           41   (rapporto 6,90)

    Sono TRE grandezze, non tutte: `odometer`, `averageFuel` e le temperature arrivano una
    volta sola. E il dizionario dei campi dell'app contiene un gemello di `mileageSurplus`
    con un nome dedicato (`mileageSurplusMile`) che quest'auto **non manda**: quindi
    l'identificazione di `cruiseRange` come gemello imperiale è un'inferenza da tre campioni
    su una sola auto, non l'accoppiamento dichiarato dal costruttore.

    ── Perché non basta più inchiodare le miglia ────────────────────────────────────────
    Il sensore dichiarava miglia per costante. Se su un altro modello quel campo fosse in
    chilometri, Home Assistant convertirebbe un valore già metrico e mostrerebbe 1,6 volte
    l'autonomia vera. ⚠️ **Non è dimostrato che accada**: la misura di @ThomasMeyer1970 sul
    Jaecoo J7 riguarda `mileageSurplus`, non questo campo, e la lettura che chiuderebbe la
    questione è stata chiesta (issue #3, e il filo su #7) e non è ancora tornata. Questa
    funzione è quindi una difesa, non la correzione di un difetto osservato.

    ── Come decide, e le tre cose da cui si difende ─────────────────────────────────────
    Sul rapporto fra due campi, che è una misura, e non sui selettori `rangeUnit` (dei quali
    si sa solo che esistono e che nella famiglia `*Unit` si osservano sia 1 sia 2 — su campi
    DIVERSI: `rangeUnit` è sempre stato 1 in ogni campione conservato, il 2 è di
    `avgHkPowerUnit`. Che 1 e 2 significhino km e miglia **non è misurato**).

    1. **Senza ancora non si indovina, e non si ripiega sul grezzo.** Manca o è zero
       `mileageSurplus` ⇒ `None` ⇒ resta l'ultimo valore noto. Restituire il grezzo
       sembrerebbe «fail open» ma su un'auto in chilometri farebbe **riapparire il difetto
       per quel frame** (misurato: 209 → 336,35 km) e per giunta lo scriverebbe nell'ultimo
       noto. È lo stesso guasto già pagato in v1.7.1 con `_range_totale`.
    2. **L'ancora si verifica quando l'auto lo consente.** Se arriva la coppia gemella *per
       nome* `pureElectricRange`/`pureElectricRangeMile`, il suo rapporto dice se i campi
       senza suffisso di QUEL veicolo sono metrici. Se lo nega, non si decide.

    ⚠️ **Limite noto, non coperto e non copribile da qui.** Non è detto che `cruiseRange` sia
    l'autonomia benzina: sul fork l'entità si chiama «Range Combined (Estimate)». Se su un
    modello fosse l'autonomia ELETTRICA in chilometri, il rapporto con `mileageSurplus`
    potrebbe valere ~1,609 per pura aritmetica (su una PHEV con 209 km di benzina e 130 di
    elettrico è esattamente così) e la funzione direbbe «è già in miglia». Una guardia che
    confronti `cruiseRange` con `pureElectricRange` è stata scritta e poi **rimossa**: in quel
    caso restituiva lo stesso identico valore del ramo normale — un ramo che non cambia niente
    è codice morto travestito da sicurezza — e in cambio faceva congelare il sensore sulla
    nostra auto ogni volta che l'autonomia elettrica, scendendo, passava vicino al valore di
    `cruiseRange`. Il caso si chiude con una misura sul J7, non con una difesa a indovinare.

    Un solo cancello converte: rapporto ≈1 fra `cruiseRange` e `mileageSurplus`. In ogni
    altro caso si spedisce il grezzo, cioè le miglia di sempre.
    """
    mi = _primo(rt, "cruiseRange")
    if mi is None or mi <= 0:
        # 0 è un segnaposto che il sensore pubblicava già come 0: non lo si trasforma.
        return mi

    # (2) l'ancora è verificabile? La coppia gemella PER NOME è l'unica prova diretta che i
    # campi senza suffisso di questo veicolo siano metrici.
    e_km = _primo(rt, *ELEC_RANGE_FIELDS)
    e_mi = _primo(rt, "pureElectricRangeMile")
    if e_km and e_mi and not (1.50 <= e_km / e_mi <= 1.72):
        return mi

    # (1) l'ancora
    km = _primo(rt, "mileageSurplus")
    if km is None or km <= 0:
        return None

    if 0.93 <= km / mi <= 1.07:        # stesso numero ⇒ cruiseRange è in chilometri
        return mi / 1.609344
    return mi                           # tutto il resto: il grezzo, come si è sempre fatto


def _range_totale(rt: dict):
    """Autonomia totale REALE = elettrica (`pureElectricRange`) + benzina (`mileageSurplus`).
    None se manca un pezzo → resta l'ultimo valore noto (RestoreSensor).

    ⚠️ NON usare `cruiseRange` come totale: il dump head unit lo dava per il combinato del
    cruscotto (ID_DISPLAY_MILEAGE), ma è falso. Sembrava "statico" perché non seguiva
    l'autonomia elettrica; il 2026-07-22 si è capito il perché — è l'autonomia BENZINA in
    miglia (182 km/1,609 = 113 e 215 km/1,609 = 134, due campioni a un mese di distanza).
    Quindi non contiene affatto la parte elettrica. La somma elettrica+benzina segue lo
    stato batteria → è la scelta corretta."""
    # 0 km = segnaposto, non una lettura: sommarlo farebbe crollare il totale di ~150 km
    # (visto il 30/07: 251 → 125 km per tutta la notte). Vedi _frame_batteria_degradato.
    if _frame_batteria_degradato(rt):
        return None
    elec = _primo(rt, *ELEC_RANGE_FIELDS)
    fuel = _primo(rt, "mileageSurplus")
    if elec is None or fuel is None:
        return None
    return elec + fuel


def _range_totale_bev(rt: dict):
    """Autonomia totale su BEV CONFERMATO = solo la parte elettrica (non c'è serbatoio).

    Sostituisce `_range_totale` unicamente quando il backend dichiara `powerType == 0`.
    ⚠️ Non si ottiene lo stesso effetto trattando la benzina mancante come 0: su una PHEV
    un `mileageSurplus` assente per un frame farebbe crollare il totale di ~150 km — è
    esattamente il difetto corretto in v1.7.1. Qui la differenza la fa la capability
    dichiarata, non l'assenza del campo."""
    if _frame_batteria_degradato(rt):
        return None
    return _primo(rt, *ELEC_RANGE_FIELDS)


_RT_SENSORS: list[_RtSpec] = [
    # ── P1 · autonomia / chilometri (valori km confermati dal vivo) ──
    # 0 km = segnaposto "alta tensione spenta", NON autonomia esaurita → tieni l'ultimo noto
    # invece di mostrare 0 km per ore ad auto carica (vedi _frame_batteria_degradato).
    _RtSpec("range_elettrico", "Autonomia elettrica", ELEC_RANGE_FIELDS,
            DIST, KM, MEAS, "mdi:map-marker-distance", invalid=(0.0,)),
    # mileageSurplus = autonomia a BENZINA (motore termico), NON il totale: verificato dal
    # vivo 2026-06-23 che resta 215 km mentre l'autonomia elettrica scende (60→27 km) e il
    # carburante è invariato (oilSurplus 23 L) → segue il serbatoio, non la batteria.
    _RtSpec("range_benzina", "Autonomia benzina", "mileageSurplus",
            DIST, KM, MEAS, "mdi:gas-station"),
    # Autonomia TOTALE = elettrica + benzina (campo CALCOLATO). Vedi _range_totale.
    # (cruiseRange NON usato come totale: è l'autonomia benzina in miglia — vedi sotto.)
    _RtSpec("range_totale", "Autonomia totale", "",
            DIST, KM, MEAS, "mdi:map-marker-distance", compute=_range_totale),
    # cruiseRange = `mileageSurplus` (autonomia benzina) espresso in MIGLIA. RISOLTO il
    # 2026-07-22 confrontando due campioni a un mese di distanza:
    #     182 km / 1,609344 = 113,09  →  cruiseRange 113   (22/07)
    #     215 km / 1,609344 = 133,59  →  cruiseRange 134   (21/06)
    # Ecco perché sembrava "statico": non lo era, si muoveva in lockstep con l'autonomia
    # benzina. Non è quindi una stima combinata e NON va usato per l'autonomia totale — è
    # lo stesso dato in un'altra unità (di qui il campo `rangeUnit` che l'auto invia).
    # Tenuto come diagnostico: conferma dal vivo l'unità di misura scelta dal cloud.
    # Dichiarare l'unità VERA (miglia) non è un dettaglio: con `device_class`
    # distanza è Home Assistant a convertire per l'utente, quindi il sensore
    # mostrerà ~182 km invece di un "113 km" che sarebbe semplicemente falso.
    # precision=0: la conversione miglia→km produce 181,855872, sei decimali di
    # falsa precisione su un dato che l'auto manda arrotondato all'unità.
    # L'unità DICHIARATA resta miglia — stabile, così Home Assistant non registra un
    # cambio di unità e non spezza lo storico — mentre è il VALORE a essere normalizzato
    # per veicolo. Vedi _cruise_range_miglia: l'unità è una proprietà dell'auto, non una
    # costante del codice.
    _RtSpec("range_combinato", "Autonomia benzina (miglia)", "cruiseRange",
            DIST, MIGLIA, MEAS, "mdi:map-marker-distance", diag=True, precision=0,
            compute=_cruise_range_miglia),
    _RtSpec("odometro", "Odometro", "odometer",
            DIST, KM, TOTAL, "mdi:counter", never_decreases=True),
    _RtSpec("km_ibrido", "Chilometraggio ibrido", "hybridMileage",
            DIST, KM, TOTAL, "mdi:counter", diag=True),
    # electricRange is NOT the remaining electric range (that is pureElectricRange): on the
    # Jaecoo 7 PHEV it is the distance driven on electricity, cumulative. Two cars agree (#64):
    # 4632 -> 4641 km of odometer moved it by the 9 km driven on battery, and 9488 km against
    # a 23464 km odometer on another. Combustion distance is then odometer minus this, which
    # hybridMileage cannot give: that car reports it as 0.
    _RtSpec("km_elettrici", "Chilometraggio elettrico", "electricRange",
            DIST, KM, TOTAL, "mdi:counter", diag=True),
    # ── P1 · TPMS pressione (campo auto in kPa → mostrata in BAR come nell'app: ÷100) ──
    _RtSpec("gomma_ant_sx_press", "Pressione gomma ant. SX", "lFrontTyreKpa",
            PRESS, BAR, MEAS, "mdi:car-tire-alert", scale=0.01, precision=2),
    _RtSpec("gomma_ant_dx_press", "Pressione gomma ant. DX", "rFrontTyreKpa",
            PRESS, BAR, MEAS, "mdi:car-tire-alert", scale=0.01, precision=2),
    _RtSpec("gomma_post_sx_press", "Pressione gomma post. SX", "lRearTyreKpa",
            PRESS, BAR, MEAS, "mdi:car-tire-alert", scale=0.01, precision=2),
    _RtSpec("gomma_post_dx_press", "Pressione gomma post. DX", "rRearTyreKpa",
            PRESS, BAR, MEAS, "mdi:car-tire-alert", scale=0.01, precision=2),
    # ── P1 · TPMS temperatura (°C, diagnostica) ──
    _RtSpec("gomma_ant_sx_temp", "Temperatura gomma ant. SX", "lFrontTyreTemp",
            TEMP, C, MEAS, "mdi:thermometer", diag=True),
    _RtSpec("gomma_ant_dx_temp", "Temperatura gomma ant. DX", "rFrontTyreTemp",
            TEMP, C, MEAS, "mdi:thermometer", diag=True),
    _RtSpec("gomma_post_sx_temp", "Temperatura gomma post. SX", "lRearTyreTemp",
            TEMP, C, MEAS, "mdi:thermometer", diag=True),
    _RtSpec("gomma_post_dx_temp", "Temperatura gomma post. DX", "rRearTyreTemp",
            TEMP, C, MEAS, "mdi:thermometer", diag=True),
    # ── P2 · consumi e residui (unità confermate dal vivo) ──
    _RtSpec("consumo_carburante", "Consumo medio carburante", "averageFuel",
            None, "L/100 km", MEAS, "mdi:gas-station"),
    # avgHkPowerKwh50km=20.6 dal vivo → kWh/100km (il nome "50km" è fuorviante).
    # -100 = segnaposto "nessun dato" ad auto ferma (HV spenta) → tieni l'ultimo noto.
    # `avgHkPower` è il nome che usano le BEV per la stessa grandezza (es. 17.7 = 177 Wh/km).
    _RtSpec("consumo_elettrico", "Consumo medio elettrico",
            ("avgHkPowerKwh50km", "avgHkPower"),
            None, "kWh/100 km", MEAS, "mdi:lightning-bolt", invalid=(-100.0,)),
    # oilSurplus=23 dal vivo → LITRI (confermato dal calcolo autonomia benzina).
    # On the Jaecoo 7 PHEV it is a PERCENTAGE (#3): 100 on a full 66 L tank, and 81 matched
    # 919 km at 5.8 L/100 km within 0.3 %. Two owners confirm it. Other models keep litres
    # until somebody measures them.
    _RtSpec("carburante_residuo", "Carburante residuo", "oilSurplus",
            None, "L", MEAS, "mdi:fuel", unit_by_model=(("jaecoo 7", PERCENTAGE),)),
    # ── P2 · batteria alta tensione (valide SOLO ad auto in marcia/ricarica) ──
    # Da ferma l'auto manda 0 V / -1000 A = segnaposto "HV spenta", non letture reali:
    # marcati invalidi → il sensore tiene l'ultimo valore noto invece di azzerarsi.
    _RtSpec("tensione_hv", "Tensione batteria HV", "totalVoltage",
            VOLTAGE, VOLT, MEAS, "mdi:flash", diag=True, invalid=(0.0,)),
    _RtSpec("corrente_hv", "Corrente batteria HV", "totalCurrent",
            CURRENT, AMP, MEAS, "mdi:current-dc", diag=True, invalid=(-1000.0,)),
    # ── P2 · ricarica ──
    # remainChargeTime: ASSENTE ad auto non in carica (comparirà sotto carica). Assunto
    # in MINUTI — da riconfermare a vettura in carica. chargeState/appointmentChargeState/
    # fastChargingGunStatus = codici (tutti 0 = a riposo dal vivo) → grezzi da decodificare.
    _RtSpec("tempo_ricarica", "Tempo di ricarica residuo", "remainChargeTime",
            DUR, MIN, None, "mdi:timer-sand", volatile=True),
    _RtSpec("stato_ricarica", "Stato ricarica", "chargeState",
            None, None, None, "mdi:ev-station", diag=True, numeric=False,
            vmap=CHARGE_STATE_MAP),
    _RtSpec("ricarica_prog_stato", "Ricarica programmata · stato", "appointmentChargeState",
            None, None, None, "mdi:calendar-clock", diag=True, numeric=False,
            vmap=APPT_CHARGE_STATE_MAP),
    _RtSpec("presa_rapida", "Presa ricarica rapida", "fastChargingGunStatus",
            None, None, None, "mdi:ev-plug-ccs2", diag=True, numeric=False,
            vmap=FAST_GUN_MAP),
    # ── P2 · clima target ──
    _RtSpec("temp_imp_sx", "Temperatura impostata SX", "frontSetTempLeft",
            TEMP, C, MEAS, "mdi:thermometer", diag=True),
    _RtSpec("temp_imp_dx", "Temperatura impostata DX", "frontSetTempRight",
            TEMP, C, MEAS, "mdi:thermometer", diag=True),
    # NB (2026-06-25): la cattura live del payload realtime (91 campi) ha SMENTITO i campi
    # del bean SDK che NON sono inviati da questa vettura (inCarTemperature, a/bOdoMeter,
    # chargingPower, averageSpeed, insFuelConsum, fastRemainChargeTime, tmpParkCountdown):
    # rimossi perché restavano `unknown` per sempre. Le novità verificate (oilCall/
    # electricityCall/engineState/hVoltageState) sono binary_sensor → vedi binary_sensor.py.
]

# ── Adattamento ai modelli SOLO ELETTRICI ────────────────────────────────────────────────
# Regola: si cambia qualcosa SOLO con `powerType == 0` dichiarato dal backend. Capability
# sconosciuta ⇒ tutto come su Omoda 9 / Jaecoo, entità comprese.

# Sensori che parlano del motore termico: su una BEV confermata non vengono proprio creati,
# invece di restare `unknown` per sempre. `range_combinato` è qui perché è `mileageSurplus`
# in miglia — cioè benzina anche lui.
_SENSORI_SOLO_TERMICO = frozenset({
    "range_benzina", "range_combinato", "consumo_carburante", "carburante_residuo",
    "km_ibrido", "km_elettrici",
})

# Campi che ESISTONO solo sulle BEV: la cattura live dei 91 campi del 2026-06-25 ha
# dimostrato che questa vettura NON li manda, quindi si creano soltanto a BEV confermata
# (altrimenti sarebbero tre entità `unknown` a vita).
_RT_SENSORI_BEV: list[_RtSpec] = [
    # potenza di ricarica istantanea: la mandano le BEV, la PHEV no
    _RtSpec("potenza_ricarica", "Potenza di ricarica", "chargingPower",
            POWER, KW, MEAS, "mdi:ev-station", volatile=True),
    # autonomia omologata WLTP (valore fisso di targa, non una lettura) → diagnostica
    _RtSpec("range_wltp", "Autonomia WLTP", "wltcPureElectricRange",
            DIST, KM, MEAS, "mdi:map-marker-distance", diag=True),
    # efficienza dichiarata dall'auto in miglia/kWh: serve a chi ha HA in unità imperiali,
    # perché HA non sa convertire kWh/100 km (energia-per-distanza).
    _RtSpec("efficienza_mi_kwh", "Efficienza elettrica (mi/kWh)", "avgHkPowerMikwh",
            None, "mi/kWh", MEAS, "mdi:lightning-bolt", diag=True),
]


def _rt(coord, field: str | tuple[str, ...]) -> str | None:
    """Valore grezzo del campo realtime, o None se assente/vuoto.

    Con una tupla di nomi alternativi vince il PRIMO presente e valorizzato: serve ai
    modelli che chiamano la stessa grandezza in modo diverso (BEV vs PHEV).

    A reduced snapshot (see `is_reduced_snapshot`) has no value for any field."""
    rt = coord.data.get("realtime") or {}
    if is_reduced_snapshot(rt):
        return None
    for nome in ((field,) if isinstance(field, str) else field):
        v = rt.get(nome)
        if v is not None and str(v).strip() not in ("", "None"):
            return str(v)
    return None


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, add: AddEntitiesCallback) -> None:
    coord = hass.data[DOMAIN][entry.entry_id]
    ents: list = [
        Omoda9FieldSensor(coord, s)
        for s in SENSORS
        if s["comp"] == "sensor" and s["key"] not in FIELDS_AS_RICH_ENTITY
    ]
    ents.append(Omoda9Battery(coord))
    ents.append(Omoda9Speed(coord))
    # Piano di partenza programmata: dato che l'auto ci manda già a ogni sonda e che finora
    # buttavamo via. Sola lettura — il comando `appointmentTravel` non è implementato.
    ents.append(Omoda9DeparturePlan(coord))
    ents.append(Omoda9DepartureDays(coord))
    # Contatori energia di ricarica casa/fuori (solo BEV: `chargingPower` esiste solo li').
    # Due entita' e non una con attributo: nella dashboard Energia una sorgente e' un'entita'.
    ents.append(Omoda9ChargedEnergy(coord, home=True))
    ents.append(Omoda9ChargedEnergy(coord, home=False))
    # — sensori "ricchi" dal canale realtime (Round B): autonomia, odometro, gomme,
    #   consumi, ricarica, clima target —
    # Su BEV CONFERMATA (powerType == 0) si tolgono i sensori del motore termico e si
    # aggiungono i campi che mandano solo le elettriche. Capability sconosciuta ⇒ elenco
    # invariato: su Omoda 9 / Jaecoo esce esattamente ciò che usciva prima.
    bev = coord.is_pure_electric()
    specs = [s for s in _RT_SENSORS if not (bev and s.suffix in _SENSORI_SOLO_TERMICO)]
    if bev:
        # senza serbatoio l'autonomia totale è quella elettrica: il calcolo a due addendi
        # resterebbe a None per sempre (manca `mileageSurplus`).
        specs = [replace(s, compute=_range_totale_bev) if s.suffix == "range_totale" else s
                 for s in specs]
        specs += _RT_SENSORI_BEV
    ents += [Omoda9RealtimeSensor(coord, s) for s in specs]
    ents.append(Omoda9SessionStatus(coord))
    # — sensori diagnostici (parità col bridge) —
    ents.append(Omoda9TextSensor(coord, "Omoda9 Esito comando", "cmd_status", "cmd_status", "mdi:car-cog"))
    ents.append(Omoda9TextSensor(coord, "Omoda9 Esito sveglia", "wake_status", "wake_status", "mdi:car-connected"))
    ents.append(Omoda9TextSensor(coord, "Omoda9 Esito sonda posizione", "probe_status", "probe_status", "mdi:crosshairs-gps"))
    ents.append(FunctionPermissionsSensor(coord))
    ents.append(Omoda9TimestampSensor(coord, "Omoda9 Ultimo contatto", "lastseen", "last_seen", "mdi:car-clock"))
    ents.append(Omoda9TimestampSensor(coord, "Omoda9 Ultima sveglia", "wake_ts", "last_wake", "mdi:car-clock"))
    ents.append(Omoda9TimestampSensor(coord, "Omoda9 Ultima posizione", "pos_fix", "last_pos_fix", "mdi:map-marker-clock"))
    # [2.0] freschezza del frame auto (resultTime del realtime): quanto è vecchio il dato
    #       batteria/odometro mostrato — utile ad auto ferma per sapere se è recente o stantio.
    ents.append(Omoda9TimestampSensor(coord, "Omoda9 Dati auto aggiornati", "car_data_ts", "car_data_ts", "mdi:database-clock"))
    add(ents)


class _Omoda9RestoreSensor(Omoda9Entity, RestoreSensor):
    """Base sensore Omoda 9 che sopravvive al riavvio di HA.

    Lo stato (telemetria 5A02, realtime, diagnostica) è in-memory nel coordinator
    → dopo un restart torna `unknown`. Qui ripristiniamo l'ultimo valore noto e lo
    usiamo come fallback finché non arriva un dato live. Le sottoclassi forniscono
    `_live_value()` (valore corrente dal coordinator, o None se assente)."""

    def __init__(self, coord, name: str, unique_suffix: str) -> None:
        super().__init__(coord, name, unique_suffix, entity_id_format=ENTITY_ID_FORMAT)
        self._restored = None
        self._ultimo_noto = None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_sensor_data()
        if last is not None:
            self._restored = last.native_value

    def _live_value(self):
        """Sottoclassi: valore corrente dal coordinator, o None se assente."""
        raise NotImplementedError

    @property
    def native_value(self):
        # ⚠️ «ultimo valore noto» = l'ultimo LETTO DAVVERO, non quello ripristinato all'avvio.
        # Prima il fallback era il solo `_restored`, che è fotografato una volta sola quando
        # HA parte e non si muove più: un segnaposto (HV spenta, 0 V, 0 km…) non riportava
        # all'ultima lettura buona ma a quella di giorni prima. Con HA riavviato di rado la
        # differenza è enorme — è la stessa classe di errore del 97% del 31/07, e senza
        # questo la protezione sul frame degradato non avrebbe niente di sensato a cui
        # ripiegare. `_restored` resta la rete di sicurezza per il primo dato dopo l'avvio.
        live = self._live_value()
        if live is not None:
            live = translate_status(live, self.coordinator.hass.config.language)
            self._ultimo_noto = live
            return live
        value = self._ultimo_noto if self._ultimo_noto is not None else self._restored
        return translate_status(value, self.coordinator.hass.config.language)


class Omoda9FieldSensor(_Omoda9RestoreSensor):
    """serratura (0=Bloccata/1=Sbloccata), livello sedile (Livello N) o valore grezzo."""

    def __init__(self, coord, spec: dict) -> None:
        super().__init__(coord, f"Omoda9 {spec['name']}", spec["key"])
        self._key = spec["key"]
        self._kind = spec["kind"]
        if spec.get("icon"):
            self._attr_icon = spec["icon"]
        # campi tecnici (es. codice di fase del tetto) → tra i dettagli diagnostici
        if spec.get("diag"):
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        value = super().native_value
        if self._kind == "sunroof_movement" and value is not None:
            return translate_status(
                _sunroof_movement_status(value),
                self.coordinator.hass.config.language,
            )
        return value

    def _live_value(self):
        v = self.coordinator.data.get("fields", {}).get(self._key)
        if v is None:
            return None
        if self._kind == "lock":
            return "Bloccata" if str(v) in ("0", "0.0") else "Sbloccata"
        if self._kind == "level":
            return f"Livello {v}"
        if self._kind == "sunroof_movement":
            return _sunroof_movement_status(v)
        return str(v)


class Omoda9Battery(_Omoda9RestoreSensor):
    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = PERCENTAGE

    def __init__(self, coord) -> None:
        super().__init__(coord, "Omoda9 Batteria", "battery")

    def _live_value(self):
        rt = self.coordinator.data.get("realtime") or {}
        if "dumpEnergy" not in rt or is_reduced_snapshot(rt):
            return None
        # frame degradato (0 km di autonomia elettrica): la percentuale che porta non è una
        # lettura → tieni l'ultimo valore noto. Vedi _frame_batteria_degradato.
        if _frame_batteria_degradato(rt):
            return None
        try:
            soc = float(rt["dumpEnergy"])
        except (TypeError, ValueError):
            return None
        # dumpEnergy=0 = segnaposto "alta tensione spenta" (auto ferma), NON una carica
        # reale dello 0%: torna None così resta l'ultimo SOC noto (come fa l'app ufficiale).
        if soc <= 0:
            return None
        return soc

    @property
    def native_value(self):
        val = super().native_value
        # non riproporre uno "0%" stantio salvato prima del fix dei segnaposto: 0 non è un
        # ultimo-valore-noto valido per la batteria → meglio "sconosciuto" finché non arriva
        # una lettura vera (primo viaggio/ricarica o pulsante "Aggiorna stato completo").
        if val in (0, 0.0, "0", "0.0"):
            return None
        return val


class Omoda9Speed(_Omoda9RestoreSensor):
    # device_class SPEED: senza, l'unità resta inchiodata a km/h. Con, Home Assistant
    # converte secondo il sistema di unità dell'utente (mph per chi ha HA in imperiale) e
    # permette l'override per-entità. Il valore nativo resta km/h → in Italia non cambia nulla.
    _attr_device_class = SensorDeviceClass.SPEED
    _attr_native_unit_of_measurement = UnitOfSpeed.KILOMETERS_PER_HOUR
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_icon = "mdi:speedometer"

    def __init__(self, coord) -> None:
        super().__init__(coord, "Omoda9 Velocità", "speed")

    def _live_value(self):
        rt = self.coordinator.data.get("realtime") or {}
        try:
            return float(rt["vehicleSpeed"]) if "vehicleSpeed" in rt else None
        except (TypeError, ValueError):
            return None


def _in_ricarica(v) -> bool:
    """True se `chargeState` dice "in ricarica".

    Tollera la forma float `'1.0'` che il canale realtime manda a volte: un confronto
    ingenuo `str(v) == "1"` teneva l'integrale fermo a zero senza dirlo — difetto trovato
    sulla linea fork e non ripetuto qui."""
    try:
        return float(v) == 1.0
    except (TypeError, ValueError):
        return False


class Omoda9ChargedEnergy(Omoda9Entity, RestoreSensor):
    """Energia caricata mentre l'auto sta DENTRO (`home=True`) o FUORI (`home=False`) dalla
    zona `home` di Home Assistant.

    E' una STIMA: l'integrale trapezoidale di `chargingPower` (kW, solo BEV) nel tempo,
    accumulato solo mentre l'auto sta effettivamente caricando E la sua posizione GPS viva
    cade dentro o fuori dalla zona di casa — la stessa logica di zona che HA usa per il
    device_tracker — ma chiedendo il CONTENIMENTO in `zone.home` (`in_zona_casa`) e non
    la zona attiva, perche' un garage disegnato dentro casa non deve spostare l'energia.

    Contatore di vita (`TOTAL_INCREASING`, kWh): si mette direttamente nella dashboard
    Energia come sorgente. Casa + Fuori ≈ energia totale caricata, divisa per luogo.

    Note sull'accuratezza, da leggere prima di fidarsi del numero:
      - i campioni arrivano dal poll realtime (~120 s durante la carica) → qualche punto
        percentuale di scarto da un contatore vero. Va bene per la dashboard Energia, NON
        e' una lettura fiscale;
      - gli intervalli piu' larghi di `CHARGE_ENERGY_MAX_GAP` NON vengono integrati, cosi'
        un buco di sonno non puo' inventare energia. **Il rovescio e' un difetto noto: su
        cariche AC lente con polling rado quasi tutta la sessione cade nei buchi e il
        contatore sottostima** (misurato: 0,53 kWh contati contro ~8,2 ricavati dal SoC).
        Portato cosi' di proposito, si corregge a parte;
      - quando la posizione viva e' ignota NESSUNO dei due contatori accumula: l'energia non
        viene mai attribuita alla zona sbagliata.
    """

    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_suggested_display_precision = 2

    def __init__(self, coord, *, home: bool) -> None:
        self._home = home
        # Il prefisso "Omoda9" e' la convenzione di questo file: da li' esce l'object_id
        # `omoda9_...` dell'entity_id, e la translation_key e' quella senza prefisso.
        nome = ("Omoda9 Energia ricarica a casa" if home
                else "Omoda9 Energia ricarica fuori casa")
        super().__init__(coord, nome,
                         "energy_charged_home" if home else "energy_charged_away",
                         entity_id_format=ENTITY_ID_FORMAT)
        self._attr_icon = "mdi:home-lightning-bolt" if home else "mdi:ev-station"
        self._energia_wh: float = 0.0
        self._ultimo_ts = None
        self._ultima_potenza: float = 0.0
        self._era_attivo: bool = False

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_sensor_data()
        if last is not None and last.native_value is not None:
            try:
                val = float(last.native_value)
            except (TypeError, ValueError):
                val = None
            if val is not None and val >= 0:
                self._energia_wh = val * 1000.0

    def _campiona(self) -> None:
        """Un passo di integrazione trapezoidale, a ogni aggiornamento del coordinator."""
        try:
            potenza = float(_rt(self.coordinator, "chargingPower") or 0.0)
        except (TypeError, ValueError):
            potenza = 0.0
        carica = _in_ricarica(_rt(self.coordinator, "chargeState")) and potenza > 0
        # CONTENIMENTO in `zone.home`, non "in che zona sei": chi carica nel proprio garage
        # sta caricando a casa, e una zona piu' stretta disegnata sopra non deve spostare
        # l'energia da un contatore all'altro. Vedi `in_zona_casa` per il perche'.
        a_casa = in_zona_casa(self.hass, self.coordinator.data.get("position"))
        attivo = carica and a_casa is not None and a_casa == self._home

        ora = dt_util.utcnow()
        # si integra SOLO su un intervallo i cui DUE estremi erano attivi e vicini nel tempo
        if attivo and self._era_attivo and self._ultimo_ts is not None:
            dt_s = (ora - self._ultimo_ts).total_seconds()
            if 0 < dt_s <= CHARGE_ENERGY_MAX_GAP:
                # kW·h → Wh:  media(kW) * (s/3600) * 1000
                self._energia_wh += 0.5 * (self._ultima_potenza + potenza) * (dt_s / 3600.0) * 1000.0
        self._ultimo_ts = ora
        self._ultima_potenza = potenza if attivo else 0.0
        self._era_attivo = attivo

    def _handle_coordinator_update(self) -> None:
        self._campiona()
        super()._handle_coordinator_update()

    @property
    def available(self) -> bool:
        # Sono contatori che integrano nel TEMPO: accumulano sul trapezio fra due campioni
        # realtime consecutivi. Con l'aggiornamento automatico spento l'auto viene letta una
        # volta sola (il seed all'avvio), due campioni attivi consecutivi non arrivano mai e
        # il valore non puo' crescere → meglio UNAVAILABLE che uno zero fermo e ingannevole.
        return bool(self.coordinator.poll_enabled)

    @property
    def native_value(self) -> float:
        return round(self._energia_wh / 1000.0, 3)


class Omoda9RealtimeSensor(_Omoda9RestoreSensor):
    """Sensore generico su un campo del canale realtime (vedi `_RT_SENSORS`).

    Stesso pattern di `Omoda9Battery`/`Omoda9Speed` ma parametrico: device_class,
    unità e state_class arrivano dalla spec. `numeric=True` converte a float (None
    se non parsabile → emerge l'ultimo valore noto del RestoreSensor); `numeric=False`
    tiene il valore grezzo (codici di stato ricarica da decodificare)."""

    def __init__(self, coord, spec: _RtSpec) -> None:
        super().__init__(coord, f"Omoda9 {spec.name}", f"rt_{spec.suffix}")
        self._spec = spec
        if spec.device_class:
            self._attr_device_class = spec.device_class
        unit = _unit_for_model(spec, getattr(coord, "vehicle_model", None))
        if unit:
            self._attr_native_unit_of_measurement = unit
        if spec.state_class:
            self._attr_state_class = spec.state_class
        if spec.icon:
            self._attr_icon = spec.icon
        if spec.precision is not None:
            self._attr_suggested_display_precision = spec.precision
        if spec.diag:
            self._attr_entity_category = EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        # VOLATILE: nessun fallback all'ultimo valore noto. Se il campo è assente ora, la
        # sua condizione è finita (es. carica terminata → remainChargeTime sparisce dal
        # payload) e il valore corretto è "sconosciuto", non l'ultimo letto. Per gli altri
        # sensori vale invece la regola normale del RestoreSensor (tieni l'ultimo noto).
        if self._spec.volatile:
            return translate_status(
                self._live_value(), self.coordinator.hass.config.language
            )
        return super().native_value

    def _live_value(self):
        # campo CALCOLATO da più field realtime (es. autonomia totale = elettrica + benzina)
        if self._spec.compute is not None:
            rt = self.coordinator.data.get("realtime") or {}
            if is_reduced_snapshot(rt):
                return None
            val = self._spec.compute(rt)
            return None if (val is None or val in self._spec.invalid) else val
        raw = _rt(self.coordinator, self._spec.field)
        if raw is None:
            return None
        if self._spec.vmap is not None:
            key = raw[:-2] if raw.endswith(".0") else raw  # "0.0" → "0"
            return translate_status(
                self._spec.vmap.get(key, f"Sconosciuto ({raw})"),
                self.coordinator.hass.config.language,
            )
        if not self._spec.numeric:
            return raw
        try:
            val = float(raw)
        except (TypeError, ValueError):
            return None
        # segnaposto "nessuna lettura" (es. HV spenta) → None ⇒ resta l'ultimo valore noto
        if val in self._spec.invalid:
            return None
        if self._spec.never_decreases and self._is_below_last_known(val):
            return None
        return val * self._spec.scale if self._spec.scale is not None else val

    def _is_below_last_known(self, value: float) -> bool:
        """Tell whether a reading of a growing counter is lower than what is already known.

        It exists for the snapshot served after sleep that is not recognised by shape, for
        example the first one after Home Assistant restarts: the odometer it carries is the one
        of a previous stop, and a counter that only grows must not follow it down.

        Args:
            value: The reading just parsed, in the unit the car sends (km for the odometer).

        Returns:
            True when a last known value exists (read in this run, or restored at startup) and
            `value` is lower. False when nothing is known yet or the known value is not a number.
        """
        last_known = self._ultimo_noto if self._ultimo_noto is not None else self._restored
        try:
            return value < float(last_known)
        except (TypeError, ValueError):
            return False


class Omoda9SessionStatus(_Omoda9RestoreSensor):
    _attr_icon = "mdi:key-chain"
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coord) -> None:
        super().__init__(coord, "Omoda9 Stato sessione", "session_detail")

    def _live_value(self):
        return self.coordinator.data.get("session_detail") or None


class FunctionPermissionsSensor(Omoda9Entity, SensorEntity):
    """What the manufacturer allows on this car, function by function.

    It exists because a refused command used to be visible only at the moment it failed. The
    state is the number of functions known as not authorised; the attributes name them, and
    name the authorised ones too, so the owner can read the whole picture when wanted.
    """

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_icon = "mdi:shield-car"

    def __init__(self, coord) -> None:
        """Create the sensor.

        Args:
            coord: The coordinator of the vehicle this sensor describes.
        """
        super().__init__(coord, "Omoda9 Functions not authorised", "function_permissions",
                         object_id=f"{ID_PREFIX}_functions_not_authorised", entity_id_format=ENTITY_ID_FORMAT,
                         translation_key="functions_not_authorised")

    def _names(self, entries: list[dict]) -> list[str]:
        """Return the names of the functions in `entries`, in the language of Home Assistant.

        Args:
            entries: Dicts as `function_permissions` returns them, each with a `name`.
        """
        language = self.coordinator.hass.config.language
        return [translate_status(entry["name"], language) for entry in entries]

    @property
    def native_value(self) -> int:
        """Number of functions the car refused or the permission list denies."""
        report = self.coordinator.function_permissions()
        return len(report["refused"]) + len(report["denied"])

    @property
    def extra_state_attributes(self) -> dict:
        """The functions by group, plus when each observed refusal is tried again."""
        report = self.coordinator.function_permissions()
        language = self.coordinator.hass.config.language
        return {
            "refused_by_the_car": self._names(report["refused"]),
            "denied_by_the_permission_list": self._names(report["denied"]),
            "authorised": self._names(report["allowed"]),
            "not_known_yet": self._names(report["not_known"]),
            "retried_after": {
                translate_status(entry["name"], language): dt_util.utc_from_timestamp(entry["retry_after"]).date().isoformat()
                for entry in report["refused"]
            },
        }


class Omoda9TextSensor(_Omoda9RestoreSensor):
    """Sensore testuale diagnostico (esito ultimo comando/sveglia/sonda)."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coord, name: str, suffix: str, data_key: str, icon: str) -> None:
        super().__init__(coord, name, suffix)
        self._data_key = data_key
        self._attr_icon = icon

    def _live_value(self):
        return self.coordinator.data.get(self._data_key) or None

    @property
    def native_value(self):
        # [H9] gli esiti diagnostici (comando/sveglia/sonda) NON si ripristinano: un
        # esito vecchio dopo un restart sarebbe fuorviante (sembrerebbe l'ultima azione
        # appena eseguita). Solo il valore live; in assenza → unknown.
        return translate_status(
            self._live_value(), self.coordinator.hass.config.language
        )


class Omoda9TimestampSensor(_Omoda9RestoreSensor):
    """Timestamp diagnostico (ultimo contatto/sveglia/posizione)."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coord, name: str, suffix: str, data_key: str, icon: str) -> None:
        super().__init__(coord, name, suffix)
        self._data_key = data_key
        self._attr_icon = icon

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # [H10] device_class TIMESTAMP esige un datetime tz-aware: valida il valore
        # ripristinato (stringa ISO → parse), altrimenti None, per non emettere il
        # warning HA "Invalid datetime" e non mostrare un timestamp malformato.
        r = self._restored
        if isinstance(r, str):
            r = dt_util.parse_datetime(r)
        if not (isinstance(r, datetime) and r.tzinfo is not None):
            r = None
        self._restored = r

    def _live_value(self):
        return self.coordinator.data.get(self._data_key)


# Giorni della settimana come li numera il backend (1 = lunedì … 7 = domenica), stessa
# convenzione di `cycleData` nella ricarica programmata.
GIORNI = {1: "lun", 2: "mar", 3: "mer", 4: "gio", 5: "ven", 6: "sab", 7: "dom"}


def _minuti_locali(minuti) -> tuple[int, int] | None:
    """Convert valid API minutes to local minutes and a weekday shift."""
    try:
        m = int(minuti)
    except (TypeError, ValueError):
        return None
    if not 0 <= m < 1440:
        return None
    return api_minutes_to_local(m)


def _orario(minuti) -> str | None:
    """API minutes since midnight → local "HH:MM", or None if invalid."""
    locale = _minuti_locali(minuti)
    if locale is None:
        return None
    m = locale[0]
    return f"{m // 60:02d}:{m % 60:02d}"


def _piano_partenza(coordinator) -> dict | None:
    rt = coordinator.data.get("realtime") or {}
    piani = rt.get("appointmentTravelSetVOS")
    if isinstance(piani, list) and piani and isinstance(piani[0], dict):
        return piani[0]
    return None


def _giorni_partenza(piano: dict) -> list:
    giorni = piano.get("travelDate")
    if not isinstance(giorni, list):
        return []
    locale = _minuti_locali(piano.get("travelTime"))
    giorno_shift = locale[1] if locale is not None else 0
    return shift_weekdays(giorni, giorno_shift)


def _giorni_partenza_testo(giorni: list, language: str | None) -> str:
    return ", ".join(
        translate_status(GIORNI.get(g, str(g)), language) for g in giorni
    )


class Omoda9DeparturePlan(_Omoda9RestoreSensor):
    """Piano di partenza programmata, letto dall'auto (`appointmentTravelSetVOS`).

    **Non costa nulla:** il campo arriva già dentro il canale realtime a ogni sonda; finora lo
    buttavamo via (0 occorrenze di `appointmentTravel` in tutto il package). Questa entità è
    di sola LETTURA: il comando `appointmentTravel` non è implementato, quindi il piano si
    imposta ancora dall'app ufficiale.

    ⚠️ **`createTime`/`updateTime`/`id` NON vengono esposti, di proposito.** Sembrano dire
    quando il piano è stato impostato e invece **il backend li rigenera a ogni interrogazione**:
    misurato il 2026-08-10 confrontando due letture a 6 settimane e mezzo di distanza — il
    contenuto (`travelTime` 350, `travelDate` [1-5], `travelAppointMainId` 63372) è rimasto
    identico mentre `id`, `createTime` e `updateTime` erano cambiati e valevano l'istante
    esatto della lettura. Mostrarli significherebbe dire all'utente «impostato oggi alle 09:31»
    di un piano che non tocca da mesi.

    `travelTime` arriva come minuti del clock API. Il 2026-12-16 il valore letto da HA era
    06:25 mentre l'app mostrava 07:25; si converte quindi dal clock API all'ora locale HA.
    Quando la conversione attraversa mezzanotte, si spostano anche i giorni del piano.
    """

    _attr_icon = "mdi:calendar-arrow-right"

    def __init__(self, coord) -> None:
        super().__init__(coord, "Omoda9 Partenza programmata", "rt_partenza_programmata")

    def _piano(self) -> dict | None:
        return _piano_partenza(self.coordinator)

    def _live_value(self):
        piano = self._piano()
        if piano is None:
            return None
        # `switcher` 0 = piano memorizzato ma spento. Si dice "Disattivata" invece dell'orario:
        # mostrare un'ora per un piano che non scatterà è peggio che non mostrarla.
        # Stessa parola già usata da `APPT_CHARGE_STATE_MAP`, per non avere due vocabolari.
        if str(piano.get("switcher", "0")).strip() in ("", "0", "None", "False"):
            return "Disattivata"
        return _orario(piano.get("travelTime"))

    @property
    def extra_state_attributes(self) -> dict | None:
        piano = self._piano()
        if piano is None:
            return None
        attrs: dict = {"attiva": str(piano.get("switcher", "0")).strip() not in ("", "0", "None", "False")}
        locale = _minuti_locali(piano.get("travelTime"))
        if locale is not None:
            minuti = locale[0]
            attrs["orario"] = f"{minuti // 60:02d}:{minuti % 60:02d}"
        giorni = _giorni_partenza(piano)
        if giorni:
            attrs["giorni"] = giorni
            attrs["giorni_testo"] = _giorni_partenza_testo(
                giorni, self.coordinator.hass.config.language)
        return attrs


class Omoda9DepartureDays(_Omoda9RestoreSensor):
    """Readable weekdays for the scheduled departure, without changing its time sensor."""

    _attr_icon = "mdi:calendar-week"

    def __init__(self, coord) -> None:
        super().__init__(coord, "Omoda9 Giorni partenza programmata",
                         "rt_partenza_programmata_giorni")

    def _live_value(self):
        piano = _piano_partenza(self.coordinator)
        if piano is None:
            return None
        giorni = _giorni_partenza(piano)
        if not giorni:
            return None
        return _giorni_partenza_testo(
            giorni, self.coordinator.hass.config.language)

    @property
    def extra_state_attributes(self) -> dict | None:
        piano = _piano_partenza(self.coordinator)
        if piano is None:
            return None
        return {"attiva": str(piano.get("switcher", "0")).strip()
                not in ("", "0", "None", "False")}
