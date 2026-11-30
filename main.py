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
        # Instantly sync commands to every server the bot is already in
        for guild in self.guilds:
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
            print(f"[*] Synced commands to {guild.name}")

    async def on_guild_join(self, guild):
        # Instantly sync commands when the bot joins a new server
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)
        print(f"[+] Joined new server, synced commands to {guild.name}")

    async def on_ready(self):
        print(f"[*] Logged in as {self.user}")

bot = BuilderBot()

@bot.tree.command(name="build", description="Build a complete Discord server")
@app_commands.checks.has_permissions(administrator=True)
async def build_cmd(interaction: discord.Interaction):
    await interaction.response.defer()
    guild = interaction.guild

    embed = discord.Embed(
        title="🏗️ NEXUS SERVER BUILDER",
        description="⏳ Building your server...\n\n🛡️ Creating roles...\n⬜ Creating categories...\n⬜ Creating channels...\n⬜ Installing rules...",
        color=discord.Color.from_rgb(43, 45, 49)
    )
    msg = await interaction.followup.send(embed=embed)

    try:
        # 1. CREATE ROLES
        await guild.create_role(name="Admin", color=discord.Color.red(), hoist=True)
        await guild.create_role(name="Moderator", color=discord.Color.blue(), hoist=True)
        
        perms = discord.Permissions()
        perms.update(send_messages=False)
        await guild.create_role(name="Muted", color=discord.Color.dark_gray(), permissions=perms)

        embed.description = "⏳ Building your server...\n\n✅ Creating roles...\n⏳ Creating categories...\n⬜ Creating channels...\n⬜ Installing rules..."
        await msg.edit(embed=embed)

        # 2. CREATE CATEGORIES AND CHANNELS
        info_cat = await guild.create_category("INFORMATION")
        general_cat = await guild.create_category("GENERAL")
        voice_cat = await guild.create_category("VOICE")

        # Info Channels
        await guild.create_text_channel("rules", category=info_cat)
        await guild.create_text_channel("announcements", category=info_cat)
        await guild.create_text_channel("welcome", category=info_cat)

        # General Channels
        await guild.create_text_channel("general-chat", category=general_cat)
        await guild.create_text_channel("media", category=general_cat)
        await guild.create_text_channel("bots", category=general_cat)

        # Voice Channels
        await guild.create_voice_channel("General VC", category=voice_cat)
        await guild.create_voice_channel("Gaming VC", category=voice_cat)

        embed.description = "⏳ Building your server...\n\n✅ Creating roles...\n✅ Creating categories...\n✅ Creating channels...\n⏳ Installing rules..."
        await msg.edit(embed=embed)

        # 3. INSTALL RULES
        rules_channel = discord.utils.get(guild.text_channels, name="rules")
        if rules_channel:
            rules_embed = discord.Embed(
                title="📜 Server Rules",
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
