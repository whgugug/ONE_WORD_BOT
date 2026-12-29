from __future__ import annotations

from typing import Literal

import discord
from discord import app_commands

from bot.discord_client import OneWordBot
from core.normalizer import normalize_for_match


def register_commands(bot: OneWordBot) -> None:
    """Register slash commands. All secret management commands are ephemeral=True."""

    @bot.tree.command(name="ask", description="用一句話召喚 ONE_WORD_BOT，回你一個字")
    @app_commands.describe(text="你想說的話")
    async def ask(interaction: discord.Interaction, text: str) -> None:
        await interaction.response.defer(ephemeral=False)
        guild_id = interaction.guild_id
        reply_char = await bot.resolve_character(
            guild_id=guild_id,
            user_id=interaction.user.id,
            raw_text=text,
            allow_algo=True,
        )
        await bot._apply_jitter()
        safe = bot.output_guard.sanitize_single_char(reply_char)
        await interaction.followup.send(safe)

    secret_group = app_commands.Group(
        name="secret",
        description="私密暗號映射管理（僅你本人可見回執）",
    )

    @secret_group.command(
        name="add",
        description="新增或覆蓋一條暗號映射（同觸發詞更新優先，最多更新 5 次）",
    )
    @app_commands.describe(
        trigger="觸發字或詞（訊息包含或等於時生效）",
        output_char="要回覆的單一字（繁體 / 古字 / 日文）",
        match_type="匹配模式：包含（預設）或完全相等",
    )
    async def secret_add(
        interaction: discord.Interaction,
        trigger: str,
        output_char: str,
        match_type: Literal["substring", "exact"] = "substring",
    ) -> None:
        norm_trigger = normalize_for_match(trigger)
        if not norm_trigger:
            await interaction.response.send_message(
                "觸發內容不能為空（需包含有效文字）。", ephemeral=True
            )
            return

        valid_char = bot.output_guard.validate_user_output_char(output_char)
        if valid_char is None:
            await interaction.response.send_message(
                "目標輸出必須是 **剛好 1 個** 漢字或日文字符。", ephemeral=True
            )
            return

        result = bot.db.upsert_secret_rule(
            guild_id=interaction.guild_id,
            owner_id=interaction.user.id,
            match_type=match_type,
            trigger_text=norm_trigger,
            output_char=valid_char,
            max_updates=bot.config.max_rule_updates,
            max_rules_per_user=bot.config.max_rules_per_user,
        )

        if result.status == "created":
            msg = (
                f"已私密設定暗號 `#{result.rule_id}`："
                f"模式 `{match_type}` → `{valid_char}`（剩餘可更新 `{result.max_updates}` 次）。\n"
                f"群內**任何人**觸發時都會回覆該字，其他人無從得知規則。"
            )
        elif result.status == "updated":
            remaining = result.max_updates - result.update_count
            msg = (
                f"已覆蓋更新暗號 `#{result.rule_id}`："
                f"模式 `{match_type}` → `{valid_char}`（已更新 `{result.update_count}/{result.max_updates}` 次，剩餘 `{remaining}` 次）。"
            )
        elif result.status == "locked_max_updates":
            # Never reveal the existing owner or output_char.
            msg = (
                f"該觸發條件已達更新上限（`{result.max_updates}` 次），已鎖定無法再覆蓋。"
            )
        else:
            msg = (
                f"你持有的有效暗號已達上限（`{bot.config.max_rules_per_user}` 條），"
                f"請先用 `/secret del` 刪除部分規則。"
            )

        await interaction.response.send_message(msg, ephemeral=True)

    @secret_group.command(name="list", description="查看你自己設定的暗號（僅本人可見）")
    async def secret_list(interaction: discord.Interaction) -> None:
        rules = bot.db.list_rules_by_owner(
            interaction.user.id, guild_id=interaction.guild_id
        )
        if not rules:
            await interaction.response.send_message("你目前沒有生效中的暗號。", ephemeral=True)
            return

        lines = [
            f"`#{r.id}` [{r.match_type}] `{r.trigger_text}` → `{r.output_char}` "
            f"(更新 {r.update_count}/{bot.config.max_rule_updates})"
            for r in rules[:25]
        ]
        if len(rules) > 25:
            lines.append(f"... 以及另外 {len(rules) - 25} 條")
        await interaction.response.send_message("\n".join(lines), ephemeral=True)

    @secret_group.command(name="del", description="刪除你自己設定的某條暗號（僅本人可見）")
    @app_commands.describe(rule_id="暗號編號（可從 /secret list 查看）")
    async def secret_del(interaction: discord.Interaction, rule_id: int) -> None:
        ok = bot.db.delete_rule_for_owner(rule_id, interaction.user.id)
        if ok:
            await interaction.response.send_message(f"已刪除暗號 `#{rule_id}`。", ephemeral=True)
        else:
            await interaction.response.send_message(
                f"找不到屬於你的暗號 `#{rule_id}`。", ephemeral=True
            )

    bot.tree.add_command(secret_group)

    @bot.tree.command(name="stats", description="查看 Bot 狀態與 API 用量（僅管理員可見）")
    async def stats(interaction: discord.Interaction) -> None:
        if (
            bot.config.admin_user_ids
            and interaction.user.id not in bot.config.admin_user_ids
        ):
            await interaction.response.send_message("無權限查看此指令。", ephemeral=True)
            return
        usage = bot.db.get_daily_usage()
        msg = (
            f"字典版本：`{bot.dictionary.version}`（`{len(bot.dictionary)}` 字）\n"
            f"演算法：`{bot.config.algo_mode}` | 歷史共振池：`{bot.config.algo_use_history_pool}`\n"
            f"DeepSeek 擴展：`{'開啟' if bot.llm_client.active else '關閉（$0 本地模式）'}`\n"
            f"今日 API（{usage['day']}）：`{usage['call_count']}` 次 | "
            f"cache hit `{usage['cache_hits']}` | miss `{usage['cache_misses']}` | "
            f"out `{usage['out_tokens']}` | 預估 `${usage['est_cost_usd']:.5f}`"
        )
        await interaction.response.send_message(msg, ephemeral=True)
