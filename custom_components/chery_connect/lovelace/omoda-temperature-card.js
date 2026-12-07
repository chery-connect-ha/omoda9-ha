class OmodaTemperatureCard extends HTMLElement {
  setConfig(config) {
    this.config = Object.assign({
      climate_entity: "climate.chery_connect_climate",
      title: "Temperatura",
      seats: [
        {
          name: "Kierowca",
          heating: "switch.chery_connect_driver_seat_heating",
          ventilation: "switch.chery_connect_driver_seat_ventilation",
        },
        {
          name: "Pasażer",
          heating: "switch.chery_connect_passenger_seat_heating",
          ventilation: "switch.chery_connect_passenger_seat_ventilation",
        },
        {
          name: "Tył lewy",
          heating: "switch.chery_connect_rear_left_seat_heating",
          ventilation: "switch.chery_connect_rear_left_seat_ventilation",
        },
        {
          name: "Tył prawy",
          heating: "switch.chery_connect_rear_right_seat_heating",
          ventilation: "switch.chery_connect_rear_right_seat_ventilation",
        },
      ],
      comfort_controls: [
        {
          name: "Przednia szyba",
          entity: "switch.chery_connect_windshield_defrost",
          icon: "mdi:car-defrost-front",
          position: "front",
        },
        {
          name: "Odparowanie szyby",
          entity: "switch.chery_connect_windshield_defog",
          icon: "mdi:car-defrost-front",
          position: "front",
        },
        {
          name: "Kierownica",
          entity: "switch.chery_connect_steering_wheel_heating",
          icon: "mdi:steering",
          position: "front",
        },
        {
          name: "Tylna szyba",
          entity: "switch.chery_connect_rear_window_heating",
          icon: "mdi:car-defrost-rear",
          position: "rear",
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
    return `<button class="seat-control ${active ? "active" : ""}" type="button"
      data-seat="${this._escape(entityId)}" aria-label="${this._escape(label)}"
      title="${this._escape(label)}" ${unavailable ? "disabled" : ""}>
      <ha-icon icon="${icon}"></ha-icon><span>${active ? "Wł." : "Wył."}</span></button>`;
  }

  _render(hass) {
    const climateId = this._climateEntity(hass);
    const climate = climateId ? hass.states[climateId] : null;
    const attributes = climate ? climate.attributes : {};
    const current = Number(attributes.temperature);
    const target = Number.isFinite(current) ? current : 21;
    const climateAvailable = climate && !["unavailable", "unknown"].includes(climate.state);
    const min = Number.isFinite(Number(attributes.min_temp)) ? Number(attributes.min_temp) : 16;
    const max = Number.isFinite(Number(attributes.max_temp)) ? Number(attributes.max_temp) : 30;
    const step = Number.isFinite(Number(attributes.target_temp_step))
      ? Number(attributes.target_temp_step) : 0.5;
    const isOn = climateAvailable && climate.state !== "off";
    const climateStatus = !climate ? "Brak klimatyzacji"
      : (climateAvailable ? (isOn ? "Włączona" : "Wyłączona") : "Niedostępna");
    const seats = Array.isArray(this.config.seats) ? this.config.seats : [];
    const seatMarkup = seats.map((seat) => {
      if (!seat || typeof seat !== "object") return "";
      const heat = this._seatButton(seat.heating, "mdi:car-seat-heater", `Ogrzewanie: ${seat.name || "fotel"}`);
      const ventilation = this._seatButton(
        seat.ventilation, "mdi:car-seat-cooler", `Wentylacja: ${seat.name || "fotel"}`);
      if (!heat && !ventilation) return "";
      return `<section class="seat">
        <div class="seat-name"><ha-icon icon="mdi:car-seat"></ha-icon>${this._escape(seat.name || "Fotel")}</div>
        <div class="seat-actions">${heat}${ventilation}</div>
      </section>`;
    }).join("");
    const comfortControls = Array.isArray(this.config.comfort_controls)
      ? this.config.comfort_controls : [];
    const renderComfortControls = (position) => comfortControls
      .filter((control) => control && typeof control === "object"
        && (control.position || "front") === position)
      .map((control) => {
        const state = control.entity && hass.states[control.entity];
        if (!state) return "";
        const active = state.state === "on";
        const unavailable = ["unavailable", "unknown"].includes(state.state);
        return `<button class="comfort-control ${active ? "active" : ""}" type="button"
          data-switch="${this._escape(control.entity)}" aria-label="${this._escape(control.name || "Komfort")}"
          ${unavailable ? "disabled" : ""}>
          <ha-icon icon="${this._escape(control.icon || "mdi:car")}"></ha-icon>
          <span>${this._escape(control.name || "Komfort")}</span>
          <small>${active ? "Wł." : "Wył."}</small></button>`;
      }).join("");
    const frontComfortMarkup = renderComfortControls("front");
    const rearComfortMarkup = renderComfortControls("rear");

    this.content.innerHTML = `
      <div class="app">
        <header class="header">
          <div><h1>${this._escape(this.config.title)}</h1></div>
          <div class="status ${isOn ? "on" : ""}">
            <span class="dot"></span>${climateStatus}
          </div>
        </header>
        ${climate ? `
          <section class="temperature">
            <div class="temp-label"><ha-icon icon="mdi:thermometer"></ha-icon> Temperatura docelowa</div>
            <div class="temp-adjust">
              <button type="button" class="adjust" data-action="down" aria-label="Zmniejsz temperaturę"
                ${climateAvailable ? "" : "disabled"}>−</button>
              <div class="reading">${target.toFixed(1)}<span>°C</span></div>
              <button type="button" class="adjust" data-action="up" aria-label="Zwiększ temperaturę"
                ${climateAvailable ? "" : "disabled"}>+</button>
            </div>
            <button type="button" class="power ${isOn ? "power-on" : ""}" data-action="power"
              ${climateAvailable ? "" : "disabled"}>
              <ha-icon icon="mdi:power"></ha-icon>${isOn ? "Wyłącz klimatyzację" : "Włącz klimatyzację"}
            </button>
          </section>
        ` : `<div class="empty">Nie znaleziono encji klimatyzacji. Ustaw <code>climate_entity</code> w konfiguracji karty.</div>`}
        ${frontComfortMarkup ? `<section class="cabin">
          <div class="section-title">Przód pojazdu</div>
          <div class="comfort-controls">${frontComfortMarkup}</div>
        </section>` : ""}
        ${seatMarkup ? `<section class="cabin">
          <div class="section-title">Komfort foteli</div>
          <div class="seats">${seatMarkup}</div>
        </section>` : ""}
        ${rearComfortMarkup ? `<section class="cabin">
          <div class="section-title">Tył pojazdu</div>
          <div class="comfort-controls">${rearComfortMarkup}</div>
        </section>` : ""}
        <div class="error" role="status" hidden></div>
      </div>`;
    this._climateId = climateId;
    this._target = target;
    this._step = step > 0 ? step : 0.5;
    this._min = min;
    this._max = max;
  }

  _showError(error) {
    const message = error && error.message ? error.message : String(error);
    const target = this.content.querySelector(".error");
    target.textContent = `Nie udało się wykonać polecenia: ${message}`;
    target.hidden = false;
  }

  async _handleClick(event) {
    const button = event.target.closest("button");
    if (!button || !this.content.contains(button) || !this._hass) return;
    try {
      const action = button.getAttribute("data-action");
      const climate = this._climateId && this._hass.states[this._climateId];
      const climateAvailable = climate && !["unavailable", "unknown"].includes(climate.state);
      if (action === "power" && climateAvailable) {
        await this._hass.callService("climate", "set_hvac_mode", {
          entity_id: this._climateId,
          hvac_mode: climate.state === "off" ? "heat_cool" : "off",
        });
      } else if ((action === "up" || action === "down") && climateAvailable) {
        const change = action === "up" ? this._step : -this._step;
        const temperature = Math.min(this._max, Math.max(this._min, this._target + change));
        if (temperature !== this._target) {
          await this._hass.callService("climate", "set_temperature", {
            entity_id: this._climateId,
            temperature,
          });
        }
      } else {
        const entityId = button.getAttribute("data-seat") || button.getAttribute("data-switch");
        const state = entityId && this._hass.states[entityId];
        if (state) {
          await this._hass.callService("switch", state.state === "on" ? "turn_off" : "turn_on", {
            entity_id: entityId,
          });
        }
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
        .app { padding: 18px; color: var(--primary-text-color); background:
          radial-gradient(ellipse at 50% 0%, #dff5fc 0, #f3fbfd 48%, var(--card-background-color) 100%); }
        .header { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
        h1 { margin: 3px 0 0; font-size: 1.35rem; font-weight: 600; }
        .status { display: flex; align-items: center; gap: 7px; color: var(--secondary-text-color);
          background: rgba(255,255,255,.82); border-radius: 99px; padding: 8px 11px; font-size: .75rem; }
        .dot { width: 7px; height: 7px; border-radius: 50%; background: #98aab1; }
        .status.on .dot { background: #44b89a; box-shadow: 0 0 0 3px rgba(68,184,154,.14); }
        .temperature { margin-top: 20px; padding: 18px; border: 1px solid rgba(151,187,198,.22);
          border-radius: 22px; background: rgba(255,255,255,.84); text-align: center;
          box-shadow: 0 8px 24px rgba(66,115,130,.07); }
        .temp-label { display: flex; justify-content: center; align-items: center; gap: 6px;
          color: var(--secondary-text-color); font-size: .82rem; }
        .temp-label ha-icon { --mdc-icon-size: 18px; color: #6ca9ba; }
        .temp-adjust { display: flex; align-items: center; justify-content: space-between; margin: 8px auto 15px;
          max-width: 250px; }
        button { font: inherit; }
        .adjust { width: 46px; height: 46px; border: 0; border-radius: 50%; color: #486f7d;
          background: #eef7f9; font-size: 1.65rem; cursor: pointer; }
        .adjust:hover { background: #deeff3; }
        .reading { color: #253f49; font-size: 3.2rem; font-weight: 300; letter-spacing: -.06em; }
        .reading span { margin-left: 3px; color: #75909a; font-size: 1.25rem; vertical-align: top; }
        .power { display: inline-flex; align-items: center; justify-content: center; gap: 8px;
          min-height: 42px; padding: 0 18px; border: 0; border-radius: 99px; color: #45636d;
          background: #edf5f6; cursor: pointer; font-size: .86rem; font-weight: 600; }
        .power ha-icon { --mdc-icon-size: 18px; }
        .power.power-on { color: #fff; background: #4e9cac; }
        .cabin { margin-top: 20px; padding: 0 2px 2px; }
        .section-title { margin: 0 0 10px 2px; color: #607983; font-size: .78rem;
          font-weight: 700; letter-spacing: .08em; text-transform: uppercase; }
        .seats { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 9px; }
        .seat { min-width: 0; padding: 12px 10px; border: 1px solid rgba(151,187,198,.22);
          border-radius: 16px; background: rgba(255,255,255,.8); }
        .seat-name { display: flex; align-items: center; gap: 6px; color: #46616b; font-size: .79rem; }
        .seat-name ha-icon { --mdc-icon-size: 18px; color: #83a5ae; }
        .seat-actions { display: flex; gap: 6px; margin-top: 10px; }
        .seat-control { display: inline-flex; flex: 1; align-items: center; justify-content: center;
          gap: 4px; min-width: 0; padding: 7px 4px; border: 0; border-radius: 10px;
          color: #778d95; background: #f1f6f7; cursor: pointer; font-size: .68rem; }
        .seat-control ha-icon { --mdc-icon-size: 17px; }
        .seat-control.active { color: #357f90; background: #e2f3f6; }
        .seat-control:disabled { opacity: .4; cursor: default; }
        .comfort-controls { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px; }
        .comfort-control { display: inline-flex; align-items: center; justify-content: flex-start;
          gap: 5px; min-width: 0; min-height: 34px; padding: 7px 6px; border: 0;
          border-radius: 10px; color: #778d95; background: #f1f6f7;
          cursor: pointer; font-size: .68rem; }
        .comfort-control ha-icon { flex: none; --mdc-icon-size: 17px; color: #83a5ae; }
        .comfort-control span { flex: 1; text-align: left; }
        .comfort-control small { color: var(--secondary-text-color); font-size: .62rem; }
        .comfort-control.active { color: #357f90; background: #e2f3f6; }
        .comfort-control.active ha-icon { color: #357f90; }
        .comfort-control:disabled { opacity: .4; cursor: default; }
        .empty { margin-top: 18px; padding: 16px; border-radius: 16px; color: var(--secondary-text-color);
          background: rgba(255,255,255,.8); font-size: .88rem; }
        .error { margin-top: 12px; padding: 10px 12px; border-radius: 12px;
          color: var(--error-color, #b3261e); background: rgba(179,38,30,.08); font-size: .82rem; }
        @media (max-width: 360px) {
          .app { padding: 14px; }
          .seat { padding: 10px 7px; }
          .seat-control { font-size: .62rem; }
          .comfort-control { gap: 4px; padding: 7px 5px; font-size: .62rem; }
        }
      `;
      this.content = document.createElement("div");
      card.appendChild(style);
      card.appendChild(this.content);
      this.appendChild(card);
      this.content.addEventListener("click", (event) => this._handleClick(event));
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
    name: "OMODA Temperatura",
    preview: true,
    description: "Widok temperatury i komfortu foteli inspirowany aplikacją OMODA.",
  });
}
