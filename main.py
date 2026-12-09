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
        print("[+] Commands synced globally.")
    except Exception as e:
        print(f"[-] Sync error: {e}")

@bot.tree.command(name="dmspam", description="Spams the current chat.")
# These flags allow User Install in DMs and Group Chats
@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
@app_commands.allowed_installs(guilds=True, users=True)
async def dmspam(interaction: discord.Interaction):
    
    # Send the confirmation
    await interaction.response.send_message("Executing...", ephemeral=True)

    payload = "█" * 1900
    channel = interaction.channel
    
    # FORCE the bot to grab the channel directly instead of relying on cache
    try:
        target_channel = await bot.fetch_channel(channel.id)
    except:
        target_channel = channel

    for i in range(15): 
        try:
            # Send the message using the forced channel object
            await target_channel.send(payload)
            print(f"[+] Sent brick {i+1}/15")
        except discord.Forbidden:
            print(f"[-] Missing Access on brick {i+1}: The Group Chat is blocking the bot.")
            break
        except Exception as e:
            print(f"[-] Error: {e}")
            break
            
        await asyncio.sleep(0.8)

    print("[+] Done.")

if __name__ == "__main__":
    if not TOKEN:
        print("[-] ERROR: DISCORD_TOKEN environment variable is missing.")
    else:
        bot.run(TOKEN)
