MINIMUM_PIN_LENGTH = 4
MAXIMUM_PIN_LENGTH = 8


class PinPolicy:
    def check_new_pin(self, pin: str, confirmation: str) -> str | None:
        if not pin.isascii() or not pin.isdigit():
            return "PIN-код должен состоять только из цифр."
        if not MINIMUM_PIN_LENGTH <= len(pin) <= MAXIMUM_PIN_LENGTH:
            return f"PIN-код должен содержать от {MINIMUM_PIN_LENGTH} до {MAXIMUM_PIN_LENGTH} цифр."
        if pin != confirmation:
            return "PIN-коды не совпадают."
        return None
