const VEHICLE_STATUS_SVG = `
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 860" role="img"
  aria-label="Widok samochodu z góry">
  <defs>
    <linearGradient id="bodyBase" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#c2c7ce"/><stop offset="8%" stop-color="#e3e6ea"/>
      <stop offset="22%" stop-color="#f8f9fa"/><stop offset="50%" stop-color="#ffffff"/>
      <stop offset="78%" stop-color="#f8f9fa"/><stop offset="92%" stop-color="#e3e6ea"/>
      <stop offset="100%" stop-color="#c2c7ce"/>
    </linearGradient>
    <linearGradient id="hoodGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#d5d9df"/><stop offset="15%" stop-color="#f4f6f8"/>
      <stop offset="60%" stop-color="#ffffff"/><stop offset="100%" stop-color="#e8ecf0"/>
    </linearGradient>
    <linearGradient id="frontBumperGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#4a5058"/><stop offset="40%" stop-color="#b8bec6"/>
      <stop offset="100%" stop-color="#eef0f3"/>
    </linearGradient>
    <linearGradient id="cabinInteriorGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#cbd2dc"/><stop offset="20%" stop-color="#e2e7ee"/>
      <stop offset="50%" stop-color="#eef2f6"/><stop offset="80%" stop-color="#e2e7ee"/>
      <stop offset="100%" stop-color="#cbd2dc"/>
    </linearGradient>
    <linearGradient id="windshieldGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#141920"/><stop offset="35%" stop-color="#222a35"/>
      <stop offset="75%" stop-color="#354152"/><stop offset="100%" stop-color="#1c222b"/>
    </linearGradient>
    <linearGradient id="sunroofGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#10141a"/><stop offset="45%" stop-color="#1e2530"/>
      <stop offset="55%" stop-color="#283140"/><stop offset="100%" stop-color="#0d1116"/>
    </linearGradient>
    <linearGradient id="windowGlassGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#1e293b" stop-opacity=".88"/>
      <stop offset="50%" stop-color="#334155" stop-opacity=".78"/>
      <stop offset="100%" stop-color="#0f172a" stop-opacity=".92"/>
    </linearGradient>
    <linearGradient id="glassReflection" x1="0%" y1="0%" x2="100%" y2="25%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity=".22"/>
      <stop offset="45%" stop-color="#ffffff" stop-opacity=".06"/>
      <stop offset="50%" stop-color="#ffffff" stop-opacity="0"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity=".10"/>
    </linearGradient>
    <filter id="carShadow" x="-25%" y="-15%" width="150%" height="135%">
      <feDropShadow dx="0" dy="14" stdDeviation="16" flood-color="#0f172a" flood-opacity=".22"/>
    </filter>
    <filter id="panelShadow" x="-30%" y="-30%" width="160%" height="160%">
      <feDropShadow dx="0" dy="6" stdDeviation="6" flood-color="#0f172a" flood-opacity=".25"/>
    </filter>
    <style>
      .movable-part { transition: transform .45s cubic-bezier(.22, 1, .36, 1), opacity .35s ease; }
    </style>
  </defs>
  <g id="status_rings" opacity=".4">
    <circle cx="380" cy="430" r="185" fill="none" stroke="#cbd5e1" stroke-width="1.2"/>
    <circle cx="380" cy="430" r="265" fill="none" stroke="#e2e8f0" stroke-width="1"/>
  </g>
  <g id="omoda_9_vehicle" transform="translate(80, 20)">
    <g id="cabin_seats_interior">
      <rect x="234" y="366" width="132" height="206" rx="10" fill="url(#cabinInteriorGrad)"/>
      <rect x="287" y="370" width="26" height="96" rx="6" fill="#f8fafc" stroke="#cbd5e1"/>
      <line x1="300" y1="405" x2="300" y2="462" stroke="#cbd5e1"/>
      <rect x="242" y="382" width="40" height="68" rx="10" fill="#fff" stroke="#cbd5e1"/>
      <rect x="250" y="428" width="24" height="16" rx="6" fill="#f1f5f9" stroke="#cbd5e1"/>
      <rect x="318" y="382" width="40" height="68" rx="10" fill="#fff" stroke="#cbd5e1"/>
      <rect x="326" y="428" width="24" height="16" rx="6" fill="#f1f5f9" stroke="#cbd5e1"/>
      <rect x="242" y="485" width="116" height="68" rx="12" fill="#fff" stroke="#cbd5e1"/>
      <line x1="280" y1="487" x2="280" y2="551" stroke="#e2e8f0"/>
      <line x1="320" y1="487" x2="320" y2="551" stroke="#e2e8f0"/>
    </g>
    <g id="omoda_9_chassis" filter="url(#carShadow)">
      <path d="M235 112c30-8 100-8 130 0 27 7 41 23 45 50 4 28 5 63 4 103l-2 50v205c2 45 2 95-4 135-5 29-18 43-43 49-33 7-97 7-130 0-25-6-38-20-43-49-6-40-6-90-4-135V315l-2-50c-1-40 0-75 4-103 4-27 18-43 45-50Z"
        fill="url(#bodyBase)" stroke="#94a3b8" stroke-width="1.5"/>
      <path d="M226 115c36-10 112-10 148 0-6 7-32 11-74 11s-68-4-74-11Z"
        fill="url(#frontBumperGrad)" stroke="#64748b" stroke-width=".8"/>
      <g stroke="#1e293b" stroke-width="1.4" stroke-linecap="round" opacity=".85">
        <path d="m252 110 2 5m8-6 1 5m8-6 1 5m8-6v6m9-6v6m9-6v6m9-6v6m10-5-1 5m11-4-1 5m11-4-2 5"/>
      </g>
      <path d="M200 148c6-18 20-28 40-32-12 9-26 22-36 46Z" fill="#e2e8f0" stroke="#94a3b8" stroke-width=".8"/>
      <path d="M202 152c6-19 19-30 36-34" fill="none" stroke="#38bdf8" stroke-width="1.8"/>
      <path d="M400 148c-6-18-20-28-40-32 12 9 26 22 36 46Z" fill="#e2e8f0" stroke="#94a3b8" stroke-width=".8"/>
      <path d="M398 152c-6-19-19-30-36-34" fill="none" stroke="#38bdf8" stroke-width="1.8"/>
      <path d="M225 696c40 9 110 9 150 0l-7 7c-36 7-100 7-136 0Z" fill="#1e293b"/>
      <path id="windshield" d="M206 272c49-14 139-14 188 0l-12 84c-47-9-117-9-164 0Z"
        fill="url(#windshieldGrad)" stroke="#0f172a" stroke-width="1.5"/>
      <path d="M222 271q46-8 83-5m-3 1q43-5 78 3" fill="none" stroke="#090d12" stroke-width="2.5"/>
      <path d="M206 272c49-14 139-14 188 0l-12 84c-47-9-117-9-164 0Z" fill="url(#glassReflection)"/>
      <line x1="199" y1="442" x2="214" y2="442" stroke="#0b0f14" stroke-width="5"/>
      <line x1="401" y1="442" x2="386" y2="442" stroke="#0b0f14" stroke-width="5"/>
      <path id="roof_frame" fill-rule="evenodd"
        d="M218 356c47-9 117-9 164 0l-4 232c-46 7-110 7-156 0Zm26 10h112c6 0 10 4 10 10v186c0 6-4 10-10 10H244c-6 0-10-4-10-10V376c0-6 4-10 10-10Z"
        fill="#f1f5f9" stroke="#cbd5e1" stroke-width="1.2"/>
      <path d="m222 362 3 220m153-220-3 220" fill="none" stroke="#334155" stroke-width="3"/>
      <path d="M296 574c0-6 8-6 8 0l-1 12c-2 2-4 2-6 0Z" fill="#1e293b" stroke="#0f172a"/>
    </g>
    <g id="sunroof_assembly">
      <path d="M234 471h132v91c0 6-4 10-10 10H244c-6 0-10-4-10-10Z"
        fill="url(#sunroofGrad)" fill-opacity=".86" stroke="#090d12" stroke-width="1.5"/>
      <path d="M234 471h132v91c0 6-4 10-10 10H244c-6 0-10-4-10-10Z" fill="url(#glassReflection)"/>
      <g id="sunroof_front_panel" class="movable-part">
        <path d="M244 366h112c6 0 10 4 10 10v95H234v-95c0-6 4-10 10-10Z"
          fill="url(#sunroofGrad)" fill-opacity=".88" stroke="#090d12" stroke-width="1.8"/>
        <rect x="234" y="466" width="132" height="6" fill="#0f172a"/>
        <path d="M244 366h112c6 0 10 4 10 10v95H234v-95c0-6 4-10 10-10Z" fill="url(#glassReflection)"/>
      </g>
    </g>
    <g id="engine_bay" class="movable-part" opacity="0">
      <path d="M247 166h106c8 0 14 6 14 14v72c0 8-6 14-14 14H247c-8 0-14-6-14-14v-72c0-8 6-14 14-14Z"
        fill="#111820" stroke="#020617" stroke-width="2"/>
      <rect x="260" y="176" width="80" height="62" rx="9" fill="#252f39" stroke="#64748b" stroke-width="1.5"/>
      <path d="M270 185h60v14h-60zm0 22h60v22h-60z"
        fill="#111820" stroke="#475569" stroke-width="1.5"/>
      <path d="M274 190h52m-52 6h52m-50 20h48m-48 6h48m-48 6h48"
        fill="none" stroke="#64748b" stroke-width="1.2"/>
      <rect x="242" y="188" width="13" height="42" rx="4" fill="#374151" stroke="#94a3b8"/>
      <rect x="345" y="188" width="13" height="42" rx="4" fill="#1f2937" stroke="#64748b"/>
      <path d="M255 248h90m-79 7h68" fill="none" stroke="#475569" stroke-width="3"/>
    </g>
    <g id="hood_assembly">
      <path d="M212 146c26-18 150-18 176 0 8 32 10 82 6 122-49-12-139-12-188 0-4-40-2-90 6-122Z"
        fill="url(#hoodGrad)" stroke="#94a3b8" stroke-width="1.3"/>
      <path d="M234 148c-2 37-2 77 2 110m130-110c2 37 2 77-2 110"
        fill="none" stroke="#d8dee6" stroke-width="2.2"/>
    </g>
    <g id="hood_hinges" class="movable-part" opacity="0">
      <path d="M230 265h20v6h-20zm120 0h20v6h-20z"
        fill="#334155" stroke="#0f172a" stroke-width="1"/>
      <path d="M236 268h8m112 0h8" stroke="#94a3b8" stroke-width="1.5"/>
    </g>
    <g id="trunk_opening" class="movable-part" opacity="0">
      <path d="M233 596c40 6 94 6 134 0l5 47c-43 7-101 7-144 0Z"
        fill="#f8fafc"/>
    </g>
    <g id="trunk_bumper">
      <path d="m208 684 184 0-6 10c-51 3-121 3-172 0Z"
        fill="url(#bodyBase)" stroke="#94a3b8" stroke-width="1.2"/>
    </g>
    <g id="trunk_assembly" class="movable-part">
      <path id="trunk_lid" d="M212 588c52 7 124 7 176 0l10 64c-59 10-137 10-196 0Z"
        fill="url(#bodyBase)" stroke="#94a3b8" stroke-width="1.5"/>
      <path d="M224 610c42 6 110 6 152 0l8 70c-48 8-120 8-168 0Z"
        fill="url(#windowGlassGrad)" stroke="#0f172a" stroke-width="1.2"/>
      <path d="M270 673c20 3 40 3 60 0" fill="none" stroke="#ef4444"
        stroke-width="4" stroke-linecap="round"/>
      <path d="m218 584 2 10c45 7 115 7 160 0l2-10c-47 8-117 8-164 0Z"
        fill="#e2e8f0" stroke="#94a3b8" stroke-width=".8"/>
      <path d="M214 695c48 9 124 9 172 0" fill="none" stroke="#ef4444" stroke-width="4"/>
    </g>
    <g id="trunk_open_lid" class="movable-part" opacity="0" filter="url(#panelShadow)">
      <path d="M222 652c46 8 110 8 156 0l13 61c-53 11-129 11-182 0Z"
        fill="#dce4e9" stroke="#64748b" stroke-width="2"/>
      <path d="M234 659c39 7 93 7 132 0l9 46c-45 8-105 8-150 0Z"
        fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>
      <path d="M228 661c44 6 100 6 144 0v23c-48 8-96 8-144 0Z"
        fill="url(#windowGlassGrad)" stroke="#0f172a" stroke-width="1.2"/>
      <path d="M240 663c40 4 80 4 120 0" fill="none" stroke="#cbd5e1" stroke-opacity=".55" stroke-width="1.5"/>
      <path d="M248 687c33 5 73 5 106 0m-101 15c31 4 65 4 96 0"
        fill="none" stroke="#d8e0e5" stroke-width="1.5"/>
      <path d="M225 653h150" fill="none" stroke="#475569" stroke-width="3"/>
      <path d="M237 657l15 11m111-11-15 11" fill="none" stroke="#94a3b8" stroke-width="2"/>
      <path d="M213 710c50 10 124 10 174 0" fill="none" stroke="#ef4444" stroke-width="4"/>
    </g>
    <g id="door_fl" class="movable-part" filter="url(#panelShadow)">
      <path d="M188 285h15l-3 155h-13c-1-55-1-110 1-155Z" fill="url(#bodyBase)" stroke="#64748b" stroke-width="1.3"/>
      <path d="m203 285 11 73v82h-14Z" fill="none" stroke="#1e293b" stroke-width="2"/>
      <path id="window_fl" class="movable-part" d="m203 286 11 72v81h-14Z"
        fill="url(#windowGlassGrad)" stroke="#0f172a" stroke-width=".8"/>
      <rect id="handle_fl" class="movable-part" x="191" y="388" width="3.5" height="22" rx="1.5" fill="#1e293b" stroke="#94a3b8"/>
      <g id="mirror_fl"><path d="M189 292c-17 4-30 14-32 22-1 4 4 6 13 3l21-11Z" fill="#1e242b" stroke="#0f1318"/>
        <path d="m188 293-29 19c7-1 19-7 31-12Z" fill="#f1f5f9"/></g>
    </g>
    <g id="door_rl" class="movable-part" filter="url(#panelShadow)">
      <path d="M187 444h13l2 141h-13c-2-50-2-100-2-141Z" fill="url(#bodyBase)" stroke="#64748b" stroke-width="1.3"/>
      <path d="M200 444h14v121l-12 20Z" fill="none" stroke="#1e293b" stroke-width="2"/>
      <path id="window_rl" class="movable-part" d="M200 445h14v120l-12 19Z"
        fill="url(#windowGlassGrad)" stroke="#0f172a" stroke-width=".8"/>
      <rect id="handle_rl" class="movable-part" x="191" y="518" width="3.5" height="22" rx="1.5" fill="#1e293b" stroke="#94a3b8"/>
    </g>
    <g id="door_fr" class="movable-part" filter="url(#panelShadow)">
      <path d="M412 285h-15l3 155h13c1-55 1-110-1-155Z" fill="url(#bodyBase)" stroke="#64748b" stroke-width="1.3"/>
      <path d="m397 285-11 73v82h14Z" fill="none" stroke="#1e293b" stroke-width="2"/>
      <path id="window_fr" class="movable-part" d="m397 286-11 72v81h14Z"
        fill="url(#windowGlassGrad)" stroke="#0f172a" stroke-width=".8"/>
      <rect id="handle_fr" class="movable-part" x="405.5" y="388" width="3.5" height="22" rx="1.5" fill="#1e293b" stroke="#94a3b8"/>
      <g id="mirror_fr"><path d="M411 292c17 4 30 14 32 22 1 4-4 6-13 3l-21-11Z" fill="#1e242b" stroke="#0f1318"/>
        <path d="m412 293 29 19c-7-1-19-7-31-12Z" fill="#f1f5f9"/></g>
    </g>
    <g id="door_rr" class="movable-part" filter="url(#panelShadow)">
      <path d="M413 444h-13l-2 141h13c2-50 2-100 2-141Z" fill="url(#bodyBase)" stroke="#64748b" stroke-width="1.3"/>
      <path d="M400 444h-14v121l12 20Z" fill="none" stroke="#1e293b" stroke-width="2"/>
      <path id="window_rr" class="movable-part" d="M400 445h-14v120l12 19Z"
        fill="url(#windowGlassGrad)" stroke="#0f172a" stroke-width=".8"/>
      <rect id="handle_rr" class="movable-part" x="405.5" y="518" width="3.5" height="22" rx="1.5" fill="#1e293b" stroke="#94a3b8"/>
    </g>
  </g>
</svg>`;

