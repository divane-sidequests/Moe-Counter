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
STEP = 120  # px between digit starts; tiles are 176 wide, so neighbours overlap a little


def tile(d):
    t = Image.open(f"assets/theme/{theme}/{d}.png").convert("RGBA")
    # square the alpha so the glow stays as soft as in the first version
    t.putalpha(t.getchannel("A").point(lambda a: a * a // 255))
    return t


tiles = [tile(d) for d in str(days)]
img = Image.new("RGBA", (STEP * (len(tiles) - 1) + tiles[-1].width, max(t.height for t in tiles)))
for i, t in enumerate(tiles):
    layer = Image.new("RGBA", img.size)
    layer.paste(t, (i * STEP, img.height - t.height))
    img = Image.alpha_composite(img, layer)
img.save(out, optimize=True)
print(f"{days} days -> {out}")
