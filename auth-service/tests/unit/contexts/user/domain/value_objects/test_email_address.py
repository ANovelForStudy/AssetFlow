import allure
import pytest

from src.contexts.user.domain.errors import (
    InvalidEmailAddressFormatError,
    NonNormalizedEmailAddressError,
)
from src.contexts.user.domain.value_objects.email_address import EmailAddress

pytestmark = [
    allure.epic("Identity and Access"),
    allure.feature("Email Identity"),
]


@pytest.mark.parametrize(
    "input_address",
    (
        "plainaddress",
        "@missing-local.org",
        "missing-domain@.com",
        "spaces in@domain.com",
        "double..dots@domain.com",
    ),
)
def test_email_address_must_have_valid_format(
    input_address: str,
) -> None:
    with pytest.raises(
        InvalidEmailAddressFormatError,
    ):
        EmailAddress(
            value=input_address,
        )


@pytest.mark.parametrize(
    "input_address",
    (
        "test@GMAIL.com",
        "John.Doe@Example.COM",
        "café@DOMAIN.com",
    ),
)
def test_email_address_must_be_in_normalized_form(
    input_address: str,
) -> None:
    with pytest.raises(
        NonNormalizedEmailAddressError,
    ):
        EmailAddress(
            value=input_address,
        )
