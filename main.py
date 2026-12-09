# language: Python, file: main.py
# DM Spam Bot - Works in Servers, DMs, and Group Chats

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
        # Sync slash commands globally
        synced = await bot.tree.sync()
        print(f"[+] Synced {len(synced)} slash command(s)")
    except Exception as e:
        print(f"[-] Failed to sync commands: {e}")
    print("[+] Ready.")

@bot.tree.command(name="dmspam", description="Floods a user's DMs with a massive text wall.")
@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
@app_commands.allowed_installs(guilds=True, users=True)
@app_commands.describe(target="The user to spam")
async def dmspam(interaction: discord.Interaction, target: discord.User):
    
    # Check if the command is being run in a server or a DM
    if interaction.guild:
        await interaction.response.send_message(f"Spamming {target.mention}...", ephemeral=True)
    else:
        await interaction.response.send_message(f"Spamming {target.mention}...")

    try:
        # Open the DM channel with the target
        dm_channel = await target.create_dm()
        
        # Create the massive block text payload (1900 characters)
        payload = "█" * 1900
        
        # Send the payload 15 times
        for i in range(15): 
            # create_task fires the message instantly without waiting
            asyncio.create_task(dm_channel.send(payload))
            
            # 0.5 seconds delay to avoid getting the bot permanently banned by Discord
            await asyncio.sleep(0.5)

    except discord.Forbidden:
        await interaction.followup.send("Failed: User has DMs disabled or blocked the bot.", ephemeral=True)
    except Exception as e:
        await interaction.followup.send(f"Error: {e}", ephemeral=True)

if __name__ == "__main__":
    if not TOKEN:
        print("[-] ERROR: DISCORD_TOKEN environment variable is missing.")
    else:
        bot.run(TOKEN)
