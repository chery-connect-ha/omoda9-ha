from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from custom_components.chery_connect import _async_register_card, _card_fingerprint


async def test_chery_card_resource_url_tracks_its_contents(monkeypatch) -> None:
    urls: list[str] = []
    hass = SimpleNamespace(
        data={},
        http=SimpleNamespace(async_register_static_paths=AsyncMock()),
        async_add_executor_job=AsyncMock(
            side_effect=lambda function, *args: function(*args)
        ),
    )

    async def get_integration(_hass, _domain):
        return SimpleNamespace(version="2.0.0")

    monkeypatch.setattr(
        "homeassistant.loader.async_get_integration", get_integration
    )
    monkeypatch.setattr(
        "homeassistant.components.frontend.add_extra_js_url",
        lambda _hass, url: urls.append(url),
    )

    await _async_register_card(hass)

    card_file = (
        Path(__file__).resolve().parents[1]
        / "custom_components/chery_connect/lovelace/chery-card.js"
    )
    fingerprint = _card_fingerprint(str(card_file))
    assert (
        f"/chery_connect_card/chery-card.js?v=2.0.0&sha={fingerprint}"
        in urls
    )
