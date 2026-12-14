from secret_holder.security.pin_hasher import PinHasher
from secret_holder.security.pin_store import PinStore
from secret_holder.transfer.backup_cipher import ScryptCost
from tests.fakes import InMemorySecretStore

FAST_COST = ScryptCost(n=2**4, r=8, p=1)


def make_pin_store(secret_store: InMemorySecretStore) -> PinStore:
    hasher = PinHasher(FAST_COST)
    return PinStore(secret_store, hasher)


def test_has_no_pin_until_saved():
    secret_store = InMemorySecretStore()
    pin_store = make_pin_store(secret_store)

    assert not pin_store.has_pin()
    assert not pin_store.verify("1234")


def test_saves_only_hash_and_verifies_pin():
    secret_store = InMemorySecretStore()
    pin_store = make_pin_store(secret_store)

    pin_store.save("1234")

    assert pin_store.has_pin()
    assert "1234" not in secret_store.values.values()
    assert pin_store.verify("1234")
    assert not pin_store.verify("4321")


def test_replaces_previous_pin():
    secret_store = InMemorySecretStore()
    pin_store = make_pin_store(secret_store)
    pin_store.save("1234")

    pin_store.save("5678")

    assert pin_store.verify("5678")
    assert not pin_store.verify("1234")
