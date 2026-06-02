import os
import discord
from discord.ext import commands, tasks
import random
import time
import sqlite3

TOKEN = os.getenv("TOKEN")

# =====================
# Intents
# =====================

intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True

bot = commands.Bot(
    command_prefix="!",
    intents=intents
)

# =====================
# SQLite
# =====================

db = sqlite3.connect(
    "xp.db"
)

cursor = db.cursor()

cursor.execute("""

CREATE TABLE IF NOT EXISTS users(

user_id INTEGER PRIMARY KEY,

xp INTEGER DEFAULT 0

)

""")

db.commit()

# =====================
# Cooldown
# =====================

cooldowns = {}

CHAT_COOLDOWN = 30

# =====================
# Functions
# =====================

def create_user(user_id):

    cursor.execute(

        "INSERT OR IGNORE INTO users(user_id) VALUES(?)",

        (user_id,)
    )

    db.commit()


def get_xp(user_id):

    create_user(user_id)

    cursor.execute(

        "SELECT xp FROM users WHERE user_id=?",

        (user_id,)
    )

    return cursor.fetchone()[0]


def add_xp(user_id, amount):

    create_user(user_id)

    cursor.execute(

        "UPDATE users SET xp=xp+? WHERE user_id=?",

        (amount, user_id)
    )

    db.commit()

def calculate_level(xp):

    level = 1

    while xp >= level * 100:

        xp -= level * 100

        level += 1

    return level


def xp_progress(xp):

    level = 1

    while xp >= level * 100:

        xp -= level * 100

        level += 1

    return level, xp, level * 100

def get_rank_name(level):

    if level >=   50:
        return "Master"

    elif level >= 40:
        return "Diamond"

    elif level >= 30:
        return "Platinum"

    elif level >= 20:
        return "Gold"

    elif level >= 10:
        return "Silver"

    else:
        return "Bronze"
    
async def update_rank_role(member, rank_name):

    guild = member.guild

    rank_roles = [

        "Bronze",
        "Silver",
        "Gold",
        "Platinum",
        "Diamond",
        "Master"

    ]

    # 古いランクロール削除
    for role_name in rank_roles:

        role = discord.utils.get(
            guild.roles,
            name=role_name
        )

        if role and role in member.roles:

            await member.remove_roles(
                role
            )

    # 新しいランクロール取得
    new_role = discord.utils.get(
        guild.roles,
        name=rank_name
    )

    if new_role:

        await member.add_roles(
            new_role
        )

# =====================
# Ready
# =====================

@bot.event
async def on_ready():

    await bot.tree.sync()

    vc_xp.start()

    print(f"{bot.user} 起動")

VC_XP = 30

@tasks.loop(minutes=1)
async def vc_xp():

    for guild in bot.guilds:

        for vc in guild.voice_channels:

            for member in vc.members:

                if member.bot:

                    continue

                add_xp(

                    member.id,

                    VC_XP

                )

                print(

                    f"{member} "

                    f"+{VC_XP}XP "

                    f"(VC)"

                )

# =====================
# XP付与
# =====================

@bot.event
async def on_message(message):

    if message.author.bot:
        return

    user_id = message.author.id

    now = time.time()

    if user_id in cooldowns:

        passed = now - cooldowns[user_id]

        if passed < CHAT_COOLDOWN:

            await bot.process_commands(
                message
            )

            return

    cooldowns[user_id] = now

    gain = random.randint(
        5,
        15
    )

    add_xp(
        user_id,
        gain
    )

    xp = get_xp(
    user_id
    )

    level = calculate_level(
    xp
    )

    rank = get_rank_name(
    level
    )

    await update_rank_role(

    message.author,

    rank
    )

    total = get_xp(
        user_id
    )

    print(

        f"{message.author}"

        f" +{gain}XP "

        f"(合計 {total})"

    )

    await bot.process_commands(
        message
    )

# =====================
# /xp
# =====================

@bot.tree.command(
    name="xp",
    description="自分のXP確認"
)
async def xp(
    interaction: discord.Interaction
):

    xp = get_xp(
        interaction.user.id
    )

    level, current, needed = xp_progress(
        xp
    )

    rank = get_rank_name(
        level
    )

    await interaction.response.send_message(

        f"🏆 Rank: {rank}\n"

        f"📈 Level: {level}\n"

        f"⭐ XP: {current}/{needed}"

    )

bot.run(TOKEN)