"""Draw the animated "days since I joined AniList" image.

Usage: python profile-age/render.py OUT.png
Each digit sits on its own flip-clock card. The animation shows yesterday's
number, flips the changed digits over to today's, then a soft gleam slides
across the cards before it loops. Join date: AniList createdAt 1615107922.
"""
import datetime
import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
import cards as F  # noqa: E402

JOINED = datetime.datetime.fromtimestamp(1615107922, datetime.timezone.utc).date()
W, H, MID, TOP, CH = F.W, F.H, F.MID, F.TOP, F.CH
FT = TOP  # flap top
XA, XB = F.X0, F.X0 + F.CW
GAP = -8

days = (datetime.datetime.now(datetime.timezone.utc).date() - JOINED).days
new = str(days)
old = str(days - 1).rjust(len(new), " ")


def strip(cards):
    out = Image.new("RGBA", (len(cards) * W + (len(cards) - 1) * GAP, H))
    for i, t in enumerate(cards):
        layer = Image.new("RGBA", out.size)
        layer.paste(t, (i * (W + GAP), 0))
        out = Image.alpha_composite(out, layer)
    return out


def region(im, y0, y1, x0=0, x1=W):
    return im.crop((x0, y0, x1, y1))


def shade(flap, alpha):
    dark = Image.new("RGBA", flap.size, (0, 0, 0, alpha))
    return Image.alpha_composite(flap, Image.composite(dark, Image.new("RGBA", flap.size), flap.getchannel("A")))


def flipframe(a, b, p):
    """Card a turning into card b, p from 0 to 1."""
    base = b.copy()
    base.paste(region(a, MID, H), (0, MID))
    base.paste(region(b, 0, MID), (0, 0))
    if p < 0.5:  # old top flap falls toward the split
        k = math.cos(p * math.pi)
        h = max(1, int((MID - FT) * k))
        flap = shade(region(a, FT, MID, XA, XB).resize((XB - XA, h)), int(150 * (1 - k)))
        base.alpha_composite(flap, (XA, MID - h))
    else:  # new bottom flap lands
        k = -math.cos(p * math.pi)
        h = max(1, int((TOP + CH - MID) * k))
        flap = shade(region(b, MID, TOP + CH, XA, XB).resize((XB - XA, h)), int(120 * (1 - k)))
        base.alpha_composite(flap, (XA, MID))
    return base


cache = {}


def card(ch, ember):
    key = (ch, round(ember, 2))
    if key not in cache:
        cache[key] = F.card(ch, ember) if ch != " " else Image.new("RGBA", (W, H))
    return cache[key]


def sheen(img, t):
    """A soft diagonal gleam crossing the cards; t from 0 to 1."""
    w, h = img.size
    band = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(band)
    x = int(-0.4 * w + t * 1.8 * w)
    for i in range(-70, 71):
        a = int(34 * (1 - abs(i) / 70) ** 2)
        d.line([(x + i, 0), (x + i - h * 0.6, h)], fill=a)
    mask = ImageChops.multiply(band, img.getchannel("A").point(lambda v: 255 if v > 250 else 0))
    light = Image.new("RGBA", (w, h), (220, 230, 245, 255))
    light.putalpha(mask)
    return Image.alpha_composite(img, light)


frames, durs = [], []
frames.append(strip([card(c, 0) for c in old]))  # yesterday
durs.append(900)
changed = [i for i in range(len(new)) if old[i] != new[i]]
STEPS = 9
for s in range(STEPS + 3 * (len(changed) - 1) + 1):  # flip right to left, staggered
    row = []
    for i in range(len(new)):
        if i not in changed:
            row.append(card(new[i], 0))
            continue
        p = (s - 3 * (len(changed) - 1 - changed.index(i))) / STEPS
        if p <= 0:
            row.append(card(old[i], 0))
        elif p >= 1:
            row.append(card(new[i], 0))
        else:
            row.append(flipframe(card(old[i], 0), card(new[i], 0), p))
    frames.append(strip(row))
    durs.append(45)
today = strip([card(c, 0) for c in new])
frames.append(today)
durs.append(1400)
N = 16
for i in range(1, N):  # a gleam slides across
    frames.append(sheen(today, i / N))
    durs.append(50)
frames.append(today)
durs.append(2200)

frames[0].save(sys.argv[1], save_all=True, append_images=frames[1:], duration=durs, loop=0, disposal=0, blend=0)
print(f"{days} days, {len(frames)} frames -> {sys.argv[1]}")
