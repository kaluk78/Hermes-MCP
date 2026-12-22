"""Decide whether the DGVCL extra balance needs a recharge."""

from __future__ import annotations


def extra_balance(outstanding_amount: float, current_balance: float | None = None) -> float:
    """Return extra credit in the account.

    Website outstanding is negative when extra balance is present.
    CurrentBalance from the portal is the positive extra amount.
    A positive outstanding amount means a bill is due, so extra balance is 0.
    """
    if current_balance is not None:
        return max(current_balance, 0.0)
    if outstanding_amount < 0:
        return abs(outstanding_amount)
    return 0.0


def payment_required(extra: float, minimum_extra_balance: float) -> bool:
    return extra < minimum_extra_balance
