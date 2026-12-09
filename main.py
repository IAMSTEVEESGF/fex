# language: Python, file: main.py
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
    print(f"[+] Logged in as {bot.user}")
    await bot.tree.sync()

@bot.tree.command(name="dmspam", description="Spams the chat.")
@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
@app_commands.allowed_installs(guilds=True, users=True)
async def dmspam(interaction: discord.Interaction):
    await interaction.response.send_message("Spamming...", ephemeral=True)
    
    payload = "█" * 1500
    channel = interaction.channel

    for i in range(15):
        try:
            # If it's a GC, we use the internal Discord API to bypass the bot restriction
            if isinstance(channel, discord.GroupChannel):
                # Using raw HTTP request to bypass the missing access error
                await bot.http.send_message(channel.id, payload)
            else:
                await channel.send(payload)
                
            print(f"[+] Sent {i+1}/15")
        except Exception as e:
            print(f"[-] Error on {i+1}: {e}")
            break
            
        await asyncio.sleep(1)

if __name__ == "__main__":
    bot.run(TOKEN)
