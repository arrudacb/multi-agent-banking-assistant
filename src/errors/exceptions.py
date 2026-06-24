class BancoAgilError(Exception):
    """Base exception for Banco Ágil."""

    recoverable: bool = True
    fatal: bool = False

    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class AuthError(BancoAgilError):
    recoverable = True
    fatal = False


class DatabaseError(BancoAgilError):
    recoverable = True
    fatal = False


class ExternalAPIError(BancoAgilError):
    recoverable = True
    fatal = False


class ValidationError(BancoAgilError):
    recoverable = True
    fatal = False


class AgentGuardError(BancoAgilError):
    recoverable = True
    fatal = False
