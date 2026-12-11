import pytest

from secret_holder.security.pin_hasher import PinHasher
from secret_holder.transfer.backup_cipher import ScryptCost

FAST_COST = ScryptCost(n=2**4, r=8, p=1)


def test_verifies_matching_pin_and_rejects_other_pin():
    hasher = PinHasher(FAST_COST)

    encoded_hash = hasher.hash("2468")

    assert "2468" not in encoded_hash
    assert hasher.verify("2468", encoded_hash)
    assert not hasher.verify("2469", encoded_hash)


def test_uses_fresh_salt_for_every_hash():
    hasher = PinHasher(FAST_COST)

    first_hash = hasher.hash("2468")
    second_hash = hasher.hash("2468")

    assert first_hash != second_hash


@pytest.mark.parametrize("encoded_hash", ["", "garbage", "bcrypt$16$8$1$AAAA$AAAA", "scrypt$3$8$1$AAAA$AAAA", "scrypt$16$8$1$!!$AAAA"])
def test_rejects_malformed_hash(encoded_hash):
    hasher = PinHasher(FAST_COST)

    assert not hasher.verify("2468", encoded_hash)
