"""Hand-pixelled art and layered geometry for the Murphy Stalker.

Every face is painted on a whole-pixel grid (three pixels to a model unit), with short
hue-shifted colour ramps, light from above and lit edges on raised trim, the same
language the armour and weapons use.  Painters work in model coordinates, so stripes
and seams run unbroken from one box to the next."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance
from scipy import ndimage

from models import C, P, slasher_claw

HERE = os.path.dirname(os.path.abspath(__file__))
PPU = 3  # pixels per model unit


class Face:
    """One face of one box: its pixel grid and where each pixel sits on the model."""

    def __init__(self, side, cube, ppu, rng):
        (x, y, z), (w, h, d) = cube.o, cube.s
        self.side, self.cube, self.rng = side, cube, rng
        fw, fh = {'front': (w, h), 'back': (w, h), 'left': (d, h), 'right': (d, h)}.get(side, (w, d))
        self.w, self.h = max(1, int(round(fw * ppu))), max(1, int(round(fh * ppu)))
        self.j, self.i = np.mgrid[0:self.h, 0:self.w]
        u, v = (self.i + 0.5) / self.w, (self.j + 0.5) / self.h
        one = np.ones_like(u)
        self.x, self.y, self.z = {
            'front': (x + u * w, y + h - v * h, one * z),
            'back': (x + w - u * w, y + h - v * h, one * (z + d)),
            'right': (one * x, y + h - v * h, z + d - u * d),
            'left': (one * (x + w), y + h - v * h, z + u * d),
            'top': (x + u * w, one * (y + h), z + d - v * d),
            'bottom': (x + u * w, one * y, z + v * d)}[side]
        self.wall = side not in ('top', 'bottom')


def contact_shadow(f):
    """Darken pixels tucked under or beside another box, so every layer reads as raised."""
    if f.cube.mat.get('fn') is skin and abs(float(f.cube.o[0]) + float(f.cube.s[0]) / 2) > 5:
        return np.ones((f.h, f.w))              # arms stay unbroken: no shadow lines where their boxes meet
    others = [c for c in getattr(f.cube, 'near', ()) if c is not f.cube and min(c.s) > 0.1]
    normal = {'front': (0, 0, -1), 'back': (0, 0, 1), 'right': (-1, 0, 0), 'left': (1, 0, 0),
              'top': (0, 1, 0), 'bottom': (0, -1, 0)}[f.side]
    across = (1, 0, 0) if f.side not in ('left', 'right') else (0, 0, 1)
    up = (0, 1, 0) if f.wall else (0, 0, 1)
    dark = np.zeros((f.h, f.w))
    for rise, slide, weight in ((0.0, 0.0, 0.2), (0.4, 0.0, 0.34), (0.85, 0.0, 0.16),
                                (-0.4, 0.0, 0.08), (0.0, 0.45, 0.11), (0.0, -0.45, 0.11)):
        p = [a + n * 0.14 + u * rise + t * slide for a, n, u, t in zip((f.x, f.y, f.z), normal, up, across)]
        inside = np.zeros((f.h, f.w), bool)
        for c in others:
            hit = True
            for axis in range(3):
                hit = hit & (p[axis] > c.o[axis]) & (p[axis] < c.o[axis] + c.s[axis])
            inside |= hit
        dark += inside * weight
    return 1.0 - 0.5 * np.clip(dark, 0, 0.85)


def pix(fn, ppu=PPU):
    return dict(kind='pix', colors=(), fn=fn, ppu=ppu)


def tone(colour, level):
    """Colours from a five-step ramp; level may be an array and may fall between steps."""
    from armor import ramp5  # late: armor itself imports the model painter
    tones = ramp5(colour)
    level = np.clip(level, 0, 4)
    lo = np.floor(level).astype(int)
    f = (level - lo)[..., None]
    return tones[lo] * (1 - f) + tones[np.minimum(lo + 1, 4)] * f


def lit(f, top=2.6, fall=1.0):
    """Light from above: bright head, shaded foot, a darker far edge."""
    level = top - fall * (f.j / max(1, f.h - 1))
    if f.side == 'top':
        level = level * 0 + top + 0.4
    if f.side == 'bottom':
        level = level * 0 + top - 1.3
    return np.round(level * 2) / 2


def speckle(f, amount):
    return f.rng.choice((-amount, 0.0, amount), (f.h, f.w), p=(0.24, 0.52, 0.24))


def rim(f, level, up=0.9, down=0.9):
    """A lit top lip and a shaded lower one, for anything that stands proud."""
    if f.h > 2:
        level[0] += up
        level[-1] -= down
    if f.w > 3:
        level[:, 0] += up / 3
        level[:, -1] -= down / 2
    return level


def rgba(rgb, alpha=None, glow=None):
    out = np.zeros(rgb.shape[:2] + (4,), np.float32)
    out[..., :3] = np.clip(rgb, 0, 255)
    out[..., 3] = 255 if alpha is None else alpha
    return out, glow


# ------------------------------------------------------------------ cloth, leather, skin, hair
# shades sampled from the artist's sheet, so the pixel version is as dark as the original
SKIN, HAIR, BEANIE, DENIM = '9c6848', '17100e', '17161b', '121216'
RED, BLACK, LEATHER, STEEL = '68141c', '141316', '3a281e', 'b8bcc8'


def knit_sweater(f):
    """Two-unit red and black hoops with rows of little V stitches."""
    band = np.floor((22.0 - f.y) / 2.0 + 1e-6).astype(int) % 2  # 0 red, 1 black
    level = 2.35 - 0.55 * np.clip((24 - f.y) / 12, 0, 1)
    across = f.i if f.side != 'top' else f.j
    stitch = (f.j + np.abs(across % 4 - 2)) % 3                      # rows of knitted chevrons
    level = level + np.where(stitch == 0, -0.45, np.where(stitch == 1, 0.35, 0.0)) + speckle(f, 0.2)
    level[(np.abs((22.0 - f.y) % 2.0) < 0.34) & f.wall] -= 0.75      # the seam where two hoops meet
    level[(np.abs((22.0 - f.y) % 2.0 - 0.5) < 0.17) & f.wall] += 0.35
    if f.side == 'front':
        for fold in (-3.2, 2.9):                                   # soft creases from the arms
            line = np.abs(f.x - (fold + (20 - f.y) * 0.16 * np.sign(fold))) < 0.18
            level[line & (f.y > 15) & (f.y < 21)] -= 0.9
            level[np.roll(line, 1, axis=1) & (f.y > 15) & (f.y < 21)] += 0.6
    if f.wall and f.side in ('front', 'back'):
        level = level + np.where(np.abs(f.x) > 3.9, -0.55, 0.0) + np.where(np.abs(f.x - 1.2) < 1.0, 0.25, 0.0)
        bunch = (f.y < 15) & (np.sin(f.x * 1.9 + f.y * 3.1) > 0.55)   # the knit gathering at the waist
        level = level - bunch * 0.6
    if f.side in ('left', 'right') and f.w > 3:
        level[:, f.w // 2] -= 0.6                                    # side seam
    out = np.where((band == 0)[..., None], tone(RED, level), tone(BLACK, level))
    return rgba(out)


def ribbing(colour, top=2.5):
    def fn(f):
        level = lit(f, top, 0.5)
        across = f.i if f.side != 'top' else f.i
        level = level + np.where(across % 2 == 0, 0.45, -0.45)
        return rgba(tone(colour, rim(f, level, 0.6, 0.8)))
    return pix(fn)


def stitches(f, level):
    """Even V stitches running down each rib."""
    stitch = (f.j + np.array((0, 1, 1, 0))[f.i % 4]) % 3
    return level + np.where(stitch == 0, -0.35, np.where(stitch == 1, 0.3, 0.0))


def beanie_knit(f):
    """Deep vertical ribs."""
    level = lit(f, 2.45, 0.6) + np.where(f.i % 4 == 0, -0.75, np.where(f.i % 4 == 2, 0.3, 0.0))
    return rgba(tone(BEANIE, stitches(f, level)))


def beanie_brim(f):
    """The folded brim: straight ribs only, so nothing runs at an angle."""
    level = lit(f, 2.65, 0.4) + np.where(f.i % 4 < 2, 0.3, -0.3)
    if f.wall and f.h > 3:
        level[1] -= 0.8                     # the turned-up fold
    return rgba(tone(BEANIE, rim(f, level, 0.8, 0.8)))


def denim(f):
    twill = np.where((f.i + f.j) % 3 == 0, 0.4, -0.15)
    level = lit(f, 2.55, 0.8) + twill + speckle(f, 0.3)
    if f.side == 'front':
        worn = ((np.abs(np.abs(f.x) - 2.1) < 1.0) & (np.abs(f.y - 8.2) < 1.5))   # faded thighs
        level = level + worn * np.where((f.i + 2 * f.j) % 3 != 0, 0.7, 0.2)
    if f.wall:
        for knee in (6.6, 3.4):                                      # creases behind knee and ankle
            level[np.abs(f.y - knee - 0.25 * np.sin(f.x * 2.3 + f.z)) < 0.18] -= 0.7
            level[np.abs(f.y - knee + 0.33 - 0.25 * np.sin(f.x * 2.3 + f.z)) < 0.18] += 0.55
    if f.side in ('left', 'right') and f.w > 4:
        level[:, f.w // 2] -= 0.8
        level[::2, f.w // 2 - 1] += 0.9                              # stitched outseam
    if f.side in ('front', 'back'):                                  # a shaded inside seam, lit beside it
        level = level - np.where(np.abs(f.x) < 0.7, 1.0, 0.0) + np.where(np.abs(np.abs(f.x) - 0.9) < 0.2, 0.5, 0.0)
    if f.side == 'front' and f.w > 6:                                # pocket mouths
        out = np.abs(f.x) > 0.6
        curve = np.abs(f.y - (10.0 + (np.abs(f.x) - 1.2) * 0.55)) < 0.18
        level[curve & out & (np.abs(f.x) < 3.9)] += 1.0
    return rgba(tone(DENIM, level))


def leather(colour=LEATHER, stitch=True):
    def fn(f):
        level = rim(f, lit(f, 2.4, 0.6) + speckle(f, 0.3), 1.0, 1.0)
        if stitch and f.wall and f.h > 3:
            level[1, 1::2] += 1.0
            level[-2, 1::2] += 0.8
        return rgba(tone(colour, level))
    return pix(fn)


def steel(f):
    level = rim(f, lit(f, 2.6, 0.9), 1.2, 1.0)
    level = level + np.where((f.i + f.j) % 5 == 0, 0.9, 0)
    return rgba(tone(STEEL, level))


def skin_base(f, top=2.45):
    level = lit(f, top, 0.45)
    if f.wall:  # one gradient down the whole limb, so stacked boxes do not band
        level = top - 0.55 * np.clip((24 - f.y) / 13, 0, 1)
    level = level + speckle(f, 0.22)
    if f.side in ('left', 'right'):
        level -= 0.15
    if f.wall and f.w > 8:  # rounded limbs: shaded edges, a highlight down the middle
        across = np.abs((f.i + 0.5) / f.w - 0.45)
        level = level + np.where(across < 0.14, 0.35, 0.0) - np.where(across > 0.38, 0.45, 0.0)
    return level


def skin(f):
    return rgba(tone(SKIN, skin_base(f)))


def curls(f):
    """Clumps of tight curls: a dark gap, a warm lit crescent above it."""
    level = np.full((f.h, f.w), 1.55) + speckle(f, 0.45)
    step = 3
    for gy in range(0, f.h + step, step):
        for gx in range(0, f.w + step, step):
            cx, cy = gx + int(f.rng.integers(-1, 2)), gy + int(f.rng.integers(-1, 2))
            for dx, dy, k in ((0, 0, 2.0), (1, 0, 1.2), (-1, 1, 0.9), (1, 1, -1.5), (0, 1, -1.0)):
                if 0 <= cx + dx < f.w and 0 <= cy + dy < f.h:
                    level[cy + dy, cx + dx] += k
    if f.side == 'bottom':
        level -= 1
    return rgba(tone(HAIR, level))


# ------------------------------------------------------------------ the face
# the artist's face, redrawn at four pixels to the unit with a short palette: more likeness than a
# hand grid can hold, still in square pixels
FACE_PPU = 4


def _portrait():
    if 'face' not in _SHEET:
        src = Image.open(os.path.join(HERE, 'sheets', 'night_stalker.png')).convert('RGB').crop((244, 76, 408, 275))
        src = _without_glasses(np.asarray(src))
        small = src.resize((8 * FACE_PPU, 9 * FACE_PPU), Image.LANCZOS)
        small = ImageEnhance.Contrast(ImageEnhance.Sharpness(small).enhance(1.7)).enhance(1.08)
        _SHEET['face'] = _tidy(np.array(small.quantize(40, dither=Image.Dither.NONE).convert('RGB'), np.float32))
    return _SHEET['face']


def _without_glasses(a):
    """Fill the painted frames with the skin beside them (crop pixels of the sheet)."""
    yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    ring = (yy >= 80) & (yy <= 140)
    for x0, x1 in ((8, 70), (100, 160)):                  # the two lenses, which keep the eyes
        ring &= ~((xx >= x0) & (xx <= x1) & (yy >= 93) & (yy <= 126))
    frame = ring & (a.astype(int).sum(axis=2) < 200) & ~((yy < 90) & ((xx < 70) | (xx > 100)))  # brows stay
    skin_px = ~ring | (a.astype(int).sum(axis=2) > 260)
    _, (iy, ix) = ndimage.distance_transform_edt(frame | ~skin_px, return_indices=True)
    out = a.copy()
    out[frame] = a[iy, ix][frame]
    return Image.fromarray(out)


def _keep_likeness(raw, a):
    """The middle of the face stays as drawn in the original art; only the sides take the clean-up."""
    out = a.copy()
    out[10:, 4:28] = raw[10:, 4:28]
    for col, share in ((4, 0.5), (27, 0.5), (5, 0.25), (26, 0.25)):     # ease into the clean sides
        skin_px = out[10:, col].sum(axis=1) > 230
        out[10:, col][skin_px] += (a[10:, col] - out[10:, col])[skin_px] * share
    tan = np.median(raw[10:12, 8:24].reshape(-1, 3), axis=0)
    nose = out[16:24, 10:22]                                            # black creases become soft shade
    dark = nose.sum(axis=2) < 210
    nose[dark] = (tan * np.random.default_rng(3).choice((0.78, 0.86, 0.94), dark.shape)[..., None])[dark]
    nose[6][dark[6]] = tan * 0.62                                       # nostrils
    # brows: the arched shape, filled with no skin slivers but two shades of hair
    rng = np.random.default_rng(5)
    for row, first, last in ((12, 6, 10), (13, 4, 11), (14, 3, 12)):
        for x in range(first, last + 1):
            for col in (x, 31 - x):
                out[row, col] = np.array((24, 16, 14)) * rng.choice((0.7, 1.0, 1.7), p=(0.3, 0.45, 0.25))
    return out


def _tidy(a):
    """Hand touch-ups on the 32x36 face: clean edges and eye corners."""
    raw = a.copy()
    a[10:, 0], a[10:, -1] = a[10:, 2], a[10:, -3]           # hair from the sheet left a black strip
    a[10:, 1], a[10:, -2] = a[10:, 2], a[10:, -3]
    skin_px = np.median(a[10:12, 8:24].reshape(-1, 3), axis=0)
    dark = a.sum(axis=2) < 210                              # creases left by the painted frames
    dark[:, :10] = dark[:, 22:] = False
    dark[:16] = dark[24:] = False                          # through the nostril dots
    a[dark] = (skin_px * 0.86)
    grain = np.random.default_rng(7).choice((0.95, 1.0, 1.05), (36, 32))[..., None]
    for cols in (slice(0, 3), slice(29, 32)):              # plain skin down both edges, brow to cheek
        a[11:24, cols] = (skin_px * 0.94 * grain)[11:24, cols]
    bridge = a[16:20, 13:19]                                            # stray pixels on the nose
    bridge[bridge.sum(axis=2) < 300] = skin_px * 0.92
    return _keep_likeness(raw, _weather(a))


def lower_skin(y, rng):
    """Skin tone levels below the glasses; y is the model height of each pixel."""
    return 2.3 - 0.5 * np.clip((30.67 - y) / 7, 0, 1) + rng.choice((-0.2, 0.0, 0.2), y.shape, p=(0.24, 0.52, 0.24))


def _weather(a):
    """Temple shading above, and a lower face that runs smoothly into the profile."""
    rng = np.random.default_rng(11)
    rows, cols = np.mgrid[0:36, 0:32]
    edge = np.minimum(cols, 31 - cols)                                   # 0 at either side
    shade = np.select([edge == 0, edge == 1, edge == 2], [0.82, 0.9, 0.96], 1.0)
    shade = shade * np.where((rows >= 11) & (rows < 16), 0.92, 1.0)      # temple, under the brim
    shade = shade * rng.choice((0.97, 1.0, 1.03), (36, 32))
    where = (edge < 7) & (rows >= 11) & (rows < 22) & (a.sum(axis=2) > 230)   # skin only, upper face
    a[where] *= shade[where][:, None]
    # lower face: the same calm skin as the side of the head, moustache and beard untouched
    jaw = (rows >= 22) & (a.sum(axis=2) > 230)
    calm = tone(SKIN, lower_skin(33 - (rows + 0.5) / FACE_PPU, rng))[..., :3]
    weight = np.where(edge < 6, 1.0, 0.7)
    a[jaw] += (calm - a)[jaw] * weight[jaw][:, None]
    hair = np.array((24, 16, 14), np.float32)
    # brow tails: stray hairs that thin out and drop a little instead of stopping dead
    for row, col, amount in ((12, 2, 0.6), (13, 2, 0.9), (13, 1, 0.55), (14, 2, 0.75), (14, 1, 0.7), (14, 0, 0.3),
                             (15, 2, 0.35), (15, 1, 0.5), (15, 0, 0.45), (16, 0, 0.25)):
        for c in (col, 31 - col):
            a[row, c] += (hair - a[row, c]) * amount
    return np.clip(a, 0, 255)


def face(f):
    img = _portrait()
    cols = np.clip(((f.x + 4) * FACE_PPU).astype(int), 0, img.shape[1] - 1)
    rows = np.clip(((33 - f.y) * FACE_PPU).astype(int), 0, img.shape[0] - 1)
    out = img[rows, cols].copy()
    if f.side == 'top':
        out *= 1.08
    elif f.side in ('left', 'right', 'bottom'):
        out *= 0.86
    return rgba(out)


def side_head(f):
    """A profile: temple, cheek and clean jaw in skin, curls from the ear back."""
    if f.side not in ('left', 'right'):
        return curls(f)
    hair = curls(f)[0][..., :3]
    level = 2.3 - 0.5 * np.clip((30.67 - f.y) / 7, 0, 1) + speckle(f, 0.25)
    bone = 27.0 - np.clip(f.z + 4, 0, 4) * 0.18                                  # soft cheekbone and hollow
    level = level + np.where(np.abs(f.y - bone) < 0.3, 0.4, 0.0) - np.where(np.abs(f.y - bone + 1.1) < 0.5, 0.35, 0.0)
    level = np.where(f.y < 27.5, lower_skin(f.y, f.rng), level)
    out = tone(SKIN, level)
    # thick through the temple, dropping further the nearer it gets to the ear
    hairline = f.y > 29.7 - np.clip(f.z + 3.2, 0, 3.2) * 0.34 - 0.25 * np.sin(f.z * 3.4)
    behind = f.z > np.where(f.y < 26.2, 1.2, 0.2 + 0.35 * np.sin(f.y * 2.7))     # straight below the ear
    covered = hairline | behind
    out[covered] = hair[covered]
    return rgba(out)


def ear(f):
    level = skin_base(f, 2.5)
    if f.side in ('left', 'right') and f.w > 3 and f.h > 4:
        u = f.i if f.side == 'left' else f.w - 1 - f.i      # 0 at the face end
        level[0] += 0.6                                      # lit rim
        level[(u == f.w - 3) & (f.j > 1) & (f.j < f.h - 3)] -= 1.2   # the curl of the ear
        level[(f.j == 2) & (u < f.w - 3) & (u > 1)] -= 1.0
        level[(f.j == f.h - 4) & (u == f.w - 4)] -= 1.0
        level[-2:] += 0.3                                    # lobe
    return rgba(tone(SKIN, level))


# ------------------------------------------------------------------ lettering and emblems
FONT = {'a': ('...', '.##', '#.#', '#.#', '.##'), 'd': ('..#', '.##', '#.#', '#.#', '.##'),
        'i': ('#', '.', '#', '#', '#'), 's': ('...', '.##', '##.', '.##', '##.'),
        'C': ('.##', '#..', '#..', '#..', '.##'), 'O': ('.#.', '#.#', '#.#', '#.#', '.#.'),
        'V': ('#.#', '#.#', '#.#', '#.#', '.#.'), 'E': ('###', '#..', '##.', '#..', '###'),
        'N': ('#..#', '##.#', '#.##', '#..#', '#..#'), 'A': ('.#.', '#.#', '###', '#.#', '#.#'),
        'T': ('###', '.#.', '.#.', '.#.', '.#.')}


def word(text):
    rows = [''] * 5
    for ch in text:
        for r in range(5):
            rows[r] += FONT[ch][r] + '.'
    return np.array([[c == '#' for c in row[:-1]] for row in rows])


def stamp(mask, art, top, left):
    h, w = art.shape
    for j in range(h):
        for i in range(w):
            if art[j, i] and 0 <= top + j < mask.shape[0] and 0 <= left + i < mask.shape[1]:
                mask[top + j, left + i] = True


def covenant(f):
    """Gold lettering with the small flame burning through the E."""
    out = np.zeros((f.h, f.w, 3), np.float32)
    text = word('COVENANT')
    letters = np.zeros((f.h, f.w), bool)
    left, top = (f.w - text.shape[1]) // 2, (f.h - 5) // 2
    stamp(letters, text, top, left)
    e_at = left + word('COV').shape[1] + 1
    flame = ('...y...', '...yy..', '..yo...', '..yooy.', '.yorroy', '.orrrro', 'yorrrro', 'oorrrro', 'yorrrro',
             '.oorroo', '..oooo.', '...rr..')  # bright tongue round a deep red heart, where the E sits
    alpha = np.zeros((f.h, f.w), np.float32)
    glow = np.zeros((f.h, f.w, 4), np.float32)
    colours = {'r': (138, 28, 18), 'o': (236, 110, 28), 'y': (255, 180, 52), 'w': (255, 238, 170)}
    for j, row in enumerate(flame):
        for i, ch in enumerate(row):
            y, x = j + (f.h - len(flame)) // 2, e_at - 2 + i
            if ch != '.' and 0 <= y < f.h and 0 <= x < f.w:
                out[y, x], alpha[y, x] = colours[ch], 255
                glow[y, x] = colours[ch] + (255,)
    shadow = np.roll(letters, 1, axis=0) & ~letters
    shadow &= alpha == 0  # the letters' shadow never cuts into the flame
    out[shadow], alpha[shadow] = (14, 10, 12), 255
    e_only = np.zeros_like(letters)
    stamp(e_only, word('E'), top, e_at)
    gold = np.where((np.arange(f.h) <= top + 1)[:, None, None], (238, 204, 128), (184, 138, 70))
    out[letters] = np.broadcast_to(gold, out.shape)[letters]
    alpha[letters] = 255
    glow[letters] = 0
    out[e_only] = (255, 240, 198)  # pale E against the red heart of the flame
    return rgba(out, alpha, glow)


def brand(f):
    """Three rising bars over the word, as on the front of the hat."""
    mask = np.zeros((f.h, f.w), bool)
    text = word('adidas')
    stamp(mask, text, f.h - 6, (f.w - text.shape[1]) // 2)
    mid = f.w // 2
    for k, height in enumerate((2, 4, 6)):  # solid slanted bars, a pixel apart
        for r in range(height):
            y = f.h - 7 - r
            x = mid - 7 + k * 4 + (r + 1) // 2
            if y >= 0:
                mask[y, max(0, x):x + 3] = True
    out = np.zeros((f.h, f.w, 3), np.float32) + (170, 168, 178)                # faded print, not stark white
    return rgba(out, np.where(mask, 255.0, 0.0))


# ------------------------------------------------------------------ tattoos, lifted from the artist's sheet
_SHEET = {}


TATTOO_PPU = 12                     # the printed designs use every texel; skin and cloth keep their own grain


def _spline(pts, n=14):
    """A smooth run of points through pts (Catmull-Rom)."""
    p = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, c, d = (np.array(v, float) for v in p[i - 1:i + 3])
        for t in np.linspace(0, 1, n):
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                                    + (3 * b - a - 3 * c + d) * t ** 3)))
    return out


def _strokes(size, strokes):
    """Pen strokes that swell through the middle and taper off at both ends."""
    im = Image.new('L', size, 0)
    d = ImageDraw.Draw(im)
    for width, pts in strokes:
        line = _spline(pts if len(pts) > 2 else [pts[0], tuple((a + b) / 2 for a, b in zip(*pts)), pts[1]], 40)
        for n, (x, y) in enumerate(line):
            r = width * (0.22 + 0.34 * np.sin(np.pi * n / (len(line) - 1)) ** 0.6)
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    return im


def _emblem(side):
    """The ringed eye with hooked barbs, as printed on the sleeves: a different throw of barbs per arm."""
    if side == 'right':
        cx, cy = 208, 192
        barbs = ((-165, 195, 30), (-112, 140, -24), (-40, 178, 28), (14, 135, -20), (55, 190, 30), (135, 165, -28))
    else:
        cx, cy = 190, 208
        barbs = ((-142, 145, -26), (-70, 192, 30), (-12, 160, -22), (42, 125, 24), (108, 195, -30), (170, 175, 26))
    strokes = []
    for deg, length, bend in barbs:
        t = np.radians(deg)
        u, n = np.array((np.cos(t), np.sin(t))), np.array((-np.sin(t), np.cos(t)))
        c = np.array((cx, cy), float)
        root, mid, tip = c + u * 66, c + u * (66 + length) / 2 + n * bend, c + u * length
        strokes.append((34, [tuple(root), tuple(mid), tuple(tip)]))
        strokes.append((18, [tuple(mid), tuple(mid + u * 6 - n * bend * 1.5)]))        # the hook
    im = _strokes((400, 400), strokes)
    d = ImageDraw.Draw(im)
    d.ellipse([cx - 80, cy - 80, cx + 80, cy + 80], outline=255, width=24)
    d.ellipse([cx - 27, cy - 27, cx + 27, cy + 27], fill=255)
    return im


def _wing_script():
    """Forearm piece traced from the reference: a wing over a run of flowing letters and a tail."""
    w = [(19, [(225, 260), (232, 150), (300, 92), (445, 48)]), (17, [(445, 48), (428, 130), (370, 215), (290, 268), (238, 252)]),
         (13, [(258, 148), (330, 130), (418, 72)]), (13, [(262, 188), (340, 170), (422, 108)]), (13, [(270, 224), (325, 214), (385, 168)]),
         (15, [(232, 290), (210, 330), (250, 345), (262, 305)]),
         (21, [(215, 330), (300, 395), (330, 440)]), (19, [(245, 300), (318, 385), (322, 470), (300, 560)]),
         (17, [(190, 420), (262, 452), (300, 520)]), (19, [(172, 480), (150, 560), (232, 548), (250, 478)]),
         (17, [(160, 540), (262, 600), (290, 560)]), (19, [(130, 610), (118, 668), (215, 660), (228, 590)]),
         (15, [(240, 612), (298, 640), (262, 700)]),
         (24, [(175, 690), (78, 700), (60, 790), (130, 835), (175, 775), (105, 735)]),
         (24, [(190, 700), (282, 706), (292, 790), (222, 818), (195, 760), (248, 746)]),
         (17, [(120, 830), (170, 872), (230, 880), (282, 925)]), (15, [(172, 840), (152, 900), (160, 968)])]
    return _strokes((480, 1000), w)


def _letter_script():
    """The second piece: a big looped capital and the lettering that climbs away from it."""
    w = [(32, [(572, 250), (640, 196), (705, 250), (702, 390), (640, 500), (565, 520), (548, 470), (600, 452)]),
         (32, [(580, 232), (622, 330), (612, 430), (575, 515)]), (18, [(566, 262), (548, 300), (566, 346), (602, 330)]),
         (18, [(505, 420), (545, 470), (512, 545), (500, 600)]),
         (22, [(702, 280), (748, 236), (736, 204), (708, 232), (722, 284), (765, 270)]),
         (26, [(790, 40), (772, 120), (778, 205), (815, 222)]), (17, [(740, 112), (810, 92), (878, 70)]),
         (22, [(815, 222), (828, 150), (866, 122), (892, 140)]), (20, [(866, 130), (882, 190), (930, 160), (922, 100), (940, 40)])]
    im = _strokes((1000, 700), w).rotate(50, Image.BICUBIC, expand=True)    # stand the line of text up
    return im.crop(im.point(lambda v: 255 if v > 90 else 0).getbbox())


SLEEVE = 'c8997a'                      # light tan, a step paler than the skin


def bare(f):
    return tone(SKIN, skin_base(f))


def sleeve_cloth(f):
    """Thin tan jersey: fine grain, a few slanting folds, shaded toward the hem."""
    across = f.x if f.side in ('front', 'back') else f.z
    level = lit(f, 2.7, 0.7) + speckle(f, 0.22)
    if f.wall:
        fold = np.sin((across * 1.1 + f.y * 2.0) * 1.7)
        level = level + np.where(fold > 0.82, 0.45, 0.0) - np.where(fold < -0.86, 0.5, 0.0)
    return tone(SLEEVE, rim(f, level, 0.35, 0.6))


def decal(mask, u0, u1, y0, y1, ground=bare):
    """A surface with a drawing on it: across the face from u0 to u1, up the model from y0 to y1."""
    def fn(f):
        coarse = Face(f.side, f.cube, 4, f.rng)      # skin and cloth look just as they do without the drawing
        base = ground(coarse)
        rows = (np.arange(f.h) * coarse.h) // f.h
        cols = (np.arange(f.w) * coarse.w) // f.w
        out = base[rows][:, cols]
        arr = np.asarray(mask, np.float32) / 255
        k = max(1, int(arr.shape[0] / ((y1 - y0) * TATTOO_PPU)))
        soft = ndimage.uniform_filter(arr, k)        # average over each pixel, so edges come out smooth
        mx = (((f.i + 0.5) / f.w - u0) / (u1 - u0) * arr.shape[1]).astype(int)
        my = ((y1 - f.y) / (y1 - y0) * arr.shape[0]).astype(int)
        inside = (mx >= 0) & (mx < arr.shape[1]) & (my >= 0) & (my < arr.shape[0])
        amount = np.where(inside, soft[np.clip(my, 0, arr.shape[0] - 1), np.clip(mx, 0, arr.shape[1] - 1)], 0.0)
        alpha = np.clip((amount - 0.08) / 0.6, 0, 1)[..., None] * 0.94
        out = out * (1 - alpha) + np.array((44, 30, 34), np.float32) * alpha
        return rgba(out)
    return pix(fn, ppu=TATTOO_PPU)


def inked(box, span=(11.0, 24.0)):
    """Skin with the sheet's tattoo redrawn pixel by pixel; box covers the arm from span top to bottom."""
    def fn(f):
        if 'img' not in _SHEET:
            _SHEET['img'] = Image.open(os.path.join(HERE, 'sheets', 'night_stalker.png')).convert('L')
        out = tone(SKIN, skin_base(f))
        if not f.wall:
            return rgba(out)
        x0, y0, x1, y1 = box
        lo, hi = span
        (_, cy, _), (_, ch, _) = f.cube.o, f.cube.s
        top = y0 + (hi - (cy + ch)) / (hi - lo) * (y1 - y0)
        bot = y0 + (hi - cy) / (hi - lo) * (y1 - y0)
        part = _SHEET['img'].crop((x0 + 4, int(top), x1 - 4, int(round(bot))))
        dark = part.point(lambda v: 255 if v < 88 else 0).resize((f.w, f.h), Image.BOX)
        amount = np.array(dark, np.float32) / 255
        row_y = top + (np.arange(f.h) + 0.5) / f.h * (bot - top)          # sheet height of each row
        joint = (row_y > 458) & (row_y < 508) & ((amount > 0.22).mean(axis=1) > 0.6)
        amount[joint] = 0                                      # the sheet's elbow outline is not a tattoo
        ink = np.array((62, 44, 48), np.float32)
        out[amount > 0.5] = ink
        soft = (amount > 0.22) & (amount <= 0.5)
        out[soft] = out[soft] * 0.55 + ink * 0.45
        return rgba(out)
    return pix(fn, ppu=4)


