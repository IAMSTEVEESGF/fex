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

@bot.tree.command(name="dmspam", description="Spams the current chat.")
@app_commands.allowed_contexts(guilds=True, dms=True, private_channels=True)
@app_commands.allowed_installs(guilds=True, users=True)
async def dmspam(interaction: discord.Interaction):
    
    # Send an ephemeral message so the chat isn't cluttered with the confirmation
    await interaction.response.send_message("Spamming now...", ephemeral=True)

    payload = "█" * 1900
    channel = interaction.channel
    
    for i in range(15): 
        try:
            # Using await guarantees it sends before moving to the next loop
            await channel.send(payload)
            print(f"[+] Sent brick {i+1}/15")
        except discord.HTTPException as e:
            print(f"[-] Failed on brick {i+1}: {e.text}")
            break # Stop if we get rate limited
        except Exception as e:
            print(f"[-] Error: {e}")
            break
            
        # Wait 1 second between each message to bypass the 5 messages per 5 seconds limit
        await asyncio.sleep(1.0)

    print("[+] Done.")

if __name__ == "__main__":
    if not TOKEN:
        print("[-] ERROR: DISCORD_TOKEN environment variable is missing.")
    else:
        bot.run(TOKEN)
