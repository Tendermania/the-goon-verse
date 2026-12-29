"""Hand-pixelled art and layered geometry for the Murphy Stalker.

Every face is painted on a whole-pixel grid (three pixels to a model unit), with short
hue-shifted colour ramps, light from above and lit edges on raised trim, the same
language the armour and weapons use.  Painters work in model coordinates, so stripes
and seams run unbroken from one box to the next."""
import os
import numpy as np
from PIL import Image, ImageEnhance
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


class _Plain:
    """A cube seen without its material, to shade it the ordinary way."""

    def __init__(self, cube):
        self.o, self.s, self.near, self.mat = cube.o, cube.s, getattr(cube, 'near', ()), {}


def contact_shadow(f):
    """Darken pixels tucked under or beside another box, so every layer reads as raised."""
    if f.cube.mat.get('exact'):
        return np.ones((f.h, f.w))              # painted faces are shown as they are
    if hasattr(f, 'cells'):
        # his face is painted texel by texel; shade it on the face's own grid all the same
        coarse = Face(f.side, _Plain(f.cube), MURPHY_PPU, f.rng)
        return contact_shadow(coarse)[np.ix_(*f.cells)]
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
SKIN, HAIR, BEANIE, DENIM = '864f35', '17100e', '17161b', '121216'
MURPHY_TAN = np.array((146.0, 91.3, 62.4), np.float32)      # one skin tone for every Murphy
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
    arm = f.wall & (np.abs(f.x) > 4.9)
    level = level + speckle(f, 0.22) + np.where(arm, speckle(f, 0.2), 0.0)
    if f.wall:  # the muscle: bicep and forearm catch the light and fall away softly beneath
        along = f.x if f.side in ('front', 'back') else f.z
        mid = np.abs(along - np.mean(along))
        swell = lambda y, spread, width: np.exp(-((f.y - y) / spread) ** 2 - (mid / width) ** 2)
        under = lambda y, spread: np.exp(-((f.y - y - 0.22 * mid) / spread) ** 2)
        level = level + arm * (0.55 * swell(20.3, 1.0, 1.5) - 0.5 * under(18.8, 0.6)
                               + 0.5 * swell(16.1, 0.9, 1.3) - 0.4 * under(14.6, 0.7))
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
FACE_PPU = 4                                # the grid his likeness was drawn and tidied on
MURPHY_PPU = 5                              # the grid and grain he shares with the other Murphys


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


