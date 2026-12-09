MINIMUM_PASSWORD_LENGTH = 8


class BackupPasswordPolicy:
    def check_new_password(self, password: str, confirmation: str) -> str | None:
        if len(password) < MINIMUM_PASSWORD_LENGTH:
            return f"Пароль короче {MINIMUM_PASSWORD_LENGTH} символов."
        if password != confirmation:
            return "Пароли не совпадают."
        return None
