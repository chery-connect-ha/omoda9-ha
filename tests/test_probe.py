"""Sonda posizione (`probe.py`): il messaggio di stato non deve rivelare dove sei.

Il difetto vero, trovato in campo il 2026-07-20: il messaggio della sonda finisce come
STATO di un sensore — quindi nel database di Home Assistant, nel file «Scarica
diagnostica» e nel log dell'integrazione. Ci scriveva dentro «lat=…, lon=…»: la
posizione dell'auto usciva in chiaro da tre canali diversi.

Il fix è a monte (togliere le coordinate dal messaggio, non filtrarle a valle in tre
posti), quindi il posto giusto dove verificarlo è qui, alla sorgente. La posizione deve
comunque continuare ad arrivare al device_tracker, che è tutto un altro percorso.
"""
from __future__ import annotations

import fixtures as FX

LAT, LON = 40.904308, 14.349437


def _realtime_con_posizione():
    """Risposta realtime dell'auto sveglia, con coordinate e telemetria ricca."""
    return {"code": "000000", "data": {
        "lat": str(LAT), "lon": str(LON), "altitude": "120.5", "direction": "180",
        "vehicleSpeed": "0", "odometer": "4062", "dumpEnergy": "68",
        "electricRange": "3260", "onlineStatus": "1"}}


def test_il_messaggio_sonda_non_contiene_le_coordinate(core, cloud):
    """`probe_status` non deve mai contenere lat/lon: è pubblicato e persistito."""
    probe = core["probe"]
    ctx = _ctx()
    cloud.on("/asr/manager/realtime", _realtime_con_posizione())
    cloud.on("/asc/vehicleControl/queryVehicleLocation", {"code": "A07900"})
    cloud.on("/asd/travelManage/travelQuery", {"code": "A07900"})

    messaggi: list[str] = []
    probe.probe_once(ctx, messaggi.append, force=True)

    testo = " ".join(messaggi)
    assert str(LAT) not in testo, "latitudine nel messaggio della sonda"
    assert str(LON) not in testo, "longitudine nel messaggio della sonda"
    assert "120.5" not in testo, "altitudine nel messaggio della sonda"


def test_il_messaggio_sonda_non_espone_la_telemetria(core, cloud):
    """I dettagli tecnici restano in `rich`, ma non entrano nel testo persistito."""
    probe = core["probe"]
    ctx = _ctx()
    cloud.on("/asr/manager/realtime", _realtime_con_posizione())
    cloud.on("/asc/vehicleControl/queryVehicleLocation", {"code": "A07900"})
    cloud.on("/asd/travelManage/travelQuery", {"code": "A07900"})

    messaggi: list[str] = []
    probe.probe_once(ctx, messaggi.append, force=True)

    testo = " ".join(messaggi)
    assert "odometer=" not in testo
    assert "dumpEnergy=" not in testo
    assert "electricRange=" not in testo
    assert "vehicleSpeed=" not in testo


def test_la_posizione_arriva_comunque_al_device_tracker(core, cloud):
    """La posizione non si perde: `on_data` riceve i dati GREZZI (con lat/lon), che è il
    canale del device_tracker — separato dal messaggio leggibile."""
    probe = core["probe"]
    ctx = _ctx()
    cloud.on("/asr/manager/realtime", _realtime_con_posizione())
    cloud.on("/asc/vehicleControl/queryVehicleLocation", {"code": "A07900"})
    cloud.on("/asd/travelManage/travelQuery", {"code": "A07900"})

    ricevuti: dict = {}
    probe.probe_once(ctx, lambda m: None, force=True, on_data=ricevuti.update)

    assert ricevuti.get("lat") == str(LAT), "la posizione non è arrivata a on_data"
    assert ricevuti.get("lon") == str(LON)


def test_il_piano_partenza_arriva_dal_body_realtime(core, cloud):
    """Il piano già presente nel body realtime arriva al coordinator senza una query nuova."""
    piano = {
        "switcher": 0,
        "travelTime": 350,
        "travelDate": [1, 2, 3, 4, 5],
    }
    cloud.on("/asr/manager/realtime", {
        "code": "000000",
        "body": {"appointmentTravelSetVOS": [piano]},
    })
    cloud.on("/asc/vehicleControl/queryVehicleLocation", {"code": "A07900"})
    cloud.on("/asd/travelManage/travelQuery", {"code": "A07900"})
    ricevuti: dict = {}

    result = core["probe"].probe_once(
        _ctx(), lambda _message: None, force=True, on_data=ricevuti.update
    )

    assert result["got_data"] is True
    assert result["got_realtime"] is True
    assert ricevuti["appointmentTravelSetVOS"] == [piano]


def test_errore_realtime_senza_payload_non_pubblica_piano(core, cloud):
    """Una risposta di errore senza body non deve sembrare un nuovo snapshot."""
    cloud.on("/asr/manager/realtime", {"code": "A07900"})
    cloud.on("/asc/vehicleControl/queryVehicleLocation", {"code": "A07900"})
    cloud.on("/asd/travelManage/travelQuery", {"code": "A07900"})
    ricevuti: dict = {}

    result = core["probe"].probe_once(
        _ctx(), lambda _message: None, force=True, on_data=ricevuti.update
    )

    assert result["got_data"] is False
    assert ricevuti == {}


def test_la_sonda_usa_il_monitor_diagnostico_invece_di_scrivere_in_silenzio(core, cloud):
    """Senza monitor la sonda non crea un file diretto; con monitor invia eventi redatti."""
    probe = core["probe"]
    ctx = _ctx()
    eventi = []
    ctx.diag_hook = lambda tipo, **campi: eventi.append((tipo, campi))
    cloud.on("/asr/manager/realtime", _realtime_con_posizione())
    cloud.on("/asc/vehicleControl/queryVehicleLocation", {"code": "A07900"})
    cloud.on("/asd/travelManage/travelQuery", {"code": "A07900"})

    probe.probe_once(ctx, lambda m: None, force=True)

    assert eventi
    assert eventi[-1][0] == "probe"


def test_online_status_zero_rende_offline_anche_con_payload(core, cloud):
    """Un payload REST con onlineStatus=0 è uno snapshot, non prova che l'auto sia sveglia."""
    probe = core["probe"]
    ctx = _ctx()
    cloud.on("/asr/manager/realtime", {
        "code": "000000",
        "data": {"onlineStatus": "0", "odometer": "9124"},
    })
    cloud.on("/asc/vehicleControl/queryVehicleLocation", {"code": "A07900"})
    cloud.on("/asd/travelManage/travelQuery", {"code": "A07900"})
    ricevuti: dict = {}

    result = probe.probe_once(
        ctx, lambda _message: None, force=True, on_data=ricevuti.update
    )

    assert result["got_data"] is True
    assert result["online"] is False
    assert ricevuti == {}


def _ctx():
    from custom_components.chery_connect.core.context import CoreCtx
    return CoreCtx(vin=FX.VIN, tuserid=FX.TUSERID, pin=FX.PIN, email=FX.EMAIL,
                   tsp_host=FX.TSP_HOST, bff=FX.BFF)
