import os
import re
import random
import asyncio
import discord
from discord.ext import commands
from discord import app_commands

print("🚀 main.py loaded")

# ===== ENV / CONFIG =====

TOKEN = os.getenv("TOKEN") or os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise RuntimeError("No TOKEN or DISCORD_TOKEN env var set.")

intents = discord.Intents.default()
intents.message_content = True

# ===== FILES DIR =====

FILES_DIR = "files"
os.makedirs(FILES_DIR, exist_ok=True)

TEXT_DIR = "text.files"
os.makedirs(TEXT_DIR, exist_ok=True)

# ===== SAFE MATH EVALUATOR =====

def safe_calc(expression: str):
    expr = expression.lower().replace("of", "*")
    expr = expr.replace("%", "/100")

    allowed = re.compile(r"^[0-9\.\+\-\*\/\(\) ]+$")
    if not allowed.match(expr):
        raise ValueError("Expression contains invalid characters.")

    try:
        return eval(expr, {"__builtins__": {}}, {})
    except Exception:
        raise ValueError("Invalid expression.")

# ===== BOT CLASS =====

class MyBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        await self.tree.sync()
        print("🌍 Synced GLOBAL application commands")

bot = MyBot()

# ===== GLOBAL VARIABLES =====

meme_heaven_enabled = False
meme_task = None

# ===== SLASH COMMANDS =====

@bot.tree.command(name="hello", description="Test if the bot works")
async def hello(interaction: discord.Interaction):
    await interaction.response.send_message("Hi, I'm comunist bot☭")

@bot.tree.command(name="pngs", description="Show all PNG files in /files")
async def pngs(interaction: discord.Interaction):
    files = [f for f in os.listdir(FILES_DIR) if f.lower().endswith(".png")]
    if not files:
        await interaction.response.send_message("No PNG files found in `/files`.")
        return

    msg = "**PNG files in `/files`:**\n" + "\n".join(f"- `{f}`" for f in files)
    await interaction.response.send_message(msg)

@bot.tree.command(name="calculate", description="Safely calculate a math expression")
@app_commands.describe(expression="Example: (5 + 3) * 2 or 50% of 200")
async def calculate(interaction: discord.Interaction, expression: str):
    try:
        result = safe_calc(expression)
        await interaction.response.send_message(
            f"**Expression:** `{expression}`\n**Result:** `{result}`"
        )
    except ValueError as e:
        await interaction.response.send_message(f"❌ {e}")

@bot.tree.command(name="send", description="Send 3 random PNGs from /files (one per message)")
async def send_random_pngs(interaction: discord.Interaction):
    pngs = [f for f in os.listdir(FILES_DIR) if f.lower().endswith(".png")]

    if not pngs:
        await interaction.response.send_message("No PNG files found in /files.")
        return

    chosen = random.sample(pngs, min(3, len(pngs)))

    await interaction.response.send_message(
        f"🎁 Sending {len(chosen)} PNG file(s) one by one..."
    )

    for filename in chosen:
        filepath = os.path.join(FILES_DIR, filename)
        file = discord.File(filepath, filename=filename)
        await interaction.followup.send(file=file)

# ===== /ping =====

@bot.tree.command(
    name="ping",
    description="Ping everyone once (requires permission)"
)
async def ping(interaction: discord.Interaction):
    if not interaction.user.guild_permissions.mention_everyone:
        await interaction.response.send_message(
            "❌ You don't have permission to ping **@everyone**.",
            ephemeral=True
        )
        return

    await interaction.response.send_message("@everyone 🔔")

# ===== /pinguser =====

@bot.tree.command(
    name="pinguser",
    description="Ping a specific user with a custom message"
)
@app_commands.describe(user="Select the friend you want to summon")
async def pinguser(interaction: discord.Interaction, user: discord.User):
    await interaction.response.send_message(f"{user.mention} You have been pinged!")

# ===== /pinguser_repeat =====

