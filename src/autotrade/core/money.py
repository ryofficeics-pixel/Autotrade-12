"""USD money as integer micro-USD. Floats are rejected (docs/TRADING/ACCOUNTING_AND_PNL.md)."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from .errors import MoneyError

MICRO = 1_000_000


@dataclass(frozen=True, order=True)
class UsdMicro:
    micro: int

    def __post_init__(self) -> None:
        if type(self.micro) is not int:  # rejects float and bool
            raise MoneyError(f"micro must be int, got {type(self.micro).__name__}")

    @classmethod
    def from_str(cls, s: str) -> "UsdMicro":
        """Parse exact decimal USD; more than 6 fractional digits is an error (no silent rounding)."""
        if not isinstance(s, str):
            raise MoneyError("from_str requires str")
        try:
            d = Decimal(s)
        except InvalidOperation as e:
            raise MoneyError(f"invalid amount: {s!r}") from e
        if not d.is_finite():
            raise MoneyError(f"non-finite amount: {s!r}")
        scaled = d * MICRO
        if scaled != scaled.to_integral_value():
            raise MoneyError(f"sub-micro precision: {s!r}")
        return cls(int(scaled))

    def __add__(self, o: "UsdMicro") -> "UsdMicro":
        if not isinstance(o, UsdMicro):
            return NotImplemented
        return UsdMicro(self.micro + o.micro)

    def __sub__(self, o: "UsdMicro") -> "UsdMicro":
        if not isinstance(o, UsdMicro):
            return NotImplemented
        return UsdMicro(self.micro - o.micro)

    def __neg__(self) -> "UsdMicro":
        return UsdMicro(-self.micro)

    def __str__(self) -> str:
        sign = "-" if self.micro < 0 else ""
        q, r = divmod(abs(self.micro), MICRO)
        return f"{sign}{q}.{r:06d}"


def mul_div_half_even(value: int, num: int, den: int) -> int:
    """round_half_even(value*num/den) with integer math only."""
    if den == 0:
        raise MoneyError("division by zero")
    if den < 0:
        num, den = -num, -den
    n = value * num
    q, r = divmod(n, den)
    twice = 2 * r
    if twice > den or (twice == den and q % 2 == 1):
        q += 1
    return q
