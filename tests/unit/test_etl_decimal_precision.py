"""Regression tests for warehouse decimal precision."""

from decimal import Decimal

import pytest

from src.etl.transform import as_decimal


@pytest.mark.parametrize(
    "source,expected",
    [
        ("5379.599999999999", "5379.60"),
        ("100.000000000001", "100.00"),
        ("125.555", "125.56"),
        ("125.554", "125.55"),
        ("0", "0.00"),
        ("17975546.30", "17975546.30"),
        ("-125.555", "-125.56"),
    ],
)
def test_decimal_precision(source, expected):
    result = as_decimal(source)

    assert result == Decimal(expected)
    assert result.as_tuple().exponent == -2


def test_mysql_decimal_equality():
    stored = Decimal("5379.60")
    incoming = as_decimal("5379.599999999999")

    assert stored == incoming


def test_nullable_decimal():
    assert as_decimal(None) is None


@pytest.mark.parametrize("value", ["Infinity", "-Infinity", "NaN"])
def test_non_finite_decimal(value):
    with pytest.raises(ValueError):
        as_decimal(value)
