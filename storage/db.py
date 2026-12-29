from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True)
class SecretRule:
    id: int
    guild_id: int | None
    owner_id: int
    match_type: str  # 'substring' | 'exact' | 'semantic'
    trigger_text: str
    output_char: str
    update_count: int
    priority: int
    enabled: bool
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class UpsertRuleResult:
    status: str  # 'created' | 'updated' | 'locked_max_updates' | 'user_quota_exceeded'
    rule_id: int | None
    update_count: int
    max_updates: int


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _today_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


class Database:
    """SQLite storage using WAL mode (safe to mount from Google Drive on Colab)."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.execute("PRAGMA synchronous=NORMAL;")
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS secret_rules (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id      INTEGER,
                owner_id      INTEGER NOT NULL,
                match_type    TEXT NOT NULL,
                trigger_text  TEXT NOT NULL,
                output_char   TEXT NOT NULL,
                update_count  INTEGER NOT NULL DEFAULT 0,
                priority      INTEGER NOT NULL DEFAULT 0,
                enabled       INTEGER NOT NULL DEFAULT 1,
                created_at    TEXT NOT NULL,
                updated_at    TEXT NOT NULL,
                UNIQUE(guild_id, match_type, trigger_text)
            );

            CREATE TABLE IF NOT EXISTS input_history (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                guild_id      INTEGER,
                norm_hash     TEXT NOT NULL,
                char_codes    TEXT NOT NULL,
                created_at    TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS api_usage (
                day           TEXT PRIMARY KEY,
                call_count    INTEGER NOT NULL DEFAULT 0,
                cache_hits    INTEGER NOT NULL DEFAULT 0,
                cache_misses  INTEGER NOT NULL DEFAULT 0,
                out_tokens    INTEGER NOT NULL DEFAULT 0,
                est_cost_usd  REAL NOT NULL DEFAULT 0.0
            );

            CREATE INDEX IF NOT EXISTS idx_rules_guild_enabled
                ON secret_rules (guild_id, enabled);
            CREATE INDEX IF NOT EXISTS idx_rules_owner
                ON secret_rules (owner_id, enabled);
            CREATE INDEX IF NOT EXISTS idx_history_guild_id
                ON input_history (guild_id, id DESC);
            """
        )
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    # ---------- Secret Rules ----------

    @staticmethod
    def _row_to_rule(row: sqlite3.Row) -> SecretRule:
        return SecretRule(
            id=int(row["id"]),
            guild_id=int(row["guild_id"]) if row["guild_id"] is not None else None,
            owner_id=int(row["owner_id"]),
            match_type=str(row["match_type"]),
            trigger_text=str(row["trigger_text"]),
            output_char=str(row["output_char"]),
            update_count=int(row["update_count"]),
            priority=int(row["priority"]),
            enabled=bool(row["enabled"]),
            created_at=str(row["created_at"]),
            updated_at=str(row["updated_at"]),
        )

    def upsert_secret_rule(
        self,
        *,
        guild_id: int | None,
        owner_id: int,
        match_type: str,
        trigger_text: str,
        output_char: str,
        max_updates: int = 5,
        max_rules_per_user: int = 30,
        priority: int = 0,
    ) -> UpsertRuleResult:
        """Create or override a secret trigger rule.

        Policy:
        - Newer update wins (override allowed even if set by another user).
        - A single (guild_id, match_type, trigger_text) can be updated at most
          `max_updates` times after creation. Once reached, it is locked.
        - Never exposes the previous owner or previous output_char.
        """
        now = _utc_now()
        existing = self.conn.execute(
            """
            SELECT id, update_count, owner_id
            FROM secret_rules
            WHERE guild_id IS ? AND match_type = ? AND trigger_text = ?
            """,
            (guild_id, match_type, trigger_text),
        ).fetchone()

        if existing is not None:
            cur_updates = int(existing["update_count"])
            if cur_updates >= max_updates:
                return UpsertRuleResult(
                    status="locked_max_updates",
                    rule_id=None,
                    update_count=cur_updates,
                    max_updates=max_updates,
                )
            new_updates = cur_updates + 1
            self.conn.execute(
                """
                UPDATE secret_rules
                SET owner_id = ?, output_char = ?, priority = ?,
                    update_count = ?, enabled = 1, updated_at = ?
                WHERE id = ?
                """,
                (owner_id, output_char, priority, new_updates, now, int(existing["id"])),
            )
            self.conn.commit()
            return UpsertRuleResult(
                status="updated",
                rule_id=int(existing["id"]),
                update_count=new_updates,
                max_updates=max_updates,
            )

        owned_count = self.conn.execute(
            "SELECT COUNT(*) FROM secret_rules WHERE owner_id = ? AND enabled = 1",
            (owner_id,),
        ).fetchone()[0]
        if int(owned_count) >= max_rules_per_user:
            return UpsertRuleResult(
                status="user_quota_exceeded",
                rule_id=None,
                update_count=0,
                max_updates=max_updates,
            )

        cur = self.conn.execute(
            """
            INSERT INTO secret_rules
                (guild_id, owner_id, match_type, trigger_text, output_char,
                 update_count, priority, enabled, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, 0, ?, 1, ?, ?)
            """,
            (guild_id, owner_id, match_type, trigger_text, output_char, priority, now, now),
        )
        self.conn.commit()
        return UpsertRuleResult(
            status="created",
            rule_id=int(cur.lastrowid),
            update_count=0,
            max_updates=max_updates,
        )

    def get_active_rules(self, guild_id: int | None) -> list[SecretRule]:
        rows = self.conn.execute(
            """
            SELECT * FROM secret_rules
            WHERE enabled = 1 AND (guild_id IS ? OR guild_id IS NULL)
            ORDER BY priority DESC, updated_at DESC, LENGTH(trigger_text) DESC, id DESC
            """,
            (guild_id,),
        ).fetchall()
        return [self._row_to_rule(r) for r in rows]

    def list_rules_by_owner(
        self, owner_id: int, guild_id: int | None = None
    ) -> list[SecretRule]:
        if guild_id is None:
            rows = self.conn.execute(
                """
                SELECT * FROM secret_rules
                WHERE owner_id = ? AND enabled = 1
                ORDER BY updated_at DESC, id DESC
                """,
                (owner_id,),
            ).fetchall()
        else:
            rows = self.conn.execute(
                """
                SELECT * FROM secret_rules
                WHERE owner_id = ? AND enabled = 1 AND guild_id IS ?
                ORDER BY updated_at DESC, id DESC
                """,
                (owner_id, guild_id),
            ).fetchall()
        return [self._row_to_rule(r) for r in rows]

    def delete_rule_for_owner(self, rule_id: int, owner_id: int) -> bool:
        cur = self.conn.execute(
            "DELETE FROM secret_rules WHERE id = ? AND owner_id = ?",
            (rule_id, owner_id),
        )
        self.conn.commit()
        return cur.rowcount > 0

    # ---------- Input History Pool ----------

    def record_input_history(
        self, guild_id: int | None, norm_hash: str, char_codes: str, max_keep: int = 200
    ) -> None:
        self.conn.execute(
            """
            INSERT INTO input_history (guild_id, norm_hash, char_codes, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (guild_id, norm_hash, char_codes, _utc_now()),
        )
        # Keep table bounded per guild
        self.conn.execute(
            """
            DELETE FROM input_history
            WHERE guild_id IS ? AND id NOT IN (
                SELECT id FROM input_history
                WHERE guild_id IS ?
                ORDER BY id DESC
                LIMIT ?
            )
            """,
            (guild_id, guild_id, max_keep),
        )
        self.conn.commit()

    def get_recent_history_codes(
        self, guild_id: int | None, limit: int = 50
    ) -> list[str]:
        rows = self.conn.execute(
            """
            SELECT char_codes FROM input_history
            WHERE guild_id IS ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (guild_id, limit),
        ).fetchall()
        return [str(r["char_codes"]) for r in rows]

    # ---------- API Usage / Budget Circuit Breaker ----------

    def get_daily_usage(self, day: str | None = None) -> dict:
        target = day or _today_utc()
        row = self.conn.execute(
            "SELECT * FROM api_usage WHERE day = ?", (target,)
        ).fetchone()
        if row is None:
            return {
                "day": target,
                "call_count": 0,
                "cache_hits": 0,
                "cache_misses": 0,
                "out_tokens": 0,
                "est_cost_usd": 0.0,
            }
        return dict(row)

    def add_api_usage(
        self,
        *,
        cache_hits: int,
        cache_misses: int,
        out_tokens: int,
        est_cost_usd: float,
        day: str | None = None,
    ) -> None:
        target = day or _today_utc()
        self.conn.execute(
            """
            INSERT INTO api_usage (day, call_count, cache_hits, cache_misses, out_tokens, est_cost_usd)
            VALUES (?, 1, ?, ?, ?, ?)
            ON CONFLICT(day) DO UPDATE SET
                call_count = call_count + 1,
                cache_hits = cache_hits + excluded.cache_hits,
                cache_misses = cache_misses + excluded.cache_misses,
                out_tokens = out_tokens + excluded.out_tokens,
                est_cost_usd = est_cost_usd + excluded.est_cost_usd
            """,
            (target, cache_hits, cache_misses, out_tokens, est_cost_usd),
        )
        self.conn.commit()
