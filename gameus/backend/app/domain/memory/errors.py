class InvalidCategory(ValueError):
    pass


class InvalidCardIndex(ValueError):
    pass


class SessionNotFound(Exception):
    pass


class SessionForbidden(Exception):
    pass


class SessionConflict(Exception):
    pass


class GameNotCompleted(Exception):
    pass
