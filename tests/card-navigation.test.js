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
