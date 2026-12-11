from secret_holder.security.pin_hasher import PinHasher
from secret_holder.storage.secret_store import SecretStore

PIN_HASH_KEY = "app-lock-pin"


class PinStore:
    def __init__(self, secret_store: SecretStore, hasher: PinHasher) -> None:
        self._secret_store = secret_store
        self._hasher = hasher

    def has_pin(self) -> bool:
        return self._secret_store.read(PIN_HASH_KEY) is not None

    def save(self, pin: str) -> None:
        encoded_hash = self._hasher.hash(pin)
        self._secret_store.write(PIN_HASH_KEY, encoded_hash)

    def verify(self, pin: str) -> bool:
        encoded_hash = self._secret_store.read(PIN_HASH_KEY)
        if encoded_hash is None:
            return False
        return self._hasher.verify(pin, encoded_hash)
