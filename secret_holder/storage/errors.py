class VaultError(Exception):
    pass


class SecretAccessError(VaultError):
    pass


class SecretNotFoundError(VaultError):
    pass


class EntryNotFoundError(VaultError):
    pass


class MissingSecretValueError(VaultError):
    pass


class MetadataCorruptedError(VaultError):
    pass


class UnsupportedStorageError(VaultError):
    pass
