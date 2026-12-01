# language: Python, file: main.py
# Requires: discord.py aiohttp

import os
import json
import asyncio
import random
import re
import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

DISCORD_TOKEN = os.environ.get("DISCORD_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

class AIBuilderBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.all()
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        # self.guilds is empty here, so sync globally; per-guild sync happens in on_ready
        await self.tree.sync()

    async def on_guild_join(self, guild):
        # The moment the bot joins a new server, register the command instantly
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)
        print(f"[+] Bot joined {guild.name}, /build command registered instantly.")

    async def on_ready(self):
        for guild in self.guilds:
            try:
                self.tree.copy_global_to(guild=guild)
                await self.tree.sync(guild=guild)
                print(f"[*] Synced /build to {guild.name}")
            except Exception as e:
                print(f"[!] Sync failed for {guild.name}: {e}")
        print(f"[*] Logged in as {self.user}")

bot = AIBuilderBot()

# Choose one channel style at the start of each build and use it for every
# channel in that build. A later build can use a different style.
CHANNEL_DESIGNS = [
    "〘{emoji}〙・{name}",
    "{emoji} ・ {name}",
    "{emoji}┃{name}",
    "「{emoji}」・{name}",
    "〔{emoji}〕・{name}",
    "⁞{emoji}⁞・{name}",
]

# Natural name-to-emoji hints. Match whole words/phrases so, for example,
# "art" does not accidentally match inside "party".
CHANNEL_EMOJI_HINTS = [
    (("announcement", "news", "update", "changelog"), "📢"),
    (("rules", "rule", "guideline", "info", "information", "faq"), "📜"),
    (("welcome", "introduce", "introduction", "greeting"), "👋"),
    (("general", "chat", "lounge", "talk", "discussion"), "💬"),
    (("support", "help", "ticket", "question"), "🆘"),
    (("suggestion", "feedback", "idea"), "💡"),
    (("report", " mod", "moderation", "staff", "admin"), "🛡️"),
    (("event", "tournament", "competition"), "🎉"),
    (("game", "gaming", "minecraft", "roblox", "valorant", "fortnite"), "🎮"),
    (("music", "song", "playlist"), "🎵"),
    (("media", "photo", "picture", "image", "art", "design"), "🎨"),
    (("bot", "command", "commands"), "🤖"),
    (("meme", "funny", "joke"), "😂"),
    (("voice", "call", "vc"), "🔊"),
    (("off-topic", "off topic", "random"), "🎲"),
]


def emoji_for_channel_name(name: str, suggested_emoji: str = "💬") -> str:
    """Pick an emoji that fits the channel name, falling back to the AI suggestion."""
    normalized = re.sub(r"[-_]+", " ", name.lower())
    for keywords, emoji in CHANNEL_EMOJI_HINTS:
        for keyword in keywords:
            if re.search(rf"(?<!\w){re.escape(keyword.strip())}(?!\w)", normalized):
                return emoji
    return suggested_emoji or "💬"


def clean_channel_name(name: str) -> str:
    """Turn an AI-provided channel name into a tidy Discord channel slug."""
    name = re.sub(r"[#@]", "", name.strip().lower())
    return re.sub(r"\s+", "-", name).strip("-") or "channel"


async def generate_and_build(interaction: discord.Interaction, prompt_text: str, msg: discord.Message, build_type: str = "Custom"):
    guild = interaction.guild

    # One style per build (