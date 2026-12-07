class OmodaTyreCard extends HTMLElement {
  setConfig(config) {
    const defaults = [
      {
        position: "front_left",
        label: "Przednia L",
        pressure: "sensor.chery_connect_tire_pressure_front_left",
        temperature: "sensor.chery_connect_tire_temperature_front_left",
      },
      {
        position: "front_right",
        label: "Przednia P",
        pressure: "sensor.chery_connect_tire_pressure_front_right",
        temperature: "sensor.chery_connect_tire_temperature_front_right",
      },
      {
        position: "rear_left",
        label: "Tylna L",
        pressure: "sensor.chery_connect_tire_pressure_rear_left",
        temperature: "sensor.chery_connect_tire_temperature_rear_left",
      },
      {
        position: "rear_right",
        label: "Tylna P",
        pressure: "sensor.chery_connect_tire_pressure_rear_right",
        temperature: "sensor.chery_connect_tire_temperature_rear_right",
      },
    ];
    const supplied = config || {};
    this.config = Object.assign({ title: "Monitoring opon" }, supplied);
    this.config.tires = defaults.map((tire) => {
      const custom = Array.isArray(supplied.tires)
        ? supplied.tires.find((item) => item && item.position === tire.position) : null;
      return Object.assign({}, tire, custom || {});
    });
  }

  getCardSize() {
    return 5;
  }

  _escape(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, (char) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
  }

  _available(state) {
    return state && !["unknown", "unavailable", ""].includes(state.state);
  }

  _value(state) {
    if (!this._available(state)) return "—";
    if (this._hass && typeof this._hass.formatEntityState === "function") {
      return this._hass.formatEntityState(state);
    }
    const unit = state.attributes.unit_of_measurement;
    return unit ? `${state.state} ${unit}` : state.state;
  }

  _tireMarkup(tire, side) {
    const pressure = this._hass.states[tire.pressure];
    const temperature = this._hass.states[tire.temperature];
    const pressureAvailable = this._available(pressure);
    const temperatureAvailable = this._available(temperature);
    const pressureId = pressureAvailable ? tire.pressure : "";
    const temperatureId = temperatureAvailable ? tire.temperature : "";
    const dataEntity = pressureId || temperatureId;

    return `<div class="tire ${side}" ${dataEntity ? `data-entity="${this._escape(dataEntity)}"` : ""}>
      <div class="readings">
        <div class="position">${this._escape(tire.label)}</div>
        <div class="pressure">${this._escape(this._value(pressure))}</div>
        <div class="temperature">${this._escape(this._value(temperature))}</div>
      </div>
    </div>`;
  }

  _render() {
    const tires = Array.isArray(this.config.tires) ? this.config.tires : [];
    const byPosition = {};
    tires.forEach((tire) => {
      if (tire && typeof tire === "object" && tire.position) byPosition[tire.position] = tire;
    });
    const getTire = (position, side) => {
      const tire = byPosition[position];
      return tire ? this._tireMarkup(tire, side) : "";
    };
    const frontLeft = getTire("front_left", "left");
    const frontRight = getTire("front_right", "right");
    const rearLeft = getTire("rear_left", "left");
    const rearRight = getTire("rear_right", "right");

    this.content.innerHTML = `
      <div class="app">
        <header class="header">
          <h1>${this._escape(this.config.title)}</h1>
          <div class="subtitle">Ciśnienie i temperatura</div>
        </header>
        <section class="layout" aria-label="Stan czterech opon">
          ${frontLeft}
          <img class="vehicle" src="/chery_connect_card/omoda-tyre-car-top.png"
            alt="Widok samochodu i kół z góry">
          ${frontRight}
          ${rearLeft}
          ${rearRight}
        </section>
        <div class="hint" ${tires.some((tire) => tire && (this._available(this._hass.states[tire.pressure])
          || this._available(this._hass.states[tire.temperature]))) ? "hidden" : ""}>
          Dane pojawią się po otrzymaniu telemetrii z samochodu.
        </div>
      </div>`;
  }

  set hass(hass) {
    this._hass = hass;
    if (!this.content) {
      const card = document.createElement("ha-card");
      const style = document.createElement("style");
      style.textContent = `
        ha-card { overflow: hidden; border-radius: 24px; }
        .app { padding: 18px 14px 14px; color: var(--primary-text-color);
          background: radial-gradient(ellipse at 50% 28%, #f9fcfc 0, #eff7f8 70%, #e8f3f5 100%); }
        .header { text-align: center; }
        h1 { margin: 3px 0 0; font-size: 1.3rem; font-weight: 600; }
        .subtitle { margin-top: 3px; color: var(--secondary-text-color); font-size: .78rem; }
        .layout { display: grid; grid-template-columns: minmax(0, 1fr) 158px minmax(0, 1fr);
          grid-template-rows: 1fr 1fr; align-items: center; gap: 5px 2px; min-height: 270px; margin-top: 12px; }
        .vehicle { grid-column: 2; grid-row: 1 / 3; width: 100%; height: 100%; max-height: 270px;
          object-fit: contain; }
        .tire { display: flex; align-items: center; justify-content: center; min-width: 0; cursor: pointer; }
        .readings { min-width: 0; text-align: center; }
        .position { color: var(--secondary-text-color); font-size: .62rem; line-height: 1.25; white-space: nowrap; }
        .pressure { margin-top: 4px; color: var(--primary-text-color); font-size: .86rem; font-weight: 600;
          white-space: nowrap; }
        .temperature { margin-top: 3px; color: #8a969a; font-size: .78rem; white-space: nowrap; }
        .tire:hover .pressure { color: var(--primary-color); }
        .hint { margin-top: 5px; color: var(--secondary-text-color); text-align: center; font-size: .75rem; }
        .hint[hidden] { display: none; }
        @media (max-width: 360px) {
          .app { padding: 16px 10px 12px; }
          .layout { grid-template-columns: minmax(0, 1fr) 140px minmax(0, 1fr); min-height: 250px; }
          .vehicle { max-height: 250px; }
          .pressure { font-size: .75rem; }
          .position { font-size: .56rem; }
        }
      `;
      this.content = document.createElement("div");
      card.appendChild(style);
      card.appendChild(this.content);
      this.appendChild(card);
      this.content.addEventListener("click", (event) => {
        const tire = event.target.closest("[data-entity]");
        if (tire) {
          this.dispatchEvent(new CustomEvent("hass-more-info", {
            bubbles: true,
            composed: true,
            detail: { entityId: tire.getAttribute("data-entity") },
          }));
        }
      });
    }
    this._render();
  }

  static getStubConfig() {
    return { type: "custom:omoda-tyre-card" };
  }
}

if (!customElements.get("omoda-tyre-card")) {
  customElements.define("omoda-tyre-card", OmodaTyreCard);
}
window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === "omoda-tyre-card")) {
  window.customCards.push({
    type: "omoda-tyre-card",
    name: "OMODA Monitor opon",
    preview: true,
    description: "Stan ciśnienia i temperatury czterech opon.",
  });
}
