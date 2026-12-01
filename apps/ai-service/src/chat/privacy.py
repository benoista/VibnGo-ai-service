import re
import uuid

EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")

# International (+33…, 0033…), French national (06…) and North American ((555) 123-4567) formats.
# Free-text names are not detected by these rules.
PHONE_PATTERN = re.compile(
    r"(?<![\w+])"
    r"(?:"
    r"(?:\+|00)\d{1,3}(?:[\s.-]?\(?\d+\)?){2,}"
    r"|0\d(?:[\s.-]?\d{2}){4}"
    r"|\(\d{3}\)\s?\d{3}[\s.-]\d{4}"
    r")"
    r"(?![\w])"
)

TOKEN_PATTERN = re.compile(r"(\[(?:email|phone):[0-9a-f-]{36}\])")

MIN_PHONE_DIGITS = 8
MAX_PHONE_DIGITS = 15


class Masker:
    """Replaces e-mails and phone numbers with UUID tokens, consistently within one request."""

    def __init__(self):
        self._tokens: dict[str, str] = {}

    def mask(self, text: str) -> str:
        text = EMAIL_PATTERN.sub(lambda match: self._token("email", match.group()), text)
        # Odd parts are tokens already placed: a UUID can contain a digit sequence.
        parts = TOKEN_PATTERN.split(text)
        return "".join(
            part if index % 2 else PHONE_PATTERN.sub(self._mask_phone, part) for index, part in enumerate(parts)
        )

    def unmask(self, text: str) -> str:
        for value, token in self._tokens.items():
            text = text.replace(token, value)
        return text

    def _mask_phone(self, match: re.Match) -> str:
        digits = sum(character.isdigit() for character in match.group())
        if not MIN_PHONE_DIGITS <= digits <= MAX_PHONE_DIGITS:
            return match.group()
        return self._token("phone", match.group())

    def _token(self, kind: str, value: str) -> str:
        if value not in self._tokens:
            self._tokens[value] = f"[{kind}:{uuid.uuid4()}]"
        return self._tokens[value]
