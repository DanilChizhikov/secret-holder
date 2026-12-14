import os
from dataclasses import dataclass
from pathlib import Path

DATA_DIRECTORY_VARIABLE = "SECRET_HOLDER_DATA_DIR"
KEYCHAIN_SERVICE_VARIABLE = "SECRET_HOLDER_KEYCHAIN_SERVICE"
DEFAULT_KEYCHAIN_SERVICE = "secret-holder"
DEFAULT_DATA_DIRECTORY = Path.home() / "Library" / "Application Support" / "SecretHolder"


@dataclass(frozen=True)
class AppPaths:
    data_directory: Path
    keychain_service: str

    @property
    def entries_file(self) -> Path:
        return self.data_directory / "entries.json"

    @property
    def settings_file(self) -> Path:
        return self.data_directory / "settings.json"

    @property
    def lock_keychain_service(self) -> str:
        return f"{self.keychain_service}-lock"

    @classmethod
    def from_environment(cls) -> "AppPaths":
        custom_directory = os.environ.get(DATA_DIRECTORY_VARIABLE)
        data_directory = Path(custom_directory).expanduser() if custom_directory else DEFAULT_DATA_DIRECTORY
        keychain_service = os.environ.get(KEYCHAIN_SERVICE_VARIABLE, DEFAULT_KEYCHAIN_SERVICE)
        return cls(data_directory, keychain_service)
