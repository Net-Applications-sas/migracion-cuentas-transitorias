from app.domain.validators import is_valid_customer_number


def test_valid_customer_number():
    assert is_valid_customer_number("0000004711") is True


def test_invalid_customer_number_too_short():
    assert is_valid_customer_number("123") is False


def test_invalid_customer_number_non_numeric():
    assert is_valid_customer_number("abcdefghij") is False