def _murphy():
    """His own features, drawn the way MurphyQuest's are: flat freckled skin and crisp hard-edged pixels on the
    same 40 x 45 grid. Where each thing sits comes from his painted likeness."""
    if 'murphy' not in _SHEET:
        import quest_art as q  # late: quest_art builds on this module
        n = MURPHY_PPU
        tan = MURPHY_TAN
        a = q.plain_skin(tan, n)
        row, col = np.mgrid[0:9 * n, 0:8 * n]
        edge = np.minimum(col, 8 * n - 1 - col)                        # both halves of the face at once
        x, y = (col + 0.5) / n - 4, 33 - (row + 0.5) / n

        def put(r0, r1, e0, e1, colour):
            a[(row >= r0) & (row < r1) & (edge >= e0) & (edge < e1)] = colour

        def shade(r0, r1, e0, e1, amount):
            a[(row >= r0) & (row < r1) & (edge >= e0) & (edge < e1)] *= amount

        # thick brows, heavier toward the nose
        hair = np.where(((col + row) % 3 == 0)[..., None], np.array((40, 28, 25)), np.array((18, 13, 14)))
        for r, lo, hi in ((15, 7, 14), (16, 4, 16), (17, 3, 17), (18, 3, 9), (18, 13, 17)):
            put(r, r + 1, lo, hi, 0)
            on = (row == r) & (edge >= lo) & (edge < hi)
            a[on] = hair[on]
        # heavy-lidded eyes looking forward: lid, white, dark iris with a glint, white
        shade(20, 21, 5, 14, 0.72)
        put(21, 22, 4, 14, (26, 17, 17))
        put(22, 24, 5, 13, (196, 178, 168))
        put(22, 24, 7, 11, (30, 18, 16))
        for c in (8, 30):
            a[22, c] = (236, 226, 218)
        put(24, 25, 5, 13, tan * 0.7)
        shade(26, 27, 5, 13, 0.86)
        # nose: lit bridge, shaded sides, broad tip over the nostrils
        shade(20, 29, 17, 18, 0.84)
        shade(20, 29, 18, 20, 1.1)
        shade(28, 31, 15, 17, 0.8)
        shade(27, 30, 18, 20, 1.14)
        put(31, 32, 15, 18, tan * 0.36)
        shade(30, 31, 14, 16, 0.78)
        shade(31, 32, 18, 20, 0.7)
        # moustache, running down both sides into the goatee
        beard = q.beard_colour(x, y, -4.0) * (1.5, 1.2, 1.1)                     # his is a very dark brown
        hairy = (((row == 33) & (edge >= 15)) | ((row == 34) & (edge >= 13))
                 | ((row == 35) & (edge >= 11))
                 | ((row >= 36) & (row < 43) & (edge >= 11) & (edge < 13))     # thin sides of the goatee
                 | ((row == 43) & (edge >= 11)) | ((row == 44) & (edge >= 13)))  # rounded chin
        a[hairy] = beard[hairy]
        # a closed, curved smile hooking up at both corners, the lips following it
        def smile(c):
            return int(round(39 - 3 * ((c - 19.5) / 6.5) ** 2))
        for c in range(13, 27):
            line, step = smile(c), smile(c + (1 if c < 20 else -1))
            a[line, c] = (32, 8, 10)
            a[min(step, line):max(step, line), c] = (32, 8, 10)               # no breaks at the steps
            if 15 <= c <= 24:
                a[line - 1, c] = (126, 68, 58)                                # upper lip
                a[line + 1, c] = (170, 102, 86)                               # lower lip
        for c in (15, 18, 21, 24):                                            # sewn shut: thread across both lips
            line = smile(c)
            a[line - 2:line + 3, c] = a[line - 2:line + 3, c] * 0.28 + np.array((20, 12, 12)) * 0.72
            for r in (line - 2, line + 2):                                    # the raw, pulled holes
                a[r, c] = a[r, c] * 0.35 + np.array((84, 14, 16)) * 0.65
        _SHEET['murphy'] = np.clip(a, 0, 255)
        _SHEET['tan'] = tan
    return _SHEET['murphy']


# blood from under the lenses: (left edge, width, lowest point).  A heavy stream thins as it falls, with a finer
# thread or two beside it; no two are alike and the sides do not mirror.
DRIPS = ((-2.6, 0.4, 25.4), (-1.6, 0.2, 26.2), (-3.4, 0.2, 26.4), (2.0, 0.4, 25.9), (2.8, 0.4, 26.0), (1.4, 0.2, 26.2))
BLOOD = (120, 2, 10)


def blood(x, y, top):
    """Streaks running down from `top`. A wide one narrows to a thread halfway; every one ends in a dark bead with
    a single wet glint. Returns the mask and its colours."""
    mask = np.zeros(x.shape, bool)
    out = np.zeros(x.shape + (3,), np.float32)
    col = np.floor((x + 4) * MURPHY_PPU).astype(int)
    for left, wide, end in DRIPS:
        first = int(round((left + 4) * MURPHY_PPU))
        blunt = left == 2.8                                             # the short thick one keeps its width
        neck = end if blunt else end + (26.8 - end) * 0.55
        cells = (col >= first) & (col < first + round(wide * MURPHY_PPU)) & (y >= neck)
        cells |= (col == first) & (y < neck) & (y >= end)
        cells &= y < top
        mask |= cells
        deep = np.clip((26.8 - y) / max(26.8 - end, 0.2), 0, 1)[..., None]     # darkening as it runs
        out[cells] = (np.array(BLOOD) * (1 - deep) + np.array((76, 0, 6)) * deep)[cells]
        bead = (col >= first) & (col < first + (round(wide * MURPHY_PPU) if blunt else 2)) & (y >= end) & (y < end + 0.2) & (y < top)
        mask |= bead
        out[bead] = (70, 0, 5)
        out[bead & (col == first)] = (168, 26, 28)
    return mask, out


HOT = ((64, 0, 4), (104, 0, 8), (146, 2, 10), (186, 4, 12), (222, 12, 16), (250, 34, 26), (255, 82, 50),
       (255, 148, 100), (255, 216, 182))


