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

test("Chery card translates plug states in custom entity rows", () => {
  const context = loadCard("chery-card.js");
  const card = vm.runInContext("new CheryCard()", context);
  card.config = { language: "pl", entities: ["binary_sensor.chery_connect_charging_cable"] };
  card.content = { innerHTML: "" };
  card._collect = () => [];

  for (const [state, expected] of [["on", "Podłączony"], ["off", "Odłączony"]]) {
    const hass = {
      language: "en",
      formatEntityState: (entity) => entity.state,
      states: {
        "binary_sensor.chery_connect_charging_cable": {
          state,
          attributes: { device_class: "plug", friendly_name: "Charging cable" },
        },
      },
    };

    card._hass = hass;
    card._render(hass);

    assert.match(card.content.innerHTML, new RegExp(`<div class="val">${expected}</div>`));
  }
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
  assert.equal(temperature._text({ language: "nl" }, "title"), "Klimaat");
  assert.equal(temperature._text({ language: "it" }, "target"), "Temperatura desiderata");
  assert.equal(temperature._text({ language: "pl" }, "open_climate"), "Otwórz sterowanie klimatyzacją");
  temperature.setConfig({ language: "en" });
  assert.equal(temperature._text({ language: "pl" }, "title"), "Climate");

  const statusContext = loadCard("omoda-vehicle-status-card.js");
  const status = vm.runInContext("new OmodaVehicleStatusCard()", statusContext);
  assert.equal(status._text({ language: "nl" }, "doors"), "Deuren");
  assert.equal(status._text({ language: "it" }, "windows"), "Finestrini");
  assert.equal(status._text({ language: "pl" }, "locked"), "Zamknięty");
  assert.equal(status._text({ language: "pl" }, "alarm_armed"), "Uzbrojony");
  assert.equal(status._text({ language: "pl" }, "alarm_disarmed"), "Rozbrojony");

  const cheryContext = loadCard("chery-card.js");
  const chery = vm.runInContext("new CheryCard()", cheryContext);
  assert.equal(chery._text({ language: "nl" }, "range"), "Bereik");
  assert.equal(chery._text({ language: "it" }, "battery_low"), "Batteria scarica");
  assert.equal(chery._text({ language: "pl" }, "charging"), "Ładowanie");
  assert.equal(chery._text({}, "range"), "Range");
});

test("vehicle status summary shows alarm armed state next to closure status", () => {
  const context = loadCard("omoda-vehicle-status-card.js");
  const card = vm.runInContext("new OmodaVehicleStatusCard()", context);
  card.setConfig({ language: "pl" });
  card.content = { innerHTML: "", querySelector: () => null, querySelectorAll: () => [] };
  card._updateSvg = () => {};

  card._render({
    states: {
      "switch.chery_connect_alarm": { state: "on" },
      "binary_sensor.chery_connect_front_left_door": { state: "off" },
      "binary_sensor.chery_connect_front_right_door": { state: "off" },
      "binary_sensor.chery_connect_rear_left_door": { state: "off" },
      "binary_sensor.chery_connect_rear_right_door": { state: "off" },
    },
  });

  assert.match(card.content.innerHTML, /Wszystko zamknięte/);
  assert.match(card.content.innerHTML, /Alarm: Uzbrojony/);
  assert.match(card.content.innerHTML, /data-entity="switch\.chery_connect_alarm"/);
  assert.match(card.content.innerHTML, /<span class="row-label">Alarm<\/span>/);
  assert.match(card.content.innerHTML, /<span class="row-state">Uzbrojony<\/span>/);
});

test("vehicle status translates charging cable on and off states", () => {
  const context = loadCard("omoda-vehicle-status-card.js");
  const card = vm.runInContext("new OmodaVehicleStatusCard()", context);
  card.setConfig({ language: "pl" });
  card.content = { innerHTML: "", querySelector: () => null, querySelectorAll: () => [] };
  card._updateSvg = () => {};
  const hass = {
    states: {
      "binary_sensor.chery_connect_charging_cable": { state: "on" },
    },
  };

  card._render(hass);
  assert.match(card.content.innerHTML, /<span class="row-state">Podłączony<\/span>/);
  assert.doesNotMatch(card.content.innerHTML, /<span class="row-state">on<\/span>/);

  hass.states["binary_sensor.chery_connect_charging_cable"].state = "off";
  card._render(hass);
  assert.match(card.content.innerHTML, /<span class="row-state">Odłączony<\/span>/);
  assert.doesNotMatch(card.content.innerHTML, /<span class="row-state">off<\/span>/);
});

