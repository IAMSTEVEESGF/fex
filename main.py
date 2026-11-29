import discord
from discord.ext import commands
import imagehash
from PIL import Image
import io
import os
import datetime
import re
import json
import asyncio

# --- CONFIGURATION ---
TOKEN = os.getenv("DISCORD_TOKEN") 
LOG_CHANNEL_NAME = "guardian-logs"
CUSTOM_HASHES_FILE = "custom_hashes.json"

# --- SETTINGS ---
DEFAULT_SETTINGS = {"enabled": False, "punishment": "timeout", "strikes": 3, "user_strikes": {}}
guild_settings = {}

# Anti-Nuke Tracking
nuke_tracker = {} 
NUKE_THRESHOLD = 2 
NUKE_TIMEFRAME = 10 

KNOWN_SCAM_HASHES = []
intents = discord.Intents.default()
intents.message_content = True 
intents.members = True 
intents.guilds = True
bot = commands.Bot(command_prefix="!", intents=intents)

# --- HELPER FUNCTIONS ---

def load_custom_hashes():
    if os.path.exists(CUSTOM_HASHES_FILE):
        try:
            with open(CUSTOM_HASHES_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_custom_hashes():
    with open(CUSTOM_HASHES_FILE, "w") as f:
        json.dump([str(h) for h in KNOWN_SCAM_HASHES], f)

async def get_log_channel(guild, create_if_missing=False):
    """Finds the log channel. Only creates it if create_if_missing is True."""
    channel = discord.utils.get(guild.text_channels, name=LOG_CHANNEL_NAME)
    if channel: 
        return channel
    
    if not create_if_missing:
        return None

    try:
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }
        channel = await guild.create_text_channel(LOG_CHANNEL_NAME, overwrites=overwrites)
        await channel.send(embed=discord.Embed(description="🛡️ **Guardian Logs Initialized.** This channel will now receive all security and moderation alerts.", color=0x2b2d31))
        return channel
    except discord.Forbidden:
        return None

def parse_duration(duration_str: str):
    match = re.match(r"(\d+)([smhd])", duration_str.lower())
    if not match: return None
    amount, unit = match.groups()
    amount = int(amount)
    if unit == 's': return datetime.timedelta(seconds=amount)
    elif unit == 'm': return datetime.timedelta(minutes=amount)
    elif unit == 'h': return datetime.timedelta(hours=amount)
    elif unit == 'd': return datetime.timedelta(days=amount)
    return None

async def send_log(guild, action: str, offender, moderator: discord.Member, duration: str = None, reason: str = "No reason provided"):
    # Will only send if the channel exists (doesn't create it)
    log_channel = await get_log_channel(guild, create_if_missing=False)
    if not log_channel: return

    bot_name = bot.user.name
    if bot.user.discriminator != '0': bot_name = f"{bot.user.name}#{bot.user.discriminator}"
    mod_name = moderator.name if moderator else bot_name

    embed = discord.Embed(title=f"Moderation Action: {action.upper()}", color=0x2b2d31)
    embed.add_field(name="Target", value=f"{offender.mention} (`{offender.id}`)", inline=True)
    embed.add_field(name="Moderator", value=mod_name, inline=True)
    if duration:
        embed.add_field(name="Duration", value=duration, inline=True)
    embed.add_field(name="Reason", value=reason, inline=False)
    embed.set_footer(text="Security System • Automated Log")

    try: await log_channel.send(embed=embed)
    except discord.Forbidden: pass

# --- UI VIEWS ---