def lens_mask(x, y):
    return (np.abs(x) > 0.8) & (np.abs(x) < 3.8) & (y > 27.2) & (y < 28.8)


def lens_colour(x, y, beat):
    """A burning eye on the face's own pixel grid: a hot core, grainy red around it and ragged streaks running
    out to a dark rim. beat (0..1) is where it is in its throb."""
    col = np.floor((x + 4) * MURPHY_PPU)
    row = np.floor((33 - y) * MURPHY_PPU)
    u = ((col + 0.5) / MURPHY_PPU - 4)
    u = (np.abs(u) - 2.3) / 1.5
    v = (33 - (row + 0.5) / MURPHY_PPU - 28.0) / 0.8
    grain = np.mod(np.abs(np.sin(col * 12.9898 + row * 78.233) * 43758.5453), 1.0)
    far = np.hypot(u, v * 0.85)
    streak = np.sin(np.arctan2(v, u) * 5 + np.where(col < 20, 0.7, 2.1))
    level = 6.6 - far * 5.0 + (grain - 0.5) * 2.4 + beat * 1.6
    level = level + np.where(far > 0.3, np.select((streak > 0.7, streak < -0.75), (1.5, -1.4), 0.0), 0.0)
    level = level - np.where(row == np.floor((33 - 28.6) * MURPHY_PPU), 1.0, 0.0)        # shade under the brow bar
    level = np.where((far < 0.22 + 0.16 * beat), 8, level)
    return np.array(HOT, np.float32)[np.clip(np.round(level), 0, 8).astype(int)]


def blood_wet(f):
    """The same streaks where they cross the frames."""
    return rgba(np.full((f.h, f.w, 3), BLOOD, np.float32))


def blood_pool(f):
    """Clotted blood lying on the frame: dark and light beads with the odd wet glint."""
    colours = np.array(((70, 0, 5), (100, 0, 8), BLOOD, (150, 8, 14), (196, 40, 40)), np.float32)
    return rgba(colours[f.rng.choice(5, (f.h, f.w), p=(0.18, 0.27, 0.3, 0.18, 0.07))])


def face(f):
    img = _murphy()
    cols = np.clip(((f.x + 4) * MURPHY_PPU).astype(int), 0, img.shape[1] - 1)
    rows = np.clip(((33 - f.y) * MURPHY_PPU).astype(int), 0, img.shape[0] - 1)
    if f.side == 'front':
        # painted one pixel per texel, picking the same grid cells the texture would have, so one stitch can be trimmed
        cols = f.i * img.shape[1] // f.w
        rows = f.j * img.shape[0] // f.h
    out = img[rows, cols].copy()
    if f.side == 'top':
        out *= 1.08
    elif f.side in ('left', 'right', 'bottom'):
        out *= 0.86
    if f.side != 'front':
        return rgba(out)
    # burning red eyes filling both lenses, lit from within, and blood running out under the frames
    f.cells = (rows[:, 0], cols[0])                  # for contact_shadow(), which shades by grid cell
    # the left stitch's grid column is three texels wide and the right one's two: give the spare one back to the skin
    spare = (cols == 15) & (np.roll(cols, 1, 1) != 15) & (rows >= 36) & (rows <= 40)
    out[spare] = img[rows[spare], 14]
    x = (cols + 0.5) / MURPHY_PPU - 4                # eyes and blood stay on the face's own grid
    y = 33 - (rows + 0.5) / MURPHY_PPU
    eyes = lens_mask(x, y)
    out[eyes] = lens_colour(x, y, 0.5)[eyes]
    wet, colour = blood(x, y, 27.3)
    out[wet] = colour[wet]
    glow = np.zeros(out.shape[:2] + (4,), np.float32)
    glow[eyes, :3] = out[eyes]
    glow[eyes, 3] = 255
    return rgba(out, glow=glow)


