# language: Python, file: main.py
# Auto DM/GC Spam Bot

import os
import discord
from discord import app_commands
from discord.ext import commands
import asyncio

TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"[+] Logged in as {bot.user} (ID: {bot.user.id})")
    try:
        synced = await bot.tree.sync()
        print(f"[+] Synced {len(synced)} slash command(s)")
    except Exception as e:
        print(f"[-] Failed to sync commands: {e}")

# No target required. It just spams wherever it is run.
@bot.tree.command(name="dmspam", description="Spams the current DM or Group Chat with bricks.")
@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
@app_commands.allowed_installs(guilds=True, users=True)
async def dmspam(interaction: discord.Interaction):
    
    # Acknowledge the command
    await interaction.response.send_message("☢️ Spamming...", ephemeral=True)

    # Create the massive block text payload (1900 characters)
    payload = "█" * 1900
    
    try:
        # 15 messages
        for i in range(15): 
            asyncio.create_task(interaction.channel.send(payload))
            await asyncio.sleep(0.5) # Prevents immediate rate limit ban

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    if not TOKEN:
        print("[-] ERROR: DISCORD_TOKEN environment variable is missing.")
    else:
        bot.run(TOKEN)
