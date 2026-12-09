class BackupError(Exception):
    pass


class BackupFormatError(BackupError):
    pass


class InvalidBackupPasswordError(BackupError):
    pass
