from keyring.backend import KeyringBackend

from secret_holder.domain.entry_serializer import EntrySerializer
from secret_holder.storage.app_paths import AppPaths
from secret_holder.storage.app_settings import AppSettings, StorageBackend
from secret_holder.storage.atomic_file_writer import AtomicFileWriter
from secret_holder.storage.errors import UnsupportedStorageError
from secret_holder.storage.keychain_secret_store import KeychainSecretStore
from secret_holder.storage.local_vault import LocalVault
from secret_holder.storage.metadata_store import MetadataStore
from secret_holder.storage.vault import Vault


class VaultFactory:
    def __init__(self, paths: AppPaths, keyring_backend: KeyringBackend, file_writer: AtomicFileWriter) -> None:
        self._paths = paths
        self._keyring_backend = keyring_backend
        self._file_writer = file_writer

    def create(self, settings: AppSettings) -> Vault:
        if settings.storage_backend is StorageBackend.LOCAL:
            return self._create_local_vault()
        raise UnsupportedStorageError("Удалённое хранилище пока не поддерживается")

    def _create_local_vault(self) -> LocalVault:
        serializer = EntrySerializer()
        metadata_store = MetadataStore(self._paths.entries_file, serializer, self._file_writer)
        secret_store = KeychainSecretStore(self._paths.keychain_service, self._keyring_backend)
        return LocalVault(metadata_store, secret_store)
