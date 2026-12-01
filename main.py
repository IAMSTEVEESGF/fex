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
        for guild in self.guilds:
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)

    async def on_guild_join(self, guild):
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)

    async def on_ready(self):
        print(f"[*] Logged in as {self.user}")

bot = AIBuilderBot()

# --- THE DESIGNS ---
# The AI will pick an emoji for the channel, and we format it based on the chosen style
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
    
    # 1. Pick a random design for this specific build
    chosen_design = random.choice(DESIGNS)
    chosen_cat_design = random.choice(DESIGNS).replace("{emoji}", "📁")

    # 2. The Master Prompt
    # We tell the AI to provide just the emoji and the raw name. WE handle the formatting.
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
        # Create Roles
        for role_name in layout.get("roles", []):
            await guild.create_role(name=role_name, reason="AI Build")

        # Create Categories and Channels
        for cat in layout.get("categories", []):
            # Format Category Name
            cat_name_raw = cat["name"]
            cat_name_formatted = chosen_cat_design.format(emoji="📁", name=cat_name_raw)
            
            category = await guild.create_category(cat_name_formatted, reason="AI Build")
            
            for ch in cat["channels"]:
                # Handle both string arrays and object arrays from AI
                if isinstance(ch, str):
                    ch_emoji = "💬"
                    ch_name_raw = ch
                else:
                    ch_emoji = ch.get("emoji", "💬")
                    ch_name_raw = ch.get("name", "chat")
                
                # Clean name
                clean_name = ch_name_raw.lower().replace(" ", "-").replace("#", "")
                
                # Format using the chosen design for this build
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

# --- THE DROPDOWN MENU ---
class BuildSelect(discord.ui.Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="Gaming", description="Build a gaming community server"),
            discord.SelectOption(label="Anime", description="Build an anime and manga server"),
            discord.SelectOption(label="Coding", description="Build a developer and programming server"),
            discord.SelectOption(label="E-girl / E-boy", description="Build an aesthetic social server"),
            discord.SelectOption(label="Trading", description="Build a crypto and stock market server")
        ]
        super().__init__(placeholder="Select a server type...", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        await interaction.response.defer()
        build_type = self.values[0]
        
        embed = discord.Embed(
            title="🏗️ Lexus SERVER BUILDER",
            description=f"🧠 **Lexus is generating a {build_type} layout...**\n\n*Please wait...*",
            color=discord.Color.blue()
        )
        msg = await interaction.followup.send(embed=embed)
        
        prompt_text = f"Make a highly detailed {build_type} community server."
        await generate_and_build(interaction, prompt_text, msg, build_type)

class BuildView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=60)
        self.add_item(BuildSelect())

# --- THE SLASH COMMAND ---
@bot.tree.command(name="build", description="Build a complete Discord server")
@app_commands.checks.has_permissions(administrator=True)
@app_commands.describe(
    idea="Type a custom idea (e.g., 'A Roblox car game server named Lexus')"
)
async def build_cmd(interaction: discord.Interaction, idea: str = None):
    await interaction.response.defer()
    
    if idea:
        embed = discord.Embed(
            title="🏗️ Lexus SERVER BUILDER",
            description=f"🧠 **LEXUS is analyzing your idea:**\n*\"{idea}\"*\n\n*Please wait...*",
            color=discord.Color.blue()
        )
        msg = await interaction.followup.send(embed=embed)
        await generate_and_build(interaction, idea, msg, "Custom")
    else:
        embed = discord.Embed(
            title="🏗️ Lexus SERVER BUILDER",
            description="Select the type of server you want to build below, or use `/build idea: <your idea>` for a custom server:",
            color=discord.Color.from_rgb(43, 45, 49)
        )
        view = BuildView()
        await interaction.followup.send(embed=embed, view=view)

if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)
