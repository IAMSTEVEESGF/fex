# language: Python, file: main.py
# Requires: discord.py aiohttp

import os
import json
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
        await self.tree.sync()

    async def on_guild_join(self, guild):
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

# The user selected these exact channel designs. Pick one at the start of a
# build and use the exact same design for every channel in that build.
CHANNEL_DESIGNS = [
    "〘{emoji}〙・{name}",
    "{emoji} ・{name}",
    "{emoji}┃{name}",
    "〚{emoji}〛・{name}",
]

CHANNEL_EMOJI_HINTS = [
    (("announcement", "news", "update", "changelog"), "📢"),
    (("rules", "rule", "guideline", "info", "information", "faq"), "📜"),
    (("welcome", "introduce", "introduction", "greeting"), "👋"),
    (("general", "chat", "lounge", "talk", "discussion"), "💬"),
    (("support", "help", "ticket", "question"), "🆘"),
    (("suggestion", "feedback", "idea"), "💡"),
    (("report", "mod", "moderation", "staff", "admin"), "🛡️"),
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
    normalized = re.sub(r"[-_]+", " ", name.lower())
    for keywords, emoji in CHANNEL_EMOJI_HINTS:
        for keyword in keywords:
            if re.search(rf"(?<!\w){re.escape(keyword)}(?!\w)", normalized):
                return emoji
    return suggested_emoji or "💬"


def clean_channel_name(name: str) -> str:
    name = re.sub(r"[#@]", "", name.strip().lower())
    return re.sub(r"\s+", "-", name).strip("-") or "channel"


async def generate_and_build(
    interaction: discord.Interaction,
    prompt_text: str,
    msg: discord.Message,
    build_type: str = "Custom",
):
    guild = interaction.guild
    if guild is None:
        return await msg.edit(content="This command can only be used in a server.")
    if not GEMINI_API_KEY:
        return await msg.edit(content="GEMINI_API_KEY is not configured in the hosting environment.")

    chosen_design = random.choice(CHANNEL_DESIGNS)

    prompt = f"""
You are an expert Discord server architect. Build a server based on this idea: {prompt_text!r}.
Make relevant, creative channel names and provide a suitable emoji for each channel.
Do not invent or add another channel-name decoration style.
For channel names, provide only a plain name and an emoji.
Return only raw JSON, with no markdown or code fences, using exactly this structure:
{{
  "roles": ["RoleName1", "RoleName2"],
  "categories": [
    {{
      "name": "Category Name",
      "channels": [
        {{"emoji": "💡", "name": "channel-name"}}
      ]
    }}
  ]
}}
"""

    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-3-flash-preview:generateContent?key={GEMINI_API_KEY}"
    )
    payload = {"contents": [{"parts": [{"text": prompt}]}]}

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as resp:
                if resp.status != 200:
                    raise RuntimeError(f"Gemini API {resp.status}: {await resp.text()}")
                data = await resp.json()
                raw_json = data["candidates"][0]["content"]["parts"][0]["text"]
                raw_json = raw_json.replace("```json", "").replace("```", "").strip()
                layout = json.loads(raw_json)
    except Exception as e:
        embed = discord.Embed(
            title="❌ AI Failed",
            description=f"Failed to generate layout: {e}",
            color=discord.Color.red(),
        )
        return await msg.edit(embed=embed)

    embed = discord.Embed(
        title="⏳ Building your server...",
        description="🛡️ Creating roles...\n📁 Creating categories...\n💬 Creating channels...",
        color=discord.Color.blue(),
    )
    await msg.edit(embed=embed)

    try:
        for role_name in layout.get("roles", []):
            await guild.create_role(name=str(role_name)[:100], reason="AI Build")

        for cat in layout.get("categories", []):
            cat_name = str(cat.get("name", "Category"))[:90]
            category_name = chosen_design.format(emoji="📁", name=clean_channel_name(cat_name))
            category = await guild.create_category(category_name[:100], reason="AI Build")

            for channel in cat.get("channels", []):
                if isinstance(channel, str):
                    suggested_emoji, raw_name = "💬", channel
                else:
                    suggested_emoji = str(channel.get("emoji", "💬"))
                    raw_name = str(channel.get("name", "chat"))

                clean_name = clean_channel_name(raw_name)
                channel_emoji = emoji_for_channel_name(clean_name, suggested_emoji)
                formatted_name = chosen_design.format(emoji=channel_emoji, name=clean_name)
                await guild.create_text_channel(formatted_name[:100], category=category, reason="AI Build")

        embed.title = "✅ BUILD COMPLETE"
        embed.description = f"Your **{build_type}** server is ready."
        embed.color = discord.Color.green()
        await msg.edit(embed=embed)
    except Exception as e:
        embed.title = "❌ Build Failed"
        embed.description = f"Error: {e}"
        embed.color = discord.Color.red()
        await msg.edit(embed=embed)


@bot.tree.command(name="build", description="Build a complete Discord server")
@app_commands.checks.has_permissions(administrator=True)
@app_commands.describe(idea="Describe the Discord server you want to build")
async def build_cmd(interaction: discord.Interaction, idea: str):
    await interaction.response.defer()
    embed = discord.Embed(
        title="🏗️ NEXUS SERVER BUILDER",
        description=f"🧠 **AI is analyzing your idea:**\n*\"{idea}\"*\n\n*Please wait...*",
        color=discord.Color.blue(),
    )
    msg = await interaction.followup.send(embed=embed)
    await generate_and_build(interaction, idea, msg, "Custom")


if __name__ == "__main__":
    if not DISCORD_TOKEN:
        raise RuntimeError("DISCORD_TOKEN is not configured in the hosting environment.")
    bot.run(DISCORD_TOKEN)
