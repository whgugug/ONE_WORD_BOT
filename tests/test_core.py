from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from config import Config
from core.algo_engine import AlgoEngine, make_history_features
from core.dict_loader import CharacterDictionary
from core.llm_client import DeepSeekClient
from core.normalizer import clean_message, normalize_for_match
from core.output_guard import OutputGuard
from core.rule_engine import RuleEngine
from storage.db import Database

ROOT = Path(__file__).resolve().parent.parent
DICT_PATH = ROOT / "data" / "trad_dict.json"


class TestOneWordBotCore(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test.db"
        self.db = Database(self.db_path)
        self.dictionary = CharacterDictionary(DICT_PATH)
        self.guard = OutputGuard(self.dictionary)
        self.rules = RuleEngine(self.db)

    def tearDown(self) -> None:
        self.db.close()
        self.tmp.cleanup()

    def test_dictionary_has_all_mixed_pools(self) -> None:
        pools = {e.pool for e in self.dictionary.entries}
        self.assertTrue(
            {"common_trad", "literary_trad", "jp_kanji", "archaic", "jp_kana"}.issubset(
                pools
            )
        )
        self.assertEqual(len(self.dictionary.entries), len(self.dictionary.chars))
        for e in self.dictionary.entries:
            self.assertEqual(len(e.char), 1)

    def test_algo_modes_return_single_dict_char(self) -> None:
        for mode in ("gaussian", "permute_hash", "pool_resonance"):
            engine = AlgoEngine(self.dictionary, mode=mode, use_history_pool=True)
            norm = normalize_for_match("今天天氣真不錯")
            _, codes = make_history_features(norm)
            c1 = engine.generate(norm, history_codes=[codes])
            c2 = engine.generate(norm, history_codes=[codes])
            self.assertEqual(len(c1), 1)
            self.assertEqual(c1, c2)
            self.assertTrue(self.dictionary.contains(c1))

    def test_gaussian_distribution_samples_tails_and_center(self) -> None:
        engine = AlgoEngine(
            self.dictionary, mode="gaussian", sigma_ratio=0.22, use_history_pool=False
        )
        seen_pools: set[str] = set()
        for i in range(400):
            idx = engine.pick_index(f"測試輸入{i}")
            seen_pools.add(self.dictionary.get_by_index(idx).pool)
        self.assertIn("common_trad", seen_pools)
        self.assertTrue(
            {"archaic", "jp_kanji", "jp_kana"} & seen_pools,
            f"Expected tail pools to appear, got {seen_pools}",
        )

    def test_normalizer_and_output_guard(self) -> None:
        cleaned = clean_message("<@12345> 你好  世界 <:smile:999>")
        self.assertEqual(cleaned, "你好 世界")
        self.assertEqual(normalize_for_match(" 你好，世界！ "), "你好世界")

        self.assertEqual(self.guard.validate_user_output_char("夢"), "夢")
        self.assertEqual(self.guard.validate_user_output_char("凪"), "凪")
        self.assertEqual(self.guard.validate_user_output_char("の"), "の")
        self.assertIsNone(self.guard.validate_user_output_char("你好"))
        self.assertIsNone(self.guard.validate_user_output_char("a"))
        self.assertIsNone(self.guard.validate_user_output_char("!"))
        self.assertEqual(self.guard.sanitize_single_char("..."), "無")
        self.assertEqual(len(self.guard.sanitize_single_char("回覆：風！")), 1)

    def test_secret_rule_override_and_max_5_updates_lock(self) -> None:
        guild_id = 100
        trigger = normalize_for_match("加班")

        # Initial create (update_count = 0)
        r0 = self.db.upsert_secret_rule(
            guild_id=guild_id,
            owner_id=1,
            match_type="substring",
            trigger_text=trigger,
            output_char="遁",
            max_updates=5,
        )
        self.assertEqual(r0.status, "created")
        self.assertEqual(r0.update_count, 0)

        # Anyone in the guild triggers it passively
        hit = self.rules.match(guild_id, "今晚又要加班了")
        self.assertIsNotNone(hit)
        self.assertEqual(hit.output_char, "遁")

        # Override 5 times (newer wins)
        chars = ["逃", "臥", "眠", "夢", "凪"]
        for i, ch in enumerate(chars, start=1):
            res = self.db.upsert_secret_rule(
                guild_id=guild_id,
                owner_id=10 + i,
                match_type="substring",
                trigger_text=trigger,
                output_char=ch,
                max_updates=5,
            )
            self.assertEqual(res.status, "updated")
            self.assertEqual(res.update_count, i)

        # 6th update must be locked without exposing previous rule
        locked = self.db.upsert_secret_rule(
            guild_id=guild_id,
            owner_id=999,
            match_type="substring",
            trigger_text=trigger,
            output_char="笑",
            max_updates=5,
        )
        self.assertEqual(locked.status, "locked_max_updates")
        self.assertIsNone(locked.rule_id)

        # Still matches the 5th updated value
        hit_final = self.rules.match(guild_id, "還是加班")
        self.assertIsNotNone(hit_final)
        self.assertEqual(hit_final.output_char, "凪")

        # Owner isolation: user 1 cannot see or delete user 15's rule
        self.assertEqual(self.db.list_rules_by_owner(1, guild_id), [])
        self.assertFalse(self.db.delete_rule_for_owner(r0.rule_id, 1))
        self.assertEqual(len(self.db.list_rules_by_owner(15, guild_id)), 1)

    def test_exact_match_rule(self) -> None:
        self.db.upsert_secret_rule(
            guild_id=200,
            owner_id=42,
            match_type="exact",
            trigger_text="晚安",
            output_char="夢",
        )
        self.assertIsNone(self.rules.match(200, "大家晚安喔"))
        hit = self.rules.match(200, "晚安！")
        self.assertIsNotNone(hit)
        self.assertEqual(hit.output_char, "夢")

    def test_llm_budget_circuit_breaker(self) -> None:
        cfg = Config(
            data_dir=Path(self.tmp.name),
            llm_enabled=False,
            llm_max_calls_per_day=2,
            llm_max_cost_usd_per_day=0.01,
        )
        client = DeepSeekClient(cfg, self.db)
        self.assertFalse(client.active)
        self.assertTrue(client.is_within_budget())
        self.db.add_api_usage(cache_hits=100, cache_misses=50, out_tokens=2, est_cost_usd=0.005)
        self.assertTrue(client.is_within_budget())
        self.db.add_api_usage(cache_hits=100, cache_misses=50, out_tokens=2, est_cost_usd=0.006)
        self.assertFalse(client.is_within_budget())


if __name__ == "__main__":
    unittest.main()
