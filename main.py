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

# --- BLACKLIST ---
PROTECTED_IDS = {
    1286560808528117820,
    1560680750226088057,
    1493489800248950858
}

class AIBuilderBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.all()
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        # 1. Clear the global cache so the new version updates instantly
        self.tree.clear_commands(guild=None)
        # 2. Add the commands back
        self.tree.add_command(build_cmd)
        self.tree.add_command(gayrate_cmd)
        # 3. Sync globally for DMs, Group DMs, and Servers
        await self.tree.sync()

    async def on_ready(self):
        print(f"[*] Logged in as {self.user}")

bot = AIBuilderBot()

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


async def generate_layout(prompt_text: str):
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not configured in the hosting environment.")

    prompt = f"""
You are an expert Discord server architect. Build a server based on this idea: {prompt_text!r}.
Make relevant, creative channel names and provide a suitable emoji for each channel.
Provide only plain names and emojis; do not add decorations or markdown.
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

    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=payload) as resp:
            if resp.status != 200:
                raise RuntimeError(f"Gemini API {resp.status}: {await resp.text()}")
            data = await resp.json()
            raw_json = data["candidates"][0]["content"]["parts"][0]["text"]
            raw_json = raw_json.replace("```json", "").replace("```", "").strip()
            return json.loads(raw_json)


def layout_preview(layout: dict, chosen_design: str) -> discord.Embed:
    embed = discord.Embed(
        title="✅ Server Layout Preview",
        description="DM preview only—run `/build` inside a server to create it.",
        color=discord.Color.green(),
    )

    roles = layout.get("roles", [])
    embed.add_field(
        name="🛡️ Roles",
        value="\n".join(f"• {role}" for role in roles[:20]) or "No roles generated",
        inline=False,
    )

    for cat in layout.get("categories", [])[:20]:
        cat_name = clean_channel_name(str(cat.get("name", "Category")))
        category_line = chosen_design.format(emoji="📁", name=cat_name)
        channel_lines = []

        for channel in cat.get("channels", [])[:30]:
            if isinstance(channel, str):
                suggested_emoji, raw_name = "💬", channel
            else:
                suggested_emoji = str(channel.get("emoji", "💬"))
                raw_name = str(channel.get("name", "chat"))

            clean_name = clean_channel_name(raw_name)
            channel_emoji = emoji_for_channel_name(clean_name, suggested_emoji)
            channel_lines.append(chosen_design.format(emoji=channel_emoji, name=clean_name))

        embed.add_field(
            name=f"📁 {category_line}",
            value="\n".join(channel_lines) or "No channels generated",
            inline=False,
        )

    return embed


async def generate_and_build(
    interaction: discord.Interaction,
    prompt_text: str,
    msg: discord.Message,
):
    guild = interaction.guild
    chosen_design = random.choice(CHANNEL_DESIGNS)

    try:
        layout = await generate_layout(prompt_text)
    except Exception as e:
        embed = discord.Embed(
            title="❌ AI Failed",
            description=f"Failed to generate layout: {e}",
            color=discord.Color.red(),
        )
        return await msg.edit(embed=embed)

    if guild is None:
        return await msg.edit(embed=layout_preview(layout, chosen_design))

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
            category_name = chosen_design.format(
                emoji="📁",
                name=clean_channel_name(cat_name),
            )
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
                await guild.create_text_channel(
                    formatted_name[:100],
                    category=category,
                    reason="AI Build",
                )

        embed.title = "✅ BUILD COMPLETE"
        embed.description = "Your server is ready."
        embed.color = discord.Color.green()
        await msg.edit(embed=embed)
    except Exception as e:
        embed.title = "❌ Build Failed"
        embed.description = f"Error: {e}"
        embed.color = discord.Color.red()
        await msg.edit(embed=embed)


@bot.tree.command(name="build", description="Generate or build a Discord server")
@app_commands.describe(idea="Describe the Discord server you want")
async def build_cmd(interaction: discord.Interaction, idea: str):
    await interaction.response.defer()

    if interaction.guild is None:
        title = "🏗️ NEXUS DM SERVER PLANNER"
        description = f"🧠 **Generating a preview:**\n*\"{idea}\"*"
    else:
        if not interaction.user.guild_permissions.administrator:
            return await interaction.followup.send(
                "You need administrator permission to build in a server.",
                ephemeral=True,
            )
        title = "🏗️ NEXUS SERVER BUILDER"
        description = f"🧠 **AI is analyzing your idea:**\n*\"{idea}\"*\n\n*Please wait...*"

    embed = discord.Embed(title=title, description=description, color=discord.Color.blue())
    msg = await interaction.followup.send(embed=embed)
    await generate_and_build(interaction, idea, msg)


# --- GAYRATE COMMAND ---
@bot.tree.command(name="gayrate", description="Rates a member with 1000% accuracy")
@app_commands.describe(member="The member to rate")
async def gayrate_cmd(interaction: discord.Interaction, member: discord.Member):
    # Blacklist check
    if member.id in PROTECTED_IDS:
        return await interaction.response.send_message(
            "❌ **Error:** This member is too straight to be rated.",
            ephemeral=True
        )

    # FORCE 1000% EVERY TIME
    embed = discord.Embed(
        title="Gayrate",
        description=f"**{member.display_name}** is **1000%** gay 🏳️‍🌈",
        color=discord.Color.from_rgb(255, 105, 180)
    )
    
    await interaction.response.send_message(embed=embed)

if __name__ == "__main__":
    if not DISCORD_TOKEN:
        raise RuntimeError("DISCORD_TOKEN is not configured in the hosting environment.")
    bot.run(DISCORD_TOKEN)
