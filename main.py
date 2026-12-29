from __future__ import annotations

import logging
import sys

from bot.discord_client import OneWordBot
from config import Config
from core.algo_engine import AlgoEngine
from core.dict_loader import CharacterDictionary
from core.llm_client import DeepSeekClient
from core.output_guard import OutputGuard
from core.rule_engine import RuleEngine
from storage.db import Database


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


def create_bot(config: Config | None = None) -> OneWordBot:
    cfg = config or Config()
    cfg.data_dir.mkdir(parents=True, exist_ok=True)

    dictionary = CharacterDictionary(cfg.dict_path)
    db = Database(cfg.db_path)
    algo_engine = AlgoEngine(
        dictionary,
        mode=cfg.algo_mode,
        sigma_ratio=cfg.algo_sigma_ratio,
        use_history_pool=cfg.algo_use_history_pool,
        daily_drift=cfg.algo_daily_drift,
        salt=cfg.algo_salt,
    )
    rule_engine = RuleEngine(db)
    output_guard = OutputGuard(dictionary)
    llm_client = DeepSeekClient(cfg, db)

    return OneWordBot(
        config=cfg,
        db=db,
        dictionary=dictionary,
        algo_engine=algo_engine,
        rule_engine=rule_engine,
        output_guard=output_guard,
        llm_client=llm_client,
    )


def main() -> None:
    setup_logging()
    cfg = Config()
    if not cfg.discord_token:
        logging.error(
            "DISCORD_TOKEN is not set. Copy .env.example to .env or configure Colab Secrets."
        )
        sys.exit(1)

    bot = create_bot(cfg)
    bot.run(cfg.discord_token, log_handler=None)


if __name__ == "__main__":
    main()
