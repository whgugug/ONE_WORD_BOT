from __future__ import annotations

import re
import unicodedata

try:
    from opencc import OpenCC

    _S2T = OpenCC("s2t")
except ImportError:
    _S2T = None

_MENTION_RE = re.compile(r"<@!?\d+>|<#\d+>|<@&\d+>")
_CUSTOM_EMOJI_RE = re.compile(r"<a?:\w+:\d+>")
_WHITESPACE_RE = re.compile(r"\s+")
_PUNCT_STRIP_RE = re.compile(
    r"[\s\.,!?;:\"'`~\-_=+\[\]{}()<>/\\|@#$%^&*，。！？；：「」『』（）【】《》、·—…～]+"
)


def to_traditional(text: str) -> str:
    """Convert Simplified Chinese to Traditional Chinese if OpenCC is installed."""
    if not text:
        return ""
    if _S2T is not None:
        return _S2T.convert(text)
    return text


def clean_message(text: str, max_len: int = 500) -> str:
    """Strip Discord mentions, custom emojis, and collapse whitespace."""
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text)
    text = _MENTION_RE.sub(" ", text)
    text = _CUSTOM_EMOJI_RE.sub(" ", text)
    text = _WHITESPACE_RE.sub(" ", text).strip()
    if len(text) > max_len:
        text = text[:max_len]
    return text


def normalize_for_match(text: str) -> str:
    """Normalize text for case-insensitive, Traditional-unified matching."""
    cleaned = clean_message(text).lower()
    cleaned = to_traditional(cleaned)
    cleaned = _PUNCT_STRIP_RE.sub("", cleaned)
    return cleaned
