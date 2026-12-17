"""Draw the animated "days since I joined AniList" image.

Usage: python profile-age/render.py OUT.png
Each digit sits on its own flip-clock card. The animation shows yesterday's
number, flips the changed digits over to today's, then holds while the red
ember in the split slowly pulses. Join date: AniList createdAt 1615107922.
"""
import datetime
import math
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import cards as F  # noqa: E402

JOINED = datetime.datetime.fromtimestamp(1615107922, datetime.timezone.utc).date()
W, H, MID, TOP, CH = F.W, F.H, F.MID, F.TOP, F.CH
FT = TOP + 24  # flap top, below the rings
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


def pulse(t):
    return 0.2 + 0.4 * (0.5 - 0.5 * math.cos(2 * math.pi * t))


frames, durs = [], []
for i in range(10):  # yesterday, ember breathing
    frames.append(strip([card(c, pulse(i / 10)) for c in old]))
    durs.append(120)
changed = [i for i in range(len(new)) if old[i] != new[i]]
STEPS = 9
for s in range(STEPS + 3 * (len(changed) - 1) + 1):  # flip right to left, staggered
    row = []
    for i in range(len(new)):
        if i not in changed:
            row.append(card(new[i], 0.4))
            continue
        p = (s - 3 * (len(changed) - 1 - changed.index(i))) / STEPS
        if p <= 0:
            row.append(card(old[i], 0.4))
        elif p >= 1:
            row.append(card(new[i], 0.4))
        else:
            row.append(flipframe(card(old[i], 0.4), card(new[i], 0.4), p))
    frames.append(strip(row))
    durs.append(45)
for i in range(24):  # today, slow pulse
    frames.append(strip([card(c, pulse(0.25 + i / 24)) for c in new]))
    durs.append(140)

frames[0].save(sys.argv[1], save_all=True, append_images=frames[1:], duration=durs, loop=0, disposal=0, blend=0)
print(f"{days} days, {len(frames)} frames -> {sys.argv[1]}")