class OmodaVehicleStatusCard extends HTMLElement {
  _language(hass) {
    return window.CheryCardTranslations.getLanguage(hass, this.config);
  }

  _text(hass, key) {
    return window.CheryCardTranslations.translate("status", hass, this.config, key);
  }
  setConfig(config) {
    this.config = Object.assign({
      title: "",
      entities: {
        front_left_door: "binary_sensor.chery_connect_front_left_door",
        front_right_door: "binary_sensor.chery_connect_front_right_door",
        rear_left_door: "binary_sensor.chery_connect_rear_left_door",
        rear_right_door: "binary_sensor.chery_connect_rear_right_door",
        front_left_window: "binary_sensor.chery_connect_front_left_window",
        front_right_window: "binary_sensor.chery_connect_front_right_window",
        rear_left_window: "binary_sensor.chery_connect_rear_left_window",
        rear_right_window: "binary_sensor.chery_connect_rear_right_window",
        hood: "binary_sensor.chery_connect_hood",
        trunk: "cover.chery_connect_trunk",
        sunroof: "cover.chery_connect_sunroof",
        sunroof_blind: "binary_sensor.chery_connect_sunroof_blind",
        tailgate_moving: "binary_sensor.chery_connect_tailgate_moving",
        lock: "lock.chery_connect_lock",
        alarm: "switch.chery_connect_alarm",
        charging_cable: "binary_sensor.chery_connect_charging_cable",
        charging_status: "sensor.chery_connect_charging_status",
        charging_fast_port: "sensor.chery_connect_fast_charging_port",
      },
    }, config || {});
    this.config.entities = Object.assign({
      front_left_door: "binary_sensor.chery_connect_front_left_door",
      front_right_door: "binary_sensor.chery_connect_front_right_door",
      rear_left_door: "binary_sensor.chery_connect_rear_left_door",
      rear_right_door: "binary_sensor.chery_connect_rear_right_door",
      front_left_window: "binary_sensor.chery_connect_front_left_window",
      front_right_window: "binary_sensor.chery_connect_front_right_window",
      rear_left_window: "binary_sensor.chery_connect_rear_left_window",
      rear_right_window: "binary_sensor.chery_connect_rear_right_window",
      hood: "binary_sensor.chery_connect_hood",
      trunk: "cover.chery_connect_trunk",
      sunroof: "cover.chery_connect_sunroof",
      sunroof_blind: "binary_sensor.chery_connect_sunroof_blind",
      tailgate_moving: "binary_sensor.chery_connect_tailgate_moving",
      lock: "lock.chery_connect_lock",
      alarm: "switch.chery_connect_alarm",
      charging_cable: "binary_sensor.chery_connect_charging_cable",
      charging_status: "sensor.chery_connect_charging_status",
      charging_fast_port: "sensor.chery_connect_fast_charging_port",
    }, this.config.entities || {});
    if (!this._svgPrefix) {
      OmodaVehicleStatusCard._nextId = (OmodaVehicleStatusCard._nextId || 0) + 1;
      this._svgPrefix = `vehicle-status-${OmodaVehicleStatusCard._nextId}-`;
    }
  }

