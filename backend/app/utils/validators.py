"""Input validation and text helpers shared by the API and the analysis pipeline."""
from __future__ import annotations

import re
import unicodedata

# The nine information categories every project brief needs (matches FIELDS in the frontend).
MISSING_FIELD_CATEGORIES: list[str] = [
    "Project goal",
    "Deliverables and page count",
    "Required features",
    "Content and content owner",
    "Design direction",
    "Deadline",
    "Budget",
    "Responsibilities",
    "Definition of done",
]

# Keywords used to map free-form AI labels onto the canonical categories above.
_FIELD_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("Project goal", ("goal", "objective", "purpose", "aim")),
    ("Deliverables and page count", ("deliverable", "page count", "pages", "scope")),
    ("Required features", ("feature", "functionalit")),
    ("Content and content owner", ("content",)),
    ("Design direction", ("design", "style", "branding", "look and feel")),
    ("Deadline", ("deadline", "timeline", "launch date", "due date", "schedule", "delivery date")),
    ("Budget", ("budget", "cost", "price", "pricing")),
    ("Responsibilities", ("responsib", "roles", "ownership", "who will")),
    ("Definition of done", ("definition of done", "acceptance", "done criteria", "completion criteria", "sign-off", "sign off")),
]

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_QUOTE_MAP = {
    "‘": "'", "’": "'", "‚": "'", "‛": "'",
    "“": '"', "”": '"', "„": '"', "‟": '"',
    "–": "-", "—": "-", " ": " ",
}
_EDGE_TRIM = " \t\r\n\"'`‘’“”"


def validate_project_request(value: object, min_chars: int, max_chars: int) -> str:
    """Validate the user's project description. Returns it unchanged (the original is preserved)."""
    if not isinstance(value, str):
        raise ValueError("'request' must be a string")
    if "\x00" in value:
        raise ValueError("'request' contains invalid characters")
    stripped = value.strip()
    if not stripped:
        raise ValueError("'request' must not be empty")
    if len(stripped) < min_chars:
        raise ValueError(f"'request' is too short; describe the project in at least {min_chars} characters")
    if len(value) > max_chars:
        raise ValueError(f"'request' is too long; the maximum is {max_chars} characters")
    if not any(ch.isalpha() for ch in stripped):
        raise ValueError("'request' must contain words describing the project")
    return value


def clean_text(value: object, max_len: int | None = None) -> str:
    """Normalise a short text field from the AI: str, no control chars, collapsed whitespace."""
    if value is None:
        return ""
    text = str(value)
    text = _CONTROL_CHARS.sub("", text)
    text = re.sub(r"\s+", " ", text).strip()
    if max_len is not None and len(text) > max_len:
        text = text[: max_len - 1].rstrip() + "…"
    return text


def _normalise_with_map(text: str) -> tuple[str, list[int]]:
    """Lower-case, unify quotes and collapse whitespace, remembering each char's source index."""
    chars: list[str] = []
    index: list[int] = []
    previous_space = True  # drops leading whitespace
    for i, ch in enumerate(text):
        ch = _QUOTE_MAP.get(ch, ch)
        if ch.isspace():
            if previous_space:
                continue
            chars.append(" ")
            index.append(i)
            previous_space = True
            continue
        lowered = ch.lower()
        chars.append(lowered if len(lowered) == 1 else ch)
        index.append(i)
        previous_space = False
    while chars and chars[-1] == " ":
        chars.pop()
        index.pop()
    return "".join(chars), index


def find_exact_quote(fragment: str | None, source: str) -> str | None:
    """Return the exact substring of ``source`` that ``fragment`` quotes, or None.

    Tolerates differences in case, whitespace and curly vs straight quotes, but the
    value returned is always copied verbatim from ``source`` so it is a real quotation.
    """
    if not fragment or not source:
        return None
    if fragment in source and fragment.strip():
        return fragment.strip()
    trimmed = fragment.strip(_EDGE_TRIM)
    if len(trimmed) < 2:
        return None
    if trimmed in source:
        return trimmed
    norm_source, index = _normalise_with_map(source)
    norm_fragment, _ = _normalise_with_map(trimmed)
    if len(norm_fragment) < 2:
        return None
    pos = norm_source.find(norm_fragment)
    if pos == -1:
        # The model sometimes adds or drops a trailing full stop.
        alt = norm_fragment.rstrip(".!?,;:")
        if len(alt) < 2:
            return None
        pos = norm_source.find(alt)
        if pos == -1:
            return None
        norm_fragment = alt
    start = index[pos]
    end = index[pos + len(norm_fragment) - 1] + 1
    return source[start:end]


def canonical_missing_field(label: object) -> str | None:
    """Map an AI-provided label onto one of the nine canonical missing-field categories."""
    text = clean_text(label).lower()
    if not text:
        return None
    for name in MISSING_FIELD_CATEGORIES:
        if text == name.lower():
            return name
    for name, keywords in _FIELD_KEYWORDS:
        if any(k in text for k in keywords):
            return name
    return None


def safe_filename(name: str, default: str = "project-brief") -> str:
    normalised = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^A-Za-z0-9]+", "-", normalised).strip("-").lower()[:60]
    return slug or default
