# language: Python, file: main.py
import os
import aiohttp
import asyncio
import discord
from discord import app_commands
from discord.ext import commands

TOKEN = os.getenv("DISCORD_TOKEN")
API_BASE = "https://discord.com/api/v10"

intents = discord.Intents.all()
bot = commands.Bot(command_prefix="!", intents=intents)

@bot.event
async def on_ready():
    print(f"[+] Logged in as {bot.user}")
    try:
        await bot.tree.sync()
        print("[+] Synced.")
    except Exception as e:
        print(f"[-] Sync error: {e}")

@bot.tree.command(name="dmspam", description="Spams the chat.")
@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
@app_commands.allowed_installs(guilds=True, users=True)
async def dmspam(interaction: discord.Interaction):
    await interaction.response.send_message("Spamming...", ephemeral=True)
    
    payload = "█" * 1900
    channel_id = interaction.channel.id
    headers = {
        "Authorization": f"Bot {TOKEN}",
        "Content-Type": "application/json"
    }

    async with aiohttp.ClientSession() as session:
        for i in range(15):
            try:
                async with session.post(f"{API_BASE}/channels/{channel_id}/messages", headers=headers, json={"content": payload}) as r:
                    if r.status == 200:
                        print(f"[+] Sent {i+1}/15")
                    else:
                        text = await r.text()
                        print(f"[-] Failed {i+1} (Status {r.status}): {text}")
                        break
            except Exception as e:
                print(f"[-] Error: {e}")
                break
            
            await asyncio.sleep(1)

if __name__ == "__main__":
    if not TOKEN:
        print("[-] ERROR: DISCORD_TOKEN missing.")
    else:
        bot.run(TOKEN)
