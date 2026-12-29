from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


BASE_DIR = Path(__file__).resolve().parent


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Config:
    # Discord
    discord_token: str = field(default_factory=lambda: os.getenv("DISCORD_TOKEN", ""))
    command_guild_id: int | None = field(
        default_factory=lambda: (
            int(os.getenv("COMMAND_GUILD_ID").strip())
            if (os.getenv("COMMAND_GUILD_ID") or "").strip().isdigit()
            else None
        )
    )

    # Paths (override DATA_DIR to /content/drive/MyDrive/ONE_WORD_BOT on Colab)
    data_dir: Path = field(
        default_factory=lambda: Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))
    )
    dict_path: Path = field(
        default_factory=lambda: Path(
            os.getenv("DICT_PATH", str(BASE_DIR / "data" / "trad_dict.json"))
        )
    )

    @property
    def db_path(self) -> Path:
        return self.data_dir / "one_word_bot.db"

    # Rule 1: Algorithmic engine
    algo_mode: str = field(default_factory=lambda: os.getenv("ALGO_MODE", "gaussian"))
    algo_sigma_ratio: float = field(
        default_factory=lambda: float(os.getenv("ALGO_SIGMA_RATIO", "0.18"))
    )
    algo_use_history_pool: bool = field(
        default_factory=lambda: _env_bool("ALGO_USE_HISTORY_POOL", True)
    )
    algo_history_window: int = field(
        default_factory=lambda: int(os.getenv("ALGO_HISTORY_WINDOW", "50"))
    )
    algo_daily_drift: bool = field(
        default_factory=lambda: _env_bool("ALGO_DAILY_DRIFT", False)
    )
    algo_salt: str = field(
        default_factory=lambda: os.getenv("ALGO_SALT", "one-word-bot-v1")
    )

    # Rule 2: Secret trigger rules
    max_rule_updates: int = field(
        default_factory=lambda: int(os.getenv("MAX_RULE_UPDATES", "5"))
    )
    max_rules_per_user: int = field(
        default_factory=lambda: int(os.getenv("MAX_RULES_PER_USER", "30"))
    )

    # Anti-abuse / Anti-side-channel
    user_cooldown_seconds: float = field(
        default_factory=lambda: float(os.getenv("USER_COOLDOWN_SECONDS", "2.0"))
    )
    reply_jitter_min: float = field(
        default_factory=lambda: float(os.getenv("REPLY_JITTER_MIN", "0.3"))
    )
    reply_jitter_max: float = field(
        default_factory=lambda: float(os.getenv("REPLY_JITTER_MAX", "1.1"))
    )
    cache_ttl_seconds: float = field(
        default_factory=lambda: float(os.getenv("CACHE_TTL_SECONDS", "30.0"))
    )

    # Optional DeepSeek API (OFF by default -> $0 local mode)
    llm_enabled: bool = field(default_factory=lambda: _env_bool("LLM_ENABLED", False))
    deepseek_api_key: str = field(
        default_factory=lambda: os.getenv("DEEPSEEK_API_KEY", "")
    )
    deepseek_base_url: str = field(
        default_factory=lambda: os.getenv(
            "DEEPSEEK_BASE_URL", "https://api.deepseek.com"
        )
    )
    deepseek_model: str = field(
        default_factory=lambda: os.getenv("DEEPSEEK_MODEL", "deepseek-flash")
    )
    llm_max_calls_per_day: int = field(
        default_factory=lambda: int(os.getenv("LLM_MAX_CALLS_PER_DAY", "200"))
    )
    llm_max_cost_usd_per_day: float = field(
        default_factory=lambda: float(os.getenv("LLM_MAX_COST_USD_PER_DAY", "0.05"))
    )
    llm_user_cooldown_seconds: float = field(
        default_factory=lambda: float(os.getenv("LLM_USER_COOLDOWN_SECONDS", "30.0"))
    )
    # Approximate pricing for circuit breaker estimation (USD per 1M tokens)
    llm_cache_hit_price_per_m: float = field(
        default_factory=lambda: float(os.getenv("LLM_CACHE_HIT_PRICE_PER_M", "0.006"))
    )
    llm_cache_miss_price_per_m: float = field(
        default_factory=lambda: float(os.getenv("LLM_CACHE_MISS_PRICE_PER_M", "0.30"))
    )
    llm_output_price_per_m: float = field(
        default_factory=lambda: float(os.getenv("LLM_OUTPUT_PRICE_PER_M", "0.50"))
    )
    # Optional comma-separated Discord user IDs allowed to view /stats
    admin_user_ids: tuple[int, ...] = field(
        default_factory=lambda: tuple(
            int(x.strip())
            for x in os.getenv("ADMIN_USER_IDS", "").split(",")
            if x.strip().isdigit()
        )
    )
