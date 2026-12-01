# language: Python, file: main.py
# Requires: discord.py aiohttp

import os
import json
import asyncio
import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

DISCORD_TOKEN = os.environ.get("DISCORD_TOKEN")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

# --- THE FIX: Swapped to a currently supported model ---
GEMINI_MODEL = "gemini-2.5-flash" 
GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"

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
        guild = interaction.guild
        build_type = self.values[0]

        embed = discord.Embed(
            title="🏗️ NEXUS SERVER BUILDER",
            description=f"🧠 **AI is generating a {build_type} layout...**\n\n*Please wait...*",
            color=discord.Color.blue()
        )
        msg = await interaction.followup.send(embed=embed)

        prompt = f"""
        Generate a JSON layout for a Discord server based on this theme: {build_type}.
        Do not include markdown formatting or backticks. Just output raw JSON.
        The JSON must follow this exact structure:
        {{
            "roles": ["RoleName1", "RoleName2"],
            "categories": [
                {{
                    "name": "Category Name",
                    "channels": ["channel-1", "channel-2"]
                }}
            ]
        }}
        """
        
        payload = {
            "contents": [{
                "parts": [{"text": prompt}]
            }]
        }
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(GEMINI_URL, json=payload) as resp:
                    if resp.status != 200:
                        # If it fails, get the error text to see why
                        error_text = await resp.text()
                        raise Exception(f"API {resp.status}: {error_text}")
                    
                    data = await resp.json()
                    raw_json = data["candidates"][0]["content"]["parts"][0]["text"]
                    raw_json = raw_json.replace("```json", "").replace("```", "").strip()
                    layout = json.loads(raw_json)
        except Exception as e:
            embed.description = f"❌ **AI Failed to generate layout:** {str(e)}"
            embed.color = discord.Color.red()
            return await msg.edit(embed=embed)

        embed.description = "⏳ **Building your server...**\n\n🛡️ Creating roles...\n📁 Creating categories...\n💬 Creating channels..."
        await msg.edit(embed=embed)

        try:
            # Create Roles
            for role_name in layout.get("roles", []):
                await guild.create_role(name=role_name, reason="AI Build")

            # Create Categories and Channels
            for cat in layout.get("categories", []):
                category = await guild.create_category(cat["name"], reason="AI Build")
                for ch_name in cat["channels"]:
                    clean_name = ch_name.lower().replace(" ", "-").replace("#", "")
                    await guild.create_text_channel(clean_name, category=category, reason="AI Build")

            embed.title = "✅ BUILD COMPLETE"
            embed.description = f"Your **{build_type}** server is ready."
            embed.color = discord.Color.green()
            await msg.edit(embed=embed)

        except Exception as e:
            embed.description = f"❌ **Build Failed:** {str(e)}"
            embed.color = discord.Color.red()
            await msg.edit(embed=embed)

class BuildView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=60)
        self.add_item(BuildSelect())

@bot.tree.command(name="build", description="Build a complete Discord server")
@app_commands.checks.has_permissions(administrator=True)
async def build_cmd(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🏗️ NEXUS SERVER BUILDER",
        description="Select the type of server you want to build below:",
        color=discord.Color.from_rgb(43, 45, 49)
    )
    view = BuildView()
    await interaction.response.send_message(embed=embed, view=view)

if __name__ == "__main__":
    bot.run(DISCORD_TOKEN)