class AutomodView(discord.ui.View):
    def __init__(self, guild):
        super().__init__(timeout=None)
        self.guild = guild

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ You must be an **Administrator** to use this.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Toggle Status", style=discord.ButtonStyle.primary)
    async def toggle_status(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.guild.id not in guild_settings: guild_settings[self.guild.id] = DEFAULT_SETTINGS.copy()
        guild_settings[self.guild.id]["enabled"] = not guild_settings[self.guild.id]["enabled"]
        button.style = discord.ButtonStyle.success if guild_settings[self.guild.id]["enabled"] else discord.ButtonStyle.danger
        await interaction.response.edit_message(embed=get_automod_embed(self.guild), view=self)

    @discord.ui.button(label="Toggle Punishment", style=discord.ButtonStyle.secondary)
    async def change_punish(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.guild.id not in guild_settings: guild_settings[self.guild.id] = DEFAULT_SETTINGS.copy()
        current = guild_settings[self.guild.id]["punishment"]
        guild_settings[self.guild.id]["punishment"] = "ban" if current == "timeout" else "timeout"
        await interaction.response.edit_message(embed=get_automod_embed(self.guild), view=self)

    @discord.ui.select(
        placeholder="Set Ban Strikes...",
        options=[
            discord.SelectOption(label="1 Strike", value="1"),
            discord.SelectOption(label="2 Strikes", value="2"),
            discord.SelectOption(label="3 Strikes", value="3"),
            discord.SelectOption(label="5 Strikes", value="5"),
        ]
    )
    async def set_strikes(self, interaction: discord.Interaction, select: discord.ui.Select):
        if self.guild.id not in guild_settings: guild_settings[self.guild.id] = DEFAULT_SETTINGS.copy()
        guild_settings[self.guild.id]["strikes"] = int(select.values[0])
        await interaction.response.edit_message(embed=get_automod_embed(self.guild), view=self)

# --- EMBEDS ---

def get_automod_embed(guild):
    settings = guild_settings.get(guild.id, DEFAULT_SETTINGS)
    status_text = "Enabled" if settings["enabled"] else "Disabled"
    status_color = 0x2ecc71 if settings["enabled"] else 0xe74c3c
    punish_text = "Ban" if settings["punishment"] == "ban" else "Timeout (28 Days)"
    
    embed = discord.Embed(
        title="🛡️ Security & Automod Configuration",
        description=f"Automod is currently **{status_text}** for **{guild.name}**.\n\n"
                    f"**Active Functions:**\n"
                    f"› Image Scam Detection (Loaded: {len(KNOWN_SCAM_HASHES)} hashes)\n"
                    f"› Text Spam Filter (Check My Bio)\n"
                    f"› Suspicious Join Alerts (< 60 days)\n"
                    f"› Anti-Nuke Protection (Channel Deletion)\n\n"
                    f"**Current Settings:**\n"
                    f"› **Image Punishment:** {punish_text}\n"
                    f"› **Auto-Ban Threshold:** {settings['strikes']} strikes",
        color=status_color
    )
    embed.set_footer(text="Use the buttons below to configure.")
    return embed

# --- COMMANDS ---

@bot.hybrid_command(name="automod", description="Open the Auto Mod configuration dashboard.")
@commands.has_permissions(administrator=True)
async def automod(ctx):
    # FORCE CHANNEL CREATION ONLY ON THIS COMMAND
    await get_log_channel(ctx.guild, create_if_missing=True)
    
    if ctx.guild.id not in guild_settings: guild_settings[ctx.guild.id] = DEFAULT_SETTINGS.copy()
    await ctx.send(embed=get_automod_embed(ctx.guild), view=AutomodView(ctx.guild))

@bot.hybrid_command(name="addscam", description="Add a new custom image to the scam filter.")
@commands.has_permissions(administrator=True)
async def addscam(ctx, attachment: discord.Attachment = None):
    if not attachment and ctx.message.attachments: attachment = ctx.message.attachments[0]
    if not attachment or not attachment.content_type.startswith('image'):
        return await ctx.send(embed=discord.Embed(description="❌ Please attach an image.", color=0xe74c3c), ephemeral=True)

    try:
        image_bytes = await attachment.read()
        img = Image.open(io.BytesIO(image_bytes))
        KNOWN_SCAM_HASHES.append(imagehash.phash(img))
        save_custom_hashes()
        embed = discord.Embed(description=f"✅ Image added to filter. Total: `{len(KNOWN_SCAM_HASHES)}`", color=0x2ecc71)
        embed.set_thumbnail(url=attachment.url)
        await ctx.send(embed=embed)
    except Exception as e:
        await ctx.send(embed=discord.Embed(description=f"❌ Error: {e}", color=0xe74c3c), ephemeral=True)

@bot.hybrid_command(name="timeout", description="Timeout a member.")
@commands.has_permissions(moderate_members=True)
async def timeout_cmd(ctx, member: discord.Member, duration: str, *, reason: str = "No reason provided"):
    td = parse_duration(duration)
    if not td or td > datetime.timedelta(days=28):
        return await ctx.send(embed=discord.Embed(description="❌ Invalid duration. Max is 28d.", color=0xe74c3c), ephemeral=True)

    try:
        await member.timeout(td, reason=reason)
        await ctx.send(embed=discord.Embed(description=f"✅ {member.mention} timed out for `{duration}`.", color=0x2ecc71))
        await send_log(ctx.guild, "Timeout", member, ctx.author, duration, reason)
    except discord.Forbidden:
        await ctx.send(embed=discord.Embed(description="❌ Missing permissions.", color=0xe74c3c), ephemeral=True)

@bot.hybrid_command(name="removetimeout", description="Remove a timeout.")
@commands.has_permissions(moderate_members=True)
async def removetimeout_cmd(ctx, member: discord.Member, *, reason: str = "No reason provided"):
    try:
        await member.timeout(None, reason=reason)
        await ctx.send(embed=discord.Embed(description=f"✅ Timeout removed for {member.mention}.", color=0x2ecc71))
        await send_log(ctx.guild, "Timeout Removed", member, ctx.author, None, reason)
    except discord.Forbidden:
        await ctx.send(embed=discord.Embed(description="❌ Missing permissions.", color=0xe74c3c), ephemeral=True)

@bot.hybrid_command(name="unban", description="Unban a user using their ID.")
@commands.has_permissions(ban_members=True)
async def unban_cmd(ctx, user_id: str, *, reason: str = "No reason provided"):
    try:
        user = await bot.fetch_user(int(user_id))
        await ctx.guild.unban(user, reason=reason)
        await ctx.send(embed=discord.Embed(description=f"✅ Unbanned {user.name}.", color=0x2ecc71))
        await send_log(ctx.guild, "Unban", user, ctx.author, None, reason)
    except Exception:
        await ctx.send(embed=discord.Embed(description="❌ Invalid ID or user not banned.", color=0xe74c3c), ephemeral=True)

# --- ANTI-NUKE & EVENTS ---

@bot.event
async def on_guild_channel_delete(channel):
    guild = channel.guild
    # FORCE CHANNEL CREATION ON ANTI-NUKE TRIGGER
    log_channel = await get_log_channel(guild, create_if_missing=True)

    async for entry in guild.audit_logs(limit=1, action=discord.AuditLogAction.channel_delete):
        if entry.user.bot: return # Ignore bots
        
        user = entry.user
        now = datetime.datetime.now()
        gid, uid = guild.id, user.id
        
        if gid not in nuke_tracker: nuke_tracker[gid] = {}
        if uid not in nuke_tracker[gid]: nuke_tracker[gid][uid] = {"count": 0, "last_time": now}

        if (now - nuke_tracker[gid][uid]["last_time"]).total_seconds() > NUKE_TIMEFRAME:
            nuke_tracker[gid][uid]["count"] = 1
        else:
            nuke_tracker[gid][uid]["count"] += 1
            
        nuke_tracker[gid][uid]["last_time"] = now

        if nuke_tracker[gid][uid]["count"] >= NUKE_THRESHOLD:
            try:
                await user.edit(roles=[], reason="Anti-Nuke: Channel Deletion Threshold Reached")
                await user.ban(reason="Anti-Nuke: Malicious Channel Deletion")
                await send_log(guild, "Anti-Nuke Ban", user, bot.user, None, f"Deleted {NUKE_THRESHOLD} channels rapidly.")
            except discord.Forbidden:
                await send_log(guild, "Anti-Nuke Alert (Failed to Ban)", user, bot.user, None, "Bot lacks permissions. Manual intervention required.")

@bot.event
async def on_member_join(member):
    account_age = discord.utils.utcnow() - member.created_at
    if account_age.days <= 60:
        log_channel = await get_log_channel(member.guild, create_if_missing=False)
        if log_channel:
            timestamp = int(member.created_at.timestamp())
            embed = discord.Embed(title="Suspicious Account Joined", color=0xe67e22)
            embed.add_field(name="User", value=f"{member.name} {member.mention} (`{member.id}`)")
            embed.add_field(name="Created", value=f"<t:{timestamp}:R> ({account_age.days} days ago)")
            embed.set_thumbnail(url=member.display_avatar.url)
            embed.set_footer(text="Account age is below the 60-day threshold.")
            try: await log_channel.send(embed=embed)
            except discord.Forbidden: pass

@bot.event
async def on_message(message):
    if message.author.bot or not message.guild: return
    await bot.process_commands(message)

    settings = guild_settings.get(message.guild.id, DEFAULT_SETTINGS)
    if not settings.get("enabled", False): return

    # 1. TEXT FILTER (Forced 28d Timeout)
    if re.search(r"#\s*check\s+my\s+bio.*?😁", message.content, re.IGNORECASE):
        try:
            await message.delete()
            await message.author.timeout(datetime.timedelta(days=28), reason="Auto-Mod: Text Scam Spam")
            await send_log(message.guild, "Timeout (Auto-Mod)", message.author, bot.user, "28 Days", "Detected 'Check My Bio' spam.")
        except discord.Forbidden: pass
        return 

    # 2. IMAGE FILTER
    if message.attachments and KNOWN_SCAM_HASHES:
        for attachment in message.attachments:
            if attachment.content_type and attachment.content_type.startswith('image'):
                try:
                    image_bytes = await attachment.read()
                    img = Image.open(io.BytesIO(image_bytes))
                    uploaded_hash = imagehash.phash(img)
                    
                    for scam_hash in KNOWN_SCAM_HASHES:
                        if uploaded_hash - scam_hash <= 5:
                            await message.delete()
                            user_id = message.author.id
                            if user_id not in settings["user_strikes"]: settings["user_strikes"][user_id] = 0
                            settings["user_strikes"][user_id] += 1
                            
                            if settings["user_strikes"][user_id] >= settings["strikes"] or settings["punishment"] == "ban":
                                await message.author.ban(reason="Auto-Mod: Known Scam Image")
                                await send_log(message.guild, "Ban (Auto-Mod)", message.author, bot.user, None, "Posted known scam image.")
                            else:
                                await message.author.timeout(datetime.timedelta(days=28), reason="Auto-Mod: Known Scam Image")
                                await send_log(message.guild, "Timeout (Auto-Mod)", message.author, bot.user, "28 Days", "Posted known scam image.")
                            return 
                except Exception as e: print(f"Image error: {e}")

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user.name}.")
    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} commands.")
    except Exception as e:
        print(f"Sync failed: {e}")
    
    folder_path = "."
    if os.path.exists(folder_path):
        for filename in os.listdir(folder_path):
            if filename.lower().endswith(('.png', '.jpg', '.jpeg', '.webp')):
                try:
                    KNOWN_SCAM_HASHES.append(imagehash.phash(Image.open(filename)))
                except Exception: pass
                
    for h_str in load_custom_hashes():
        KNOWN_SCAM_HASHES.append(imagehash.hex_to_hash(h_str))
    print(f"Loaded {len(KNOWN_SCAM_HASHES)} scam image hashes.")

bot.run(TOKEN)
