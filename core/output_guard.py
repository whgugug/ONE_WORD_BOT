from __future__ import annotations

from core.dict_loader import CharacterDictionary
from core.normalizer import to_traditional


def is_cjk_or_kana(ch: str) -> bool:
    """Allow BMP CJK ideographs, Japanese Hiragana/Katakana, and extension A."""
    if len(ch) != 1:
        return False
    code = ord(ch)
    return (
        0x3040 <= code <= 0x309F  # Hiragana
        or 0x30A0 <= code <= 0x30FF  # Katakana
        or 0x3400 <= code <= 0x4DBF  # CJK Unified Ideographs Extension A
        or 0x4E00 <= code <= 0x9FFF  # CJK Unified Ideographs (common + rare BMP)
    )


class OutputGuard:
    """Enforces the invariant: ALWAYS return exactly 1 valid character."""

    def __init__(self, dictionary: CharacterDictionary, fallback_char: str = "無") -> None:
        self.dictionary = dictionary
        self.fallback_char = (
            fallback_char if len(fallback_char) == 1 else dictionary.get_char(0)
        )

    def sanitize_single_char(self, candidate: str | None) -> str:
        if not candidate:
            return self.fallback_char
        converted = to_traditional(candidate.strip())
        # First prefer exact dictionary hit
        for ch in converted:
            if self.dictionary.contains(ch):
                return ch
        # Second accept any valid single CJK/Japanese char (e.g., user-defined secret char)
        for ch in converted:
            if is_cjk_or_kana(ch):
                return ch
        return self.fallback_char

    def validate_user_output_char(self, raw: str) -> str | None:
        """Validate the single character a user submits for a secret rule."""
        if not raw:
            return None
        stripped = to_traditional(raw.strip())
        if len(stripped) != 1:
            return None
        if self.dictionary.contains(stripped) or is_cjk_or_kana(stripped):
            return stripped
        return None
