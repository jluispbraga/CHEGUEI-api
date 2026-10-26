import re

CNPJ_LENGTH = 14
_FIRST_DIGIT_WEIGHTS = (5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2)
_SECOND_DIGIT_WEIGHTS = (6, *_FIRST_DIGIT_WEIGHTS)


def only_digits(value):
    return re.sub(r"\D", "", value or "")


def _check_digit(digits, weights):
    remainder = sum(int(d) * w for d, w in zip(digits, weights)) % 11
    return "0" if remainder < 2 else str(11 - remainder)


def is_valid_cnpj(digits):
    """Valida um CNPJ (somente dígitos) pelos dois dígitos verificadores."""
    if len(digits) != CNPJ_LENGTH or not digits.isdigit() or len(set(digits)) == 1:
        return False
    first = _check_digit(digits[:12], _FIRST_DIGIT_WEIGHTS)
    second = _check_digit(digits[:12] + first, _SECOND_DIGIT_WEIGHTS)
    return digits[12:] == first + second