def side_head(f):
    """A profile: temple, cheek and clean jaw in skin, curls from the ear back."""
    if f.side not in ('left', 'right'):
        return curls(f)
    hair = curls(f)[0][..., :3]
    level = 2.3 - 0.5 * np.clip((30.67 - f.y) / 7, 0, 1) + speckle(f, 0.25)
    bone = 27.0 - np.clip(f.z + 4, 0, 4) * 0.18                                  # soft cheekbone and hollow
    level = level + np.where(np.abs(f.y - bone) < 0.3, 0.4, 0.0) - np.where(np.abs(f.y - bone + 1.1) < 0.5, 0.35, 0.0)
    level = np.where(f.y < 27.5, lower_skin(f.y, f.rng), level)
    import quest_art as q
    _murphy()                                                     # the face's own tone runs round the sides
    out = (_SHEET['tan'] * np.clip(0.9 + (level - 2.2) * 0.14, 0.72, 1.0)[..., None]
           * q.skin_grain(f.x, f.y, f.z)).astype(np.float32)   # the Murphys' grain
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


def _ink_map():
    """Where the sheet is inked: anything clearly darker than the skin around it, so fine lines count.

    Each arm panel steps to a darker skin tone at the elbow, with a hard line along the step.  The two
    halves are read separately and the strokes joined across the line, so a design that crosses it stays
    whole and the line itself is not mistaken for ink."""
    if 'ink' not in _SHEET:
        grey = np.asarray(Image.open(os.path.join(HERE, 'sheets', 'night_stalker.png')).convert('L'), np.float32)

        def read(part):
            smooth = ndimage.gaussian_filter(part, 0.7)
            return (ndimage.gaussian_filter(part, 11) - smooth > 17) | (smooth < 62)

        dark = read(grey)
        for x0, x1, seam in ((89, 226, 468), (336, 440, 496), (640, 752, 496), (848, 968, 496),
                             (1216, 1343, 496), (1384, 1504, 496)):
            top, foot = seam - 7, seam + 9
            dark[314:top, x0:x1] = read(grey[314:top, x0:x1])
            dark[foot:645, x0:x1] = read(grey[foot:645, x0:x1])
            # carry each stroke across by blending the row above into the row below, so it slants, not squares off
            above, below = (ndimage.gaussian_filter1d(dark[r, x0:x1].astype(np.float32), 2.0) for r in (top - 2, foot + 1))
            for r in range(top, foot):
                t = (r - top + 0.5) / (foot - top)
                dark[r, x0:x1] = above * (1 - t) + below * t > 0.5
        lab, _ = ndimage.label(dark)
        dark &= np.bincount(lab.ravel())[lab] > 24                  # specks of sheet noise are not ink
        _SHEET['ink'] = Image.fromarray((dark * 255).astype(np.uint8))
    return _SHEET['ink']


def _sheet_y(row, span=(11.0, 24.0)):
    """The height on the arm that a row of the sheet's arm panel has always landed on."""
    return span[1] - (row - 314) / 326 * (span[1] - span[0])


TATTOO_SIZE = 0.935                 # a little bare skin around every design


