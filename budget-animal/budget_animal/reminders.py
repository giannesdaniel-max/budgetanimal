"""When a next-morning reminder should fire.

The operating system delivers it. Web and desktop do not schedule one.
A built Android or iOS app does, through flet-notifications.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone, tzinfo

REMINDER_HOUR = 12
NOTIFICATION_PAYLOAD = "budget-animal:last-night"


def reminder_moment(night: date, now: datetime, tz: tzinfo) -> datetime | None:
    """Noon on the day after the night, if that moment is still ahead."""

    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    local_now = now.astimezone(tz)
    morning = datetime.combine(
        night + timedelta(days=1),
        time(REMINDER_HOUR, 0),
        tzinfo=local_now.tzinfo,
    )
    if morning <= local_now:
        return None
    return morning


def notification_id(night: date) -> int:
    """Stable id so a later log replaces the same pending reminder."""

    return 1_000 + (night.toordinal() % 1_000_000)


def can_schedule_on(platform: str | None, *, web: bool) -> bool:
    if web:
        return False
    return (platform or "").lower() in {"ios", "android"}
