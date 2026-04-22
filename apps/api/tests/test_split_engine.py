"""Tests for the split engine pure functions."""
from decimal import Decimal

import pytest

from domains.split.engine import (
    calculate_custom_amount,
    calculate_equal_split,
    calculate_item_claim,
    calculate_remaining_balance,
    summarize_claim_amounts,
    validate_claim_availability,
)


def test_calculate_item_claim_basic():
    result = calculate_item_claim(unit_price=180.0, quantity=2)
    assert result == Decimal("360.00")


def test_calculate_item_claim_single():
    result = calculate_item_claim(unit_price=320.0, quantity=1)
    assert result == Decimal("320.00")


def test_calculate_equal_split_two_people():
    result = calculate_equal_split(total_remaining=1200.0, participant_count=2)
    assert result == Decimal("600.00")


def test_calculate_equal_split_three_people_rounds():
    result = calculate_equal_split(total_remaining=100.0, participant_count=3)
    assert result == Decimal("33.33")


def test_calculate_equal_split_invalid_count():
    with pytest.raises(ValueError):
        calculate_equal_split(total_remaining=100.0, participant_count=0)


def test_calculate_custom_amount_within_remaining():
    result = calculate_custom_amount(requested=200.0, remaining=500.0)
    assert result == Decimal("200.00")


def test_calculate_custom_amount_capped_at_remaining():
    result = calculate_custom_amount(requested=800.0, remaining=500.0)
    assert result == Decimal("500.00")


def test_calculate_custom_amount_zero_raises():
    with pytest.raises(ValueError):
        calculate_custom_amount(requested=0.0, remaining=500.0)


def test_calculate_remaining_balance():
    result = calculate_remaining_balance(total_amount=1200.0, paid_amount=360.0)
    assert result == Decimal("840.00")


def test_calculate_remaining_balance_fully_paid():
    result = calculate_remaining_balance(total_amount=1200.0, paid_amount=1200.0)
    assert result == Decimal("0.00")


def test_calculate_remaining_balance_no_negative():
    result = calculate_remaining_balance(total_amount=1200.0, paid_amount=1500.0)
    assert result == Decimal("0.00")


def test_validate_claim_availability_enough():
    assert validate_claim_availability(quantity_unclaimed=3, requested_quantity=2) is True


def test_validate_claim_availability_exact():
    assert validate_claim_availability(quantity_unclaimed=2, requested_quantity=2) is True


def test_validate_claim_availability_blocks_double_claim():
    assert validate_claim_availability(quantity_unclaimed=1, requested_quantity=2) is False


def test_validate_claim_availability_fully_claimed():
    assert validate_claim_availability(quantity_unclaimed=0, requested_quantity=1) is False


def test_summarize_claim_amounts():
    result = summarize_claim_amounts([180.0, 320.0, 65.0])
    assert result == Decimal("565.00")


def test_summarize_claim_amounts_empty():
    result = summarize_claim_amounts([])
    assert result == Decimal("0.00")
