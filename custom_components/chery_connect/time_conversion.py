"""Convert vehicle schedule times between the API clock and Home Assistant local time."""
from __future__ import annotations

from homeassistant.util import dt as dt_util


def current_utc_offset_minutes() -> int:
    """Return Home Assistant's current local UTC offset in whole minutes."""
    offset = dt_util.now().utcoffset()
    if offset is None:
        return 0
    return int(offset.total_seconds() // 60)


def api_minutes_to_local(minutes: int, *, preserve_midnight: bool = False) -> tuple[int, int]:
    """Convert API minutes since midnight to local minutes and weekday shift."""
    if preserve_midnight and minutes == 0:
        return 0, 0
    total = minutes + current_utc_offset_minutes()
    return total % 1440, total // 1440


def local_minutes_to_api(minutes: int, *, preserve_midnight: bool = False) -> tuple[int, int]:
    """Convert local minutes since midnight to API minutes and weekday shift."""
    if preserve_midnight and minutes == 0:
        return 0, 0
    total = minutes - current_utc_offset_minutes()
    return total % 1440, total // 1440


def normalize_weekdays(days: object) -> list:
    """Convert a seven-slot 0/1 weekday mask to Monday-based weekday numbers."""
    if not isinstance(days, list):
        return []
    if len(days) == 7:
        flags = []
        for day in days:
            if isinstance(day, bool):
                flags.append(int(day))
                continue
            try:
                number = int(day)
            except (TypeError, ValueError):
                break
            if number not in (0, 1) or str(day).strip() not in (
                str(number), f"{number}.0"
            ):
                break
            flags.append(number)
        else:
            return [index + 1 for index, enabled in enumerate(flags) if enabled]
    return list(days)


def shift_weekdays(days: list, day_shift: int) -> list:
    """Shift weekday numbers (Monday=1) while leaving malformed values untouched."""
    if not day_shift or not days:
        return list(days)

    try:
        parsed = [int(day) for day in days]
    except (TypeError, ValueError):
        return list(days)
    if any(day < 1 or day > 7 for day in parsed):
        return list(days)

    return sorted({(day - 1 + day_shift) % 7 + 1 for day in parsed})