@bot.tree.command(
    name="pinguser_repeat",
    description="Ping a specific user 1–10 times with any custom message"
)
@app_commands.describe(
    user="Select the friend you want to ping",
    message="Type any message for the situation",
    times="How many times to send (1–10)"
)
async def pinguser_repeat(interaction: discord.Interaction, user: discord.User, message: str, times: int):

    if times < 1 or times > 10:
        await interaction.response.send_message(
            "❌ You must choose **between 1 and 10** times.",
            ephemeral=True
        )
        return

    print(f"🔔 {interaction.user} used /pinguser_repeat on {user} {times} time(s) with message: {message}")

    await interaction.response.send_message(
        f"🔔 Sending your message {times} time(s) to {user.mention}...",
        ephemeral=True
    )

    for _ in range(times):
        await interaction.followup.send(f"{user.mention} {message}")
        await asyncio.sleep(0.1)

# ===== /send_txt_random =====

@bot.tree.command(
    name="send_txt_random",
    description="Send the content of up to 3 random .txt files from /text.files"
)
async def send_txt_random(interaction: discord.Interaction):
    txt_files = [f for f in os.listdir(TEXT_DIR) if f.lower().endswith(".txt")]

    if not txt_files:
        await interaction.response.send_message("No .txt files found in `/text.files`.")
        return

    chosen = random.sample(txt_files, min(3, len(txt_files)))

    await interaction.response.send_message(
        f"📄 Sending contents of {len(chosen)} random text file(s)..."
    )

    for filename in chosen:
        filepath = os.path.join(TEXT_DIR, filename)
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if not content:
                    content = "[Empty file]"
        except Exception as e:
            content = f"[Error reading file: {e}]"

        if len(content) > 1900:
            content = content[:1900] + "\n...[truncated]"

        await interaction.followup.send(f"**{filename}:**\n{content}")

# ===== /clear =====

@bot.tree.command(
    name="clear",
    description="Delete a number of messages (max 100)"
)
@app_commands.describe(amount="Number of messages to delete (max 100)")
async def clear(interaction: discord.Interaction, amount: int):

    allowed_id = 1202340440049991740
    if interaction.user.id != allowed_id:
        await interaction.response.send_message(
            "❌ You are not allowed to use this command.",
            ephemeral=True
        )
        return

    if amount < 1 or amount > 100:
        await interaction.response.send_message(
            "❌ You can only delete between 1 and 100 messages.",
            ephemeral=True
        )
        return

    deleted = await interaction.channel.purge(limit=amount)
    await interaction.response.send_message(
        f"🗑 Deleted {len(deleted)} message(s).",
        ephemeral=True
    )

# ======================================================
# 🚀 NEW COMMAND: /make_channels (text channels only)
# ======================================================

@bot.tree.command(
    name="make_channels",
    description="Create multiple text channels with a base name (max 50)"
)
@app_commands.describe(
    base_name="Base name (example: channel)",
    amount="How many channels to create (1–50)"
)
async def make_channels(interaction: discord.Interaction, base_name: str, amount: int):

    if not interaction.guild.me.guild_permissions.administrator:
        await interaction.response.send_message(
            "❌ I need **Administrator** permission to create channels.",
            ephemeral=True
        )
        return

    if amount < 1 or amount > 50:
        await interaction.response.send_message(
            "❌ Choose **1–50** channels.",
            ephemeral=True
        )
        return

    await interaction.response.send_message(
        f"📁 Creating {amount} text channels...",
        ephemeral=True
    )

    created = 0
    for i in range(1, amount + 1):
        cname = f"{base_name}-{i}"

        if discord.utils.get(interaction.guild.text_channels, name=cname):
            continue

        await interaction.guild.create_text_channel(cname)
        created += 1
        await asyncio.sleep(0.3)

    await interaction.followup.send(f"✅ Created **{created}** new text channels!")

# ======================================================
# 🚀 NEW COMMAND: /make_roles
# ======================================================

