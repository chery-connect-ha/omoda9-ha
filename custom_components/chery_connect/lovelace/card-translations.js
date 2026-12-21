(function () {
  "use strict";

  const strings = {
    en: {
      chery: {
        locked: "Locked", unlocked: "Unlocked", charging: "Charging", idle: "Idle",
        range: "Range", odometer: "Odometer", cable: "Cable", plugged: "Plugged in",
        unplugged: "Unplugged", battery_low: "Battery low", offline: "Offline",
        details: "Details", more: "More", error: "Chery card error",
      },
      temperature: {
        title: "Climate", driver: "Driver", passenger: "Passenger",
        rear_left: "Rear left", rear_right: "Rear right", windshield: "Windshield",
        defog: "Windscreen defog", steering: "Steering wheel", rear_glass: "Rear window",
        cooling: "Cool everything", heating: "Heat everything", on: "On", off: "Off",
        no_climate: "No climate control", climate_on: "On", climate_off: "Off",
        unavailable: "Unavailable", presets: "Climate presets", target: "Target temperature",
        decrease: "Decrease temperature", increase: "Increase temperature",
        open_climate: "Open climate controls",
        power_on: "Turn off climate", power_off: "Turn on climate",
        empty: "No climate entity found. Set climate_entity in the card configuration.",
        comfort: "Cabin comfort controls", cabin: "Top view of the cabin",
        comfort_fallback: "Comfort", heating_label: "Heating", ventilation: "Ventilation",
        seat: "seat", command_error: "Could not execute command",
      },
      tyre: {
        title: "Tyre monitoring", subtitle: "Pressure and temperature",
        front_left: "Front left", front_right: "Front right",
        rear_left: "Rear left", rear_right: "Rear right", missing: "No data",
        active: "Active", clear: "Clear", warning: "Tyre warning",
        hint: "Data will appear after vehicle telemetry is received.",
        image: "Top view of the vehicle and wheels",
      },
      status: {
        title: "Vehicle status", subtitle: "Doors, windows and body elements",
        doors: "Doors", windows: "Windows", other: "Other",
        front_left: "Front left", front_right: "Front right",
        rear_left: "Rear left", rear_right: "Rear right", sunroof: "Sunroof",
        blind: "Sunroof blind", hood: "Bonnet", trunk: "Tailgate",
        tailgate_moving: "Tailgate moving", lock: "Central locking",
        missing: "No data", locked: "Locked", unlocked: "Unlocked",
        moving: "Moving", resting: "Resting", open_blind: "Open",
        closed_blind: "Closed", open: "Open", closed: "Closed",
        alarm: "Alarm", alarm_armed: "Armed", alarm_disarmed: "Disarmed",
        charging_cable: "Charging cable", charging_status: "Charging status",
        summary_open: "open / active", summary_closed: "Everything closed",
        summary_waiting: "Waiting for data", load_error: "Could not load vehicle graphic",
        load_failed: "OMODA vehicle status: unable to load vehicle SVG",
        image: "Top view of the vehicle",
      },
    },
    nl: {
      chery: {
        locked: "Vergrendeld", unlocked: "Ontgrendeld", charging: "Opladen", idle: "Inactief",
        range: "Bereik", odometer: "Kilometerstand", cable: "Kabel", plugged: "Aangesloten",
        unplugged: "Niet aangesloten", battery_low: "Laag batterijniveau", offline: "Offline",
        details: "Details", more: "Meer", error: "Fout in Chery-kaart",
      },
      temperature: {
        title: "Klimaat", driver: "Bestuurder", passenger: "Passagier",
        rear_left: "Linksachter", rear_right: "Rechtsachter", windshield: "Voorruit",
        defog: "Voorruit ontwasemen", steering: "Stuurwiel", rear_glass: "Achterruit",
        cooling: "Alles koelen", heating: "Alles verwarmen", on: "Aan", off: "Uit",
        no_climate: "Geen klimaatregeling", climate_on: "Aan", climate_off: "Uit",
        unavailable: "Niet beschikbaar", presets: "Klimaatpresets", target: "Doeltemperatuur",
        decrease: "Temperatuur verlagen", increase: "Temperatuur verhogen",
        open_climate: "Open klimaatbediening",
        power_on: "Klimaat uitschakelen", power_off: "Klimaat inschakelen",
        empty: "Geen klimaat-entiteit gevonden. Stel climate_entity in de kaartconfiguratie in.",
        comfort: "Comfortbediening in de cabine", cabin: "Bovenaanzicht van de cabine",
        comfort_fallback: "Comfort", heating_label: "Verwarming", ventilation: "Ventilatie",
        seat: "stoel", command_error: "Kon commando niet uitvoeren",
      },
      tyre: {
        title: "Bandmonitoring", subtitle: "Bandenspanning en temperatuur",
        front_left: "Voorlinks", front_right: "Voorrechts", rear_left: "Achterlinks",
        rear_right: "Achterrechts", missing: "Geen gegevens", active: "Actief",
        clear: "Geen waarschuwing", warning: "Bandwaarschuwing",
        hint: "Gegevens verschijnen na ontvangst van voertuigtelemetrie.",
        image: "Bovenaanzicht van auto en banden",
      },
      status: {
        title: "Voertuigstatus", subtitle: "Deuren, ramen en carrosserie",
        doors: "Deuren", windows: "Ramen", other: "Overig",
        front_left: "Voorlinks", front_right: "Voorrechts", rear_left: "Achterlinks",
        rear_right: "Achterrechts", sunroof: "Zonnedak", blind: "Zonnedakrolgordijn",
        hood: "Motorkap", trunk: "Kofferbak", tailgate_moving: "Kofferbak in beweging",
        lock: "Central vergrendeling", missing: "Geen gegevens", locked: "Vergrendeld",
        unlocked: "Ontgrendeld", moving: "In beweging", resting: "Rustend",
        open_blind: "Geopend", closed_blind: "Gesloten", open: "Open", closed: "Gesloten",
        alarm: "Alarm", alarm_armed: "Ingeschakeld", alarm_disarmed: "Uitgeschakeld",
        charging_cable: "Laadkabel", charging_status: "Laadstatus",
        summary_open: "open / actief", summary_closed: "Alles gesloten",
        summary_waiting: "Wachten op gegevens", load_error: "Kon voertuigafbeelding niet laden",
        load_failed: "OMODA voertuigstatus: voertuig-SVG kon niet worden geladen",
        image: "Bovenaanzicht van het voertuig",
      },
    },
    it: {
      chery: {
        locked: "Bloccato", unlocked: "Sbloccato", charging: "In carica", idle: "Inattivo",
        range: "Autonomia", odometer: "Contachilometri", cable: "Cavo", plugged: "Collegato",
        unplugged: "Scollegato", battery_low: "Batteria scarica", offline: "Offline",
        details: "Dettagli", more: "Altro", error: "Errore carta Chery",
      },
      temperature: {
        title: "Clima", driver: "Guidatore", passenger: "Passeggero",
        rear_left: "Posteriore sinistro", rear_right: "Posteriore destro",
        windshield: "Parabrezza", defog: "Disappannamento parabrezza", steering: "Volante",
        rear_glass: "Vetro posteriore", cooling: "Raffreddamento completo",
        heating: "Riscaldamento completo", on: "Acceso", off: "Spento",
        no_climate: "Nessun climatizzatore", climate_on: "Acceso", climate_off: "Spento",
        unavailable: "Non disponibile", presets: "Preset clima", target: "Temperatura desiderata",
        decrease: "Riduci temperatura", increase: "Aumenta temperatura",
        open_climate: "Apri controlli clima",
        power_on: "Spegni climatizzatore", power_off: "Accendi climatizzatore",
        empty: "Nessuna entità climatizzazione trovata. Imposta climate_entity nella configurazione della carta.",
        comfort: "Controlli comfort abitacolo", cabin: "Vista dall'alto dell'abitacolo",
        comfort_fallback: "Comfort", heating_label: "Riscaldamento", ventilation: "Ventilazione",
        seat: "sedile", command_error: "Impossibile eseguire il comando",
      },
      tyre: {
        title: "Monitoraggio pneumatici", subtitle: "Pressione e temperatura",
        front_left: "Anteriore sinistro", front_right: "Anteriore destro",
        rear_left: "Posteriore sinistro", rear_right: "Posteriore destro",
        missing: "Nessun dato", active: "Attivo", clear: "Nessuna segnalazione",
        warning: "Avviso pneumatici",
        hint: "I dati verranno visualizzati dopo la ricezione della telemetria.",
        image: "Vista dall'alto dell'auto e delle ruote",
      },
      status: {
        title: "Stato veicolo", subtitle: "Portiere, finestrini e elementi carrozzeria",
        doors: "Portiere", windows: "Finestrini", other: "Altro",
        front_left: "Anteriore sinistra", front_right: "Anteriore destra",
        rear_left: "Posteriore sinistra", rear_right: "Posteriore destra",
        sunroof: "Tetto apribile", blind: "Oscurante tetto", hood: "Cofano",
        trunk: "Bagagliaio", tailgate_moving: "Bagagliaio in movimento",
        lock: "Chiusura centralizzata", missing: "Nessun dato", locked: "Bloccato",
        unlocked: "Sbloccato", moving: "In movimento", resting: "A riposo",
        open_blind: "Aperto", closed_blind: "Chiuso", open: "Aperto", closed: "Chiuso",
        alarm: "Allarme", alarm_armed: "Inserito", alarm_disarmed: "Disinserito",
        charging_cable: "Cavo di ricarica", charging_status: "Stato ricarica",
        summary_open: "aperti / attivi", summary_closed: "Tutto chiuso",
        summary_waiting: "In attesa dei dati", load_error: "Impossibile caricare la grafica del veicolo",
        load_failed: "OMODA stato veicolo: impossibile caricare il SVG",
        image: "Vista dall'alto del veicolo",
      },
    },
    pl: {
      chery: {
        locked: "Zablokowany", unlocked: "Odblokowany", charging: "Ładowanie", idle: "Bezczynny",
        range: "Zasięg", odometer: "Drogomierz", cable: "Kabel", plugged: "Podłączony",
        unplugged: "Odłączony", battery_low: "Niski poziom baterii", offline: "Offline",
        details: "Szczegóły", more: "Więcej", error: "Błąd karty Chery",
      },
      temperature: {
        title: "Klimat", driver: "Kierowca", passenger: "Pasażer",
        rear_left: "Tył lewy", rear_right: "Tył prawy", windshield: "Przednia szyba",
        defog: "Odparowanie szyby", steering: "Kierownica", rear_glass: "Tylna szyba",
        cooling: "Całe chłodzenie", heating: "Całe ogrzewanie", on: "Wł.", off: "Wył.",
        no_climate: "Brak klimatyzacji", climate_on: "Włączona", climate_off: "Wyłączona",
        unavailable: "Niedostępna", presets: "Presety klimatyzacji", target: "Temperatura docelowa",
        decrease: "Zmniejsz temperaturę", increase: "Zwiększ temperaturę",
        open_climate: "Otwórz sterowanie klimatyzacją",
        power_on: "Wyłącz klimatyzację", power_off: "Włącz klimatyzację",
        empty: "Nie znaleziono encji klimatyzacji. Ustaw climate_entity w konfiguracji karty.",
        comfort: "Sterowanie komfortem w kabinie", cabin: "Widok kabiny samochodu z góry",
        comfort_fallback: "Komfort", heating_label: "Ogrzewanie", ventilation: "Wentylacja",
        seat: "fotel", command_error: "Nie udało się wykonać polecenia",
      },
      tyre: {
        title: "Monitoring opon", subtitle: "Ciśnienie i temperatura",
        front_left: "Przednia lewa", front_right: "Przednia prawa",
        rear_left: "Tylna lewa", rear_right: "Tylna prawa", missing: "Brak danych",
        active: "Aktywne", clear: "Brak", warning: "Ostrzeżenie opon",
        hint: "Dane pojawią się po otrzymaniu telemetrii z samochodu.",
        image: "Widok samochodu i kół z góry",
      },
      status: {
        title: "Stan pojazdu", subtitle: "Drzwi, okna i elementy nadwozia",
        doors: "Drzwi", windows: "Okna", other: "Pozostałe",
        front_left: "Przednie lewe", front_right: "Przednie prawe",
        rear_left: "Tylne lewe", rear_right: "Tylne prawe", sunroof: "Szyberdach",
        blind: "Roleta szyberdachu", hood: "Maska", trunk: "Klapa bagażnika",
        tailgate_moving: "Klapa bagażnika w ruchu", lock: "Centralny zamek",
        missing: "Brak danych", locked: "Zamknięty", unlocked: "Otwarty",
        moving: "W ruchu", resting: "Spoczynek", open_blind: "Odsłonięta",
        closed_blind: "Zasłonięta", open: "Otwarte", closed: "Zamknięte",
        alarm: "Alarm", alarm_armed: "Uzbrojony", alarm_disarmed: "Rozbrojony",
        charging_cable: "Przewód ładowania", charging_status: "Stan ładowania",
        summary_open: "otwartych / aktywnych", summary_closed: "Wszystko zamknięte",
        summary_waiting: "Oczekiwanie na dane", load_error: "Nie udało się załadować grafiki pojazdu",
        load_failed: "OMODA status pojazdu: nie udało się załadować SVG",
        image: "Widok samochodu z góry",
      },
    },
  };

  function getLanguage(hass, config) {
    const configured = config && config.language;
    const localeLanguage = hass && (hass.locale && hass.locale.language || hass.language);
    const raw = configured || localeLanguage || "en";
    const language = String(raw).toLowerCase().replace("_", "-").split("-")[0];
    return Object.prototype.hasOwnProperty.call(strings, language) ? language : "en";
  }

  function translate(card, hass, config, key) {
    const language = getLanguage(hass, config);
    return (strings[language][card] && strings[language][card][key])
      || (strings.en[card] && strings.en[card][key])
      || key;
  }

  window.CheryCardTranslations = Object.freeze({
    getLanguage,
    translate,
  });
})();
