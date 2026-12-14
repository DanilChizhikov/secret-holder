import pytest

from secret_holder.security.pin_policy import PinPolicy


@pytest.mark.parametrize("pin", ["1234", "12345678"])
def test_accepts_digit_pins_within_length_bounds(pin):
    policy = PinPolicy()

    assert policy.check_new_pin(pin, pin) is None


@pytest.mark.parametrize("pin", ["123", "123456789", "12a4", "", "١٢٣٤"])
def test_rejects_short_long_or_non_digit_pins(pin):
    policy = PinPolicy()

    assert policy.check_new_pin(pin, pin) is not None


def test_rejects_mismatched_confirmation():
    policy = PinPolicy()

    assert policy.check_new_pin("1234", "1243") == "PIN-коды не совпадают."
