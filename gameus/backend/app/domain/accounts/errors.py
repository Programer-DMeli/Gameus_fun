class AccountAlreadyExists(Exception):
    pass


class InvalidCredentials(Exception):
    pass


class InvalidAccount(ValueError):
    pass


class WeakPassword(InvalidAccount):
    pass


class PasskeyNotFound(Exception):
    pass


class PasskeyConflict(Exception):
    pass


class PasskeyChallengeInvalid(Exception):
    pass


class PasskeyVerificationFailed(Exception):
    pass