test("vehicle status marks a disarmed alarm as warning", () => {
  const context = loadCard("omoda-vehicle-status-card.js");
  const card = vm.runInContext("new OmodaVehicleStatusCard()", context);
  card.setConfig({ language: "pl" });
  card.content = { innerHTML: "", querySelector: () => null, querySelectorAll: () => [] };
  card._updateSvg = () => {};

  card._render({
    states: {
      "switch.chery_connect_alarm": { state: "off" },
    },
  });

  assert.match(card.content.innerHTML, /alarm-summary warning/);
  assert.match(card.content.innerHTML, /status-row active[^"]*"[^>]*data-entity="switch\.chery_connect_alarm"/);
  assert.match(card.content.innerHTML, /<span class="row-state">Rozbrojony<\/span>/);
});

test("vehicle status summary hides unknown alarm state", () => {
  const context = loadCard("omoda-vehicle-status-card.js");
  const card = vm.runInContext("new OmodaVehicleStatusCard()", context);
  card.setConfig({ language: "pl" });
  card.content = { innerHTML: "", querySelector: () => null, querySelectorAll: () => [] };
  card._updateSvg = () => {};

  card._render({
    states: {
      "switch.chery_connect_alarm": { state: "unknown" },
    },
  });

  assert.doesNotMatch(card.content.innerHTML, /alarm-summary/);
  assert.doesNotMatch(card.content.innerHTML, /Alarm:/);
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

test("vehicle status hides entities with unknown state", () => {
  const context = loadCard("omoda-vehicle-status-card.js");
  const card = vm.runInContext("new OmodaVehicleStatusCard()", context);
  card.setConfig({});
  card.content = { innerHTML: "", querySelector: () => null, querySelectorAll: () => [] };
  card._updateSvg = () => {};

  const hass = {
    states: {
      "binary_sensor.chery_connect_front_left_door": { state: "unknown" },
      "binary_sensor.chery_connect_front_right_door": { state: "off" },
      "binary_sensor.chery_connect_rear_left_door": { state: "on" },
      "binary_sensor.chery_connect_rear_right_door": { state: "unknown" },
    },
  };

  card._render(hass);

  assert.doesNotMatch(card.content.innerHTML, /data-entity="binary_sensor\.chery_connect_front_left_door"/);
  assert.doesNotMatch(card.content.innerHTML, /data-entity="binary_sensor\.chery_connect_rear_right_door"/);
  assert.match(card.content.innerHTML, /data-entity="binary_sensor\.chery_connect_front_right_door"/);
  assert.match(card.content.innerHTML, /data-entity="binary_sensor\.chery_connect_rear_left_door"/);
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
        attributes: { temperature: 21 },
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

test("temperature reading opens the climate entity's more-info controls", async () => {
  const context = loadCard("omoda-temperature-card.js");
  const card = vm.runInContext("new OmodaTemperatureCard()", context);
  card.setConfig({});
  const climateSection = {
    getAttribute: () => "climate.chery_connect_climate",
  };
  card.content = {
    innerHTML: "",
    contains: (element) => element === climateSection,
  };
  card._hass = {
    language: "en",
    states: {
      "climate.chery_connect_climate": {
        state: "off",
        attributes: { temperature: 22 },
      },
    },
  };
  const events = [];
  card.dispatchEvent = (event) => events.push(event);

  card._render(card._hass);
  assert.match(card.content.innerHTML, /data-climate-entity="climate\.chery_connect_climate"/);
  assert.doesNotMatch(card.content.innerHTML, /Dotknij, aby zmienić|class="adjust"/);
  assert.match(card.content.innerHTML, /data-action="down"[^>]*>−/);
  assert.match(card.content.innerHTML, /data-action="up"[^>]*>\+/);
  assert.match(card.content.innerHTML, /class="power-quick/);

  await card._handleClick({
    target: { closest: (selector) => selector === "[data-climate-entity]" ? climateSection : null },
  });

  assert.equal(events.length, 1);
  assert.equal(events[0].type, "hass-more-info");
  assert.equal(events[0].detail.entityId, "climate.chery_connect_climate");
});

test("quick climate button toggles hvac mode without opening more-info", async () => {
  const context = loadCard("omoda-temperature-card.js");
  const card = vm.runInContext("new OmodaTemperatureCard()", context);
  const calls = [];
  const button = {
    getAttribute: (name) => name === "data-action" ? "power" : null,
  };
  card.content = {
    innerHTML: "",
    contains: (element) => element === button,
  };
  card._hass = {
    states: {
      "climate.chery_connect_climate": { state: "heat_cool" },
    },
    callService: (...args) => calls.push(args),
  };
  card._climateId = "climate.chery_connect_climate";
  card.dispatchEvent = () => assert.fail("power button should not open more-info");

  await card._handleClick({
    target: { closest: (selector) => selector === "button" ? button : null },
  });

  assert.deepEqual(JSON.parse(JSON.stringify(calls)), [[
    "climate",
    "set_hvac_mode",
    { entity_id: "climate.chery_connect_climate", hvac_mode: "off" },
  ]]);
});

test("temperature step buttons set the climate target by its configured step", async () => {
  const context = loadCard("omoda-temperature-card.js");
  const card = vm.runInContext("new OmodaTemperatureCard()", context);
  const calls = [];
  const button = {
    getAttribute: (name) => name === "data-action" ? "up" : null,
  };
  card.content = { contains: (element) => element === button };
  card._hass = {
    states: {
      "climate.chery_connect_climate": {
        state: "heat_cool",
        attributes: { temperature: 21, min_temp: 16, max_temp: 30, target_temp_step: 1 },
      },
    },
    callService: (...args) => calls.push(args),
  };
  card._climateId = "climate.chery_connect_climate";

  await card._handleClick({
    target: { closest: (selector) => selector === "button" ? button : null },
  });

  assert.deepEqual(JSON.parse(JSON.stringify(calls)), [[
    "climate",
    "set_temperature",
    { entity_id: "climate.chery_connect_climate", temperature: 22 },
  ]]);
});

test("temperature reading opens climate controls from the keyboard", () => {
  const context = loadCard("omoda-temperature-card.js");
  const card = vm.runInContext("new OmodaTemperatureCard()", context);
  const climateSection = {
    getAttribute: () => "climate.chery_connect_climate",
  };
  card.content = { contains: (element) => element === climateSection };
  const events = [];
  card.dispatchEvent = (event) => events.push(event);
  let prevented = false;

  card._handleKeydown({
    key: "Enter",
    target: { closest: (selector) => selector === "[data-climate-entity]" ? climateSection : null },
    preventDefault: () => { prevented = true; },
  });

  assert.equal(prevented, true);
  assert.equal(events[0].detail.entityId, "climate.chery_connect_climate");
});
