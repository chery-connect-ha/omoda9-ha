class OmodaTemperatureCard extends HTMLElement {
  _language(hass) {
    return window.CheryCardTranslations.getLanguage(hass, this.config);
  }

  _text(hass, key) {
    return window.CheryCardTranslations.translate("temperature", hass, this.config, key);
  }

  setConfig(config) {
    this.config = Object.assign({
      climate_entity: "climate.chery_connect_climate",
      title: "",
      seats: [
        {
          name: "",
          heating: "switch.chery_connect_driver_seat_heating",
          ventilation: "switch.chery_connect_driver_seat_ventilation",
        },
        {
          name: "",
          heating: "switch.chery_connect_passenger_seat_heating",
          ventilation: "switch.chery_connect_passenger_seat_ventilation",
        },
        {
          name: "",
          heating: "switch.chery_connect_rear_left_seat_heating",
          ventilation: "switch.chery_connect_rear_left_seat_ventilation",
        },
        {
          name: "",
          heating: "switch.chery_connect_rear_right_seat_heating",
          ventilation: "switch.chery_connect_rear_right_seat_ventilation",
        },
      ],
      comfort_controls: [
        {
          name: "",
          entity: "switch.chery_connect_windshield_defrost",
          icon: "mdi:car-defrost-front",
          position: "front",
          location: "front-glass",
        },
        {
          name: "",
          entity: "switch.chery_connect_windshield_defog",
          icon: "mdi:car-defrost-front",
          position: "front",
          location: "front-defog",
        },
        {
          name: "",
          entity: "switch.chery_connect_steering_wheel_heating",
          icon: "mdi:steering",
          position: "front",
          location: "steering",
        },
        {
          name: "",
          entity: "switch.chery_connect_rear_window_heating",
          icon: "mdi:car-defrost-rear",
          position: "rear",
          location: "rear-glass",
        },
      ],
    }, config || {});
  }

  getCardSize() {
    return 5;
  }

  _escape(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, (char) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
  }

  _climateEntity(hass) {
    if (hass.states[this.config.climate_entity]) return this.config.climate_entity;
    const entities = hass.entities || {};
    for (const entityId in entities) {
      if (entityId.startsWith("climate.") && entities[entityId].platform === "chery_connect"
        && hass.states[entityId]) return entityId;
    }
    return null;
  }

  _seatButton(entityId, icon, label) {
    if (!entityId || !this._hass.states[entityId]) return "";
    const state = this._hass.states[entityId];
    const active = state.state === "on";
    const unavailable = ["unavailable", "unknown"].includes(state.state);
    const heating = icon === "mdi:car-seat-heater";
    const cooling = icon === "mdi:car-seat-cooler";
    return `<button class="seat-control ${active ? "active" : ""} ${active && heating ? "heating" : ""} ${active && cooling ? "cooling" : ""}" type="button"
      data-seat="${this._escape(entityId)}" aria-label="${this._escape(label)}"
      title="${this._escape(label)}" ${unavailable ? "disabled" : ""}>
      <ha-icon icon="${icon}"></ha-icon><span>${active ? this._text(this._hass, "on") : this._text(this._hass, "off")}</span></button>`;
  }

  _render(hass) {
    const climateId = this._climateEntity(hass);
    const climate = climateId ? hass.states[climateId] : null;
    const attributes = climate ? climate.attributes : {};
    const current = Number(attributes.temperature);
    const target = Number.isFinite(current) ? current : 21;
    const climateAvailable = climate && !["unavailable", "unknown"].includes(climate.state);
    const isOn = climateAvailable && climate.state !== "off";
    const heatingMode = isOn && ["heat", "heat_cool", "auto"].includes(climate.state);
    const climateStatus = !climate ? this._text(hass, "no_climate")
      : (climateAvailable ? (isOn ? this._text(hass, "climate_on") : this._text(hass, "climate_off")) : this._text(hass, "unavailable"));
    const powerLabel = this._text(hass, isOn ? "power_on" : "power_off");
    const presets = [
      {
        name: this._text(hass, "cooling"),
        entity: "switch.chery_connect_cool_everything",
        icon: "mdi:snowflake",
      },
      {
        name: this._text(hass, "heating"),
        entity: "switch.chery_connect_heat_everything",
        icon: "mdi:heat-wave",
      },
    ];
    const presetMarkup = presets.map((preset) => {
      const state = hass.states[preset.entity];
      if (!state) return "";
      const active = state.state === "on";
      const unavailable = ["unavailable", "unknown"].includes(state.state);
      const heating = preset.entity.includes("heat_");
      const cooling = preset.entity.includes("cool_");
      return `<button class="preset-control ${active ? "active" : ""} ${active && heating ? "heating" : ""} ${active && cooling ? "cooling" : ""}" type="button"
        data-switch="${preset.entity}" aria-label="${preset.name}"
        ${unavailable ? "disabled" : ""}>
        <ha-icon icon="${preset.icon}"></ha-icon>
        <span>${preset.name}</span><small>${active ? this._text(hass, "on") : this._text(hass, "off")}</small>
      </button>`;
    }).join("");
    const seats = Array.isArray(this.config.seats) ? this.config.seats : [];
    const seatPositions = ["driver", "passenger", "rear-left", "rear-right"];
    const seatMarkup = seats.map((seat, index) => {
      if (!seat || typeof seat !== "object") return "";
      const position = seatPositions.includes(seat.position) ? seat.position : seatPositions[index];
      if (!position) return "";
      const seatNames = { driver: "driver", passenger: "passenger", "rear-left": "rear_left", "rear-right": "rear_right" };
      const seatName = seat.name || this._text(hass, seatNames[position] || "seat");
      const heat = this._seatButton(seat.heating, "mdi:car-seat-heater", `${this._text(hass, "heating_label")}: ${seatName}`);
      const ventilation = this._seatButton(
        seat.ventilation, "mdi:car-seat-cooler", `${this._text(hass, "ventilation")}: ${seatName}`);
      if (!heat && !ventilation) return "";
      return `<div class="seat-overlay ${position}">
        <div class="seat-actions">${heat}${ventilation}</div>
      </div>`;
    }).join("");
    const comfortControls = Array.isArray(this.config.comfort_controls)
      ? this.config.comfort_controls : [];
    const renderComfortControls = (position) => comfortControls
      .filter((control) => control && typeof control === "object"
        && (control.position || "front") === position)
      .map((control) => {
        const state = control.entity && hass.states[control.entity];
        if (!state) return "";
        const validLocations = ["front-glass", "front-defog", "steering", "rear-glass"];
        const fallbackLocation = position === "rear" ? "rear-glass" : "front-glass";
        const location = validLocations.includes(control.location) ? control.location : fallbackLocation;
        const active = state.state === "on";
        const unknown = state.state === "unknown";
        const unavailable = state.state === "unavailable"
          || (unknown && location !== "rear-glass");
        const steering = location === "steering";
        const heating = ["mdi:steering", "mdi:car-defrost-front", "mdi:car-defrost-rear"].includes(control.icon)
          || /heating|defrost|defog|heat/i.test(control.entity);
        return `<div class="control-overlay ${location}">
          <button class="comfort-control ${active ? "active" : ""} ${active && heating ? "heating" : ""}" type="button"
            data-switch="${this._escape(control.entity)}"             aria-label="${this._escape(control.name || this._text(hass, "comfort_fallback"))}"
            title="${this._escape(control.name || this._text(hass, "comfort_fallback"))}" ${unavailable ? "disabled" : ""}>
            <ha-icon icon="${this._escape(control.icon || "mdi:car")}"></ha-icon>
            ${steering ? "" : `<span>${this._escape(control.name || this._text(hass, location === "front-glass" ? "windshield" : location === "front-defog" ? "defog" : location === "steering" ? "steering" : "rear_glass"))}</span>`}
            <small>${unknown ? "?" : (active ? this._text(hass, "on") : this._text(hass, "off"))}</small></button>
        </div>`;
      }).join("");
    const frontComfortMarkup = renderComfortControls("front");
    const rearComfortMarkup = renderComfortControls("rear");

    this.content.innerHTML = `
      <div class="app">
        <header class="header">
          <div><h1>${this._escape(this.config.title || this._text(hass, "title"))}</h1></div>
          <div class="status ${isOn ? "on" : ""} ${heatingMode ? "heating" : ""}">
            <span class="dot"></span>${climateStatus}
          </div>
        </header>
        ${presetMarkup ? `<section class="preset-controls" aria-label="${this._escape(this._text(hass, "presets"))}">
          ${presetMarkup}
        </section>` : ""}
        ${climate ? `
          <section class="temperature">
            <div class="temp-label"><ha-icon icon="mdi:thermometer"></ha-icon><span>${this._escape(this._text(hass, "target"))}</span></div>
            <button type="button" class="temp-step" data-action="down"
              aria-label="${this._escape(this._text(hass, "decrease"))}"
              ${climateAvailable ? "" : "disabled"}>−</button>
            <div class="reading" data-climate-entity="${this._escape(climateId)}"
              role="button" tabindex="0"
              aria-label="${this._escape(`${target.toFixed(1)} °C. ${this._text(hass, "open_climate")}`)}">
              ${target.toFixed(1)}<span>°C</span>
            </div>
            <button type="button" class="temp-step" data-action="up"
              aria-label="${this._escape(this._text(hass, "increase"))}"
              ${climateAvailable ? "" : "disabled"}>+</button>
            <button type="button" class="power-quick ${isOn ? "is-on" : ""}" data-action="power"
              aria-label="${this._escape(powerLabel)}" title="${this._escape(powerLabel)}"
              ${climateAvailable ? "" : "disabled"}>
              <ha-icon icon="mdi:power"></ha-icon>
              <span>${this._escape(this._text(hass, isOn ? "off" : "on"))}</span>
            </button>
          </section>
        ` : `<div class="empty">${this._escape(this._text(hass, "empty"))}</div>`}
        <section class="cabin-map" aria-label="${this._escape(this._text(hass, "comfort"))}">
          <img class="cabin-image" src="/chery_connect_card/omoda-temperature-cabin.png"
            alt="${this._escape(this._text(hass, "cabin"))}">
          ${frontComfortMarkup}
          ${seatMarkup}
          ${rearComfortMarkup}
        </section>
        <div class="error" role="status" hidden></div>
      </div>`;
    this._climateId = climateId;
  }

  _showError(error) {
    const message = error && error.message ? error.message : String(error);
    const target = this.content.querySelector(".error");
    target.textContent = `${this._text(this._hass, "command_error")}: ${message}`;
    target.hidden = false;
  }

  _openClimate(entityId) {
    this.dispatchEvent(new CustomEvent("hass-more-info", {
      bubbles: true,
      composed: true,
      detail: { entityId },
    }));
  }

  _handleKeydown(event) {
    if (event.key !== "Enter" && event.key !== " ") return;
    const climateSection = event.target.closest("[data-climate-entity]");
    if (!climateSection || !this.content.contains(climateSection)) return;
    event.preventDefault();
    this._openClimate(climateSection.getAttribute("data-climate-entity"));
  }

  async _handleClick(event) {
    const climateSection = event.target.closest("[data-climate-entity]");
    if (climateSection && this.content.contains(climateSection)) {
      this._openClimate(climateSection.getAttribute("data-climate-entity"));
      return;
    }
    const button = event.target.closest("button");
    if (!button || !this.content.contains(button) || !this._hass) return;
    try {
      if (button.getAttribute("data-action") === "power") {
        const climate = this._climateId && this._hass.states[this._climateId];
        if (climate && !["unavailable", "unknown"].includes(climate.state)) {
          await this._hass.callService("climate", "set_hvac_mode", {
            entity_id: this._climateId,
            hvac_mode: climate.state === "off" ? "heat_cool" : "off",
          });
        }
        return;
      }
      const action = button.getAttribute("data-action");
      if (action === "up" || action === "down") {
        const climate = this._climateId && this._hass.states[this._climateId];
        if (climate && !["unavailable", "unknown"].includes(climate.state)) {
          const attributes = climate.attributes || {};
          const current = Number(attributes.temperature);
          const target = Number.isFinite(current) ? current : 21;
          const min = Number.isFinite(Number(attributes.min_temp)) ? Number(attributes.min_temp) : 16;
          const max = Number.isFinite(Number(attributes.max_temp)) ? Number(attributes.max_temp) : 30;
          const step = Number.isFinite(Number(attributes.target_temp_step))
            && Number(attributes.target_temp_step) > 0 ? Number(attributes.target_temp_step) : 0.5;
          const delta = action === "up" ? step : -step;
          const temperature = Math.min(max, Math.max(min, target + delta));
          if (temperature !== target) {
            await this._hass.callService("climate", "set_temperature", {
              entity_id: this._climateId,
              temperature,
            });
          }
        }
        return;
      }
      const entityId = button.getAttribute("data-seat") || button.getAttribute("data-switch");
      const state = entityId && this._hass.states[entityId];
      if (state) {
        await this._hass.callService("switch", state.state === "on" ? "turn_off" : "turn_on", {
          entity_id: entityId,
        });
      }
    } catch (error) {
      this._showError(error);
    }
  }

  set hass(hass) {
    this._hass = hass;
    if (!this.content) {
      const card = document.createElement("ha-card");
      const style = document.createElement("style");
      style.textContent = `
        ha-card { overflow: hidden; border-radius: 26px; }
        .app { padding: 14px; color: var(--primary-text-color); background:
          radial-gradient(ellipse at 50% 28%, #f9fcfc 0, #eff7f8 70%, #e8f3f5 100%); }
        .header { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
        h1 { margin: 3px 0 0; font-size: 1.35rem; font-weight: 600; }
        .status { display: flex; align-items: center; gap: 7px; color: var(--secondary-text-color);
          background: rgba(255,255,255,.82); border-radius: 99px; padding: 8px 11px; font-size: .75rem; }
        .dot { width: 7px; height: 7px; border-radius: 50%; background: #98aab1; }
        .status.on .dot { background: #44b89a; box-shadow: 0 0 0 3px rgba(68,184,154,.14); }
        .status.heating .dot { background: #b3261e; box-shadow: 0 0 0 3px rgba(179,38,30,.14); }
        .preset-controls { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr));
          gap: 8px; margin-top: 12px; }
        .preset-control { display: flex; align-items: center; justify-content: center; gap: 7px;
          min-width: 0; min-height: 42px; padding: 8px 10px; border: 1px solid rgba(151,187,198,.25);
          border-radius: 14px; color: #607983; background: rgba(255,255,255,.84);
          box-shadow: 0 3px 10px rgba(66,115,130,.05); cursor: pointer; font-size: .76rem; }
        .preset-control ha-icon { flex: none; --mdc-icon-size: 18px; color: #83a5ae; }
        .preset-control span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
        .preset-control small { flex: none; color: var(--secondary-text-color); font-size: .66rem; }
        .preset-control.active { color: #357f90; background: #e2f3f6; border-color: rgba(53,127,144,.2); }
        .preset-control.active ha-icon { color: #357f90; }
        .preset-control.heating.active { color: #b3261e; background: #fdebe8; border-color: rgba(179,38,30,.24); }
        .preset-control.heating.active ha-icon { color: #b3261e; }
        .preset-control.cooling.active { color: #1769aa; background: #e7f3fc; border-color: rgba(23,105,170,.24); }
        .preset-control.cooling.active ha-icon { color: #1769aa; }
        .preset-control:disabled { opacity: .45; cursor: default; }
        .temperature { margin-top: 12px; padding: 8px; border: 1px solid rgba(151,187,198,.22);
          display: flex; align-items: center; gap: 5px; border-radius: 16px;
          background: rgba(255,255,255,.84); box-shadow: 0 5px 16px rgba(66,115,130,.06); }
        .temp-label { display: flex; flex: 1; min-width: 0; align-items: center; gap: 4px;
          overflow: hidden; color: var(--secondary-text-color); font-size: .75rem; white-space: nowrap; }
        .temp-label span { overflow: hidden; text-overflow: ellipsis; }
        .temp-label ha-icon { flex: none; --mdc-icon-size: 14px; color: #6ca9ba; }
        button { font: inherit; }
        .temp-step { display: inline-flex; flex: none; width: 26px; height: 26px; align-items: center;
          justify-content: center; padding: 0; border: 0; border-radius: 50%; color: #486f7d;
          background: #eef7f9; font-size: .75rem; cursor: pointer; }
        .temp-step:hover { background: #deeff3; }
        .temp-step:disabled { opacity: .45; cursor: default; }
        .reading { flex: none; margin: 0; padding: 4px 1px; border-radius: 6px; color: #253f49;
          font-size: .75rem; font-weight: 600; white-space: nowrap; cursor: pointer; }
        .reading:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
        .reading span { margin-left: 2px; color: #75909a; font-size: inherit; }
        .power-quick { display: inline-flex; flex: none; align-items: center; justify-content: center;
          gap: 4px; min-height: 30px; padding: 0 8px; border: 0; border-radius: 99px;
          color: #fff; background: #4e9cac; cursor: pointer; font-size: .75rem; font-weight: 600; }
        .power-quick ha-icon { --mdc-icon-size: 14px; }
        .power-quick.is-on { background: #b3261e; }
        .power-quick:disabled { opacity: .45; cursor: default; }
        .cabin-map { position: relative; width: min(100%, 430px); aspect-ratio: 600 / 620;
          margin: 12px auto 0; overflow: hidden; border: 1px solid rgba(151,187,198,.22);
          border-radius: 20px; background: #e4e8ee; }
        .cabin-image { display: block; width: 100%; height: 100%; object-fit: cover; }
        .seat-overlay, .control-overlay { position: absolute; z-index: 1; transform: translate(-50%, -50%); }
        .seat-overlay.driver { left: 25%; top: 41%; }
        .seat-overlay.passenger { left: 75%; top: 41%; }
        .seat-overlay.rear-left { left: 25%; top: 85%; }
        .seat-overlay.rear-right { left: 75%; top: 85%; }
        .seat-actions { display: flex; flex-direction: column; justify-content: center; gap: 3px; }
        .seat-control { display: inline-flex; align-items: center; justify-content: center;
          gap: 3px; min-width: 0; padding: 5px 5px; border: 1px solid rgba(151,187,198,.25);
          border-radius: 10px; color: #657d85; background: rgba(255,255,255,.92);
          box-shadow: 0 2px 7px rgba(48,75,84,.12); cursor: pointer; font-size: .62rem; }
        .seat-control ha-icon { --mdc-icon-size: 16px; }
        .seat-control.active { color: #357f90; background: #e2f3f6; }
        .seat-control.heating.active { color: #b3261e; background: #fdebe8; border-color: rgba(179,38,30,.24); }
        .seat-control.cooling.active { color: #1769aa; background: #e7f3fc; border-color: rgba(23,105,170,.24); }
        .seat-control:disabled { opacity: .4; cursor: default; }
        .control-overlay.front-glass { left: 30%; top: 8%; }
        .control-overlay.front-defog { left: 70%; top: 8%; }
        .control-overlay.steering { left: 25%; top: 19%; }
        .control-overlay.rear-glass { left: 50%; top: 94%; }
        .comfort-control { display: inline-flex; align-items: center; justify-content: center;
          gap: 4px; min-width: 0; min-height: 32px; padding: 6px 8px; border: 1px solid rgba(151,187,198,.25);
          border-radius: 10px; color: #657d85; background: rgba(255,255,255,.94);
          box-shadow: 0 2px 7px rgba(48,75,84,.12); cursor: pointer; font-size: .62rem; }
        .comfort-control ha-icon { flex: none; --mdc-icon-size: 17px; color: #83a5ae; }
        .comfort-control span { max-width: 110px; overflow: hidden; text-align: left; text-overflow: ellipsis;
          white-space: nowrap; }
        .comfort-control small { color: var(--secondary-text-color); font-size: .58rem; }
        .control-overlay.steering .comfort-control { width: 40px; height: 40px; padding: 4px;
          flex-direction: column; gap: 0; border-radius: 50%; }
        .control-overlay.steering .comfort-control ha-icon { --mdc-icon-size: 19px; }
        .control-overlay.steering .comfort-control small { font-size: .48rem; line-height: 1; }
        .comfort-control.active { color: #357f90; background: #e2f3f6; }
        .comfort-control.active ha-icon { color: #357f90; }
        .comfort-control.heating.active { color: #b3261e; background: #fdebe8; border-color: rgba(179,38,30,.24); }
        .comfort-control.heating.active ha-icon { color: #b3261e; }
        .comfort-control:disabled { opacity: .4; cursor: default; }
        .empty { margin-top: 18px; padding: 16px; border-radius: 16px; color: var(--secondary-text-color);
          background: rgba(255,255,255,.8); font-size: .88rem; }
        .error { margin-top: 12px; padding: 10px 12px; border-radius: 12px;
          color: var(--error-color, #b3261e); background: rgba(179,38,30,.08); font-size: .82rem; }
        @media (max-width: 360px) {
          .app { padding: 12px; }
          .seat-control { gap: 2px; padding: 5px 3px; font-size: .58rem; }
          .seat-control ha-icon { --mdc-icon-size: 14px; }
          .comfort-control { gap: 3px; padding: 5px 6px; font-size: .58rem; }
          .comfort-control span { max-width: 82px; }
          .control-overlay.steering .comfort-control { width: 36px; height: 36px; }
        }
      `;
      this.content = document.createElement("div");
      card.appendChild(style);
      card.appendChild(this.content);
      this.appendChild(card);
      this.content.addEventListener("click", (event) => this._handleClick(event));
      this.content.addEventListener("keydown", (event) => this._handleKeydown(event));
    }
    this._render(hass);
  }

  static getStubConfig() {
    return { type: "custom:omoda-temperature-card" };
  }
}

if (!customElements.get("omoda-temperature-card")) {
  customElements.define("omoda-temperature-card", OmodaTemperatureCard);
}
window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === "omoda-temperature-card")) {
  window.customCards.push({
    type: "omoda-temperature-card",
    name: "OMODA Climate",
    preview: true,
    description: "Climate and seat comfort controls inspired by the OMODA app.",
  });
}
