import discord
from collections import defaultdict

# In-memory store: {guild_id: {user_id: count}}
claims = defaultdict(lambda: defaultdict(int))

# Configurable defaults per guild (can be hardcoded or loaded from a DB)
MAX_CLAIMS_PER_USER = 1
TOTAL_FREE_MEMBERS = 100

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)

@client.event
async def on_ready():
    print(f'Logged in as {client.user}')
    # Load slash commands
    await client.tree.sync()

@client.tree.command(name="claim", description="Claim a free member slot")
async def claim(ctx: discord.Interaction):
    guild_id = ctx.guild.id
    user_id = ctx.user.id
    current = claims[guild_id][user_id]

    if current >= MAX_CLAIMS_PER_USER:
        return await ctx.respond(f"❌ You've already claimed your free member. Max claims: {MAX_CLAIMS_PER_USER}.", ephemeral=True)

    total_claims = sum(claims[guild_id].values())
    if total_claims >= TOTAL_FREE_MEMBERS:
        return await ctx.respond("❌ All free members have been claimed!", ephemeral=True)

    claims[guild_id][user_id] += 1
    new_claim_number = total_claims + 1

    embed = discord.Embed(title="🎉 Free Member Claimed!", color=discord.Color.green())
    embed.add_field(name="Your Claim", value=f"Slot #{new_claim_number}", inline=True)
    embed.add_field(name="Total Free Members", value=f"{new_claim_number}/{TOTAL_FREE_MEMBERS}", inline=True)
    embed.description = f"You've claimed free member slot **#{new_claim_number}** in **{ctx.guild.name}**."
    
    return await ctx.respond(embed=embed)

@client.tree.command(name="stats", description="View free member giveaway stats")
async def stats(ctx: discord.Interaction):
    guild_id = ctx.guild.id
    total_claims = sum(claims[guild_id].values())
    unique_claimants = len(claims[guild_id])

    embed = discord.Embed(title=f"📊 Free Member Stats - {ctx.guild.name}", color=discord.Color.blurple())
    embed.add_field(name="Total Claims", value=f"{total_claims}/{TOTAL_FREE_MEMBERS}", inline=True)
    embed.add_field(name="Unique Claimants", value=unique_claimants, inline=True)
    
    return await ctx.respond(embed=embed)

@client.tree.command(name="reset", description="Reset all free member claims (Admin)")
@discord.app_commands.checks.has_permissions(administrator=True)
async def reset(ctx: discord.Interaction):
    claims[ctx.guild.id].clear()
    return await ctx.respond("✅ All free member claims have been reset.", ephemeral=True)

# Error handler for permission checks
@reset.error
async def on_error(ctx: discord.Interaction, error: Exception):
    if isinstance(error, discord.app_commands.MissingPermissions):
        await ctx.respond("❌ You need Administrator permission.", ephemeral=True)

if __name__ == "__main__":
    import os
    token = os.environ.get("DISCORD_TOKEN")
    if not token:
        raise ValueError("DISCORD_TOKEN environment variable not set")
    client.run(token)
