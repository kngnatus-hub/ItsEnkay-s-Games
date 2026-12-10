import json
import time
import urllib.request
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

USERNAME = "Natusalmind12"


def request_json(url, data=None):
    headers = {
        "User-Agent": "Natusalmind12-GamePortfolio/1.0"
    }

    if data is not None:
        headers["Content-Type"] = "application/json"

    request = urllib.request.Request(
        url,
        data=data,
        headers=headers
    )

    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception:
            if attempt == 2:
                raise
            time.sleep(2)


# Find Roblox user ID
user_data = request_json(
    "https://users.roblox.com/v1/usernames/users",
    json.dumps({
        "usernames": [USERNAME],
        "excludeBannedUsers": True
    }).encode("utf-8")
)

if not user_data.get("data"):
    raise RuntimeError("Roblox username was not found.")

user = user_data["data"][0]

if user["name"].lower() != USERNAME.lower():
    raise RuntimeError("Roblox returned a different username.")

user_id = user["id"]

print(f"Found Roblox user: {user['name']} ({user_id})")


# Get all public games
games = []
cursor = None

while True:
    params = {
        "accessFilter": "Public",
        "sortOrder": "Desc",
        "limit": 50
    }

    if cursor:
        params["cursor"] = cursor

    url = (
        f"https://games.roblox.com/v2/users/{user_id}/games?"
        + urllib.parse.urlencode(params)
    )

    result = request_json(url)
    games.extend(result.get("data", []))

    cursor = result.get("nextPageCursor")

    if not cursor:
        break

print(f"Found {len(games)} public games.")


# Get game thumbnails
game_ids = [str(game["id"]) for game in games]
thumbnails = {}

for start in range(0, len(game_ids), 50):
    batch = game_ids[start:start + 50]

    if not batch:
        continue

    params = {
        "universeIds": ",".join(batch),
        "size": "512x512",
        "format": "Png",
        "isCircular": "false"
    }

    url = (
        "https://thumbnails.roblox.com/v1/games/icons?"
        + urllib.parse.urlencode(params)
    )

    try:
        result = request_json(url)

        for item in result.get("data", []):
            thumbnails[item["targetId"]] = item.get("imageUrl")
    except Exception as error:
        print(f"Thumbnail request failed: {error}")


# Prepare website data
game_list = []

for game in games:
    game_id = game["id"]

    game_list.append({
        "id": game_id,
        "rootPlaceId": game.get("rootPlaceId"),
        "name": game.get("name", "Untitled Game"),
        "description": game.get("description", ""),
        "playing": game.get("playing", 0),
        "placeVisits": game.get("placeVisits", 0),
        "thumbnailUrl": thumbnails.get(game_id)
    })


# Save games.json
output = {
    "creator": USERNAME,
    "userId": user_id,
    "updatedAt": datetime.now(timezone.utc).isoformat(),
    "count": len(game_list),
    "games": game_list
}

Path("games.json").write_text(
    json.dumps(output, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("Successfully updated games.json!")
