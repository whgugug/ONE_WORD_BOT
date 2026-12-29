from __future__ import annotations

import logging
import time

from config import Config
from storage.db import Database

logger = logging.getLogger(__name__)

# IMPORTANT: Keep this prefix 100% static so DeepSeek automatic Context Caching hits (~98% cheaper).
_STATIC_SYSTEM_PROMPT = (
    "You are a single-character responder. "
    "Reply with EXACTLY ONE Traditional Chinese character, rare kanji, or Japanese kana. "
    "No punctuation, no explanation, no spaces."
)


class DeepSeekClient:
    """Optional low-cost DeepSeek API hook (DISABLED by default).

    Features:
    - Fixed static system prompt for automatic prefix caching
    - Hard max_tokens=4 cap
    - Daily call count & USD cost circuit breaker
    - Per-user cooldown
    - Silent fallback on any error (bot never breaks the 1-char rule)
    """

    def __init__(self, config: Config, db: Database) -> None:
        self.config = config
        self.db = db
        self._last_user_call: dict[int, float] = {}
        self._client = None

        if self.config.llm_enabled and self.config.deepseek_api_key:
            try:
                from openai import AsyncOpenAI

                self._client = AsyncOpenAI(
                    api_key=self.config.deepseek_api_key,
                    base_url=self.config.deepseek_base_url,
                )
            except ImportError:
                logger.warning("openai package not installed; DeepSeek hook disabled.")

    @property
    def active(self) -> bool:
        return self._client is not None and self.config.llm_enabled

    def is_within_budget(self) -> bool:
        usage = self.db.get_daily_usage()
        if usage["call_count"] >= self.config.llm_max_calls_per_day:
            return False
        if usage["est_cost_usd"] >= self.config.llm_max_cost_usd_per_day:
            return False
        return True

    def _estimate_cost(
        self, cache_hits: int, cache_misses: int, out_tokens: int
    ) -> float:
        return (
            (cache_hits / 1_000_000) * self.config.llm_cache_hit_price_per_m
            + (cache_misses / 1_000_000) * self.config.llm_cache_miss_price_per_m
            + (out_tokens / 1_000_000) * self.config.llm_output_price_per_m
        )

    async def suggest_char(self, user_id: int, text: str) -> str | None:
        if not self.active or not text.strip():
            return None

        now = time.monotonic()
        last = self._last_user_call.get(user_id, 0.0)
        if now - last < self.config.llm_user_cooldown_seconds:
            return None

        if not self.is_within_budget():
            logger.info("DeepSeek daily budget reached; falling back to local algo.")
            return None

        self._last_user_call[user_id] = now
        try:
            resp = await self._client.chat.completions.create(
                model=self.config.deepseek_model,
                messages=[
                    {"role": "system", "content": _STATIC_SYSTEM_PROMPT},
                    {"role": "user", "content": text[:200]},
                ],
                max_tokens=4,
                temperature=0.8,
            )
            usage = getattr(resp, "usage", None)
            if usage is not None:
                cache_hits = int(getattr(usage, "prompt_cache_hit_tokens", 0) or 0)
                cache_misses = int(getattr(usage, "prompt_cache_miss_tokens", 0) or 0)
                if cache_hits == 0 and cache_misses == 0:
                    cache_misses = int(getattr(usage, "prompt_tokens", 0) or 0)
                out_tokens = int(getattr(usage, "completion_tokens", 0) or 0)
                cost = self._estimate_cost(cache_hits, cache_misses, out_tokens)
                self.db.add_api_usage(
                    cache_hits=cache_hits,
                    cache_misses=cache_misses,
                    out_tokens=out_tokens,
                    est_cost_usd=cost,
                )
            content = resp.choices[0].message.content or ""
            return content.strip() or None
        except Exception as exc:
            logger.warning("DeepSeek API call failed (%s); falling back.", exc)
            return None