# ------------------------------------------------------------------ the model
def stalker():
    knit, jeans, flesh, hair = pix(knit_sweater), pix(denim), pix(skin), pix(curls)
    steel_m, hide = pix(steel), leather()
    black = leather('26242e', stitch=False)
    white = leather('d4d6de', stitch=False)
    cushion = leather('55506a', stitch=False)

    # head: face, ears, nose, glasses, curls and the beanie
    head_c = [C(-4, 24, -4, 8, 9, 7, hair, front=pix(face, FACE_PPU), bottom=flesh,
                left=pix(side_head, FACE_PPU), right=pix(side_head, FACE_PPU))]
    head_c += [C(sx, 26.0, -0.8, 0.75, 2.5, 1.5, pix(ear, FACE_PPU)) for sx in (-4.65, 3.9)]
    frame, edge = leather('17161c', stitch=False), -4.3
    head_c.append(C(-4.2, 28.9, edge, 8.4, 0.45, 0.35, frame))
    for x0 in (-4.2, 0.3):
        head_c += [C(x0, 26.85, edge, 3.9, 0.45, 0.35, frame),
                   C(x0, 27.2, edge + 0.02, 0.45, 1.85, 0.33, frame), C(x0 + 3.45, 27.2, edge + 0.02, 0.45, 1.85, 0.33, frame)]
    head_c += [C(-0.3, 28.35, edge + 0.02, 0.6, 0.7, 0.33, frame),
               C(-4.4, 28.45, -4.29, 0.48, 0.55, 3.69, frame), C(3.92, 28.45, -4.29, 0.48, 0.55, 3.69, frame)]
    head_c += [C(-5, 26, 0.6, 1, 4.7, 2.7, hair), C(4, 26, 0.6, 1, 4.7, 2.7, hair),
               C(-4.67, 28.67, -0.8, 0.67, 2, 1.67, hair), C(4.0, 28.67, -0.8, 0.67, 2, 1.67, hair),  # over the ears
               C(-3.6, 24.7, 3, 7.2, 6, 0.8, hair), C(-4.45, 25.8, 2.9, 8.9, 3.9, 0.75, hair)]
    head_c += [C(x, 23.3, 2.5, 1.67, 1.7, 1.2, hair) for x in (-2.55, 0.88)]   # nape curls over the collar
    for x, y, z, w, h, d in ((4.0, 29.67, -4.0, 0.45, 1.0, 1.0), (4.0, 29.0, -3.0, 0.6, 1.0, 1.0),
                             (4.0, 29.67, -2.67, 0.95, 1.0, 1.0), (4.0, 28.85, -2.0, 0.75, 1.0, 1.0),
                             (4.0, 29.33, -1.67, 1.1, 1.0, 1.0), (4.0, 28.85, -0.9, 1.25, 1.0, 1.0)):
        head_c += [C(x, y, z, w, h, d, hair), C(-x - w, y, z, w, h, d, hair)]   # temple curls
    # filler curls standing off the temples and above the ears
    for x, y, z, w, h, d in ((4.0, 29.67, -3.33, 0.67, 1.0, 1.33), (4.0, 29.33, -2.33, 0.85, 1.67, 1.33),
                             (4.0, 28.9, -1.33, 1.0, 2.0, 1.33), (4.0, 28.67, -0.33, 1.15, 2.33, 2.0),
                             (4.3, 28.33, 0.67, 1.0, 2.0, 1.33), (4.45, 30.0, -1.67, 0.67, 0.67, 0.67),
                             (4.6, 29.33, 0.0, 0.67, 1.0, 1.0)):
        z -= 0.5
        head_c += [C(x, y, z, w, h, d, hair), C(-x - w, y, z, w, h, d, hair)]
    for i, (x, y, z) in enumerate(((-5.9, 27.6, 1.4), (-5.6, 25.6, 1.8), (-5.8, 26.4, 2.8), (4.2, 27.9, 1.6),
                                   (4.0, 25.4, 1.6), (4.1, 26.6, 2.6), (-5.2, 24.4, 2.6), (3.4, 24.2, 3.0),
                                   (-3.6, 23.9, 3.9), (-0.9, 23.6, 4.2), (1.9, 24.0, 3.9), (-4.9, 29.0, 1.2),
                                   (3.2, 29.0, 1.2), (-2.6, 27.4, 4.3), (0.9, 27.8, 4.4))):
        s = 1.6
        z = z - 1.3 if z > 3.5 else z - 0.9
        head_c.append(C(x, y, z, s, s, s, hair))
    head_c += [C(-4.67, 30.67, -4.67, 9.34, 2, 8.67, pix(beanie_brim)),
               C(-4.5, 32.67, -4.5, 9, 2.33, 8.33, pix(beanie_knit)),
               C(-3.67, 35, -3.67, 7.34, 1.33, 6.67, pix(beanie_knit)),
               C(-2.33, 36.33, -2.33, 4.67, 0.67, 4.0, pix(beanie_knit))]
    # a cloud of single curls breaking up the flat sides and back of the hair
    for i in range(30):
        a = i * 2.39996
        u, v = np.cos(a), ((i * 0.618) % 1)
        s = 1.0
        if i % 2:
            x, z = (-5.3 if i % 4 == 1 else 4.3), 0.5 + (u + 1) * 1.3
        else:
            x, z = -4.6 + (u + 1) * 4.2, 3.5
        head_c.append(C(round(x * 2) / 2, round((24.3 + v * 5.6) * 2) / 2, round(z * 2) / 2, s, s, s, hair))
    # ribs knitted proud of the hat
    for c in head_c:                             # no curls bulging forward under the ears
        (bx, by, bz), (bw, bh, bd) = c.o, c.s
        if (bx < -4.01 or bx + bw > 4.01) and by < 26.2 and bz < 1.2 < bz + bd:
            c.o, c.s = (bx, by, 1.2), (bw, bh, bz + bd - 1.2)
    # more curls in front of each ear: the same chunky cubes as the rest of the hair
    for x, y, z, side in ((4.0, 27.45, -2.45, 0.9), (4.0, 27.55, -1.6, 1.0), (4.0, 26.65, -2.0, 0.85),
                          (4.0, 26.55, -1.3, 0.95), (4.0, 27.0, -0.95, 0.8), (4.0, 25.85, -1.65, 0.75)):
        w = 0.45 + 0.25 * (side - 0.75) * 4 * 0.5
        head_c += [C(x, y, z, w, side, side, hair), C(-x - w, y, z, w, side, side, hair)]
    # one full mass under the back curls, so no notch or gap shows between them
    head_c += [C(-3.3, 25.0, 3.0, 6.6, 5.5, 1.45, hair), C(-4.1, 26.0, 2.9, 8.2, 3.5, 1.1, hair),
               C(-2.6, 24.2, 2.9, 5.2, 0.9, 1.1, hair)]
    head_c += [C(x, 25.9, 2.2, 0.8, 4.0, 1.35, hair) for x in (-4.8, 4.0)]
    # the back swells out in rounded steps through the middle; the sides and front are untouched
    head_c += [C(-3.0, 25.6, 4.1, 6.0, 4.0, 0.65, hair), C(-2.1, 26.2, 4.55, 4.2, 2.8, 0.4, hair)]
    for x, y, z in ((-3.9, 27.9, 4.1), (-3.2, 25.6, 4.4), (-2.4, 28.7, 4.5), (-2.1, 26.9, 5.0),
                    (-1.1, 24.8, 4.0), (-0.3, 26.0, 5.1), (-0.7, 28.1, 5.0), (0.9, 27.2, 5.2),
                    (1.4, 25.2, 4.3), (2.1, 28.2, 4.5), (2.4, 26.3, 4.8), (-1.6, 29.3, 3.9)):
        size = 1.25
        tuck = 0.45 + 0.35 * max(abs(x + size * 0.5) - 1.8, 0.0)      # further in toward the corners
        head_c.append(C(x * 0.93, y, z - tuck, size, size, 1.0, hair))
    # round the back line in profile: slice the hair and cap each slice by its height
    sliced = []
    for c in head_c:
        (bx, by, bz), (bw, bh, bd) = c.o, c.s
        if c.mat != hair or bz + bd <= 3.0:
            sliced.append(c)
            continue
        curve = lambda y: float(np.interp(y, (24.2, 24.9, 25.8, 26.8, 27.8, 28.8, 29.7, 30.6),
                                          (3.3, 3.95, 4.5, 4.85, 4.85, 4.55, 4.05, 3.6)))
        if max(bw, bh) <= 2.0:
            sliced.append(C(bx, by, min(bz, curve(by + bh * 0.5) - bd), bw, bh, bd, c.mat))
            continue
        n = max(1, int(np.ceil(bh / 1.1 - 1e-6)))
        for i in range(n):
            y, h = by + bh * i / n, bh / n
            cap = curve(y + h * 0.5)
            end = min(bz + bd, cap)
            start = min(bz, end - min(bd, 0.5))
            sliced.append(C(bx, y, start, bw, h, end - start, c.mat))
    head_c = sliced
    head_p = P('head', (0, 24, 0), head_c)

    # torso: sweater, collar, hem, armholes, lettering, belt
    body = [C(-5, 18, -2.5, 10, 6, 5, knit), C(-4.5, 13, -2.25, 9, 5, 4.5, knit),
            C(-2.67, 23.33, -3, 5.34, 1.0, 1, ribbing(RED)), C(-2.67, 23.33, 2, 5.34, 1.0, 1, ribbing(RED)),
            C(-3.33, 23.67, -2.3, 1, 0.67, 4.6, ribbing(RED)), C(2.33, 23.67, -2.3, 1, 0.67, 4.6, ribbing(RED)),
            C(-1.67, 23.9, -1.6, 3.34, 0.8, 3.2, flesh),
            C(-4.5, 12.9, -2.3, 9, 1.1, 4.6, ribbing(BLACK, 2.3)),
            C(-4.45, 11.6, -2.25, 8.9, 1.1, 4.5, jeans),                  # waistband, so no slit shows under the belt
            C(-4.6, 12.6, -2.4, 9.2, 1.0, 4.8, leather('605c6c')),
            C(-1.17, 12.45, -2.65, 2.34, 1.3, 0.3, steel_m), C(-0.5, 12.75, -2.75, 1, 0.7, 0.12, black)]
    body += [C(x, 12.45, -2.55, 0.67, 1.3, 0.18, leather('3d3a46', stitch=False)) for x in (-3.67, 3.0)]
    # depth: chest and shoulder blades under the knit, rolled armholes, a sagging hem, belt studs
    body += [C(-4.33, 20.0, -2.62, 8.66, 2.33, 0.3, knit), C(-4.33, 19.67, 2.32, 8.66, 3.0, 0.3, knit)]
    for x in (-5.12, 4.45):
        body.append(C(x, 18.0, -2.66, 0.67, 6.0, 5.32, ribbing(RED, 2.2)))
    body += [C(x, 12.85, -2.52, 0.34, 0.5, 0.14, steel_m) for x in (-4.3, -2.6, 2.3, 4.0)]
    body.append(C(-4.5, 17.85, -2.95, 9, 3, 0.05, pix(covenant, ppu=4),
                  back=_clear(), left=_clear(), right=_clear(), top=_clear(), bottom=_clear()))

    # arms: rounded shoulder, inked upper arm, elbow, forearm, fist
    arms = []
    for side, sx in (('right', -1), ('left', 1)):
        x0 = -10.0 if sx < 0 else 5.0
        cx = x0 + 2.5
        rb = (89, 314, 226, 640) if sx < 0 else (1220, 314, 1337, 640)
        bk = (1391, 314, 1498, 640) if sx < 0 else (857, 314, 959, 640)
        upper_ink = dict(front=inked(bk), back=inked(bk), left=inked(bk), right=inked(bk))
        script = (decal(_letter_script(), 0.2, 0.8, 14.4, 18.0) if sx < 0       # the gauntlet covers the rest
                  else decal(_wing_script(), 0.06, 0.94, 12.1, 18.0))
        fore_ink = dict(upper_ink, front=script)
        ax = x0 + 0.2 if sx < 0 else x0          # one width from shoulder to wrist: no ring at the elbow
        upper = [C(ax, 18, -2.4, 4.8, 6, 4.8, flesh, **upper_ink),
                 C(ax + 0.25, 23.9, -2.15, 4.3, 0.43, 4.3, flesh)]
        lo = 14 if sx < 0 else 11.67                  # the bare arm is one piece from elbow to knuckles
        fore = [C(ax, lo, -2.4, 4.8, 18 - lo, 4.8, flesh, **fore_ink)]
        # short sleeves: thin tan jersey with the ringed eye printed on the front and the outer side
        plain = pix(lambda f: rgba(sleeve_cloth(f)), ppu=4)
        print_ = decal(_emblem(side), 0.06, 0.94, 19.9, 23.9, sleeve_cloth)
        outer = 'right' if sx < 0 else 'left'
        upper += [C(ax - 0.15, 20.0, -2.55, 5.1, 4.45, 5.1, plain, front=print_, **{outer: print_}),
                  C(ax - 0.22, 19.55, -2.62, 5.24, 0.55, 5.24, pix(lambda f: rgba(tone(SLEEVE, rim(f, lit(f, 1.6, 0.4))))))]
        digits = []
        if sx < 0:
            cubes, digits = slasher_claw(-7.5)
            fore += cubes
            brass = leather('b08840', stitch=False)
            for px in (-9.6, -8.2, -6.8, -5.8):                      # rivets round both brass bands
                fore += [C(px, 13.65, -3.3, 0.4, 0.45, 0.3, steel_m), C(px, 10.85, -3.25, 0.4, 0.4, 0.3, steel_m)]
            fore += [C(-9.0, 11.5, -3.0, 0.5, 1.9, 0.3, brass), C(-6.5, 11.5, -3.0, 0.5, 1.9, 0.3, brass),
                     C(-10.45, 11.6, -1.0, 0.3, 1.8, 2.0, hide)]
        else:
            fore += [C(x0 + 0.35, 11, -2.45, 4.3, 1.33, 1.6, flesh),       # curled fingers
                     C(x0 - 0.05, 11.9, -2.0, 0.8, 1.6, 2.0, flesh)]       # thumb
            fore += [C(x0 + 1.35 + i * 1.07, 11.05, -2.55, 0.12, 1.2, 0.12, black) for i in range(3)]
            fore += [C(x0 + 0.45 + i * 1.07, 12.0, -2.5, 0.8, 0.55, 0.3, flesh) for i in range(4)]   # knuckles
        arms.append(P(f'{side}_arm', (sx * 6, 22, 0), upper,
                      [P(f'{side}_forearm', (cx, 18, 0), fore, digits)]))

    parts = [P('body', (0, 12, 0), body, [head_p] + arms)]

    # legs: jeans with a knee, bunched ankle, and a proper trainer
    for side, sx in (('right', -1), ('left', 1)):
        x0 = -4.1 if sx < 0 else 0.1
        cx = x0 + 2
        thigh = [C(x0, 6, -2, 4, 6, 4, jeans),
                 C(x0 + 0.5, 6.0, -2.3, 3.0, 1.67, 0.35, pix(denim)),      # knee patch
                 C(x0 + (0.0 if sx < 0 else 3.6) - (0.2 if sx < 0 else -0.2), 7.7, -1.2, 0.4, 2.3, 2.4, jeans)]
        out = x0 - 0.12 if sx < 0 else x0 + 3.87  # outer face of the shoe
        shin = [C(x0 + 0.15, 3.33, -1.85, 3.7, 2.9, 3.7, jeans),
                C(x0 - 0.05, 2.33, -2.1, 4.1, 1.2, 4.2, ribbing(DENIM, 2.6)),
                C(x0 - 0.05, 0.9, -2.2, 4.1, 1.55, 4.4, black),           # ankle collar
                C(x0, 0.9, -3.0, 4, 1.0, 1.0, black),                     # toe box
                C(x0 - 0.1, 0.33, -3.2, 4.2, 0.67, 5.5, white),
                C(x0 - 0.05, 0, -3.1, 4.1, 0.34, 5.3, cushion),
                C(x0 + 1.0, 1.9, -2.5, 2, 0.34, 0.4, white), C(x0 + 1.0, 1.35, -2.75, 2, 0.34, 0.4, white)]
        shin += [C(x0 + 1.2, 2.4, -2.45, 1.6, 0.67, 0.4, black), C(x0 + 1.4, 1.2, 2.2, 1.2, 1.1, 0.3, white),
                 C(x0 + 0.8, 1.62, -2.65, 2.4, 0.2, 0.3, white)]                 # tongue, heel tab, lace
        shin += [C(x0 + 0.1 + k * 0.8, 0.33, -3.3, 0.4, 0.34, 0.15, cushion) for k in range(5)]   # tread
        for k in range(3):                                                # three stripes, stepping up
            shin.append(C(out, 1.0, -1.7 + k * 1.1, 0.25, 0.8 + 0.35 * k, 0.45, white))
        for c in thigh + shin:                    # one clean gap from hip to sole, front and back
            (bx, by, bz), (bw, bh, bd) = c.o, c.s
            lo, hi = (bx, min(bx + bw, -0.3)) if sx < 0 else (max(bx, 0.3), bx + bw)
            c.o, c.s = (lo, by, bz), (hi - lo, bh, bd)
        parts.append(P(f'{side}_leg', (cx, 12, 0), thigh, [P(f'{side}_shin', (cx, 6, 0), shin)]))
    _separate(parts)
    _neighbours(parts)
    return parts


