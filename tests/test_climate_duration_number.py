from __future__ import annotations

from types import SimpleNamespace

import pytest

from custom_components.chery_connect.entity import Omoda9Entity
from custom_components.chery_connect.number import NUMBERS, Omoda9ConfigNumber


@pytest.mark.parametrize(
    ("durations", "expected"),
    [
        ([5, 10, 15], (5.0, 15.0, 5.0)),
        ([5, 15], (5.0, 15.0, 10.0)),
        ([15], (15.0, 15.0, 1.0)),
    ],
)
def test_climate_number_uses_declared_durations(monkeypatch, durations, expected):
    monkeypatch.setattr(Omoda9Entity, "__init__", lambda self, *args, **kwargs: None)
    coordinator = SimpleNamespace(air_durations=lambda: durations)

    entity = Omoda9ConfigNumber(coordinator, *NUMBERS[0])

    assert (
        entity._attr_native_min_value,
        entity._attr_native_max_value,
        entity._attr_native_step,
    ) == expected


def test_climate_number_keeps_historic_range_without_declaration(monkeypatch):
    monkeypatch.setattr(Omoda9Entity, "__init__", lambda self, *args, **kwargs: None)
    coordinator = SimpleNamespace(air_durations=lambda: [])

    entity = Omoda9ConfigNumber(coordinator, *NUMBERS[0])

    assert (
        entity._attr_native_min_value,
        entity._attr_native_max_value,
        entity._attr_native_step,
    ) == (5, 30, 5)
