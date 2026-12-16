const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

const loadCard = (file) => {
  const source = fs.readFileSync(
    path.join(__dirname, "../custom_components/chery_connect/lovelace", file),
    "utf8"
  );
  const context = vm.createContext({
    CustomEvent,
    HTMLElement: class {
      appendChild() {}
    },
    customElements: {
      get: () => undefined,
      define: () => {},
    },
    window: { customCards: [] },
  });
  if (file !== "card-translations.js") {
    const translations = fs.readFileSync(
      path.join(__dirname, "../custom_components/chery_connect/lovelace/card-translations.js"),
      "utf8"
    );
    vm.runInContext(translations, context);
  }
  vm.runInContext(source, context);
  return context;
};

test("Chery card hero uses an internal link to the device", () => {
  const context = loadCard("chery-card.js");
  const card = vm.runInContext("new CheryCard()", context);
  card.config = { show_all: false };
  card.content = { innerHTML: "" };
  card._collect = () => [{
    id: "sensor.car",
    key: "car",
    s: { attributes: { friendly_name: "Omoda 9" }, state: "ok" },
  }];
  card._deviceId = () => "car-id";

  card._render({ states: {} });

  assert.match(
    card.content.innerHTML,
    /<a class="hero-link" href="\/config\/devices\/device\/car-id">/
  );
  assert.doesNotMatch(card.content.innerHTML, /data-device=/);
});

test("tyre card vehicle image uses an internal link to the device", () => {
  const context = loadCard("omoda-tyre-card.js");
  const card = vm.runInContext("new OmodaTyreCard()", context);
  card.setConfig({});
  card._hass = {
    entities: {
      "sensor.chery_connect_tire_pressure_front_left": { device_id: "car-id" },
    },
    states: {},
  };
  card.content = { innerHTML: "" };

  card._render();

  assert.match(
    card.content.innerHTML,
    /<a class="vehicle-link" href="\/config\/devices\/device\/car-id"><img class="vehicle"/
  );
});

test("bundled cards translate built-in labels for supported languages", () => {
  const tyreContext = loadCard("omoda-tyre-card.js");
  const tyre = vm.runInContext("new OmodaTyreCard()", tyreContext);
  assert.equal(tyre._text({ language: "nl" }, "title"), "Bandmonitoring");
  assert.equal(tyre._text({ language: "it" }, "title"), "Monitoraggio pneumatici");
  assert.equal(tyre._text({ language: "pl" }, "title"), "Monitoring opon");

  const temperatureContext = loadCard("omoda-temperature-card.js");
  const temperature = vm.runInContext("new OmodaTemperatureCard()", temperatureContext);
  assert.equal(temperature._text({ language: "nl" }, "title"), "Temperatuur");
  assert.equal(temperature._text({ language: "it" }, "target"), "Temperatura desiderata");
  assert.equal(temperature._text({ language: "pl" }, "power_on"), "Wyłącz klimatyzację");
  temperature.setConfig({ language: "en" });
  assert.equal(temperature._text({ language: "pl" }, "title"), "Temperature");

  const statusContext = loadCard("omoda-vehicle-status-card.js");
  const status = vm.runInContext("new OmodaVehicleStatusCard()", statusContext);
  assert.equal(status._text({ language: "nl" }, "doors"), "Deuren");
  assert.equal(status._text({ language: "it" }, "windows"), "Finestrini");
  assert.equal(status._text({ language: "pl" }, "locked"), "Zamknięty");

  const cheryContext = loadCard("chery-card.js");
  const chery = vm.runInContext("new CheryCard()", cheryContext);
  assert.equal(chery._text({ language: "nl" }, "range"), "Bereik");
  assert.equal(chery._text({ language: "it" }, "battery_low"), "Batteria scarica");
  assert.equal(chery._text({ language: "pl" }, "charging"), "Ładowanie");
  assert.equal(chery._text({}, "range"), "Range");
});

test("vehicle status groups collapse by default and expand for new alerts", () => {
  const context = loadCard("omoda-vehicle-status-card.js");
  const card = vm.runInContext("new OmodaVehicleStatusCard()", context);
  card.setConfig({});
  const content = {
    innerHTML: "",
    querySelector: () => null,
    querySelectorAll() {
      return Array.from(
        this.innerHTML.matchAll(/<details class="status-group" data-group="([^"]+)" open>/g),
        (match) => ({ dataset: { group: match[1] } })
      );
    },
  };
  card.content = content;
  card._updateSvg = () => {};
  const hass = { states: {} };

  card._render(hass);
  assert.match(content.innerHTML, /<details class="status-group" data-group="doors">/);
  assert.match(content.innerHTML, /<details class="status-group" data-group="windows">/);

  hass.states["binary_sensor.chery_connect_front_left_door"] = { state: "on" };
  card._render(hass);
  assert.match(content.innerHTML, /<details class="status-group" data-group="doors" open>/);

  content.innerHTML = content.innerHTML.replace(
    'data-group="doors" open>',
    'data-group="doors">'
  );
  card._render(hass);
  assert.match(content.innerHTML, /<details class="status-group" data-group="doors">/);

  hass.states["binary_sensor.chery_connect_front_left_door"] = { state: "off" };
  card._render(hass);
  hass.states["binary_sensor.chery_connect_front_left_door"] = { state: "on" };
  card._render(hass);
  assert.match(content.innerHTML, /<details class="status-group" data-group="doors" open>/);
});

test("temperature card renders localized seat labels without a position-before-definition error", () => {
  const context = loadCard("omoda-temperature-card.js");
  const card = vm.runInContext("new OmodaTemperatureCard()", context);
  card.setConfig({
    seats: [{
      position: "driver",
      heating: "switch.chery_connect_driver_seat_heating",
      ventilation: "switch.chery_connect_driver_seat_ventilation",
    }],
    comfort_controls: [],
  });
  card._hass = {
    language: "nl",
    states: {
      "climate.chery_connect_climate": {
        state: "heat",
        attributes: { temperature: 21, min_temp: 16, max_temp: 30, target_temp_step: 0.5 },
      },
      "switch.chery_connect_driver_seat_heating": { state: "off", attributes: {} },
      "switch.chery_connect_driver_seat_ventilation": { state: "off", attributes: {} },
    },
  };
  card.content = { innerHTML: "" };

  card._render(card._hass);

  assert.match(card.content.innerHTML, /Verwarming: Bestuurder/);
  assert.match(card.content.innerHTML, /Temperatuur/);
});
