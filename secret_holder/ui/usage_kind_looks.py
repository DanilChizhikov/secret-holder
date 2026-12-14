from dataclasses import dataclass

from secret_holder.domain.secret_usage import UsageKind


@dataclass(frozen=True)
class UsageKindLook:
    group_title: str
    chip_title: str
    option_title: str
    name: str
    icon_name: str
    placeholder: str


USAGE_KIND_LOOKS = {
    UsageKind.REPOSITORY: UsageKindLook("GITHUB", "GitHub", "GitHub", "Репозиторий", "repo", "owner/repo"),
    UsageKind.WEBSITE: UsageKindLook("САЙТЫ", "Сайты", "Сайт", "Сайт", "globe", "example.com/path"),
    UsageKind.APPLICATION: UsageKindLook("ПРИЛОЖЕНИЯ", "Приложения", "Приложение", "Приложение", "app", "Название"),
}
