# language: Python, file: main.py
# Requires: discord.py aiohttp

import os
import json
import asyncio
import random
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

# --- THE DESIGNS ---
DESIGNS = [
    "〘{emoji}〙・{name}",
    "「{emoji}」・{name}",
    "┃{emoji}┃{name}",
    "⁞{emoji}⁞{name}",
    "{emoji} ─ {name}",
    "〔{emoji}〕{name}",
    "💠 {name}",
    "❖ {name}"
]

async def generate_and_build(interaction: discord.Interaction, prompt_text: str, msg: discord.Message, build_type: str = "Custom"):
    guild = interaction.guild
    
    chosen_design = random.choice(DESIGNS)
    chosen_cat_design = random.choice(DESIGNS).replace("{emoji}", "📁")

    prompt = f"""
    You are an expert Discord server architect. 
    Build a server based on this exact idea: "{prompt_text}".
    
    Make the channel names extremely creative, relevant, and aesthetic.
    Do not include markdown formatting or backticks. Just output raw JSON.
    
    The JSON must follow this exact structure:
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
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3-flash-preview:generateContent?key={GEMINI_API_KEY}"
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload) as resp:
                if resp.status != 200:
                    error_text = await resp.text()
                    raise Exception(f"API {resp.status}: {error_text}")
                
                data = await resp.json()
                raw_json = data["candidates"][0]["content"]["parts"][0]["text"]
                raw_json = raw_json.replace("```json", "").replace("```", "").strip()
                layout = json.loads(raw_json)
    except Exception as e:
        embed = discord.Embed(
            title="❌ AI Failed",
            description=f"Failed to generate layout: {str(e)}",
            color=discord.Color.red()
        )
        return await msg.edit(embed=embed)

    embed = discord.Embed(
        title="⏳ Building your server...",
        description="🛡️ Creating roles...\n📁 Creating categories...\n💬 Creating channels...",
        color=discord.Color.blue()
    )
    await msg.edit(embed=embed)

    try:
        for role_name in layout.get("roles", []):
            await guild.create_role(name=role_name, reason="AI Build")

        for cat in layout.get("categories", []):
            cat_name_raw = cat["name"]
            cat_name_formatted = chosen_cat_design.format(emoji="📁", name=cat_name_raw)
            category = await guild.create_category(cat_name_formatted, reason="AI Build")
            
            for ch in cat["channels"]:
                if isinstance(ch, str):
                    ch_emoji = "💬"
                    ch_name_raw = ch
                else:
                    ch_emoji = ch.get("emoji", "💬")
                    ch_name_raw = ch.get("name", "chat")
                
                clean_name = ch_name_raw.lower().replace(" ", "-").replace("#", "")
                formatted_channel_name = chosen_design.format(emoji=ch_emoji, name=clean_name)
                
                await guild.create_text_channel(formatted_channel_name, category=category, reason="AI Build")

        embed.title = "✅ BUILD COMPLETE"
        embed.description = f"Your **{build_type}** server is ready."
        embed.color = discord.Color.green()
        await msg.edit(embed=embed)

    except Exception as e:
        embed.title = "❌ Build Failed"
        embed.description = f"Error: {str(e)}"
        embed.color = discord.Color.red()
        await msg.edit(embed=embed)

@bot.tree.command(name="build", description="Build a complete Discord server")
@app_commands.checks.has_permissions(administrator=True)
@app_commands.describe(
    idea="Type your server idea (e.g., 'A Roblox car game server named Lexus')"
)
async def build_cmd(interaction: discord.Interaction, idea: str):
    await interaction.response.defer()
    
    embed = discord.Embed(
        title="🏗️ NEXUS SERVER BUILDER",
        description=f"🧠 **AI is analyzing your idea:**\n*\"{idea}\"*\n\n*Please wait...*",
        color=discord.Color.blue()
    )
    msg = await interaction.followup.send(embed=embed)
    await generate_and_build(interaction, idea, msg, "Custom")

if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)