  async _loadSvg(hass) {
    if (this._svgLoading) return;
    this._svgLoading = true;
    try {
      const response = await fetch(`/chery_connect_card/omoda-vehicle-status.svg?v=${Date.now()}`, {
        cache: "no-store",
      });
      if (!response.ok) throw new Error(`${this._text(hass, "load_failed")}: ${response.status}`);
      const svg = await response.text();
      this._svgMarkup = svg
        .replace(/id="/g, `id="${this._svgPrefix}`)
        .replace(/url\(#/g, `url(#${this._svgPrefix}`)
        .replace(/href="#/g, `href="#${this._svgPrefix}`)
        .replace(/aria-label="[^"]*"/, `aria-label="${this._escape(this._text(hass, "image"))}"`);
      this._render(hass);
    } catch (error) {
      console.error(this._text(hass, "load_failed"), error);
      this.content.innerHTML = `<div class="vehicle-load-error">${this._text(hass, "load_error")}</div>`;
    } finally {
      this._svgLoading = false;
    }
  }

  getCardSize() {
    return 7;
  }

  _escape(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, (char) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
  }

  _state(hass, key) {
    const entityId = this.config.entities[key];
    return entityId && hass.states[entityId] ? hass.states[entityId] : null;
  }

  _isOpen(state) {
    return state && ["on", "open"].includes(state.state);
  }

  _isUnknown(state) {
    return state && state.state === "unknown";
  }

  _isCharging(hass) {
    const status = this._state(hass, "charging_status");
    if (status && !["unknown", "unavailable"].includes(status.state)) {
      const raw = String(status.state).trim().toLowerCase();
      const numeric = raw.match(/^([0-9]+(?:\.0+)?)$/);
      if (numeric && Number(numeric[1]) === 1) return true;
      return [
        "charging",
        "in charging",
        "in ricarica",
        "in carica",
        "ricarica in corso",
        "ładuje",
        "laduje",
      ].includes(raw);
    }
    return false;
  }

  _chargingType(hass) {
    const port = this._state(hass, "charging_fast_port");
    if (!port || ["unknown", "unavailable"].includes(port.state)) return "?";
    const raw = String(port.state).trim().toLowerCase();
    const numeric = raw.match(/^([0-9]+(?:\.0+)?)$/);
    if (numeric) {
      const code = Number(numeric[1]);
      if (code === 0) return "AC";
      if (code === 1 || code === 2) return "DC";
      return "?";
    }
    if (["off", "disconnected"].includes(raw)
        || /scollegat|odłącz|not connected/.test(raw)) return "AC";
    if (["on", "connected"].includes(raw)
        || /collegat|podłącz/.test(raw)) return "DC";
    return "?";
  }

  _label(hass, key, state) {
    if (!state || ["unknown", "unavailable"].includes(state.state)) return this._text(hass, "missing");
    if (key === "alarm") {
      if (state.state === "on") return this._text(hass, "alarm_armed");
      if (state.state === "off") return this._text(hass, "alarm_disarmed");
      return state.state;
    }
    if (key === "lock") {
      if (state.state === "locked") return this._text(hass, "locked");
      if (state.state === "unlocked") return this._text(hass, "unlocked");
      return state.state;
    }
    if (key === "charging_cable") {
      if (state.state === "on") {
        return window.CheryCardTranslations.translate("chery", hass, this.config, "plugged");
      }
      if (state.state === "off") {
        return window.CheryCardTranslations.translate("chery", hass, this.config, "unplugged");
      }
      return state.state;
    }
    if (key === "tailgate_moving") return this._isOpen(state) ? this._text(hass, "moving") : this._text(hass, "resting");
    if (key === "sunroof_blind") return this._isOpen(state) ? this._text(hass, "open_blind") : this._text(hass, "closed_blind");
    const opened = this._isOpen(state);
    if (["hood", "trunk", "sunroof", "front_left_door", "front_right_door",
      "rear_left_door", "rear_right_door", "front_left_window", "front_right_window",
      "rear_left_window", "rear_right_window"].includes(key)) {
      return opened ? this._text(hass, "open") : this._text(hass, "closed");
    }
    return state.state;
  }

  _row(item, hass) {
    const state = this._state(hass, item.key);
    const entityId = this.config.entities[item.key];
    const missing = !state || ["unknown", "unavailable"].includes(state.state);
    const active = item.key === "lock"
      ? state && state.state === "unlocked"
      : item.key === "alarm"
        ? state && state.state === "off"
      : item.key === "charging_status"
        ? this._isCharging(hass)
      : item.key === "sunroof_blind"
        ? this._isOpen(state)
        : this._isOpen(state);
    return `<button class="status-row ${active ? "active" : ""} ${missing ? "missing" : ""}"
      type="button" data-entity="${this._escape(entityId)}" ${state ? "" : "disabled"}>
      <span class="indicator"></span><span class="row-label">${this._escape(item.label)}</span>
      <span class="row-state">${this._escape(this._label(hass, item.key, state))}</span>
    </button>`;
  }

  _setSvgState(id, open, transform, opacity) {
    const element = this.svg.querySelector(`#${this._svgPrefix}${id}`);
    if (!element) return;
    if (transform) {
      if (open) element.setAttribute("transform", transform);
      else element.removeAttribute("transform");
    }
    if (opacity !== null) element.setAttribute("opacity", open ? String(opacity) : "1");
    element.classList.toggle("open", Boolean(open));
  }

  _render(hass) {
    const groups = [
      {
        id: "doors",
        title: this._text(hass, "doors"),
        items: [
          { key: "front_left_door", label: this._text(hass, "front_left") },
          { key: "front_right_door", label: this._text(hass, "front_right") },
          { key: "rear_left_door", label: this._text(hass, "rear_left") },
          { key: "rear_right_door", label: this._text(hass, "rear_right") },
        ],
      },
      {
        id: "windows",
        title: this._text(hass, "windows"),
        items: [
          { key: "front_left_window", label: this._text(hass, "front_left") },
          { key: "front_right_window", label: this._text(hass, "front_right") },
          { key: "rear_left_window", label: this._text(hass, "rear_left") },
          { key: "rear_right_window", label: this._text(hass, "rear_right") },
        ],
      },
      {
        id: "other",
        title: this._text(hass, "other"),
        items: [
          { key: "sunroof", label: this._text(hass, "sunroof") },
          { key: "sunroof_blind", label: this._text(hass, "blind") },
          { key: "hood", label: this._text(hass, "hood") },
          { key: "trunk", label: this._text(hass, "trunk") },
          { key: "tailgate_moving", label: this._text(hass, "tailgate_moving") },
          { key: "lock", label: this._text(hass, "lock") },
          { key: "alarm", label: this._text(hass, "alarm") },
          { key: "charging_cable", label: this._text(hass, "charging_cable") },
          { key: "charging_status", label: this._text(hass, "charging_status") },
        ],
      },
    ];
    const isActive = (item) => {
      const state = this._state(hass, item.key);
      if (item.key === "lock") return state && state.state === "unlocked";
      if (item.key === "alarm") return state && state.state === "off";
      if (item.key === "charging_status") return this._isCharging(hass);
      return this._isOpen(state);
    };
    const visibleGroups = groups
      .map((group) => ({
        ...group,
        items: group.items.filter((item) => !this._isUnknown(this._state(hass, item.key))),
      }))
      .filter((group) => group.items.length);
    const previouslyExpanded = new Set(
      Array.from(this.content.querySelectorAll(".status-group[open]"))
        .map((group) => group.dataset.group)
    );
    const activeGroups = new Set(
      visibleGroups.filter((group) => group.items.some(isActive)).map((group) => group.id)
    );
    const expandedGroups = new Set(previouslyExpanded);
    activeGroups.forEach((id) => {
      if (!this._statusGroupsInitialized || !this._activeStatusGroups.has(id)) {
        expandedGroups.add(id);
      }
    });
    this._activeStatusGroups = activeGroups;
    this._statusGroupsInitialized = true;

    const items = [];
    visibleGroups.forEach((group) => group.items.forEach((item) => items.push(item)));
    const closureItems = items.filter((item) => item.key !== "alarm");
    const known = closureItems.map((item) => this._state(hass, item.key)).filter(Boolean)
      .filter((state) => !["unknown", "unavailable"].includes(state.state));
    const openCount = closureItems.filter(isActive).length;
    const summary = openCount
      ? `${openCount} ${this._text(hass, "summary_open")}`
      : (known.length ? this._text(hass, "summary_closed") : this._text(hass, "summary_waiting"));
    const alarmState = this._state(hass, "alarm");
    const alarmKnown = alarmState && !["unknown", "unavailable"].includes(alarmState.state);
    const alarmArmed = alarmState && alarmState.state === "on";
    const alarmText = alarmKnown
      ? `${this._text(hass, "alarm")}: ${this._label(hass, "alarm", alarmState)}`
      : "";
    const alarmClass = !alarmKnown ? "missing" : alarmArmed ? "" : "warning";
    this.content.innerHTML = `
      <div class="app">
        <header class="header">
          <div><h1>${this._escape(this.config.title || this._text(hass, "title"))}</h1><p>${this._escape(this._text(hass, "subtitle"))}</p></div>
          <div class="summaries">
            <div class="summary ${openCount ? "warning" : ""}">${this._escape(summary)}</div>
            ${alarmText ? `<div class="summary alarm-summary ${alarmClass}">${this._escape(alarmText)}</div>` : ""}
          </div>
        </header>
        <div class="vehicle">${this._svgMarkup || ""}</div>
        <div class="status-groups">
          ${visibleGroups.map((group) => {
            const activeCount = group.items.filter(isActive).length;
            const groupKnown = group.items.filter((item) => {
              const state = this._state(hass, item.key);
              return state && !["unknown", "unavailable"].includes(state.state);
            }).length;
            const groupHealthy = groupKnown === group.items.length;
            const groupStatus = activeCount
              ? activeCount
              : groupHealthy ? "OK" : `${groupKnown}/${group.items.length}`;
            const groupDescription = activeCount
              ? `${activeCount} ${this._text(hass, "summary_open")}`
              : groupHealthy ? this._text(hass, "summary_closed") : this._text(hass, "summary_waiting");
            const openAttr = expandedGroups.has(group.id) ? " open" : "";
            return `<details class="status-group" data-group="${group.id}"${openAttr}>
            <summary class="group-heading">
              <span class="group-title">${this._escape(group.title)}</span>
              <span class="group-status ${activeCount ? "warning" : groupHealthy ? "okay" : "missing"}"
                aria-label="${this._escape(groupDescription)}">${groupStatus}</span>
              <span class="group-chevron" aria-hidden="true"></span>
            </summary>
            <div class="rows">${group.items.map((item) => this._row(item, hass)).join("")}</div>
          </details>`;
          }).join("")}
        </div>
      </div>`;
    this.svg = this.content.querySelector("svg");
    this._updateSvg(hass);
  }

  _updateSvg(hass) {
    const entityOpen = (key) => this._isOpen(this._state(hass, key));
    this._setSvgState("door_fl", entityOpen("front_left_door"), "rotate(42 203 285)", null);
    this._setSvgState("door_rl", entityOpen("rear_left_door"), "rotate(38 200 444)", null);
    this._setSvgState("door_fr", entityOpen("front_right_door"), "rotate(-42 397 285)", null);
    this._setSvgState("door_rr", entityOpen("rear_right_door"), "rotate(-38 400 444)", null);
    this._setSvgState("window_fl", entityOpen("front_left_window"), null, 0.12);
    this._setSvgState("window_rl", entityOpen("rear_left_window"), null, 0.12);
    this._setSvgState("window_fr", entityOpen("front_right_window"), null, 0.12);
    this._setSvgState("window_rr", entityOpen("rear_right_window"), null, 0.12);
    const lockState = this._state(hass, "lock");
    const unlocked = lockState && lockState.state === "unlocked";
    this._setSvgState("handle_fl", unlocked, "translate(-10 0)", null);
    this._setSvgState("handle_rl", unlocked, "translate(-10 0)", null);
    this._setSvgState("handle_fr", unlocked, "translate(10 0)", null);
    this._setSvgState("handle_rr", unlocked, "translate(10 0)", null);
    this._setSvgState("sunroof_front_panel", entityOpen("sunroof"), "translate(0 72)", null);
    const hoodOpen = entityOpen("hood");
    this._setSvgState("hood_assembly", hoodOpen, "matrix(1 0 0 0.45 0 147.4)", null);
    const engineBay = this.svg.querySelector(`#${this._svgPrefix}engine_bay`);
    const hoodHinges = this.svg.querySelector(`#${this._svgPrefix}hood_hinges`);
    if (engineBay) engineBay.setAttribute("opacity", hoodOpen ? "1" : "0");
    if (hoodHinges) hoodHinges.setAttribute("opacity", hoodOpen ? "1" : "0");
    const trunkOpen = entityOpen("trunk") || entityOpen("tailgate_moving");
    this._setSvgState("trunk_assembly", trunkOpen, null, null);
    this._setSvgState("trunk_opening", trunkOpen, null, null);
    const trunkAssembly = this.svg.querySelector(`#${this._svgPrefix}trunk_assembly`);
    const trunkOpening = this.svg.querySelector(`#${this._svgPrefix}trunk_opening`);
    const trunkOpenLid = this.svg.querySelector(`#${this._svgPrefix}trunk_open_lid`);
    if (trunkAssembly) {
      trunkAssembly.setAttribute("opacity", trunkOpen ? "0" : "1");
      trunkAssembly.style.display = trunkOpen ? "none" : "inline";
    }
    if (trunkOpening) trunkOpening.setAttribute("opacity", trunkOpen ? "1" : "0");
    if (trunkOpenLid) {
      trunkOpenLid.setAttribute("opacity", trunkOpen ? "1" : "0");
      trunkOpenLid.style.display = trunkOpen ? "inline" : "none";
    }
    const chargingCable = this.svg.querySelector(`#${this._svgPrefix}charging_cable_assembly`);
    const cablePlugged = this._isOpen(this._state(hass, "charging_cable"));
    const charging = this._isCharging(hass);
    if (chargingCable) {
      chargingCable.setAttribute("opacity", cablePlugged ? "1" : "0");
      chargingCable.style.display = cablePlugged ? "inline" : "none";
      const cableColor = charging ? "#ef4444" : "#38bdf8";
      chargingCable.querySelectorAll("[data-charging-cable]").forEach((part) => {
        part.setAttribute("stroke", cableColor);
        if (part.hasAttribute("data-cable-fill")) part.setAttribute("fill", cableColor);
      });
      const chargingGlow = chargingCable.querySelector("#" + this._svgPrefix + "charging_cable_glow");
      if (chargingGlow) chargingGlow.setAttribute("opacity", charging ? "0.42" : "0");
      const chargingType = chargingCable.querySelector("#" + this._svgPrefix + "charging_type_label");
      if (chargingType) chargingType.textContent = cablePlugged ? this._chargingType(hass) : "";
    }
  }

  set hass(hass) {
    this._hass = hass;
    if (!this.content) {
      const card = document.createElement("ha-card");
      const style = document.createElement("style");
      style.textContent = `
        ha-card { overflow: hidden; border-radius: 24px; }
        .app { padding: 18px; color: var(--primary-text-color); background:
          radial-gradient(ellipse at 50% 28%, #f9fcfc 0, #eff7f8 70%, #e8f3f5 100%); }
        .header { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; }
        h1 { margin: 0; font-size: 1.28rem; font-weight: 650; }
        .header p { margin: 4px 0 0; color: var(--secondary-text-color); font-size: .78rem; }
        .summaries { display: flex; flex: none; flex-direction: column; align-items: flex-end; gap: 6px; }
        .summary { flex: none; padding: 7px 10px; border-radius: 99px; color: #367f70;
          background: rgba(68,184,154,.12); font-size: .72rem; font-weight: 600; }
        .summary.warning { color: #9a5a16; background: rgba(245,166,35,.17); }
        .summary.missing { color: var(--secondary-text-color); background: var(--secondary-background-color); }
        .vehicle { width: min(100%, 430px); margin: 4px auto 0; }
        .vehicle svg { display: block; width: 100%; height: auto; overflow: visible; }
        .status-groups { display: grid; grid-template-columns: minmax(0, 1fr); gap: 12px; }
        .status-group { min-width: 0; padding: 0 10px; border: 1px solid var(--divider-color, rgba(127,127,127,.16));
          border-radius: 16px; background: var(--card-background-color); }
        .group-heading { display: flex; align-items: center; gap: 8px; min-height: 40px;
          cursor: pointer; list-style: none; }
        .group-heading::-webkit-details-marker { display: none; }
        .group-title { flex: 1; min-width: 0; color: var(--secondary-text-color); font-size: .72rem;
          font-weight: 700; letter-spacing: .06em; text-transform: uppercase; }
        .group-status { padding: 3px 7px; border-radius: 99px; color: var(--secondary-text-color);
          background: var(--secondary-background-color); font-size: .66rem; font-weight: 650; }
        .group-status.okay { color: #367f70; background: rgba(68,184,154,.12); }
        .group-status.warning { color: #9a5a16; background: rgba(245,166,35,.17); }
        .group-status.missing { color: var(--secondary-text-color); }
        .group-chevron { width: 7px; height: 7px; border-right: 1.5px solid currentColor;
          border-bottom: 1.5px solid currentColor; transform: rotate(45deg); transition: transform .15s ease;
          margin: -4px 3px 0 0; color: var(--secondary-text-color); }
        .status-group[open] .group-chevron { transform: rotate(225deg); margin-top: 4px; }
        .rows { display: grid; gap: 3px; padding: 0 0 8px; }
        .status-row { display: flex; align-items: center; gap: 7px; width: 100%; min-width: 0;
          padding: 5px 2px; border: 0; border-radius: 7px; color: var(--primary-text-color);
          background: transparent; text-align: left; cursor: pointer; font: inherit; }
        .status-row:hover { background: var(--secondary-background-color); }
        .status-row:disabled { cursor: default; }
        .indicator { flex: none; width: 8px; height: 8px; border-radius: 50%; background: #48a88d; }
        .status-row.active .indicator { background: #e59b35; box-shadow: 0 0 0 3px rgba(229,155,53,.13); }
        .status-row.missing .indicator { background: #aab4b8; box-shadow: none; }
        .row-label { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
          font-size: .78rem; }
        .row-state { flex: none; color: var(--secondary-text-color); font-size: .68rem; }
        .status-row.active .row-state { color: #a46619; font-weight: 600; }
        @media (max-width: 420px) {
          .app { padding: 14px; }
          .header { flex-direction: column; gap: 8px; }
          .summaries { align-self: flex-start; align-items: flex-start; }
          .status-groups { grid-template-columns: 1fr; }
          .status-group { padding: 8px 10px; }
        }
      `;
      this.content = document.createElement("div");
      card.appendChild(style);
      card.appendChild(this.content);
      this.appendChild(card);
      this.content.addEventListener("click", (event) => {
        const row = event.target.closest("[data-entity]");
        if (row && this.content.contains(row) && this._hass.states[row.getAttribute("data-entity")]) {
          this.dispatchEvent(new CustomEvent("hass-more-info", {
            bubbles: true,
            composed: true,
            detail: { entityId: row.getAttribute("data-entity") },
          }));
        }
      });
    }
    if (!this._svgMarkup) {
      this._loadSvg(hass);
      return;
    }
    this._render(hass);
  }

  static getStubConfig() {
    return { type: "custom:omoda-vehicle-status-card" };
  }
}

if (!customElements.get("omoda-vehicle-status-card")) {
  customElements.define("omoda-vehicle-status-card", OmodaVehicleStatusCard);
}
window.customCards = window.customCards || [];
if (!window.customCards.some((card) => card.type === "omoda-vehicle-status-card")) {
  window.customCards.push({
    type: "omoda-vehicle-status-card",
    name: "OMODA Vehicle Status",
    preview: true,
    description: "Animated top view of doors, windows, sunroof, and tailgate.",
  });
}
