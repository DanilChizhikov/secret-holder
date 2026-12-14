import base64
import binascii
import hmac
import os
from collections.abc import Callable

from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from secret_holder.transfer.backup_cipher import DEFAULT_SCRYPT_COST, MAXIMUM_SCRYPT_N, ScryptCost

HASH_SCHEME = "scrypt"
HASH_LENGTH = 32
SALT_LENGTH = 16
FIELD_SEPARATOR = "$"


class PinHasher:
    def __init__(self, cost: ScryptCost = DEFAULT_SCRYPT_COST, random_bytes: Callable[[int], bytes] = os.urandom) -> None:
        self._cost = cost
        self._random_bytes = random_bytes

    def hash(self, pin: str) -> str:
        salt = self._random_bytes(SALT_LENGTH)
        digest = self._derive(pin, salt, self._cost)
        encoded_salt = base64.b64encode(salt).decode("ascii")
        encoded_digest = base64.b64encode(digest).decode("ascii")
        fields = [HASH_SCHEME, str(self._cost.n), str(self._cost.r), str(self._cost.p), encoded_salt, encoded_digest]
        return FIELD_SEPARATOR.join(fields)

    def verify(self, pin: str, encoded_hash: str) -> bool:
        try:
            cost, salt, expected_digest = self._parse(encoded_hash)
        except (ValueError, binascii.Error):
            return False
        actual_digest = self._derive(pin, salt, cost)
        return hmac.compare_digest(actual_digest, expected_digest)

    @staticmethod
    def _parse(encoded_hash: str) -> tuple[ScryptCost, bytes, bytes]:
        scheme, n_text, r_text, p_text, encoded_salt, encoded_digest = encoded_hash.split(FIELD_SEPARATOR)
        if scheme != HASH_SCHEME:
            raise ValueError("неизвестная схема хеша")
        n, r, p = int(n_text), int(r_text), int(p_text)
        if n < 2 or n > MAXIMUM_SCRYPT_N or n & (n - 1) or not 1 <= r <= 32 or not 1 <= p <= 16:
            raise ValueError("недопустимые параметры scrypt")
        salt = base64.b64decode(encoded_salt, validate=True)
        digest = base64.b64decode(encoded_digest, validate=True)
        cost = ScryptCost(n, r, p)
        return cost, salt, digest

    @staticmethod
    def _derive(pin: str, salt: bytes, cost: ScryptCost) -> bytes:
        key_derivation = Scrypt(salt=salt, length=HASH_LENGTH, n=cost.n, r=cost.r, p=cost.p)
        pin_bytes = pin.encode("utf-8")
        return key_derivation.derive(pin_bytes)
