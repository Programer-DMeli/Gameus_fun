class RiddleNotFound(Exception):
    pass


class AttemptNotFound(Exception):
    pass


class AttemptForbidden(Exception):
    pass


class InvalidOption(ValueError):
    pass


class AttemptAlreadyCompleted(Exception):
    pass
