# language: Python, file: main.py
# Railway deployment ready. Reads token from Environment Variables.

import os
import discord
from discord.ext import commands
import asyncio

# Railway Environment Variable: DISCORD_TOKEN
TOKEN = os.getenv("DISCORD_TOKEN")
PREFIX = "!"

intents = discord.Intents.all()
bot = commands.Bot(command_prefix=PREFIX, intents=intents)

@bot.event
async def on_ready():
    print(f"[+] Logged in as {bot.user} (ID: {bot.user.id})")
    print("[+] Ready to nuke.")

@bot.command()
@commands.has_permissions(administrator=True)
async def nuke(ctx):
    # 1. Ephemeral Blue Embed (Only executor sees this)
    embed = discord.Embed(
        title="☢️ Destruction Initiated",
        description="You have triggered the nuke sequence. The following actions are being executed.",
        color=discord.Color.blue()
    )
    embed.add_field(
        name="Status", 
        value="`[🟢]` Ban All\n`[🟢]` Delete All Channels\n`[🟢]` Create Spam Channels\n`[🟢]` Create Spam Roles", 
        inline=False
    )
    embed.set_footer(text="This message is only visible to you.")
    
    await ctx.send(embed=embed, ephemeral=True)

    # 2. Delay to let the user read the status
    await asyncio.sleep(1.5)

    # 3. Execute Nuke
    try:
        # Ban All
        for member in ctx.guild.members:
            if member != ctx.guild.owner and member != bot.user:
                try:
                    await member.ban(reason="Nuke")
                except:
                    pass

        # Delete All Channels
        for channel in ctx.guild.channels:
            try:
                await channel.delete()
            except:
                pass

        # Create Spam Channels & Roles
        for i in range(10):
            try:
                await ctx.guild.create_text_channel(name="destroyed-by-meteor")
            except:
                pass
                
        for i in range(10):
            try:
                await ctx.guild.create_role(name="destroyed-by-meteor")
            except:
                pass

    except Exception as e:
        print(f"Error during nuke: {e}")

@nuke.error
async def nuke_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        await ctx.send("You need Administrator permissions to run this.", ephemeral=True)

if __name__ == "__main__":
    if not TOKEN:
        print("[-] ERROR: DISCORD_TOKEN environment variable is missing in Railway.")
    else:
        bot.run(TOKEN)
