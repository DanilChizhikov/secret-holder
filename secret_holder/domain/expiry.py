from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from secret_holder.domain.entry import Entry

EXPIRY_WARNING_DAYS = 14


class ExpiryLevel(StrEnum):
    EXPIRING = "expiring"
    EXPIRED = "expired"


@dataclass(frozen=True)
class ExpiryNotice:
    level: ExpiryLevel
    days: int

    @property
    def text(self) -> str:
        if self.level is ExpiryLevel.EXPIRED:
            return f"истёк {self.days} дн. назад"
        if self.days == 0:
            return "истекает сегодня"
        return f"истекает через {self.days} дн."

    @property
    def short_text(self) -> str:
        if self.level is ExpiryLevel.EXPIRED:
            return "истёк"
        if self.days == 0:
            return "сегодня"
        return f"ещё {self.days} дн."


def evaluate_expiry(entry: Entry, today: date) -> ExpiryNotice | None:
    if not entry.is_secret or entry.expires_on is None:
        return None
    days_left = (entry.expires_on - today).days
    if days_left < 0:
        return ExpiryNotice(ExpiryLevel.EXPIRED, -days_left)
    if days_left <= EXPIRY_WARNING_DAYS:
        return ExpiryNotice(ExpiryLevel.EXPIRING, days_left)
    return None
