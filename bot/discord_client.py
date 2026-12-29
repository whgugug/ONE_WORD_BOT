from __future__ import annotations

import asyncio
import logging
import random
import time

import discord
from discord.ext import commands

from config import Config
from core.algo_engine import AlgoEngine, make_history_features
from core.dict_loader import CharacterDictionary
from core.llm_client import DeepSeekClient
from core.normalizer import clean_message, normalize_for_match
from core.output_guard import OutputGuard
from core.rule_engine import RuleEngine
from storage.db import Database

logger = logging.getLogger(__name__)


class OneWordBot(commands.Bot):
    """Discord bot that ALWAYS replies with exactly ONE character.

    Rule 1 (explicit): @Bot / reply to Bot / /ask -> local zero-cost algorithm
    Rule 2 (passive):  any channel message matching a secret rule -> specified char
                       (Rule 2 takes priority if both match; identical jitter/format)
    """

    def __init__(
        self,
        *,
        config: Config,
        db: Database,
        dictionary: CharacterDictionary,
        algo_engine: AlgoEngine,
        rule_engine: RuleEngine,
        output_guard: OutputGuard,
        llm_client: DeepSeekClient,
    ) -> None:
        intents = discord.Intents.default()
        intents.message_content = True  # Required for passive Rule 2 listening
        intents.guilds = True
        intents.messages = True
        intents.dm_messages = True

        super().__init__(command_prefix="!", intents=intents)

        self.config = config
        self.db = db
        self.dictionary = dictionary
        self.algo_engine = algo_engine
        self.rule_engine = rule_engine
        self.output_guard = output_guard
        self.llm_client = llm_client

        self._user_cooldowns: dict[int, float] = {}
        self._algo_cache: dict[tuple[int | None, str], tuple[float, str]] = {}

    async def setup_hook(self) -> None:
        from bot.commands import register_commands

        register_commands(self)
        if self.config.command_guild_id:
            guild = discord.Object(id=self.config.command_guild_id)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
            logger.info("Synced slash commands to guild %s", self.config.command_guild_id)
        else:
            await self.tree.sync()
            logger.info("Synced global slash commands.")

    async def on_ready(self) -> None:
        logger.info(
            "Logged in as %s (id=%s) | dict=%s (%d chars) | algo=%s | llm=%s",
            self.user,
            self.user.id if self.user else "?",
            self.dictionary.version,
            len(self.dictionary),
            self.config.algo_mode,
            "on" if self.llm_client.active else "off ($0 mode)",
        )

    def _is_on_cooldown(self, user_id: int) -> bool:
        now = time.monotonic()
        last = self._user_cooldowns.get(user_id, 0.0)
        if now - last < self.config.user_cooldown_seconds:
            return True
        self._user_cooldowns[user_id] = now
        return False

    def _cache_get(self, guild_id: int | None, norm_text: str) -> str | None:
        key = (guild_id, norm_text)
        item = self._algo_cache.get(key)
        if item is None:
            return None
        expires_at, char = item
        if time.monotonic() > expires_at:
            self._algo_cache.pop(key, None)
            return None
        return char

    def _cache_set(self, guild_id: int | None, norm_text: str, char: str) -> None:
        if self.config.cache_ttl_seconds <= 0:
            return
        self._algo_cache[(guild_id, norm_text)] = (
            time.monotonic() + self.config.cache_ttl_seconds,
            char,
        )

    async def _apply_jitter(self) -> None:
        lo = max(0.0, self.config.reply_jitter_min)
        hi = max(lo, self.config.reply_jitter_max)
        if hi > 0:
            await asyncio.sleep(random.uniform(lo, hi))

    async def resolve_character(
        self,
        *,
        guild_id: int | None,
        user_id: int,
        raw_text: str,
        allow_algo: bool,
    ) -> str | None:
        """Resolve the single-character output for a message.

        Returns None when the message should be ignored (no secret match and not @Bot).
        """
        cleaned = clean_message(raw_text)
        norm = normalize_for_match(cleaned)

        # Rule 2: Passive secret rule check (server-wide, anyone can trigger)
        matched_rule = self.rule_engine.match(guild_id, cleaned)
        if matched_rule is not None:
            return self.output_guard.sanitize_single_char(matched_rule.output_char)

        # If not explicitly invoking Rule 1, stay silent
        if not allow_algo:
            return None

        # Short-term cache check
        if norm:
            cached = self._cache_get(guild_id, norm)
            if cached is not None:
                return self.output_guard.sanitize_single_char(cached)

        # Optional DeepSeek hook (OFF by default)
        if self.llm_client.active and norm:
            llm_candidate = await self.llm_client.suggest_char(user_id, cleaned)
            if llm_candidate:
                ch = self.output_guard.sanitize_single_char(llm_candidate)
                self._cache_set(guild_id, norm, ch)
                return ch

        # Rule 1: Zero-cost local algorithm engine
        history_codes: list[str] = []
        if self.config.algo_use_history_pool:
            history_codes = self.db.get_recent_history_codes(
                guild_id, limit=self.config.algo_history_window
            )

        char = self.algo_engine.generate(norm, history_codes=history_codes)
        safe_char = self.output_guard.sanitize_single_char(char)

        if norm:
            norm_hash, char_codes = make_history_features(norm)
            self.db.record_input_history(guild_id, norm_hash, char_codes)
            self._cache_set(guild_id, norm, safe_char)

        return safe_char

    def _is_explicit_invocation(self, message: discord.Message) -> bool:
        if self.user is None:
            return False
        if isinstance(message.channel, discord.DMChannel):
            return True
        if self.user in message.mentions:
            return True
        if message.reference and message.reference.resolved:
            resolved = message.reference.resolved
            if isinstance(resolved, discord.Message) and resolved.author.id == self.user.id:
                return True
        return False

    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return

        if self._is_on_cooldown(message.author.id):
            return

        guild_id = message.guild.id if message.guild else None
        is_explicit = self._is_explicit_invocation(message)

        reply_char = await self.resolve_character(
            guild_id=guild_id,
            user_id=message.author.id,
            raw_text=message.content,
            allow_algo=is_explicit,
        )
        if reply_char is None:
            return

        await self._apply_jitter()
        try:
            await message.reply(reply_char, mention_author=False)
        except discord.HTTPException:
            # Fallback if original message was deleted before reply
            try:
                await message.channel.send(reply_char)
            except discord.HTTPException as exc:
                logger.warning("Failed to send reply: %s", exc)
