class AutotradeError(Exception):
    """Base error."""


class MoneyError(AutotradeError):
    """Invalid money operation (fail closed)."""


class ClockError(AutotradeError):
    """Clock misuse or anomaly (fail closed)."""
