"""Draw the animated "days since I joined AniList" image.

Usage: python profile-age/render.py OUT.png
Each digit sits on its own flip-clock card. The animation shows yesterday's
number, flips the changed digits over to today's, while a pair of animated
eyes (eyes.gif) plays beside the caption and a soft gleam slides across the cards. Join date: AniList createdAt 1615107922.
"""
import datetime
import math
import os
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFont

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


CAPTION = "DAYS ON ANILIST"
CAP_DROP = 6  # px the text sits below the eyes' centre line
CAP_SIZE, CAP_SPACING, CAP_COLOUR = 34, 12, (150, 163, 182)
FONT = ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), "Cinzel.ttf"), CAP_SIZE)
FONT.set_variation_by_axes([500])


EYES_H, EYES_GAP = 66, 12
TICK = 40  # ms per frame; the eyes gif runs at 25 fps
EYES_TILT = -11.0          # degrees; turns the gif so both eyes are level
EYES_CENTRE = (394, 287)   # midpoint between the irises in the gif
EYES_MID = 0.5
_eyes_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eyes.gif")


def _load_eyes():
    """Frames of the eyes gif, black background removed, cropped and sized to the caption."""
    if not os.path.exists(_eyes_path):
        return []
    import numpy as np
    from PIL import ImageSequence
    raw = [f.convert("RGB") for f in ImageSequence.Iterator(Image.open(_eyes_path))]
    alphas = []
    for f in raw:
        a = np.asarray(f).astype(float)
        red = np.clip((a[..., 0] - np.maximum(a[..., 1], a[..., 2])) / 150, 0, 1)
        m = Image.fromarray((red * 255).astype("uint8"))
        # level the eyes: the two irises sit at about (259, 333) and (529, 241)
        alphas.append(m.rotate(EYES_TILT, resample=Image.BICUBIC, center=EYES_CENTRE))
    box = None
    for m in alphas:
        bb = m.point(lambda v: 255 if v > 20 else 0).getbbox()
        if bb:
            box = bb if box is None else (min(box[0], bb[0]), min(box[1], bb[1]), max(box[2], bb[2]), max(box[3], bb[3]))
    box = (box[0] - 8, box[1] - 8, box[2] + 8, box[3] + 8)
    global EYES_MID
    EYES_MID = (EYES_CENTRE[1] - box[1]) / (box[3] - box[1])  # iris line, as a fraction of the height
    out = []
    for m in alphas:
        e = Image.new("RGBA", m.size, (214, 20, 58, 255))
        e.putalpha(m)
        e = e.crop(box)
        out.append(e.resize((round(e.width * EYES_H / e.height), EYES_H), Image.LANCZOS))
    return out


EYES = _load_eyes()
EYES_W = EYES[0].width if EYES else 0


def caption(img, tick=None):
    """Caption text, with frame `tick` of the eyes gif just after it."""
    d = ImageDraw.Draw(img)
    widths = [d.textlength(ch, font=FONT) for ch in CAPTION]
    text_w = sum(widths) + CAP_SPACING * (len(CAPTION) - 1)
    total = text_w + (EYES_GAP + EYES_W if EYES else 0)
    x = (img.width - total) / 2
    y = H + CAP_SIZE // 2 + 4
    for ch, w in zip(CAPTION, widths):
        d.text((x, y + CAP_DROP), ch, font=FONT, fill=CAP_COLOUR, anchor="lm")
        x += w + CAP_SPACING
    if EYES and tick is not None:
        img.alpha_composite(EYES[tick % len(EYES)], (int(x - CAP_SPACING + EYES_GAP), int(y - EYES_H * EYES_MID)))


def strip(cards, tick=None):
    out = Image.new("RGBA", (len(cards) * W + (len(cards) - 1) * GAP, H + max(CAP_SIZE, EYES_H) + 6))
    for i, t in enumerate(cards):
        layer = Image.new("RGBA", out.size)
        layer.paste(t, (i * (W + GAP), 0))
        out = Image.alpha_composite(out, layer)
    caption(out, tick)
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
    cards_only = img.getchannel("A").point(lambda v: 255 if v > 250 else 0)
    ImageDraw.Draw(cards_only).rectangle((0, H, w, h), fill=0)
    mask = ImageChops.multiply(band, cards_only)
    light = Image.new("RGBA", (w, h), (220, 230, 245, 255))
    light.putalpha(mask)
    return Image.alpha_composite(img, light)


# One loop = one pass of the eyes gif (120 frames x 40 ms = 4.8 s), so both stay in step.
LOOP = len(EYES) or 120
FLIP_AT, STEPS = 15, 10            # yesterday for 0.6 s, then the flip
GLEAM_AT, GLEAM_N = 60, 16         # a soft gleam slides across the cards
changed = [i for i in range(len(new)) if old[i] != new[i]]
flip_len = STEPS + 3 * (len(changed) - 1)
cards_old = [card(c, 0) for c in old]
cards_new = [card(c, 0) for c in new]
frames, durs = [], []
for t in range(LOOP):
    s = t - FLIP_AT
    if s < 0:
        row = cards_old
    elif s <= flip_len:
        row = []
        for i in range(len(new)):
            if i not in changed:
                row.append(cards_new[i])
                continue
            p = (s - 3 * (len(changed) - 1 - changed.index(i))) / STEPS
            row.append(cards_old[i] if p <= 0 else cards_new[i] if p >= 1 else flipframe(cards_old[i], cards_new[i], p))
    else:
        row = cards_new
    img = strip(row, t)
    if GLEAM_AT < t < GLEAM_AT + GLEAM_N:
        img = sheen(img, (t - GLEAM_AT) / GLEAM_N)
    frames.append(img)
    durs.append(TICK)

frames[0].save(sys.argv[1], save_all=True, append_images=frames[1:], duration=durs, loop=0, disposal=0, blend=0)
print(f"{days} days, {len(frames)} frames -> {sys.argv[1]}")
