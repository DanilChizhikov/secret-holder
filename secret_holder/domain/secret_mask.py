import re

MASK = "••••••••"
VISIBLE_SUFFIX_LENGTH = 4
MINIMUM_MASKABLE_LENGTH = 12
_PREFIX_PATTERN = re.compile(r"^[A-Za-z]{2,7}[_-]")


def mask_secret(value: str) -> str:
    if len(value) < MINIMUM_MASKABLE_LENGTH:
        return MASK
    prefix_match = _PREFIX_PATTERN.match(value)
    prefix = prefix_match.group(0) if prefix_match else value[:VISIBLE_SUFFIX_LENGTH]
    suffix = value[-VISIBLE_SUFFIX_LENGTH:]
    return f"{prefix}{MASK}{suffix}"
