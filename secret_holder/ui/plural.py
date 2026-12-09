def plural(count: int, one: str, few: str, many: str) -> str:
    last_two_digits = count % 100
    last_digit = count % 10
    if 11 <= last_two_digits <= 14:
        word = many
    elif last_digit == 1:
        word = one
    elif 2 <= last_digit <= 4:
        word = few
    else:
        word = many
    return f"{count} {word}"
