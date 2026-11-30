# language: Python, file: main.py
# Requires: discord.py

import os
import asyncio
import discord
from discord import app_commands
from discord.ext import commands

TOKEN = os.environ.get("DISCORD_TOKEN")

class BuilderBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.all()
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        for guild in self.guilds:
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
            print(f"[*] Synced to {guild.name}")

    async def on_guild_join(self, guild):
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)

    async def on_ready(self):
        print(f"[*] Logged in as {self.user}")

bot = BuilderBot()

@bot.tree.command(name="build", description="Build a complete Discord server")
@app_commands.checks.has_permissions(administrator=True)
async def build_cmd(interaction: discord.Interaction):
    await interaction.response.defer()
    guild = interaction.guild

    # The exact layout from the screenshot
    embed = discord.Embed(
        title="🚨 NEXUS SERVER BUILDER",
        description=(
            "⏳ Building your server...\n\n"
            "🛡️ Creating roles...\n"
            "📁 Creating categories...\n"
            "💬 Creating channels...\n"
            "📜 Installing rules...\n\n"
            "*Please wait...*"
        ),
        color=discord.Color.from_rgb(43, 45, 49) # Dark theme color
    )
    msg = await interaction.followup.send(embed=embed)

    try:
        # 1. CREATE ROLES
        await guild.create_role(name="Admin", color=discord.Color.red(), hoist=True)
        await guild.create_role(name="Moderator", color=discord.Color.blue(), hoist=True)
        perms = discord.Permissions()
        perms.update(send_messages=False)
        await guild.create_role(name="Muted", color=discord.Color.dark_gray(), permissions=perms)

        # 2. CREATE CATEGORIES
        info_cat = await guild.create_category("📁 INFORMATION")
        stream_cat = await guild.create_category("📺 STREAMING")

        # 3. CREATE CHANNELS
        await guild.create_text_channel("📜・rules", category=info_cat)
        await guild.create_text_channel("📢・announcements", category=info_cat)
        await guild.create_text_channel("👋・welcome", category=info_cat)
        
        # 4. INSTALL RULES
        rules_channel = discord.utils.get(guild.text_channels, name="📜・rules")
        if rules_channel:
            rules_embed = discord.Embed(
                title="Server Rules",
                description="1. Be respectful.\n2. No spam.\n3. Have fun.",
                color=discord.Color.green()
            )
            await rules_channel.send(embed=rules_embed)

        # DONE
        embed.title = "✅ BUILD COMPLETE"
        embed.description = "Your server has been generated successfully."
        embed.color = discord.Color.green()
        await msg.edit(embed=embed)

    except Exception as e:
        embed.title = "❌ BUILD FAILED"
        embed.description = f"An error occurred: {str(e)}"
        embed.color = discord.Color.red()
        await msg.edit(embed=embed)

if __name__ == "__main__":
    bot.run(TOKEN)
