import json
import stat
from dataclasses import replace
from datetime import date

import pytest

from secret_holder.domain.secret_usage import SecretUsage, UsageKind
from secret_holder.storage.app_paths import AppPaths
from secret_holder.storage.app_settings import (
    AppSettings,
    SettingsStore,
    StorageBackend,
)
from secret_holder.storage.atomic_file_writer import AtomicFileWriter
from secret_holder.storage.errors import (
    MetadataCorruptedError,
    MissingSecretValueError,
    SecretNotFoundError,
    UnsupportedStorageError,
)
from secret_holder.storage.vault_factory import VaultFactory
from tests.fakes import (
    InMemorySecretStore,
    make_link,
    make_metadata_store,
    make_secret,
    make_vault,
)


def test_metadata_store_returns_empty_list_without_file(tmp_path):
    store = make_metadata_store(tmp_path)

    assert store.load() == []


def test_metadata_store_roundtrip_keeps_all_fields_and_private_mode(tmp_path):
    store = make_metadata_store(tmp_path)
    secret = replace(make_secret(), note="scopes: repo", expires_on=date(2027, 1, 1))
    link = make_link()

    store.save([secret, link])
    reloaded = store.load()
    file_mode = stat.S_IMODE((tmp_path / "entries.json").stat().st_mode)

    assert reloaded == [secret, link]
    assert file_mode == 0o600
    assert list(tmp_path.glob("*.tmp")) == []


def test_metadata_store_never_writes_secret_values(tmp_path):
    secret_store = InMemorySecretStore()
    vault = make_vault(tmp_path, secret_store)
    secret = make_secret()

    vault.save(secret, "ghp_top_secret_value")
    raw_text = (tmp_path / "entries.json").read_text()

    assert "ghp_top_secret_value" not in raw_text
    assert secret_store.values == {"gh": "ghp_top_secret_value"}


def test_metadata_store_reports_corrupted_file(tmp_path):
    (tmp_path / "entries.json").write_text("{not json")
    store = make_metadata_store(tmp_path)

    with pytest.raises(MetadataCorruptedError):
        store.load()


def test_vault_crud_persists_between_instances(tmp_path):
    secret_store = InMemorySecretStore()
    vault = make_vault(tmp_path, secret_store)
    secret = make_secret()
    link = make_link()

    vault.save(secret, "value-1")
    vault.save(link)
    reopened = make_vault(tmp_path, secret_store)

    assert [entry.id for entry in reopened.list_entries()] == ["gh", "pulls"]
    assert reopened.read_secret("gh") == "value-1"


def test_vault_update_without_value_keeps_existing_secret(tmp_path):
    secret_store = InMemorySecretStore()
    vault = make_vault(tmp_path, secret_store)
    secret = make_secret()
    vault.save(secret, "value-1")
    renamed = replace(secret, title="GitHub renamed")

    vault.save(renamed)

    assert vault.get_entry("gh").title == "GitHub renamed"
    assert vault.read_secret("gh") == "value-1"


def test_vault_rejects_new_secret_without_value(tmp_path):
    vault = make_vault(tmp_path, InMemorySecretStore())
    secret = make_secret()

    with pytest.raises(MissingSecretValueError):
        vault.save(secret)


def test_vault_delete_removes_keychain_value(tmp_path):
    secret_store = InMemorySecretStore()
    vault = make_vault(tmp_path, secret_store)
    secret = make_secret()
    vault.save(secret, "value-1")

    vault.delete("gh")

    assert vault.list_entries() == []
    assert secret_store.values == {}


def test_vault_reports_missing_keychain_value(tmp_path):
    secret_store = InMemorySecretStore()
    vault = make_vault(tmp_path, secret_store)
    secret = make_secret()
    vault.save(secret, "value-1")
    secret_store.values.clear()

    with pytest.raises(SecretNotFoundError):
        vault.read_secret("gh")


def test_settings_store_roundtrip_and_defaults(tmp_path):
    settings_file = tmp_path / "settings.json"
    store = SettingsStore(settings_file, AtomicFileWriter())
    changed = AppSettings(auto_lock_minutes=15)

    defaults = store.load()
    store.save(changed)
    settings_file_text = settings_file.read_text()

    assert defaults == AppSettings()
    assert store.load() == changed
    assert json.loads(settings_file_text)["storage_backend"] == "local"


def test_vault_factory_rejects_remote_backend(tmp_path):
    paths = AppPaths(tmp_path, "secret-holder-test")
    factory = VaultFactory(paths, keyring_backend=None, file_writer=AtomicFileWriter())
    remote_settings = AppSettings(storage_backend=StorageBackend.REMOTE)

    with pytest.raises(UnsupportedStorageError):
        factory.create(remote_settings)


def test_settings_store_falls_back_to_default_auto_lock_for_unknown_value(tmp_path):
    settings_file = tmp_path / "settings.json"
    settings_file.write_text(json.dumps({"auto_lock_minutes": 7}))
    store = SettingsStore(settings_file, AtomicFileWriter())

    loaded = store.load()

    assert loaded.auto_lock_minutes == AppSettings().auto_lock_minutes


def test_settings_store_ignores_removed_menu_bar_icon_setting(tmp_path):
    settings_file = tmp_path / "settings.json"
    settings_file.write_text(json.dumps({"show_menu_bar_icon": False, "auto_lock_minutes": 60}))
    store = SettingsStore(settings_file, AtomicFileWriter())

    loaded = store.load()

    assert loaded == AppSettings(auto_lock_minutes=60)


def test_app_paths_use_separate_keychain_service_for_lock(tmp_path):
    paths = AppPaths(tmp_path, "secret-holder-test")

    assert paths.lock_keychain_service == "secret-holder-test-lock"


def test_metadata_store_roundtrip_keeps_usages(tmp_path):
    store = make_metadata_store(tmp_path)
    usages = (SecretUsage(UsageKind.REPOSITORY, "acme/infra", "GH_PAT"), SecretUsage(UsageKind.WEBSITE, "vercel.com/acme", "TOKEN"))
    secret = replace(make_secret(), usages=usages)

    store.save([secret])

    assert store.load() == [secret]


def test_metadata_store_reads_files_written_before_usages(tmp_path):
    store = make_metadata_store(tmp_path)
    store.save([make_secret()])
    document = json.loads((tmp_path / "entries.json").read_text())
    for record in document["entries"]:
        del record["usages"]
    (tmp_path / "entries.json").write_text(json.dumps(document))

    reloaded = store.load()

    assert reloaded == [make_secret()]