@bot.tree.command(
    name="make_roles",
    description="Create multiple roles with a base name (max 50)"
)
@app_commands.describe(
    base_name="Base name (example: role)",
    amount="How many roles to create (1–50)"
)
async def make_roles(interaction: discord.Interaction, base_name: str, amount: int):

    if not interaction.guild.me.guild_permissions.manage_roles:
        await interaction.response.send_message(
            "❌ I need **Manage Roles** to create roles.",
            ephemeral=True
        )
        return

    if amount < 1 or amount > 50:
        await interaction.response.send_message(
            "❌ Choose **1–50** roles.",
            ephemeral=True
        )
        return

    await interaction.response.send_message(
        f"🎨 Creating {amount} roles...",
        ephemeral=True
    )

    created = 0
    for i in range(1, amount + 1):
        rname = f"{base_name}-{i}"

        if discord.utils.get(interaction.guild.roles, name=rname):
            continue

        await interaction.guild.create_role(name=rname)
        created += 1
        await asyncio.sleep(0.3)

    await interaction.followup.send(f"✅ Created **{created}** new roles!")

# ===== /overload =====

@bot.tree.command(
    name="overload",
    description="Toggle Meme Heaven, create 50 text channels and 50 roles"
)
@app_commands.describe(base_name="Base name for channels/roles (example: overload)")
async def overload(interaction: discord.Interaction, base_name: str):
    # ---- Check permissions ----
    if not interaction.guild.me.guild_permissions.administrator:
        await interaction.response.send_message(
            "❌ I need **Administrator** permission to perform overload.",
            ephemeral=True
        )
        return

    await interaction.response.send_message("🚀 Starting overload sequence...", ephemeral=True)

    # ---- Toggle Meme Heaven ----
    global meme_heaven_enabled, meme_task
    meme_heaven_enabled = not meme_heaven_enabled
    if meme_heaven_enabled:
        if meme_task is None or meme_task.done():
            meme_task = bot.loop.create_task(send_memes_periodically(interaction.channel))
        await interaction.followup.send("🎉 Meme Heaven ENABLED!")
    else:
        await interaction.followup.send("🛑 Meme Heaven DISABLED!")

    # ---- Create 50 text channels using /make_channels ----
    await make_channels(interaction, base_name=base_name, amount=50)

    # ---- Create 50 roles using /make_roles ----
    await make_roles(interaction, base_name=base_name, amount=50)

# ===== Meme Heaven =====

@bot.tree.command(
    name="toggle_memes",
    description="Toggle automatic sending of random PNGs from /files"
)
async def toggle_memes(interaction: discord.Interaction):
    global meme_heaven_enabled, meme_task

    allowed_id = 1202340440049991740
    if interaction.user.id != allowed_id:
        await interaction.response.send_message(
            "❌ You are not allowed to toggle memes.",
            ephemeral=True
        )
        return

    meme_heaven_enabled = not meme_heaven_enabled

    if meme_heaven_enabled:
        await interaction.response.send_message("🎉 Meme Heaven ENABLED!")
        if meme_task is None or meme_task.done():
            meme_task = bot.loop.create_task(send_memes_periodically(interaction.channel))
    else:
        await interaction.response.send_message("🛑 Meme Heaven DISABLED!")

async def send_memes_periodically(channel: discord.TextChannel):
    global meme_heaven_enabled
    while meme_heaven_enabled:
        pngs = [f for f in os.listdir(FILES_DIR) if f.lower().endswith(".png")]
        if pngs:
            chosen = random.choices(pngs, k=min(5, len(pngs)))
            for filename in chosen:
                filepath = os.path.join(FILES_DIR, filename)
                file = discord.File(filepath, filename=filename)
                await channel.send(file=file)
        await asyncio.sleep(2)

# ===== EVENTS =====

@bot.event
async def on_ready():
    print(f"✅ Logged in as {bot.user} (id={bot.user.id})")

# ===== RUN =====

if __name__ == "__main__":
    print("▶ Calling bot.run(TOKEN)...")
    bot.run(TOKEN)
