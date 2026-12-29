from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from custom_components.chery_connect import time_conversion


@pytest.mark.parametrize(
    ("local_time", "expected_offset"),
    [
        (datetime(2026, 1, 15, 12, tzinfo=ZoneInfo("Europe/Warsaw")), 60),
        (datetime(2026, 7, 15, 12, tzinfo=ZoneInfo("Europe/Warsaw")), 120),
    ],
)
def test_current_offset_follows_home_assistant_timezone(
    monkeypatch, local_time, expected_offset
):
    monkeypatch.setattr(time_conversion.dt_util, "now", lambda: local_time)

    assert time_conversion.current_utc_offset_minutes() == expected_offset
