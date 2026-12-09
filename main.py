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
    try:
        await bot.tree.sync()
    except:
        pass

@bot.tree.command(name="dmspam", description="Spams the chat.")
@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
@app_commands.allowed_installs(guilds=True, users=True)
async def dmspam(interaction: discord.Interaction):
    # 1. Reply so you know it triggered
    await interaction.response.send_message("Spamming now...", ephemeral=True)
    
    payload = "█" * 1900
    channel = interaction.channel
    
    for i in range(15):
        try:
            # 2. Direct HTTP POST to Discord's API bypasses all bot-caching permissions
            await bot.http.request(
                discord.http.Route('POST', '/channels/{channel_id}/messages', channel_id=channel.id),
                json={'content': payload}
            )
            print(f"[+] Sent {i+1}/15")
        except Exception as e:
            print(f"[-] Error: {e}")
            break
            
        await asyncio.sleep(1)

if __name__ == "__main__":
    bot.run(TOKEN)
