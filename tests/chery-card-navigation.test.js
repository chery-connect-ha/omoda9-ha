const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");

test("vehicle hero uses a Home Assistant internal link to the device", () => {
  const source = fs.readFileSync(
    path.join(__dirname, "../custom_components/chery_connect/lovelace/chery-card.js"),
    "utf8"
  );
  const context = vm.createContext({
    Event,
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
