import json
from dataclasses import replace

import pytest

from secret_holder.domain.entry_serializer import EntrySerializer
from secret_holder.domain.secret_usage import SecretUsage, UsageKind
from secret_holder.storage.atomic_file_writer import AtomicFileWriter
from secret_holder.transfer.backup_cipher import BackupCipher, ScryptCost
from secret_holder.transfer.backup_service import BackupService, ImportStrategy
from secret_holder.transfer.errors import BackupFormatError, InvalidBackupPasswordError
from secret_holder.transfer.password_policy import BackupPasswordPolicy
from tests.fakes import InMemorySecretStore, make_link, make_secret, make_vault

FAST_COST = ScryptCost(n=2**10, r=8, p=1)
PASSWORD = "correct horse"


def make_service(vault):
    cipher = BackupCipher(FAST_COST)
    return BackupService(vault, cipher, EntrySerializer(), AtomicFileWriter())


def test_cipher_roundtrip_with_default_cost():
    cipher = BackupCipher()

    encrypted = cipher.encrypt(b"payload", PASSWORD)

    assert b"payload" not in encrypted
    assert cipher.decrypt(encrypted, PASSWORD) == b"payload"


def test_cipher_rejects_wrong_password():
    cipher = BackupCipher(FAST_COST)
    encrypted = cipher.encrypt(b"payload", PASSWORD)

    with pytest.raises(InvalidBackupPasswordError):
        cipher.decrypt(encrypted, "wrong password")


def test_cipher_detects_tampered_header():
    cipher = BackupCipher(FAST_COST)
    encrypted = cipher.encrypt(b"payload", PASSWORD)
    document = json.loads(encrypted)
    document["kdf"]["r"] = 4
    tampered = json.dumps(document).encode()

    with pytest.raises(InvalidBackupPasswordError):
        cipher.decrypt(tampered, PASSWORD)


def test_cipher_rejects_foreign_files():
    cipher = BackupCipher(FAST_COST)

    with pytest.raises(BackupFormatError):
        cipher.decrypt(b"not a backup", PASSWORD)
    with pytest.raises(BackupFormatError):
        cipher.decrypt(b'{"format": "something-else"}', PASSWORD)


def test_export_then_import_into_empty_vault_restores_values(tmp_path):
    source_vault = make_vault(tmp_path / "source", InMemorySecretStore())
    secret = make_secret()
    link = make_link()
    source_vault.save(secret, "ghp_value")
    source_vault.save(link)
    backup_path = tmp_path / "backup.shbackup"
    exported = make_service(source_vault).export_to(backup_path, PASSWORD)
    target_secret_store = InMemorySecretStore()
    target_vault = make_vault(tmp_path / "target", target_secret_store)

    result = make_service(target_vault).import_from(backup_path, PASSWORD, ImportStrategy.SKIP_EXISTING)

    assert exported == 2
    assert b"ghp_value" not in backup_path.read_bytes()
    assert (result.imported, result.skipped) == (2, 0)
    assert target_vault.list_entries() == source_vault.list_entries()
    assert target_vault.read_secret("gh") == "ghp_value"


def test_import_skip_and_replace_strategies(tmp_path):
    vault = make_vault(tmp_path / "vault", InMemorySecretStore())
    secret = make_secret()
    vault.save(secret, "old-value")
    backup_path = tmp_path / "backup.shbackup"
    make_service(vault).export_to(backup_path, PASSWORD)
    vault.save(secret, "new-value")
    service = make_service(vault)

    skipped = service.import_from(backup_path, PASSWORD, ImportStrategy.SKIP_EXISTING)
    value_after_skip = vault.read_secret("gh")
    replaced = service.import_from(backup_path, PASSWORD, ImportStrategy.REPLACE_EXISTING)

    assert (skipped.imported, skipped.skipped) == (0, 1)
    assert value_after_skip == "new-value"
    assert (replaced.imported, replaced.skipped) == (1, 0)
    assert vault.read_secret("gh") == "old-value"


def test_import_rejects_secret_without_value(tmp_path):
    cipher = BackupCipher(FAST_COST)
    record = EntrySerializer().to_dict(make_secret())
    record["secret"] = None
    payload = json.dumps({"entries": [record]}).encode()
    backup_path = tmp_path / "broken.shbackup"
    backup_path.write_bytes(cipher.encrypt(payload, PASSWORD))
    vault = make_vault(tmp_path / "vault", InMemorySecretStore())

    with pytest.raises(BackupFormatError):
        make_service(vault).import_from(backup_path, PASSWORD, ImportStrategy.SKIP_EXISTING)
    assert vault.list_entries() == []


def test_password_policy():
    policy = BackupPasswordPolicy()

    assert policy.check_new_password("short", "short") is not None
    assert policy.check_new_password("long enough", "different") == "Пароли не совпадают."
    assert policy.check_new_password("long enough", "long enough") is None


def test_export_then_import_keeps_usages(tmp_path):
    source_vault = make_vault(tmp_path / "source", InMemorySecretStore())
    usages = (SecretUsage(UsageKind.REPOSITORY, "acme/infra", "GH_PAT"), SecretUsage(UsageKind.APPLICATION, "Terraform Cloud", "aws-staging"))
    secret = replace(make_secret(), usages=usages)
    source_vault.save(secret, "ghp_value")
    backup_path = tmp_path / "backup.shbackup"
    make_service(source_vault).export_to(backup_path, PASSWORD)
    target_vault = make_vault(tmp_path / "target", InMemorySecretStore())

    make_service(target_vault).import_from(backup_path, PASSWORD, ImportStrategy.SKIP_EXISTING)

    assert target_vault.get_entry("gh").usages == usages
