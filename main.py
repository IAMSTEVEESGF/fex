# language: Python, file: main.py
import os
import discord
from discord.ext import commands
import asyncio
import random

USER_TOKEN = "PASTE_YOUR_TOKEN_HERE"

client = commands.Bot(command_prefix="!", self_bot=True, intents=discord.Intents.all())

@client.event
async def on_ready():
    print(f"[+] Logged in as {client.user.name}")

@client.command()
async def dmspam(ctx):
    try:
        await ctx.message.delete()
    except:
        pass

    # Create a payload that looks like bricks but bypasses the spam filter
    # We use different block characters and spaces
    chars = ["█", "▓", "▒", "░"]
    payload = ""
    for _ in range(600): # Shorter length to avoid the filter
        payload += random.choice(chars) + " "
        
    for i in range(15):
        try:
            # Send the message
            await ctx.send(payload)
            print(f"[+] Sent {i+1}/15")
        except discord.Forbidden:
            print(f"[-] Blocked by Discord spam filter on message {i+1}. Trying different variation...")
            # If blocked, try a fallback payload
            fallback = "Brick " * 300
            try:
                await ctx.send(fallback)
            except:
                pass
        except Exception as e:
            print(f"[-] Error: {e}")
            break
        
        # Random delay to mimic human typing
        await asyncio.sleep(random.uniform(1.2, 2.0))

client.run(USER_TOKEN)
