from keyring.backend import KeyringBackend
from keyring.errors import KeyringError, PasswordDeleteError

from secret_holder.storage.errors import SecretAccessError


class KeychainSecretStore:
    def __init__(self, service_name: str, backend: KeyringBackend) -> None:
        self._service_name = service_name
        self._backend = backend

    def read(self, key: str) -> str | None:
        try:
            return self._backend.get_password(self._service_name, key)
        except KeyringError as error:
            raise SecretAccessError(f"Связка ключей не выдала секрет: {error}") from error

    def write(self, key: str, value: str) -> None:
        try:
            self._backend.set_password(self._service_name, key, value)
        except KeyringError as error:
            raise SecretAccessError(f"Связка ключей не сохранила секрет: {error}") from error

    def delete(self, key: str) -> None:
        try:
            self._backend.delete_password(self._service_name, key)
        except PasswordDeleteError:
            return
        except KeyringError as error:
            raise SecretAccessError(f"Связка ключей не удалила секрет: {error}") from error
