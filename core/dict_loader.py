from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class DictEntry:
    idx: int
    char: str
    pool: str


class CharacterDictionary:
    def __init__(self, path: Path) -> None:
        self.path = path
        raw = json.loads(path.read_text(encoding="utf-8"))
        self.version: str = raw.get("version", "unknown")
        self.entries: list[DictEntry] = [
            DictEntry(idx=int(item["idx"]), char=item["char"], pool=item.get("pool", "unknown"))
            for item in raw["chars"]
        ]
        if not self.entries:
            raise ValueError(f"Dictionary at {path} is empty.")
        self.chars: set[str] = {e.char for e in self.entries}
        self.pool_counts: dict[str, int] = raw.get("pool_counts", {})

    def __len__(self) -> int:
        return len(self.entries)

    def get_by_index(self, idx: int) -> DictEntry:
        clamped = max(0, min(len(self.entries) - 1, idx))
        return self.entries[clamped]

    def get_char(self, idx: int) -> str:
        return self.get_by_index(idx).char

    def contains(self, ch: str) -> bool:
        return ch in self.chars
