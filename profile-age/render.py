"""Render how many days the AniList profile has existed, in the divane digit theme.

Usage: python profile-age/render.py OUT.png [theme]
The join date is AniList createdAt 1615107922 (2021-03-07 UTC).
"""
import datetime
import sys

from PIL import Image

JOINED = datetime.datetime.fromtimestamp(1615107922, datetime.timezone.utc).date()

out = sys.argv[1]
theme = sys.argv[2] if len(sys.argv) > 2 else "divane"

days = (datetime.datetime.now(datetime.timezone.utc).date() - JOINED).days
tiles = [Image.open(f"assets/theme/{theme}/{d}.png").convert("RGBA") for d in str(days)]
img = Image.new("RGBA", (sum(t.width for t in tiles), max(t.height for t in tiles)))
x = 0
for t in tiles:
    img.paste(t, (x, img.height - t.height), t)
    x += t.width
img.save(out, optimize=True)
print(f"{days} days -> {out}")
