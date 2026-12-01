import re
import pytest
from src.chat.privacy import Masker

TOKEN = r"\[(email|phone):[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\]"


@pytest.mark.parametrize(
    "email",
    ["jean.dupont@gmail.com", "jean+voyage@mail.co.uk", "J_Doe-42@sub.example.org"],
)
def test_masks_emails(email):
    masked = Masker().mask(f"Écris-moi à {email} stp")

    assert email not in masked
    assert re.fullmatch(rf"Écris-moi à {TOKEN} stp", masked).group(1) == "email"


@pytest.mark.parametrize(
    "phone",
    [
        "06 12 34 56 78",
        "06.12.34.56.78",
        "06-12-34-56-78",
        "0612345678",
        "+33 6 12 34 56 78",
        "+33612345678",
        "+33 (0)6 12 34 56 78",
        "0033 6 12 34 56 78",
        "+44 20 7946 0958",
        "+1 (555) 123-4567",
        "(555) 123-4567",
    ],
)
def test_masks_phone_numbers(phone):
    masked = Masker().mask(f"Mon numéro : {phone}.")

    assert phone not in masked
    assert re.fullmatch(rf"Mon numéro : {TOKEN}\.", masked).group(1) == "phone"


@pytest.mark.parametrize(
    "text",
    [
        "Saison 2025-2026",
        "Budget de 1500 euros, ou 2 000 € maximum",
        "Départ le 12/06/2026 à 08:30",
        "Vol AF1234, code postal 75011",
        "Réservation 123456789012",
        "Entre 10 et 12 personnes pendant 3 semaines",
    ],
)
def test_keeps_travel_numbers(text):
    assert Masker().mask(text) == text


def test_same_value_gets_same_token_within_a_request():
    masker = Masker()

    first = masker.mask("a@b.fr et 0612345678")
    second = masker.mask("Encore a@b.fr et 0612345678")

    assert second == f"Encore {first}"


def test_different_values_get_different_tokens():
    masked = Masker().mask("a@b.fr c@d.fr")

    first, second = re.findall(TOKEN.replace("(email|phone)", "(?:email|phone)"), masked)
    assert first != second


def test_requests_get_different_tokens():
    assert Masker().mask("a@b.fr") != Masker().mask("a@b.fr")


def test_email_digits_are_not_masked_as_phone():
    masked = Masker().mask("0612345678@example.com")

    assert re.fullmatch(TOKEN, masked).group(1) == "email"


def test_tokens_are_not_masked_again():
    masker = Masker()
    masked = masker.mask("a@b.fr")

    assert masker.mask(masked) == masked


def test_unmask_restores_original_values():
    masker = Masker()
    masked = masker.mask("Contact : a@b.fr, 06 12 34 56 78")

    assert masker.unmask(f"Je note {masked}") == "Je note Contact : a@b.fr, 06 12 34 56 78"
