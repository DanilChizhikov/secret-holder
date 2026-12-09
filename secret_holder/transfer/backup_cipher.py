import base64
import json
import os
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

from secret_holder.transfer.errors import BackupFormatError, InvalidBackupPasswordError

BACKUP_FORMAT = "secret-holder-backup"
BACKUP_VERSION = 1
KEY_LENGTH = 32
SALT_LENGTH = 16
NONCE_LENGTH = 12
MAXIMUM_SCRYPT_N = 2**20


@dataclass(frozen=True)
class ScryptCost:
    n: int = 2**15
    r: int = 8
    p: int = 1


DEFAULT_SCRYPT_COST = ScryptCost()


class BackupCipher:
    def __init__(self, cost: ScryptCost = DEFAULT_SCRYPT_COST, random_bytes: Callable[[int], bytes] = os.urandom) -> None:
        self._cost = cost
        self._random_bytes = random_bytes

    def encrypt(self, plaintext: bytes, password: str) -> bytes:
        salt = self._random_bytes(SALT_LENGTH)
        nonce = self._random_bytes(NONCE_LENGTH)
        header = self._build_header(salt, nonce)
        associated_data = self._canonical_bytes(header)
        key = self._derive_key(password, salt, self._cost)
        cipher = AESGCM(key)
        ciphertext = cipher.encrypt(nonce, plaintext, associated_data)
        encoded_ciphertext = self._encode(ciphertext)
        document = {**header, "ciphertext": encoded_ciphertext}
        return json.dumps(document, indent=2).encode("utf-8")

    def decrypt(self, data: bytes, password: str) -> bytes:
        document = self._parse_document(data)
        try:
            header = {key: document[key] for key in ("format", "version", "kdf", "cipher")}
            cost = self._read_cost(header["kdf"])
            salt = self._decode(header["kdf"]["salt"])
            nonce = self._decode(header["cipher"]["nonce"])
            ciphertext = self._decode(document["ciphertext"])
        except (KeyError, TypeError, ValueError) as error:
            raise BackupFormatError("Файл резервной копии повреждён") from error
        self._ensure_supported(header)
        associated_data = self._canonical_bytes(header)
        key = self._derive_key(password, salt, cost)
        cipher = AESGCM(key)
        try:
            return cipher.decrypt(nonce, ciphertext, associated_data)
        except InvalidTag as error:
            raise InvalidBackupPasswordError("Пароль не подходит к этому файлу или файл изменён") from error

    def _build_header(self, salt: bytes, nonce: bytes) -> dict[str, Any]:
        encoded_salt = self._encode(salt)
        encoded_nonce = self._encode(nonce)
        return {
            "format": BACKUP_FORMAT,
            "version": BACKUP_VERSION,
            "kdf": {"name": "scrypt", "n": self._cost.n, "r": self._cost.r, "p": self._cost.p, "salt": encoded_salt},
            "cipher": {"name": "aes-256-gcm", "nonce": encoded_nonce},
        }

    @staticmethod
    def _parse_document(data: bytes) -> dict[str, Any]:
        try:
            document = json.loads(data)
        except (UnicodeDecodeError, ValueError) as error:
            raise BackupFormatError("Это не файл резервной копии Secret Holder") from error
        if not isinstance(document, dict) or document.get("format") != BACKUP_FORMAT:
            raise BackupFormatError("Это не файл резервной копии Secret Holder")
        return document

    @staticmethod
    def _ensure_supported(header: dict[str, Any]) -> None:
        if header["version"] != BACKUP_VERSION:
            raise BackupFormatError(f"Версия файла {header['version']} не поддерживается")
        if header["kdf"].get("name") != "scrypt" or header["cipher"].get("name") != "aes-256-gcm":
            raise BackupFormatError("Неизвестный способ шифрования файла")

    @staticmethod
    def _read_cost(kdf: dict[str, Any]) -> ScryptCost:
        n, r, p = int(kdf["n"]), int(kdf["r"]), int(kdf["p"])
        if n < 2 or n > MAXIMUM_SCRYPT_N or n & (n - 1) or not 1 <= r <= 32 or not 1 <= p <= 16:
            raise ValueError("недопустимые параметры scrypt")
        return ScryptCost(n, r, p)

    @staticmethod
    def _derive_key(password: str, salt: bytes, cost: ScryptCost) -> bytes:
        key_derivation = Scrypt(salt=salt, length=KEY_LENGTH, n=cost.n, r=cost.r, p=cost.p)
        password_bytes = password.encode("utf-8")
        return key_derivation.derive(password_bytes)

    @staticmethod
    def _canonical_bytes(header: dict[str, Any]) -> bytes:
        return json.dumps(header, sort_keys=True, separators=(",", ":")).encode("utf-8")

    @staticmethod
    def _encode(raw: bytes) -> str:
        return base64.b64encode(raw).decode("ascii")

    @staticmethod
    def _decode(text: str) -> bytes:
        return base64.b64decode(text, validate=True)
