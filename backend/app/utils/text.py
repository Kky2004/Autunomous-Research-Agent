"""Small text helpers. The excerpt check here is the heart of the grounding feature."""

import re
import unicodedata

MIN_EXCERPT_CHARS = 20
MIN_EXCERPT_WORDS = 4
MAX_EXCERPT_CHARS = 300

# Curly quotes and long dashes look the same to a reader but not to a computer.
_PUNCTUATION = str.maketrans(
    {"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-"}
)


def normalize(text: str) -> str:
    """Ignore differences in case, spacing and quote/dash style."""
    text = unicodedata.normalize("NFKC", text).translate(_PUNCTUATION)
    return " ".join(text.split()).casefold()


def clean_excerpt(excerpt: str) -> str:
    """Remove wrapping quotes and trailing dots the model sometimes adds."""
    return " ".join(excerpt.split()).strip(" \"'“”‘’.…")


def excerpt_in_text(excerpt: str, text: str) -> bool:
    """True only if the excerpt really occurs in the text, as whole words."""
    needle = normalize(clean_excerpt(excerpt))
    if len(needle) < MIN_EXCERPT_CHARS or len(needle.split()) < MIN_EXCERPT_WORDS:
        return False  # too short to prove anything
    if len(needle) > MAX_EXCERPT_CHARS:
        return False
    return re.search(rf"(?<!\w){re.escape(needle)}(?!\w)", normalize(text)) is not None


def numbers_in(text: str) -> set[str]:
    """Stand-alone numbers such as 40, 2.5 or 1,000 (not the 19 in COVID-19)."""
    text = re.sub(r"(?<=\d),(?=\d{3})", "", text)
    return set(re.findall(r"(?<![\w.\-])\d+(?:\.\d+)?", text))


def escape_markdown(text: str) -> str:
    """Show web and model text literally, so it cannot add links, images or HTML."""
    text = " ".join(text.split())
    text = re.sub(r"([\\`*_{}\[\]()<>#!|~$:@])", r"\\\1", text)
    return re.sub(r"(?i)\bwww\.", lambda m: m.group(0)[:-1] + "\\.", text)
