"""
Split engine — pure calculation logic. No DB calls, no side effects.
All functions take plain values and return plain values.
"""
from decimal import ROUND_HALF_UP, Decimal


def _d(value) -> Decimal:
    return Decimal(str(value))


def calculate_item_claim(unit_price: float, quantity: int) -> Decimal:
    return (_d(unit_price) * _d(quantity)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_equal_split(total_remaining: float, participant_count: int) -> Decimal:
    if participant_count <= 0:
        raise ValueError("participant_count must be >= 1")
    share = (_d(total_remaining) / _d(participant_count)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return share


def calculate_custom_amount(requested: float, remaining: float) -> Decimal:
    req = _d(requested)
    rem = _d(remaining)
    if req <= 0:
        raise ValueError("Amount must be positive")
    return min(req, rem).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_remaining_balance(total_amount: float, paid_amount: float) -> Decimal:
    remaining = _d(total_amount) - _d(paid_amount)
    return max(Decimal("0"), remaining).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def validate_claim_availability(quantity_unclaimed: int, requested_quantity: int) -> bool:
    """Returns True if the requested quantity is available to claim."""
    return quantity_unclaimed >= requested_quantity


def calculate_shared_item_claim(unit_price: float, split_denominator: int) -> Decimal:
    """Amount one payer owes for their share of a shared item."""
    if split_denominator < 1:
        raise ValueError("split_denominator must be >= 1")
    return (_d(unit_price) / _d(split_denominator)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def validate_shared_allocation(
    unit_price: float,
    quantity_total: int,
    amount_reserved: Decimal,
    amount_paid: Decimal,
    new_claim_amount: Decimal,
) -> bool:
    """Returns True if new_claim_amount fits within the item's remaining unallocated capacity."""
    capacity = _d(unit_price) * _d(quantity_total)
    already_allocated = _d(str(amount_reserved)) + _d(str(amount_paid))
    return already_allocated + new_claim_amount <= capacity


def remaining_allocatable(
    unit_price: float,
    quantity_total: int,
    amount_reserved: Decimal,
    amount_paid: Decimal,
) -> Decimal:
    """How much of this item's total value is still available for new claims."""
    capacity = _d(unit_price) * _d(quantity_total)
    allocated = _d(str(amount_reserved)) + _d(str(amount_paid))
    return max(Decimal("0"), capacity - allocated).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def compute_paid_amount(total_amount: float, remaining_amount: float) -> Decimal:
    return (_d(total_amount) - _d(remaining_amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def summarize_claim_amounts(claim_amounts: list[float]) -> Decimal:
    return sum((_d(a) for a in claim_amounts), Decimal("0")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