def _separate(parts, step=0.008):
    """No two overlapping boxes may share a face plane, or their textures flicker through each other:
    each box is grown by a hair until every face of it has its own depth."""
    def clash(a, b):
        for axis in range(3):
            others = [k for k in range(3) if k != axis]
            if all(min(a[1][k], b[1][k]) - max(a[0][k], b[0][k]) > 0.02 for k in others):
                if abs(a[0][axis] - b[0][axis]) < step * 0.75 or abs(a[1][axis] - b[1][axis]) < step * 0.75:
                    return True
        return False

    def walk(p):
        placed = []
        for c in p.cubes:
            for k in range(60):
                lo = [float(o) - k * step for o in c.o]
                hi = [float(o + d) + k * step for o, d in zip(c.o, c.s)]
                if not any(clash((lo, hi), other) for other in placed):
                    break
            c.o, c.s = tuple(lo), tuple(h - l for h, l in zip(hi, lo))
            placed.append((lo, hi))
        for child in p.children:
            walk(child)

    for p in parts:
        walk(p)


def _neighbours(parts):
    """Tell each box what can shade it: its own limb, and for the trunk the head above it."""
    def walk(p, extra):
        kin = p.cubes + extra
        for child in p.children:
            kin = kin + ([c for c in child.cubes] if child.name.startswith(('finger', 'thumb', 'head')) else [])
        for c in p.cubes:
            c.near = kin
        for child in p.children:
            walk(child, p.cubes if child.name.endswith(('forearm', 'shin')) else [])
    for p in parts:
        walk(p, [])


def _clear():
    def fn(f):
        return rgba(np.zeros((f.h, f.w, 3)), np.zeros((f.h, f.w)))
    return pix(fn)
