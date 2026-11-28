"""Known-answer and rejection tests for PKCE."""

import allure
import pytest

from src.contexts.oauth.domain.errors import InvalidGrantError
from src.contexts.oauth.domain.pkce import challenge, verify

pytestmark = [
    allure.epic("Identity and Access"),
    allure.feature("OAuth and Token Lifecycle"),
]


def test_pkce_matches_rfc7636_example() -> None:
    verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"

    result = challenge(verifier)

    assert result == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"


@pytest.mark.parametrize("verifier", ("short", "a" * 129, "é" * 43))
def test_invalid_pkce_verifier_is_rejected(verifier: str) -> None:
    with pytest.raises(InvalidGrantError):
        challenge(verifier)


def test_wrong_pkce_verifier_cannot_redeem_code() -> None:
    expected = challenge("a" * 43)

    with pytest.raises(InvalidGrantError):
        verify("b" * 43, expected)