def inked(box, pieces, pose=(0.0, 0.0, 0.0), slide=0.0):
    """Skin with the sheet's tattoos over it.  Each piece is (first row, last row, top height, bottom height,
    width): that band of the panel, drawn between those heights and inset to that share of the face.
    pose = (degrees turned, shift across, shift up) for the upper piece, the shifts in model units.
    slide moves everything on the face across by that many model units."""
    def fn(f):
        coarse = Face(f.side, f.cube, 4, f.rng)
        base = tone(SKIN, skin_base(coarse))
        out = base[(np.arange(f.h) * coarse.h) // f.h][:, (np.arange(f.w) * coarse.w) // f.w]
        if not f.wall:
            return rgba(out)
        x0, _, x1, _ = box
        art = ndimage.gaussian_filter(np.asarray(_ink_map(), np.float32) / 255, 1.3)      # fine detail eased off
        (_, cy, _), (cw, ch, _) = f.cube.o, f.cube.s
        ink = np.asarray(_ink_map())[:, x0 + 4:x1 - 4] > 128
        split = 455 - 314 + int(np.argmin(ink[455 - 314:496 - 314].sum(1))) + 314    # part the two where least is drawn
        placed = []
        for n, (first, last, top, foot, wide) in enumerate(pieces):
            lo, hi = (first, split) if n == 0 else (split, last)    # the rows of ink this piece owns
            rows, cols = np.nonzero(ink[lo - 314:hi - 314])
            mid_row = lo + (rows.min() + rows.max()) / 2
            mid_u = 0.5 + ((cols.min() + cols.max()) / 2 / ink.shape[1] - 0.5) * wide
            mid_y = top - (mid_row - first) / (last - first) * (top - foot)
            placed.append((first, last, top, foot, wide, lo, hi, mid_u, mid_y))
        amount = np.zeros((f.h, f.w))
        for sy in (0.17, 0.5, 0.83):                                   # average over each pixel's footprint
            for sx in (0.17, 0.5, 0.83):
                u = (f.i + sx) / f.w
                y = cy + ch - (f.j + sy) / f.h * ch
                for first, last, top, foot, wide, lo, hi, mid_u, mid_y in placed:
                    # each design is drawn smaller about its own middle, so it stays where it was
                    turn, right, up = pose if lo == first else (0.0, 0.0, 0.0)
                    cos, sin = np.cos(np.radians(turn)), np.sin(np.radians(turn))
                    ox, oy = (u - mid_u) * cw - right - slide, y - mid_y - up
                    back_u = mid_u + (ox * cos + oy * sin) / TATTOO_SIZE / cw
                    back_y = mid_y + (oy * cos - ox * sin) / TATTOO_SIZE
                    row = first + (top - back_y) / (top - foot) * (last - first)
                    across = 0.5 + (back_u - 0.5) / wide
                    inside = (row >= lo) & (row < hi) & (across >= 0) & (across <= 1)
                    col = x0 + 4 + np.clip(across, 0, 1) * (x1 - x0 - 9)
                    fade = np.clip(np.minimum(across, 1 - across) / 0.07, 0, 1)    # ends taper, never chop
                    fade = fade * np.clip(((hi - row) if lo == first else (row - lo)) / 9.0, 0, 1)
                    got = art[np.clip(row, 0, art.shape[0] - 1).astype(int), col.astype(int)] * fade
                    amount += np.where(inside, got, 0.0) / 9
        lab, _ = ndimage.label(amount > 0.17, np.ones((3, 3)))     # no stray dots left on their own
        amount[np.bincount(lab.ravel())[lab] < 16] = 0
        alpha = np.clip((amount - 0.17) / 0.34, 0, 1)[..., None] * 0.93
        return rgba(out * (1 - alpha) + np.array((54, 37, 42), np.float32) * alpha)
    return pix(fn, ppu=9)


def sleeve_cloth(f):
    """Plain tan jersey, a step paler than the skin: fine grain, lit from above."""
    level = lit(f, 2.7, 0.7) + speckle(f, 0.22)
    return rgba(tone('c8997a', rim(f, level, 0.35, 0.6)))


# ------------------------------------------------------------------ the model
def stalker():
    knit, jeans, flesh, hair = pix(knit_sweater), pix(denim), pix(skin), pix(curls)
    steel_m, hide = pix(steel), leather()
    black = leather('26242e', stitch=False)
    white = leather('d4d6de', stitch=False)
    cushion = leather('55506a', stitch=False)

    # head: face, ears, nose, glasses, curls and the beanie
    head_c = [C(-4, 24, -4, 8, 9, 7, hair, front=pix(face, 12), bottom=flesh,
                left=pix(side_head, MURPHY_PPU), right=pix(side_head, MURPHY_PPU))]
    head_c += [C(sx, 26.0, -0.8, 0.75, 2.5, 1.5, pix(ear, FACE_PPU)) for sx in (-4.65, 3.9)]
    frame, edge = leather('17161c', stitch=False), -4.3
    head_c.append(C(-4.4, 28.8, edge, 8.8, 0.6, 0.4, frame))                        # one brow bar, hinge to hinge
    for x0 in (-4.4, 0.2):
        head_c.append(C(x0, 26.8, edge, 4.2, 0.4, 0.4, frame))                      # lower rim
        head_c += [C(x0 + dx, 27.2, edge, 0.6, 1.6, 0.4, frame) for dx in (0, 3.6)]  # posts, rim to brow bar
    head_c.append(C(-0.2, 28.2, edge, 0.4, 0.6, 0.4, frame))                        # bridge
    head_c += [C(x, 28.8, edge + 0.4, 0.45, 0.6, 3.3, frame) for x in (-4.4, 3.95)]  # arms, out of the brow bar
    # the streaks cross the front of the lower rim, then drop back under it onto the face
    for left, wide, _ in DRIPS:
        head_c += [C(left, 26.8, edge - 0.03, wide, 0.4, 0.03, pix(blood_wet, MURPHY_PPU)),
                   C(left, 26.6, edge - 0.03, wide, 0.2, -4.0 - edge + 0.03, pix(blood_wet, MURPHY_PPU))]
    # and pool along the top of the lower rim before spilling over it: a thin wet lip on the ledge of the frame
    for left, wide, _ in DRIPS:
        head_c.append(C(left, 27.2, edge - 0.03, wide, 0.13, -4.0 - edge + 0.03, pix(blood_pool, 15)))
    for x, y, z, w, h, d in ((3.98, 28.2, -2.15, 0.62, 0.95, 0.95), (3.99, 28.27, -1.35, 0.72, 0.95, 0.95),
                             (3.97, 28.15, -0.55, 0.78, 1.0, 1.0), (3.96, 28.25, 0.3, 0.8, 0.95, 0.95)):
        head_c += [C(x, y, z, w, h, d, hair), C(-x - w, y, z, w, h, d, hair)]   # joins the drop by each ear to the rest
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
    for n, c in enumerate(head_c):                  # nothing up by the brim sticks out past the beanie
        if c.mat.get('fn') is not hair['fn'] or n == 0:
            continue
        (x, y, z), (w, h, d) = c.o, c.s
        if y + h <= 28.9:
            continue
        side, rear = 4.82 - 0.035 * (n % 6), 4.12 - 0.035 * (n % 5)      # staggered, so no two faces coincide
        c.o = (max(-side, min(x, side - w)), y, min(z, rear - d))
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
        sides_of = {}

        def pieces(box, front):
            # upper design: where it always was; the eye on the front is drawn in a little to clear the sleeve
            upper = ((344, 468, 21.65, _sheet_y(468), 0.8) if front
                     else (340, 468, _sheet_y(340), _sheet_y(468), 0.86))
            if sx < 0:                      # the lower design sits above the claw gauntlet, whole
                lower = (468, 562 if front else 628, _sheet_y(468), 14.7, 0.82)
            else:
                lower = (468, 628, _sheet_y(468), _sheet_y(628), 0.86)
            # the two eyes seen from the front sit and lean differently, like real ink
            pose = (0.0, 0.0, 0.0) if not front else (14.0, 0.2, -0.1) if sx < 0 else (-12.0, -0.25, -0.15)
            sides_of[int(front is False)] = (upper, lower)
            return inked(box, (upper, lower), pose)
        sides = pieces(bk, False)
        upper_ink = dict(front=pieces(rb, True), back=sides, left=sides, right=sides)
        if sx > 0:                              # the bare arm's outer side sits more to the middle
            upper_ink['left'] = inked(bk, sides_of[1], slide=0.36)
        ax = x0 + 0.2 if sx < 0 else x0          # one width from shoulder to wrist: no ring at the elbow
        upper = [C(ax, 18, -2.4, 4.8, 6, 4.8, flesh, **upper_ink),
                 C(ax + 0.25, 23.9, -2.15, 4.3, 0.43, 4.3, flesh)]
        lo = 14 if sx < 0 else 11.67                  # the bare arm is one piece from elbow to knuckles
        fore = [C(ax + 0.011, lo, -2.389, 4.778, 18.3 - lo, 4.778, flesh, **upper_ink)]     # tucked up inside: no ledge
        # short sleeves: plain tan jersey over the shoulder, with a slightly deeper hem
        upper += [C(ax - 0.15, 22.15, -2.55, 5.1, 2.3, 5.1, pix(sleeve_cloth)),
                  C(ax - 0.22, 21.7, -2.62, 5.24, 0.55, 5.24, ribbing('a87c62', 2.2))]
        digits = []
        if sx < 0:
            cubes, digits = slasher_claw(-7.5)
            fore += cubes
            brass = leather('b08840', stitch=False)
            for px in (-9.6, -8.2, -6.8, -5.8):                      # rivets round both brass bands
                fore += [C(px, 13.65, -3.3, 0.4, 0.45, 0.3, steel_m), C(px, 10.85, -3.25, 0.4, 0.4, 0.3, steel_m)]
            fore += [C(-9.0, 11.5, -3.0, 0.5, 1.9, 0.3, brass), C(-6.5, 11.5, -3.0, 0.5, 1.9, 0.3, brass),
                     C(-10.45, 11.6, -1.0, 0.3, 1.8, 2.0, hide)]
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
