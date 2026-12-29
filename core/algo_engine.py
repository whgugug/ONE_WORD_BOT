from __future__ import annotations

import hashlib
import random
from datetime import datetime, timezone

from core.dict_loader import CharacterDictionary


def make_history_features(norm_text: str) -> tuple[str, str]:
    """Return privacy-preserving summary features for the rolling group pool."""
    norm_hash = hashlib.sha256(norm_text.encode("utf-8")).hexdigest()[:16]
    # Store only folded character codepoints (sorted & truncated) so raw chat isn't piled up.
    codes = sorted(ord(ch) for ch in norm_text[:64])
    char_codes = ",".join(str(c) for c in codes)
    return norm_hash, char_codes


class AlgoEngine:
    """Zero-cost local deterministic single-character generator."""

    def __init__(
        self,
        dictionary: CharacterDictionary,
        *,
        mode: str = "gaussian",
        sigma_ratio: float = 0.18,
        use_history_pool: bool = True,
        daily_drift: bool = False,
        salt: str = "one-word-bot-v1",
    ) -> None:
        self.dictionary = dictionary
        self.mode = mode
        self.sigma_ratio = max(0.05, min(0.5, sigma_ratio))
        self.use_history_pool = use_history_pool
        self.daily_drift = daily_drift
        self.salt = salt

    def _build_seed(
        self,
        norm_text: str,
        history_codes: list[str] | None = None,
        extra_offset: int = 0,
    ) -> int:
        parts = [self.salt, norm_text or "∅", str(extra_offset)]
        if self.use_history_pool and history_codes:
            parts.append("|".join(history_codes))
        if self.daily_drift:
            parts.append(datetime.now(timezone.utc).strftime("%Y-%m-%d"))
        digest = hashlib.sha256("::".join(parts).encode("utf-8")).digest()
        return int.from_bytes(digest[:8], "big")

    def _index_gaussian(self, seed: int, mu_shift: float = 0.0) -> int:
        n = len(self.dictionary)
        rng = random.Random(seed)
        mu = (n - 1) / 2.0 + mu_shift
        sigma = max(1.0, n * self.sigma_ratio)
        value = int(round(rng.gauss(mu, sigma)))
        # Fold softly into [0, n - 1] instead of hard-clamping so tails stay interesting.
        while value < 0 or value >= n:
            if value < 0:
                value = -value
            elif value >= n:
                value = 2 * (n - 1) - value
        return max(0, min(n - 1, value))

    def _index_permute_hash(self, norm_text: str, seed: int) -> int:
        n = len(self.dictionary)
        rng = random.Random(seed)
        raw = list((norm_text or "空").encode("utf-8"))
        rng.shuffle(raw)
        acc = 0
        for pos, byte in enumerate(raw, start=1):
            acc = (acc * 131 + byte * pos + seed) & 0xFFFFFFFFFFFFFFFF
        return acc % n

    def _index_pool_resonance(
        self,
        norm_text: str,
        history_codes: list[str] | None,
        seed: int,
    ) -> int:
        n = len(self.dictionary)
        cur_sum = sum(ord(ch) * (i + 1) for i, ch in enumerate(norm_text))
        hist_sum = 0
        if history_codes:
            for item in history_codes:
                for token in item.split(","):
                    if token.isdigit():
                        hist_sum ^= int(token)
                        hist_sum = (hist_sum * 33) & 0xFFFFFFFF
        # Mix resonance offset into Gaussian center so group vibe drifts output.
        shift_ratio = ((cur_sum ^ hist_sum) % 1000) / 1000.0 - 0.5
        mu_shift = shift_ratio * (n * 0.25)
        return self._index_gaussian(seed, mu_shift=mu_shift)

    def pick_index(
        self,
        norm_text: str,
        history_codes: list[str] | None = None,
        *,
        mu_shift: float = 0.0,
        extra_offset: int = 0,
    ) -> int:
        seed = self._build_seed(norm_text, history_codes, extra_offset=extra_offset)
        if self.mode == "permute_hash":
            return self._index_permute_hash(norm_text, seed)
        if self.mode == "pool_resonance":
            return self._index_pool_resonance(norm_text, history_codes, seed)
        return self._index_gaussian(seed, mu_shift=mu_shift)

    def generate(
        self,
        norm_text: str,
        history_codes: list[str] | None = None,
        *,
        mu_shift: float = 0.0,
        extra_offset: int = 0,
    ) -> str:
        idx = self.pick_index(
            norm_text,
            history_codes=history_codes,
            mu_shift=mu_shift,
            extra_offset=extra_offset,
        )
        return self.dictionary.get_char(idx)
