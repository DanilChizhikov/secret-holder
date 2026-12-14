import re
from dataclasses import dataclass
from enum import StrEnum

URL_SCHEME_PATTERN = re.compile(r"^https?://", re.IGNORECASE)
GITHUB_HOST_PREFIX = "github.com/"
GIT_SUFFIX = ".git"


class UsageKind(StrEnum):
    REPOSITORY = "repository"
    WEBSITE = "website"
    APPLICATION = "application"


@dataclass(frozen=True)
class SecretUsage:
    kind: UsageKind
    target: str
    name: str

    @property
    def display_target(self) -> str:
        text = self.target.strip()
        if self.kind is UsageKind.APPLICATION:
            return text
        without_scheme = URL_SCHEME_PATTERN.sub("", text).rstrip("/")
        if self.kind is UsageKind.WEBSITE:
            return without_scheme
        if without_scheme.casefold().startswith(GITHUB_HOST_PREFIX):
            without_scheme = without_scheme[len(GITHUB_HOST_PREFIX):]
        return without_scheme.removesuffix(GIT_SUFFIX)

    @property
    def target_key(self) -> str:
        normalized_target = self.display_target.casefold()
        return f"{self.kind.value}:{normalized_target}"

    @property
    def url(self) -> str:
        display_target = self.display_target
        if self.kind is UsageKind.APPLICATION or not display_target:
            return ""
        if self.kind is UsageKind.REPOSITORY:
            return f"https://{GITHUB_HOST_PREFIX}{display_target}"
        stripped_target = self.target.strip()
        if URL_SCHEME_PATTERN.match(stripped_target):
            return stripped_target
        return f"https://{display_target}"
