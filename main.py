import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import os
from scraper import get_level  # your scraper.py must be in the same folder

# fake port
port = int(os.environ.get("PORT", 10000))
from flask import Flask
app = Flask(__name__)
@app.route("/")
def home():
    return "Bot is running"
app.run(host="0.0.0.0", port=port)

# ──────────────────────────────────────────────
# Config
# ──────────────────────────────────────────────
TOKEN = os.getenv("DISCORD_TOKEN")

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)


# ──────────────────────────────────────────────
# Embed builders
# ──────────────────────────────────────────────
def build_main_embed(level: dict) -> discord.Embed:
    diff_name, diff_icon = level["difficulty"]

    embed = discord.Embed(
        title=level["name"],
        url=level["link"]["gdb"],
        color=discord.Color.purple()
    )
    embed.set_author(name=level["publisher"])
    embed.set_thumbnail(url=diff_icon)

    if level.get("thumbnail"):
        embed.set_image(url=level["thumbnail"])

    # Pills: difficulty / feature / demon list
    pills = [diff_name]
    if level.get("feature"):
        pills.append(f"⭐ {level['feature']}")
    if level.get("demon_list"):
        dl_text, _ = level["demon_list"]
        pills.append(f"👹 Demon List {dl_text}")
    embed.add_field(name="Difficulty", value=" | ".join(pills), inline=False)

    if level.get("description"):
        embed.add_field(name="Description", value=level["description"], inline=False)

    # Stats: downloads, likes, stars/moons
    dl_text, _ = level["download"]
    like_text, _ = level["like"]
    embed.add_field(name="📥 Downloads", value=dl_text, inline=True)
    embed.add_field(name="👍 Likes", value=like_text, inline=True)

    if level.get("star"):
        mode, count, _ = level["star"]
        embed.add_field(
            name=f"{'🌙' if mode == 'moon' else '⭐'} {mode.capitalize()}s",
            value=count,
            inline=True
        )

    # Details: id, size, orbs
    embed.add_field(name="🆔 Level ID", value=f"#{level['level_id']}", inline=True)
    size_text, _ = level["size"]
    embed.add_field(name="💾 Size", value=size_text, inline=True)
    if level.get("orb"):
        orb_text, _ = level["orb"]
        embed.add_field(name="🔮 Mana Orbs", value=orb_text, inline=True)

    # Song
    song = level["song"]
    if len(song) == 2:
        # official soundtrack: (title, artist)
        title, artist = song
        embed.add_field(
            name="🎵 Soundtrack",
            value=f"**{title}**\n{artist}\n*In-Game OST*",
            inline=False
        )
    else:
        # newgrounds: (id, title, artist, size, url)
        song_id, title, artist, song_size, song_url = song
        embed.add_field(
            name="🎵 Soundtrack",
            value=f"**[{title}]({song_url})**\n{artist}\n{song_size} · NG #{song_id}",
            inline=False
        )

    embed.set_footer(text="Source: GDBrowser")
    return embed


def build_gddl_embed(level: dict) -> discord.Embed | None:
    gddl = level.get("gddl")
    if not gddl:
        return None

    embed = discord.Embed(
        title="GD Demon Ladder",
        url=level["link"]["gddl"],
        color=discord.Color.fuchsia()
    )

    rating = gddl["rating"]
    if isinstance(rating, tuple):
        rounded, precise = rating
        embed.add_field(name="Tier Rating", value=f"**{rounded}**\n(Precise: {precise})", inline=True)
    else:
        embed.add_field(name="Tier Rating", value=str(rating), inline=True)

    if gddl.get("enjoyment"):
        rounded, precise = gddl["enjoyment"]
        embed.add_field(name="Enjoyment", value=f"**{rounded}**\n(Precise: {precise})", inline=True)

    if gddl.get("showcase"):
        embed.add_field(name="Showcase", value=f"[▶ Watch on YouTube]({gddl['showcase']})", inline=False)

    return embed


def build_aredl_embed(level: dict) -> discord.Embed | None:
    if "aredl" not in level["link"]:
        return None

    embed = discord.Embed(
        title="Approximate Rated Extreme Demon List",
        url=level["link"]["aredl"],
        color=discord.Color.gold()
    )

    aredl = level.get("aredl")
    if not aredl:
        embed.add_field(name="Position", value="-", inline=True)
        embed.add_field(name="Points", value="-", inline=True)
        return embed

    embed.add_field(name="Position", value=f"#{aredl['position']}", inline=True)
    embed.add_field(name="Points", value=str(aredl["points"]), inline=True)

    if aredl.get("edel") is not None:
        edel_val = aredl["edel"]
        note = " *(Unreliable)*" if str(edel_val).endswith("*") else ""
        embed.add_field(name="EDEL Score", value=f"{edel_val}{note}", inline=True)

    if aredl.get("nlw"):
        embed.add_field(name="NLW Tier", value=str(aredl["nlw"]), inline=False)

    if aredl.get("tags"):
        embed.add_field(name="Tags", value=", ".join(aredl["tags"]), inline=False)

    verifier, video_url = aredl["verifications"]
    embed.add_field(name="Verified by", value=f"[{verifier}]({video_url})", inline=False)

    if aredl.get("description"):
        embed.add_field(name="Description", value=aredl["description"], inline=False)

    return embed


# ──────────────────────────────────────────────
# Bot events & commands
# ──────────────────────────────────────────────
@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"✅ Logged in as {bot.user}")


@bot.tree.command(name="level", description="Get info about a Geometry Dash level")
@app_commands.describe(level_id="The level ID to look up")
async def level_command(interaction: discord.Interaction, level_id: str):
    await interaction.response.defer()

    try:
        # scraper does blocking requests, run it off the event loop
        level = await asyncio.to_thread(get_level, level_id)
    except Exception as e:
        await interaction.followup.send(f"⚠️ Something went wrong while fetching that level: `{e}`")
        return

    if level is None:
        await interaction.followup.send(f"❌ Could not find a level with ID `{level_id}`.")
        return

    embeds = [build_main_embed(level)]

    gddl_embed = build_gddl_embed(level)
    if gddl_embed:
        embeds.append(gddl_embed)

    aredl_embed = build_aredl_embed(level)
    if aredl_embed:
        embeds.append(aredl_embed)

    await interaction.followup.send(embeds=embeds)


# ──────────────────────────────────────────────
# Run
# ──────────────────────────────────────────────
if __name__ == "__main__":
    bot.run(TOKEN)
