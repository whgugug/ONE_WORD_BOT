from __future__ import annotations

from core.normalizer import normalize_for_match
from storage.db import Database, SecretRule


class RuleEngine:
    """Matches secret trigger rules (server-wide, anyone can trigger).

    Arbitration order (from DB query + specificity):
      1. priority DESC
      2. updated_at DESC  (newer update wins)
      3. match_type exact > substring
      4. longer trigger_text
    """

    def __init__(self, db: Database) -> None:
        self.db = db

    def match(self, guild_id: int | None, raw_text: str) -> SecretRule | None:
        norm = normalize_for_match(raw_text)
        if not norm:
            return None

        rules = self.db.get_active_rules(guild_id)
        for rule in rules:
            if rule.match_type == "exact":
                if norm == rule.trigger_text:
                    return rule
            elif rule.match_type == "substring":
                if rule.trigger_text and rule.trigger_text in norm:
                    return rule
        return None
