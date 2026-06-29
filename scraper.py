#%%
import requests
from bs4 import BeautifulSoup

def get_level(level_id):

    level = {
        "level_id": level_id
    }

    url = f"https://gdbrowser.com/{level_id}"
    page = requests.get(url)
    page = BeautifulSoup(page.content, "html.parser")
    page = page.find("body")

    name = page.find("h1", class_="pre")
    if name is None:
        return None

    level["name"] = name.text

    publisher = page.find("h2", id="authorName")
    level["publisher"] = publisher.text[3:]

    face = page.find("img", id="dFace")
    difficulty = page.find("h1", id="difficultytext")
    level["difficulty"] = difficulty.text, face.get("src").replace("..", "https://gdbrowser.com")


    feature = face.get("src").split("/")[-1]
    if set(feature.replace(".png?", "").split("-")) != set(difficulty.text.lower().split(" ")):
        feature = feature.split("-")[-1]
        feature = feature.split(".")[0]
        level["feature"] = feature.capitalize()

    demon_list = page.find("h1", class_="smaller inline demonList")
    if demon_list.text != "#[[DEMONLIST]]":
        demon_icon = page.find("img", class_="inline demonList")
        level["demon_list"] = demon_list.text, demon_icon.get("src").replace("..", "https://gdbrowser.com")

    download, like, size = page.find_all("h1", class_="valign inline smaller spaced")
    download_icon, like_icon, size_icon = page.find_all("img", class_="valign inline spaced")
    level["download"] = download.text, download_icon.get("src").replace("..", "https://gdbrowser.com")
    level["like"] = like.text, like_icon.get("src").replace("..", "https://gdbrowser.com")
    level["size"] = size.text, size_icon.get("src").replace("..", "https://gdbrowser.com")

    orb = page.find("h1", class_="valign inline smaller spaced orbs")
    if int(orb.text) > 0:
        orb_icon = page.find("img", class_="valign inline spaced orbs")
        level["orb"] = orb.text, orb_icon.get("src").replace("..", "https://gdbrowser.com")

    mode = "star"
    if size.text == "Plat":
        mode = "moon"
    star_count = page.find("h1", class_="smaller inline stars")
    if int(star_count.text) > 0:
            star_icon = page.find("img", id="starIcon")
            level["star"] = mode, star_count.text, star_icon.get("src").replace("..", "https://gdbrowser.com").replace("star", mode)

    description = page.find("div", class_="transparentBox center")
    description = description.find("p", class_="pre")
    if description.text != "(No description provided)":
        level["description"] = description.text

    song = page.find("h1", id="songname")
    song_artist = page.find("h2", class_="pre smaller")
    song_link = page.find("a", id="songURL")
    if "Level" not in song_link.get("href"):
        song_id, song_size = page.find("h1", id="songInfo").text.split(" ")[1:4:2]
        song_id = song_id.strip()
        level["song"] = song_id, song.text, song_artist.text, song_size, song_link.get("href")
    else:
        level["song"] = song.text, song_artist.text
    
    level["link"] = {
        "gdb": f"https://gdbrowser.com/{level_id}"
    }

    if "Demon" in level["difficulty"][0]:
        gddl = requests.get(f"https://gdladder.com/api/level/{level_id}")
        gddl = gddl.json()

        level["gddl"] = {}

        if gddl["Rating"] is not None:
            level["gddl"]["rating"] = int(round((gddl["Rating"]), 0)), round(gddl["Rating"], 2)
        elif gddl["DefaultRating"] is not None:
            level["gddl"]["rating"] = gddl["DefaultRating"]
        else:
            level["gddl"]["rating"] = "-", "-"
        
        if gddl["Enjoyment"] is not None:
            level["gddl"]["enjoyment"] = int(round((gddl["Enjoyment"]), 0)), round(gddl["Enjoyment"], 2)

        if gddl["Showcase"] is not None:
            level["gddl"]["showcase"] = f"https://www.youtube.com/watch?v={gddl["Showcase"]}"
        
        level["link"]["gddl"] = f"https://gdladder.com/level/{level_id}"

    if level["difficulty"][0] == "Extreme Demon":
        if level["size"][0] == "Plat":
            level["link"]["aredl"] = f"https://aredl.net/list/{level_id}?list=platformer"
            
        else:
            level["link"]["aredl"] = f"https://aredl.net/list/{level_id}"
                
            aredl = requests.get(f"https://api.aredl.net/api/aredl/levels/{level_id}")
            aredl = aredl.json()

            level["aredl"] = {
                "position": aredl["position"],
                "points": aredl["points"]/10
            }

            if aredl["description"] is not None:
                level["aredl"]["description"] = aredl["description"]

            if aredl["tags"] != []:
                level["aredl"]["tags"] = aredl["tags"]

            if aredl["edel_enjoyment"] is not None:
                if not aredl["is_edel_pending"]:
                    level["aredl"]["edel"] = round(aredl["edel_enjoyment"], 2)
                else:
                    level["aredl"]["edel"] = f"{round(aredl["edel_enjoyment"], 2)}*"
            
            if aredl["nlw_tier"] is not None:
                level["aredl"]["nlw"] = aredl["nlw_tier"]

            level["aredl"]["verifications"] = (
                aredl["verifications"][0]["submitted_by"]["global_name"],
                aredl["verifications"][0]["video_url"]
            )

    try:
        requests.get(f"https://levelthumbs.prevter.me/thumbnail/{level_id}").json()
    except:
        level["thumbnail"] = f"https://levelthumbs.prevter.me/thumbnail/{level_id}"
        
    return level