"""Worn armor: one 3D model and texture per boss set.  Writes ArmorData.java.

Coordinates match tools/models.py: +y up from the ground, front = -z, the wearer's right = -x."""
import os
import sys
import zlib
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gen_models import face_rects, pack, render, jf  # noqa: E402
from models import C, P  # noqa: E402
from pixelart import rgb, shift  # noqa: E402

ROOT = os.path.dirname(HERE)
S = 2  # texels per model unit; everything is painted finer than the game's own armor
PIVOT = {'head': (0, 24, 0), 'body': (0, 24, 0), 'right_arm': (-5, 22, 0), 'left_arm': (5, 22, 0),
         'right_leg': (-1.9, 12, 0), 'left_leg': (1.9, 12, 0)}
SLOTS = ('helmet', 'chestplate', 'leggings', 'boots')


def M(colour, style='plate', trim=None):
    """A material: its colour, how it is painted, and the colour of its trim or second stripe."""
    return colour, style, trim


def ramp5(h):
    """Darkest to lightest, shadows leaning violet and highlights leaning gold."""
    c = rgb(h)
    return np.stack([shift(c, 0.75, 0.22, 1.18, 0.42), shift(c, 0.75, 0.12, 1.1, 0.68), c,
                     shift(c, 0.13, 0.12, 0.92, 1.2) + 8, shift(c, 0.13, 0.25, 0.66, 1.34) + 26]).clip(0, 255)


def pixels(mat, w, h, rng, plain=False, smooth=False):
    """One face, a pixel to each half unit: (h, w, 3) colours."""
    colour, style, trim = mat
    tones = ramp5(colour)
    y, x = np.mgrid[0:h, 0:w]
    if style == 'void':
        return np.broadcast_to(tones[0] * 0.55, (h, w, 3)).copy()
    if style == 'flat':  # one even colour, no shaded lower lip
        return np.broadcast_to(tones[2], (h, w, 3)).copy()
    if style == 'glow':
        out = tones[np.full((h, w), 2)]
        core = (x >= w // 3) & (x <= (2 * w - 1) // 3) & (y >= h // 3) & (y <= (2 * h - 1) // 3)
        out[core] = tones[3]
        out[0, 0] = tones[4]
        out[-1], out[:, -1] = out[-1] * 0.78, out[:, -1] * 0.78
        return out

    def blend(level):
        """A tone anywhere along the ramp, so shading can move in half steps."""
        level = np.clip(level, 0, 4)
        lo = np.floor(level).astype(int)
        f = (level - lo)[..., None]
        return tones[lo] * (1 - f) + tones[np.minimum(lo + 1, 4)] * f

    # light falls from above: every surface runs from a bright head to a shaded foot
    level = 2.55 - 1.0 * (y / max(1, h - 1)) - 0.25 * (x / max(1, w - 1))
    level = np.round(level * 2) / 2
    if style == 'stripes':
        other = ramp5(trim)
        band = (y // 4) % 2 == 0
        k = np.clip(np.round(level), 1, 3).astype(int)
        out = np.where(band[..., None], tones[k], other[k])
        out[(y % 4 == 3)] = out[(y % 4 == 3)] * 0.8
        rng.random((h, w))  # drawn but unused, so every other piece keeps its texture
        out[:, -1] = out[:, -1] * 0.72
        return out
    if plain and style in ('plate', 'metal'):
        level = np.round((2.6 - 1.0 * (y / max(1, h - 1))) * 2) / 2
        for _ in range(0 if smooth else w * h // 45):
            cy, cx = int(rng.integers(h)), int(rng.integers(w))
            level[cy, cx:cx + 2] += -0.8 if rng.random() < 0.6 else 0.7
        if h > 2:
            level[0] += 1.1
            level[-1] -= 1
        if w > 3:
            level[:, 0] += 0.6
            level[:, -1] -= 0.7
        if h > 5 and w > 5:
            level[1, 1:-1] += 0.3
            level[-2, 1:-1] -= 0.4
        out = blend(level)
        if trim and w >= 6 and h >= 6:
            edge = ramp5(trim)
            out[0], out[:, 0] = edge[3], edge[3]
            out[-1], out[:, -1] = edge[1], edge[1]
            out[0, 0], out[-1, -1] = edge[4], edge[0]
            out[1, 1:-1] = out[1, 1:-1] * 0.7
            out[1:-1, 1] = out[1:-1, 1] * 0.7
        return out
    if style == 'cloth':
        weave = np.where((x + y) % 2 == 0, 0.22, -0.22)
        fold = np.sin(x * 1.3 + rng.random() * 6) * 0.35
        level = level + (0 if smooth else weave + fold)
        if h > 3:
            level[-1] -= 0.8
        return blend(level)
    for _ in range(w * h // 30):  # a few nicks and glints
        cy, cx = int(rng.integers(h)), int(rng.integers(w))
        d = -1.0 if rng.random() < 0.6 else 0.9
        level[cy, cx] += d
        level[min(h - 1, cy + 1), min(w - 1, cx + 1)] += d * 0.5
    if style == 'metal':
        band = (x + y) % 7
        level = level + np.where(band < 2, 1.0, np.where(band == 4, -0.8, 0))
    # two steps of bevel: a bright lip and a soft second line, the same in shadow below
    if h > 2:
        level[0] += 1.2
        level[-1] -= 1.1
    if w > 3:
        level[:, 0] += 0.7
        level[:, -1] -= 0.9
    if h > 5 and w > 5:
        level[1, 1:-1] += 0.3
        level[-2, 1:-1] -= 0.35
    out = blend(level)
    if trim and w >= 5 and h >= 5:
        edge = ramp5(trim)
        ring = (x == 0) | (y == 0) | (x == w - 1) | (y == h - 1)
        lit = (x == 0) | (y == 0)
        out[ring & lit] = edge[3]
        out[ring & ~lit] = edge[1]
        second = ~ring & ((x == 1) | (y == 1) | (x == w - 2) | (y == h - 2))
        under = (x == 1) | (y == 1)
        out[second & under] = out[second & under] * 0.62   # the shadow the raised rim throws
        out[0, 0], out[-1, -1] = edge[4], edge[0]
    elif trim:
        out[-1] = ramp5(trim)[2]
        out[0] = ramp5(trim)[3]
    return out


class Set:
    def __init__(self):
        self.parts = {s: {p: [] for p in PIVOT} for s in SLOTS}

    def box(self, slot, part, x, y, z, w, h, d, mat, decal=None, glow=False):
        self.n = getattr(self, 'n', 0) + 1
        nudge = self.n % 6 * 0.008  # no two faces exactly coplanar, so overlaps cannot speckle through
        c = C(x, y + nudge, z - nudge, w, h, d, mat)
        c.decal, c.lit = decal, glow
        self.parts[slot][part].append(c)
        return self

    def pair(self, slot, part, x, y, z, w, h, d, mat, decal=None, glow=False):
        """Given for the wearer's right side (-x); mirrored onto the left."""
        self.box(slot, 'right_' + part, x, y, z, w, h, d, mat, decal, glow)
        return self.box(slot, 'left_' + part, -x - w, y, z, w, h, d, mat, decal, glow)

    def mirror(self, slot, part, x, y, z, w, h, d, mat, glow=False):
        """Two copies within one centred part."""
        self.box(slot, part, x, y, z, w, h, d, mat, glow=glow)
        return self.box(slot, part, -x - w, y, z, w, h, d, mat, glow=glow)

    def horn(self, slot, part, pts, mats, tip=None):
        """A tapering chain of blocks through points (x, y, z, size), shading from mats[0] to mats[-1]."""
        last = len(pts) - 2
        for i, ((ax, ay, az, asz), (bx, by, bz, bsz)) in enumerate(zip(pts, pts[1:])):
            steps = max(2, int(np.ceil(max(abs(bx - ax), abs(by - ay), abs(bz - az)) / max(asz, bsz, 1) * 1.6)))
            for k in range(steps):
                t = k / steps
                sz = asz + (bsz - asz) * t
                mat = mats[min(len(mats) - 1, int((i + t) / (last + 1) * len(mats)))]
                end = tip and i == last and k == steps - 1
                self.box(slot, part, ax + (bx - ax) * t - sz / 2, ay + (by - ay) * t - sz / 2,
                         az + (bz - az) * t - sz / 2, sz, sz, sz, tip if end else mat, glow=bool(end))
        return self

    def spikes(self, slot, part, pts, mats, tip=None):
        """The same horn on both sides; pts are given for the wearer's right (-x)."""
        self.horn(slot, 'right_' + part, pts, mats, tip)
        return self.horn(slot, 'left_' + part, [(-x, y, z, sz) for x, y, z, sz in pts], mats, tip)


def helm(a, shell, posts=True):
    """A helmet: crown, back and cheeks, open at the face."""
    a.box('helmet', 'head', -4.8, 30.6, -4.8, 9.6, 2.2, 9.6, shell)
    a.box('helmet', 'head', -4.8, 24, 3.2, 9.6, 6.6, 1.6, shell)
    a.mirror('helmet', 'head', -4.8, 24, -3.4, 1.6, 6.6, 6.6, shell)
    if posts:
        a.mirror('helmet', 'head', -4.9, 24, -4.9, 1.8, 4, 1.6, shell)


def base_chest(a, mat, sleeve=None):
    a.box('chestplate', 'body', -4.6, 14.6, -2.7, 9.2, 9.9, 5.4, mat)
    a.pair('chestplate', 'arm', -8.6, 19, -2.7, 5, 5.4, 5.4, sleeve or mat)


def base_legs(a, mat, belt, buckle, clasp=(11.4, 3.4, 0.8)):
    y, h, d = clasp
    a.box('leggings', 'body', -4.45, 11.6, -2.5, 8.9, 3.2, 5, belt)
    a.box('leggings', 'body', -1.5, y, -3.1, 3, h, d, buckle)
    a.pair('leggings', 'leg', -4.35, 4.4, -2.4, 4.6, 7.6, 4.8, mat)


def base_boots(a, mat, sole, cuff, band=(-4.8, -2.9, 5.6, 5.8)):
    x, z, w, d = band
    a.pair('boots', 'leg', -4.45, 0.6, -2.6, 4.9, 4.4, 5.2, mat)
    a.pair('boots', 'leg', -4.45, -0.2, -3.6, 4.9, 1.4, 6.3, sole)
    a.pair('boots', 'leg', x, 4.4, z, w, 2, d, cuff)


# ------------------------------------------------------------------ Nico Cockroach: a horned insect carapace
def roach():
    a = Set()
    shell = M('6e2c16', 'plate', 'd8842c')
    plate, dark, amber = M('8a3c18'), M('2e1018'), M('e89a2c')
    bright, eye = M('ffc850'), M('3affa0', 'glow')
    helm(a, shell)
    a.box('helmet', 'head', -1.2, 28.6, -5.2, 2.4, 3.4, 1, amber)          # the brow ridge
    a.box('helmet', 'head', -4.9, 29.4, -5, 9.8, 1.4, 1.4, shell)
    a.mirror('helmet', 'head', -3.8, 23.2, -5.4, 1.6, 2.8, 1.6, amber)      # mandibles
    a.mirror('helmet', 'head', -2.4, 22.4, -5.4, 1.4, 1.4, 1.4, bright)
    for s in (-1, 1):                                                       # antennae, thick and banded
        a.horn('helmet', 'head', [(s * 2.4, 32.5, -3, 2.2), (s * 4.6, 36.5, -3.4, 1.9), (s * 7.6, 39, -2.4, 1.5),
                                  (s * 10.6, 39.4, -0.6, 1.2)], [dark, plate, amber, bright], tip=eye)
    base_chest(a, shell)
    a.box('chestplate', 'body', -5, 19.6, -3.6, 10, 4.8, 1.2, shell)
    a.box('chestplate', 'body', -1.5, 20.6, -4.2, 3, 3, 0.8, amber)
    a.box('chestplate', 'body', -0.8, 21.3, -4.6, 1.6, 1.6, 0.5, eye, glow=True)
    a.box('chestplate', 'body', -3.8, 17.4, -3.3, 7.6, 2.2, 0.9, M('a85a1c', 'plate', '4a1810'))
    a.box('chestplate', 'body', -3, 15, -3.1, 6, 2.2, 0.8, M('c87c24', 'plate', '4a1810'))
    a.mirror('chestplate', 'body', -4.6, 11, 2.6, 4.4, 13, 1.4, shell)      # folded wing cases
    a.mirror('chestplate', 'body', -3.6, 7.8, 3, 2.6, 3.4, 1, dark)
    a.pair('chestplate', 'arm', -10.6, 21.6, -3.6, 6.8, 3.8, 7.2, shell)
    a.pair('chestplate', 'arm', -11, 20.2, -2.8, 3, 2, 5.6, plate)
    a.pair('chestplate', 'arm', -8.9, 12.2, -2.9, 5.4, 5.4, 5.8, shell)
    base_legs(a, plate, dark, amber)
    a.box('leggings', 'body', -0.7, 12.4, -3.6, 1.4, 1.4, 0.5, eye, glow=True)
    a.pair('leggings', 'leg', -4.8, 5.8, -3.2, 5, 3.4, 1.4, shell)
    base_boots(a, shell, dark, plate)
    a.pair('boots', 'leg', -4.2, -0.2, -4.8, 1.4, 1.4, 1.6, bright)
    a.pair('boots', 'leg', -1.6, -0.2, -4.8, 1.4, 1.4, 1.6, bright)
    return a


# ------------------------------------------------------------------ Comedy Professor: a war scholar
def tweed():
    a = Set()
    wool = M('6a3e28', 'plate', 'c89030')
    cloth, board = M('5a3424', 'cloth'), M('241c34', 'plate', 'c89030')
    gold, red, white = M('f2c040', 'metal'), M('b02028', 'plate', 'f2c040'), M('e8e0d0', 'cloth')
    eye = M('ffd860', 'glow')
    helm(a, M('34203a', 'plate', 'c89030'))
    for x, y, w, h in ((0.6, 28.8, 3.4, 0.8), (0.6, 25.8, 3.4, 0.8), (0.6, 26.6, 0.8, 2.2), (3.2, 26.6, 0.8, 2.2)):
        a.box('helmet', 'head', x, y, -5.1, w, h, 0.6, gold)                  # the monocle
    a.box('helmet', 'head', 3.4, 22.6, -5, 0.6, 3.4, 0.5, gold)
    a.box('helmet', 'head', -5, 32.4, -5, 10, 1.6, 10, board)
    a.box('helmet', 'head', -8, 34, -8, 16, 1.4, 16, board)                   # the mortarboard
    a.box('helmet', 'head', -1.2, 35.4, -1.2, 2.4, 1, 2.4, gold)
    a.box('helmet', 'head', 0, 35.4, -0.5, 7.8, 0.6, 1, gold)
    a.box('helmet', 'head', 7.4, 29.6, -0.7, 1.2, 6.4, 1.4, gold)
    a.box('helmet', 'head', 6.9, 26.6, -1.2, 2.2, 3.2, 2.4, red)
    base_chest(a, wool)
    a.box('chestplate', 'body', -2.4, 14.8, -3.1, 4.8, 8, 0.5, M('3a2030', 'plate'))
    for y in (15.8, 18.1, 20.4):  # buttons, dead centre
        a.box('chestplate', 'body', -0.8, y, -3.4, 1.6, 1, 0.4, gold)
    a.mirror('chestplate', 'body', -5, 18.4, -3.5, 3, 6.2, 1, M('8a5a34', 'plate', 'f2c040'))  # lapels
    a.mirror('chestplate', 'body', -3, 22.6, -4.2, 2.6, 2.2, 0.9, red)        # the bow tie
    a.box('chestplate', 'body', -0.9, 22.8, -4.5, 1.8, 1.8, 0.9, gold)
    a.mirror('chestplate', 'body', -5.8, 23.6, -1.6, 1.4, 4, 4.6, red)        # the high collar
    a.box('chestplate', 'body', -5, 23.6, 2.6, 10, 4.2, 1, red)
    a.mirror('chestplate', 'body', -5.4, 5, 2.8, 4.8, 18.6, 0.9, M('2a1c3c', 'plate', 'c89030'))  # gown tails
    a.pair('chestplate', 'arm', -10.4, 22, -3.5, 6.6, 3, 7, red)              # epaulettes
    for z in (-2.6, 0, 2.4):  # epaulette fringe
        a.pair('chestplate', 'arm', -10.6, 19.8, z, 0.8, 2.2, 0.9, gold)
    a.pair('chestplate', 'arm', -8.8, 12.4, -2.85, 5.3, 5.8, 5.7, wool)
    a.pair('chestplate', 'arm', -9.1, 17, -3.1, 5.9, 1.6, 6.2, white)
    base_legs(a, cloth, M('2e1c12', 'plate', 'c89030'), gold)
    a.pair('leggings', 'leg', -4.8, 6, -3.1, 5, 3.6, 1.2, wool)
    base_boots(a, M('4a2414', 'plate', 'c89030'), M('1e1210'), white)
    a.pair('boots', 'leg', -3.4, 2.2, -3.1, 2.8, 2, 0.6, gold)
    return a


# ------------------------------------------------------------------ Murphy Stalker: beanie, red lenses, claws
SCARF = M('5c101c', 'cloth')   # not shaded by the glasses above it, which left a dark top row


HOLDER = M('6a6680', 'cloth')  # plain gray behind the knee pads


SOLE = M('c8ccd8', 'flat')    # plain white, so no shaded rim makes one shoe look taller


def stalker():
    a = Set()
    knit, band = M('262432', 'cloth'), M('3a3748', 'plate', '14121c')
    sweater, black = M('b01c24', 'stripes', '141418'), M('1c1a24', 'plate', '50485c')
    lens, steel, brass = M('ff3040', 'glow'), M('dce2f0', 'metal'), M('7a5a30', 'plate', 'c8983c')
    helm(a, M('1a1822', 'cloth'), posts=False)
    a.box('helmet', 'head', -4.9, 31.4, -4.9, 9.8, 2.4, 9.8, knit)
    a.box('helmet', 'head', -4.2, 33.6, -3.8, 8.4, 2.2, 8.4, knit)
    a.box('helmet', 'head', -2.8, 35.6, -0.6, 5.6, 1.8, 6, knit)
    a.box('helmet', 'head', -5.1, 29.6, -5.1, 10.2, 2.2, 10.2, band)
    a.box('helmet', 'head', -4.8, 23.3, 3.2, 9.6, 1.4, 1.6, M('1a1822', 'cloth'))            # hood hem over the nape
    a.mirror('helmet', 'head', -4.8, 23.3, -3.4, 1.6, 1.4, 6.6, M('1a1822', 'cloth'))
    a.mirror('helmet', 'head', -4.9, 24, -4.9, 1.1, 6, 1.6, M('1a1822', 'cloth'))            # black strips, up into the beanie
    for x in (-3.8, 0.6):  # square glasses, strip to strip: bars that butt together round each burning lens
        for dx, dy, w, h in ((0, 2.6, 3.2, 0.7), (0, -0.35, 3.2, 1.05), (0, 0.7, 0.65, 1.9), (2.55, 0.7, 0.65, 1.9)):
            a.box('helmet', 'head', x + dx, 26 + dy, -5, w, h, 0.6, black)
        a.box('helmet', 'head', x + 0.55, 26.6, -4.7, 2.1, 2.1, 0.3, lens, glow=True)
    a.box('helmet', 'head', -0.6, 28, -5, 1.2, 1, 0.6, M('1c1a24', 'flat'))                              # bridge, frame to frame
    a.box('helmet', 'head', -4.4, 23.4, -5, 8.8, 2.4, 1.4, SCARF)                   # scarf
    base_chest(a, sweater)
    lower = M('141418', 'stripes', 'b01c24')  # the same knit, starting on a black band under the neckline
    a.box('chestplate', 'body', -4.75, 14.6, -3.1, 9.5, 7.9, 0.4, lower)               # the stripes, on one level
    a.box('chestplate', 'body', -4.75, 14.6, 2.75, 9.5, 7.9, 0.4, lower)                # and behind, over the cuffs
    a.box('chestplate', 'body', -4.75, 22.5, -3.1, 9.5, 2.15, 6.25, M('141418', 'cloth'))  # neckline, flush with the stripes
    a.pair('chestplate', 'arm', -10, 22, -3.3, 6.2, 2.8, 6.6, black)
    a.pair('chestplate', 'arm', -10, 20.6, -3.1, 5.4, 1.6, 6.2, black)                     # closes the shoulder gap
    a.pair('chestplate', 'arm', -8.5, 16, -2.5, 4.9, 3.2, 5, sweater)
    a.pair('chestplate', 'arm', -8.7, 11.8, -2.7, 5.2, 4.4, 5.4, black)           # down over the wrist
    base_legs(a, M('252330', 'cloth'), black, M('dce2f0', 'flat'), clasp=(11.65, 3.05, 0.3))   # buckle centred on the belt
    a.box('leggings', 'body', -4.6, 11.6, -2.85, 9.2, 3.1, 5.55, M('605d74', 'plate'))                         # belt behind the buckle
    a.pair('leggings', 'leg', -4.45, 9, -2.55, 4.45, 1.2, 5.1, M('b01c24', 'cloth'))
    a.pair('leggings', 'leg', -4.4, 5.6, -3.1, 4.4, 3, 1.2, HOLDER)         # centred on the leg
    for part, side in (('right_leg', -1), ('left_leg', 1)):  # trouser legs as wide as the boots below
        for c in a.parts['leggings'][part]:
            if abs(c.s[0] - 4.35) < 0.01:
                c.o, c.s = (c.o[0] - (0.1 if side < 0 else 0), c.o[1], c.o[2]), (c.s[0] + 0.1, c.s[1], c.s[2])
    # boots: one column, each layer the same size and butted to the next, so no ledges or slits
    for y, h, mat in ((-0.2, 0.75, M('4a4760', 'cloth')),  # gray cushion
                      (0.55, 1.25, SOLE), (1.7, 2.74, M('2e2a38', 'cloth')), (4.4, 2, SCARF)):
        front = -3.6 if y < 1.5 else -2.55  # only the sole reaches forward, as a toe
        a.pair('boots', 'leg', -4.45, y, front, 4.45, h, 2.55 - front, mat)
    for r, l in zip(a.parts['boots']['right_leg'], a.parts['boots']['left_leg']):  # both shoes exactly level
        l.o, l.s = (l.o[0], r.o[1], r.o[2]), (l.s[0], r.s[1], r.s[2])
    return a


# ------------------------------------------------------------------ MurphyQuest: a rune-lit golem
def drip(t, w, h):
    ink = (16, 14, 22)
    mid = w // 2
    t[1:4, mid - 2:mid + 2] = ink
    for x, end in ((mid - 2, h - 2), (mid, h - 1), (mid + 1, 5)):
        t[3:min(h, end), x] = ink


INSIGNIA = ('....#....',   # MurphyQuest's mark: a split disc on a stem
            '..#.###..',
            '.##.####.',
            '###.#.###',
            '#####.#.#',
            '.####.#..',
            '..###.#..',
            '....#....')


def insignia(t, w, h):
    top, left = max(0, (h - len(INSIGNIA)) // 2), (w - len(INSIGNIA[0])) // 2
    for y, row in enumerate(INSIGNIA[:h - top]):
        for x, c in enumerate(row):
            if c == '#' and 0 <= left + x < w:
                t[top + y, left + x] = (24, 22, 30)


def quest():
    a = Set()
    grey = M('6a6a7c', 'plate', 'a8a8b8')
    dark, stone = M('302e40'), M('7c7a8a', 'plate', '34323e')
    gem = M('48b0ff', 'glow')
    helm(a, grey)
    a.box('helmet', 'head', -5, 28.6, -5.4, 10, 2.4, 1.8, stone)                 # heavy brow
    a.box('helmet', 'head', -1.4, 29.4, -5.6, 2.8, 4.8, 10.6, dark)              # crest
    a.box('helmet', 'head', -3.6, 22.8, -5.2, 7.2, 2.4, 1.6, stone)
    for s in (-1, 1):
        a.horn('helmet', 'head', [(s * 5, 28.4, -0.6, 3), (s * 8, 30, -0.8, 2.4), (s * 9, 33.6, -1.4, 1.6),
                                  (s * 8.4, 36.2, -2, 1)], [dark, stone, grey], tip=gem)
    base_chest(a, grey)
    a.box('chestplate', 'body', -5, 17, -3.6, 10, 7.6, 1.2, stone)
    a.box('chestplate', 'body', -4.5, 14.8, -4.3, 9, 8, 0.8, M('9a98aa', 'plate', '4a4856'), decal=insignia)
    a.box('chestplate', 'body', -5.2, 14, -3.2, 10.4, 2.4, 6.4, dark)
    a.box('chestplate', 'body', -3.8, 17, 2.6, 7.6, 7, 1.8, stone)
    for x, y, h in ((-3.4, 22, 5), (-0.8, 23, 7), (2, 21, 5.4)):                 # crystals off the back
        a.box('chestplate', 'body', x, y, 4.2, 1.6, h, 1.6, gem, glow=True)
    a.pair('chestplate', 'arm', -10, 20.8, -3.3, 6.2, 4.2, 6.6, stone)           # pauldrons, close to the body
    a.pair('chestplate', 'arm', -10.3, 24.4, -2.8, 5.2, 1.5, 5.6, grey)
    a.pair('chestplate', 'arm', -10.3, 21.6, -1.2, 0.5, 2.6, 2.6, gem, glow=True)
    a.pair('chestplate', 'arm', -8.6, 16, -2.7, 5, 3, 5.4, dark)
    a.pair('chestplate', 'arm', -10, 11.2, -3.8, 6.6, 5.8, 7.6, grey)            # stone fists
    a.pair('chestplate', 'arm', -10.4, 12.4, -1.6, 0.6, 3.2, 3.2, gem, glow=True)
    base_legs(a, M('2a2838', 'cloth'), dark, stone)
    a.box('leggings', 'body', -0.8, 12.2, -3.5, 1.6, 1.8, 0.5, gem, glow=True)
    a.pair('leggings', 'leg', -5, 6.6, -3.4, 5.2, 4.8, 1.6, grey)
    a.pair('leggings', 'leg', -3.3, 8, -3.8, 1.8, 2, 0.5, gem, glow=True)
    base_boots(a, dark, M('23202c'), grey)
    a.pair('boots', 'leg', -5, 0, -4.4, 5.8, 3.2, 2.4, stone)
    a.pair('boots', 'leg', -3, 3.2, -3.2, 2, 1.8, 0.6, gem, glow=True)
    return a


# ------------------------------------------------------------------ Jagg: the crowned champion
def sigil(t, w, h):
    red = ramp5('c02018')[2]
    mid = w // 2
    t[1:h - 1, mid - 1:mid + 1] = red
    t[h - 3, mid - 3:mid + 3] = red
    t[h - 4, mid - 3] = t[h - 4, mid + 2] = red


def regalia():
    a = Set()
    white = M('dcd6e0', 'plate', 'e0a830')
    plain, gold = M('d4d0dc'), M('e8b838', 'metal')
    red, deep = M('a81820', 'plate', 'e0a830'), M('6a0c14', 'cloth')
    ruby = M('ff3030', 'glow')
    helm(a, white)
    a.box('helmet', 'head', -5.2, 30.4, -5.2, 10.4, 2, 10.4, red)
    for x, h in ((-5, 4.2), (-2.6, 2.6), (-0.9, 6), (1.2, 2.6), (3.4, 4.2)):     # the crown
        a.box('helmet', 'head', x, 32.4, -5, 1.6, h, 1.6, gold)
        a.box('helmet', 'head', x + 0.3, 32.4 + h, -4.7, 1, 0.8, 1, gold)
    a.mirror('helmet', 'head', -5, 32.4, -1.2, 1.4, 3.6, 1.6, gold)
    a.mirror('helmet', 'head', -5, 32.4, 3, 1.4, 2.8, 1.6, gold)
    a.box('helmet', 'head', -1.2, 30.2, -5.7, 2.4, 2.4, 0.6, ruby, glow=True)
    for s in (-1, 1):
        a.horn('helmet', 'head', [(s * 5.4, 28, 0, 2.4), (s * 8.2, 29.6, -0.4, 1.8), (s * 9.4, 32.8, -1, 1.2),
                                  (s * 9, 35.6, -1.6, 0.8)], [plain, plain, gold])
    base_chest(a, red)
    a.box('chestplate', 'body', -5.2, 18, -3.8, 10.4, 6.6, 1.3, white, decal=sigil)
    a.pair('chestplate', 'arm', -12, 21.4, -4, 8.4, 3.8, 8, white)
    a.pair('chestplate', 'arm', -10.4, 25, -3, 6, 2.2, 6, red)
    a.pair('chestplate', 'arm', -8.5, 15.8, -2.55, 4.9, 3.4, 5.1, red)
    a.pair('chestplate', 'arm', -9.2, 12.2, -3.2, 6, 4, 6.4, white)
    a.box('chestplate', 'body', -6.2, 21.8, 2.8, 12.4, 3, 1.4, white)
    a.box('chestplate', 'body', -6.4, 7, 3.4, 12.8, 15.2, 0.9, red)              # the cape
    for x, y, h in ((-7, 2.4, 4.8), (-2.4, 3.6, 3.6), (2.2, 2, 5.2)):
        a.box('chestplate', 'body', x, y, 3.8, 4.8, h, 0.9, deep)
    base_legs(a, red, gold, ruby)
    a.box('leggings', 'body', -2.6, 5.4, -3.3, 5.2, 6.2, 0.7, red, decal=sigil)
    base_boots(a, white, M('7a6a60'), red)
    a.pair('boots', 'leg', -3.2, 1.8, -3.1, 2.4, 2.2, 0.6, ruby, glow=True)
    return a


# ------------------------------------------------------------------ depth
def detail(a, plate, rim, stud, crest=True, lames=True, light=False, throat=True, knee=(-3.8, 3.6, -3, 2), hips=True, cuffs=True, dot=-8.2, toe=True):
    """Layered armour over a set: collar, stacked plates, joint cops, hip plates and rivets."""
    if crest:  # a ridge over the crown and a layered guard over each ear
        a.box('helmet', 'head', -1, 32.8, -4.4, 2, 0.8, 9, rim)
        a.mirror('helmet', 'head', -5.4, 26.2, -1.6, 0.7, 3.4, 3.4, plate)
    # the gorget: a collar in two steps
    a.box('chestplate', 'body', -4.2, 23.6, -3.5, 8.4, 1.4, 1.2, plate)
    if throat:
        a.box('chestplate', 'body', -2.8, 22.6, -4, 5.6, 1.2, 0.8, rim)
    if throat:
        a.mirror('chestplate', 'body', -4.9, 23.6, -2.4, 1.2, 1.8, 5, rim)
    if light:  # just enough for depth: under-plate and stud on the shoulder, knee cop, layered toe
        a.pair('chestplate', 'arm', -10.2, 19.4, -3.1, 5.6, 1.4, 6.2, plate)
        if dot is not None:
            a.pair('chestplate', 'arm', dot, 22.4, -4.1, 1.4, 1.4, 1, stud)
        if cuffs:
            a.pair('chestplate', 'arm', -9, 12.6, -3.1, 5.6, 0.8, 6.2, rim)
        a.pair('leggings', 'leg', knee[0], 5.6, -3.4, knee[1], 2.6, 1.2, rim)
        a.pair('leggings', 'leg', knee[2], 6, -3.9, knee[3], 1.8, 0.6, plate)
        if hips:
            a.pair('leggings', 'leg', -5.2, 8.8, -2.2, 1, 3.4, 4.4, plate)
        if toe:
            a.pair('boots', 'leg', -4.2, 1.2, -3.9, 4.4, 1.2, 1.4, plate)
        return
    if lames:  # overlapping bands down the belly, each a little proud of the one below
        for i, (w, y) in enumerate(((8.2, 16), (6.8, 14.2))):
            a.box('chestplate', 'body', -w / 2, y, -3.45 + i * 0.3, w, 1.9, 1, plate)
    for i, y in enumerate((14.6, 17.4, 20.2)):  # the spine
        a.box('chestplate', 'body', -1, y, 2.5 + i * 0.3, 2, 2.2, 1, rim)
    # shoulders: two more plates stepping down under the pauldron, with a stud
    a.pair('chestplate', 'arm', -10.2, 19.4, -3.1, 5.6, 1.4, 6.2, plate)
    a.pair('chestplate', 'arm', -8.2, 22.4, -4.1, 1.4, 1.4, 1, stud)
    a.pair('chestplate', 'arm', -9.4, 15.4, -1.2, 1, 2.2, 2.4, rim)          # elbow
    a.pair('chestplate', 'arm', -9, 12.6, -3.1, 5.6, 0.8, 6.2, rim)
    # hips and knees
    a.pair('leggings', 'leg', -5.2, 8.6, -2.2, 1, 3.8, 4.4, plate)
    a.pair('leggings', 'leg', -4.4, 8.6, -3, 4.4, 3, 0.8, plate)
    a.pair('leggings', 'leg', -3.8, 5.6, -3.4, 3.6, 2.6, 1.2, rim)
    a.pair('leggings', 'leg', -3, 6, -3.9, 2, 1.8, 0.6, plate)
    # boots: a shin ridge, a layered toe and a heel spur
    a.pair('boots', 'leg', -2.7, 1.8, -3.1, 1.4, 3.2, 0.7, rim)
    a.pair('boots', 'leg', -4.2, 1.2, -3.9, 4.4, 1.2, 1.4, plate)


DETAIL = {
    'pixel': lambda: dict(plate=M('7a3014'), rim=M('d8842c'), stud=M('ffc850', 'metal')),
    'tweed': lambda: dict(plate=M('6a3e28'), rim=M('c89030', 'metal'), stud=M('f2c040', 'metal'),
                          crest=False),
    'dreamweave': lambda: dict(plate=M('2a2834'), rim=M('6a1420'), stud=M('c8d0e0', 'metal'),
                               crest=False, lames=False, throat=False, hips=False, cuffs=False, dot=None, toe=False,
                              knee=(-3.8, 3.2, -3, 1.6)),  # knee caps centred on the leg as seen, -2.2
    'titan': lambda: dict(plate=M('6a6a7c'), rim=M('3a3848'), stud=M('b8b8c8', 'metal'),
                          crest=False),
    'regalia': lambda: dict(plate=M('dcd6e0'), rim=M('e0a830', 'metal'), stud=M('c02028'),
                            crest=False),
}


SETS = {'pixel': roach, 'tweed': tweed, 'dreamweave': stalker, 'titan': quest, 'regalia': regalia}


# ------------------------------------------------------------------ atlas + java
# the light that runs in veins through some sets' plates
VEINS = {'pixel': '3affa0', 'titan': '48b0ff'}


def vein(t, colour, rng):
    """A short right-angled crack of light with a brighter node at its end; returns where it lies."""
    h, w = t.shape[:2]
    lit = np.zeros((h, w), bool)
    x, y = int(rng.integers(1, w - 1)), 1
    while y < h - 1:
        lit[y, x] = True
        if rng.random() < 0.35:
            x = int(np.clip(x + rng.choice((-1, 1)), 1, w - 2))
            lit[y, x] = True
        y += 1
    t[lit] = rgb(colour)
    t[y - 1, x] = ramp5(colour)[4]
    lit[y - 1, x] = True
    return lit


def occlusion(tile, cube, side, others):
    """Darken the parts of a face that another plate overlaps or overhangs."""
    (x, y, z), (w, h, d) = cube.o, cube.s
    th, tw = tile.shape[:2]
    u = (np.arange(tw) + 0.5) / tw
    v = (np.arange(th) + 0.5) / th
    U, V = np.meshgrid(u, v)
    one = np.ones_like(U)
    pos, normal = {'front': ((x + U * w, y + h - V * h, z * one), (0, 0, -1)),
                   'back': ((x + w - U * w, y + h - V * h, (z + d) * one), (0, 0, 1)),
                   'right': ((x * one, y + h - V * h, z + d - U * d), (-1, 0, 0)),
                   'left': (((x + w) * one, y + h - V * h, z + U * d), (1, 0, 0)),
                   'top': ((x + U * w, (y + h) * one, z + d - V * d), (0, 1, 0)),
                   'bottom': ((x + U * w, y * one, z + V * d), (0, -1, 0))}[side]
    hits = np.zeros_like(U)
    samples = [(0.3, 0, 0), (0.7, 0, 0), (0.4, 0.8, 0), (1.0, 1.6, 0), (0.4, 0, 0.8), (0.4, 0, -0.8)]
    for out, up, along in samples:
        p = [pos[i] + normal[i] * out for i in range(3)]
        if normal[1] == 0:
            p[1] = p[1] + up
            p[0 if normal[2] else 2] = p[0 if normal[2] else 2] + along
        inside = np.zeros_like(U, bool)
        for o in others:
            if o is cube:
                continue
            (ox, oy, oz), (ow, oh, od) = o.o, o.s
            inside |= ((p[0] > ox) & (p[0] < ox + ow) & (p[1] > oy) & (p[1] < oy + oh) & (p[2] > oz) & (p[2] < oz + od))
        hits += inside
    out = tile.astype(np.float32)
    k = np.clip(hits / 3, 0, 1)[..., None]
    out[..., :3] *= 1 - k * np.array([0.48, 0.55, 0.38], np.float32)
    return out.astype(np.uint8)


PLAIN = ('pixel', 'tweed', 'dreamweave')  # calmer sets: no added layers, flat plates


def grain(art, style, rng, smooth=False):
    """Surface texture only: soft mottling, speckle and hammered pits. Draws no lines or trim."""
    h, w = art.shape[:2]
    soft = rng.choice((-0.11, -0.05, 0.0, 0.05, 0.1), ((h + 2) // 3 + 1, (w + 2) // 3 + 1))
    oy, ox = rng.integers(3, size=2)
    k = 1 + soft.repeat(3, 0).repeat(3, 1)[oy:oy + h, ox:ox + w]
    if smooth:
        return art * (1 + (k - 1) * 0.45)[..., None]
    if style == 'stripes':  # knit, not blotches: the big soft patches read as dirty smudges
        k = 1 + (k - 1) * 0.2
    k += rng.choice((-0.09, 0.0, 0.08), (h, w), p=(0.2, 0.62, 0.18)) * (0.4 if style == 'stripes' else 1)
    if style in ('plate', 'metal'):
        for _ in range(w * h // 26):  # a dent: dark pixel, its lower lip catching the light
            y, x = int(rng.integers(h)), int(rng.integers(w))
            k[y, x] -= 0.2
            if y + 1 < h:
                k[y + 1, x] += 0.16
    elif style in ('cloth', 'stripes'):
        k += np.where((np.indices((h, w)).sum(0) % 2) == 0, 0.05, -0.05)
    return art * k[..., None]


SMOOTH = ('tweed',)


def centre_seam(a):
    """End every leg layer that reaches the middle on the same line, so the two legs meet in one straight seam."""
    for slot in ('leggings', 'boots'):
        for part, side in (('right_leg', -1), ('left_leg', 1)):
            for c in a.parts[slot][part]:
                (x, y, z), (w, h, d) = c.o, c.s
                inner = x + w if side < 0 else x
                if side * inner < 0.3:  # reaches, or all but reaches, the middle
                    lap = 0.12  # a hair past the middle, so nothing shows through the seam
                    c.o, c.s = (x if side < 0 else -lap, y, z), ((-x if side < 0 else x + w) + lap, h, d)


def trim_shoulders(a, edge=4.75):
    """Stop the shoulder plates at the side of the sweater, so their inner corners do not poke out of the chest."""
    for part, side in (('right_arm', -1), ('left_arm', 1)):
        for c in a.parts['chestplate'][part]:
            (x, y, z), (w, h, d) = c.o, c.s
            if c.mat[1] in ('plate', 'stripes') and y >= 19 and (x + w > -edge if side < 0 else x < edge):
                c.o, c.s = (x if side < 0 else edge, y, z), (-edge - x if side < 0 else x + w - edge, h, d)


def separate_faces(a, gap=0.06):
    """Two faces on one plane fight over each pixel and show as speckles: nudge the later one outwards."""
    for part in PIVOT:
        # arms rest against the body, so theirs must clear its faces as well as each other's
        done = [c for s in SLOTS for c in a.parts[s]['body']] if part.endswith('arm') else []
        for slot in SLOTS:
            for c in a.parts[slot][part]:
                if slot == 'boots':  # built to butt together; nudging them would reopen ledges
                    done.append(c)
                    continue
                lo, hi = list(c.o), [o + s for o, s in zip(c.o, c.s)]
                for _ in range(8):
                    moved = False
                    for p in done:
                        top = [o + s for o, s in zip(p.o, p.s)]
                        for ax in range(3):
                            if any(min(hi[i], top[i]) - max(lo[i], p.o[i]) < 0.05 for i in range(3) if i != ax):
                                continue
                            for face, other, out in ((lo, p.o, -1), (hi, top, 1)):
                                seam = ax == 0 and part.endswith('leg') and abs(face[ax]) < 0.15
                                if not seam and abs(face[ax] - other[ax]) < gap * 0.6:
                                    face[ax] = other[ax] + out * gap
                                    moved = True
                    if not moved:
                        break
                c.o, c.s = tuple(lo), tuple(h - l for l, h in zip(lo, hi))
                done.append(c)


def build(name):
    a = SETS[name]()
    detail(a, light=name in PLAIN, **DETAIL[name]())
    if name == 'dreamweave':
        centre_seam(a)
        trim_shoulders(a)
        separate_faces(a)
    cubes = [c for s in SLOTS for p in PIVOT for c in a.parts[s][p]]
    width = 128
    pos, height = pack(cubes, width)
    while height > width:
        width *= 2
        pos, height = pack(cubes, width)
    atlas = np.zeros((height * S, width * S, 4), np.uint8)
    glow = np.zeros_like(atlas)
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    arms = {id(c) for s in SLOTS for p in ('right_arm', 'left_arm') for c in a.parts[s][p]}
    home = {id(c): [o for s in SLOTS for o in a.parts[s][p]] for s in SLOTS for p in PIVOT for c in a.parts[s][p]}
    for c, (u, v) in zip(cubes, pos):
        c.uv = (u, v)
        for side, (fx, fy, fw, fh) in face_rects(u, v, *c.s).items():
            x0, y0 = int(round(fx * S)), int(round(fy * S))
            w, h = int(round((fx + fw) * S)) - x0, int(round((fy + fh) * S)) - y0
            if w <= 0 or h <= 0:
                continue
            cw, ch = w, h
            art = np.asarray(pixels(c.mat, cw, ch, rng, name in PLAIN, name in SMOOTH), np.float32).copy()
            if c.decal and side == 'front':
                uw, uh = max(1, int(round(fw))), max(1, int(round(fh)))
                mark = np.full((uh, uw, 3), -1.0, np.float32)
                c.decal(mark, uw, uh)
                big = np.asarray(Image.fromarray(np.uint8(mark[..., 0] >= 0) * 255).resize((cw, ch), Image.NEAREST)) > 0
                col = np.stack([np.asarray(Image.fromarray(mark[..., i].clip(0, 255).astype(np.uint8))
                                           .resize((cw, ch), Image.NEAREST)) for i in range(3)], -1)
                art[big] = col[big]
                art[big & ~np.roll(big, 1, 0)] = np.minimum(255, art[big & ~np.roll(big, 1, 0)] * 1.35)
            if c.mat[1] not in ('glow', 'void'):
                art = grain(art, c.mat[1], np.random.default_rng(zlib.crc32(f'{name}{u},{v}{side}'.encode())), name in SMOOTH)
            if c.mat == SCARF and side == 'top' and ch > 1:
                art[-1] = art[-2]  # cloth darkens a face's last row, which here is the lip seen from the front
            lit = None
            if name in VEINS and c.mat[1] == 'plate' and cw >= 7 and ch >= 7 and rng.random() < (0.2 if name in PLAIN else 0.4):
                lit = vein(art, VEINS[name], rng)
            small = np.dstack([art.clip(0, 255).astype(np.uint8), np.full((ch, cw), 255, np.uint8)])
            if c.mat[1] not in ('glow', 'void') and c.mat not in (HOLDER, SOLE) and not (c.mat == SCARF and side in ('front', 'top')) and not (
                    name == 'dreamweave' and c.mat[1] == 'stripes'):  # plate shadows smudged the sweater
                small = occlusion(small, c, side, home[id(c)])
            if name == 'dreamweave' and id(c) in arms and c.mat[1] == 'plate' and c.mat[2] and cw >= 6 and ch >= 6:
                ring = np.ones((ch, cw), bool)  # the same light gray all the way round, on every face
                ring[1:-1, 1:-1] = False
                small = small.copy()
                speckle = np.random.default_rng(zlib.crc32(f'ring{u},{v}{side}'.encode()))  # worn, not flat
                shade = speckle.choice((0.76, 0.87, 1.0, 1.0, 1.12), int(ring.sum()))[:, None]
                small[ring, :3] = (ramp5(c.mat[2])[3] * shade).clip(0, 255).astype(np.uint8)
            tile = np.asarray(Image.fromarray(small, 'RGBA').resize((w, h), Image.NEAREST))
            atlas[y0:y0 + h, x0:x0 + w] = tile
            if c.lit:
                glow[y0:y0 + h, x0:x0 + w] = tile
            elif lit is not None:
                m = np.asarray(Image.fromarray(lit).resize((w, h), Image.NEAREST))
                glow[y0:y0 + h, x0:x0 + w][m] = tile[m]
    return a, width, height, Image.fromarray(atlas, 'RGBA'), Image.fromarray(glow, 'RGBA') if glow.any() else None


def java_slot(name, slot, a, tw, th):
    out = [f'    private static LayerDefinition {name}_{slot}() {{',
           '        MeshDefinition mesh = HumanoidModel.createMesh(CubeDeformation.NONE, 0.0F);',
           '        PartDefinition root = mesh.getRoot();']
    for part, (px, py, pz) in PIVOT.items():
        builder = 'CubeListBuilder.create()'
        for c in a.parts[slot][part]:
            (x, y, z), (w, h, d) = c.o, c.s
            builder += (f'\n                .texOffs({c.uv[0]}, {c.uv[1]}).addBox({jf(x - px)}, {jf(-(y + h - py))}, '
                        f'{jf(z - pz)}, {jf(w)}, {jf(h)}, {jf(d)})')
        out.append(f'        root.addOrReplaceChild("{part}", {builder},\n                '
                   f'PartPose.offset({jf(px)}, {jf(24 - py)}, {jf(pz)}));')
    out.append('        root.addOrReplaceChild("hat", CubeListBuilder.create(), PartPose.ZERO);')
    out += [f'        return LayerDefinition.create(mesh, {tw}, {th});', '    }', '']
    return out


def write(assets):
    out = ['package com.nicoverse.client.model;', '', '// Generated by tools/armor.py - edit that instead.',
           'import net.minecraft.client.model.HumanoidModel;', 'import net.minecraft.client.model.geom.PartPose;',
           'import net.minecraft.client.model.geom.builders.*;', '', 'public final class ArmorData {']
    cases, glowing = [], []
    for name in SETS:
        a, tw, th, tex, glow = build(name)
        tex.save(os.path.join(assets, f'textures/models/armor/{name}.png'), optimize=True)
        # a blank map if nothing shines, so a stale one is never drawn
        (glow or Image.new('RGBA', tex.size)).save(os.path.join(assets, f'textures/models/armor/{name}_glow.png'),
                                                     optimize=True)
        if glow:
            glowing.append(name)
        for slot in SLOTS:
            out += java_slot(name, slot, a, tw, th)
            cases.append(f'            case "{name}_{slot}" -> {name}_{slot}();')
    out += ['    /** key is set_piece, e.g. "titan_boots". */', '    public static LayerDefinition layer(String key) {',
            '        return switch (key) {'] + cases + [
        '            default -> throw new IllegalArgumentException(key);', '        };', '    }', '}', '']
    with open(os.path.join(ROOT, 'src/main/java/com/nicoverse/client/model/ArmorData.java'), 'w') as f:
        f.write('\n'.join(out))


# ------------------------------------------------------------------ preview on a mannequin
def preview(path):
    sheet = Image.new('RGB', (1200, 520 * len(SETS)), (58, 62, 74))
    for row, name in enumerate(SETS):
        a, tw, th, tex, glow = build(name)
        # the mannequin lives in a spare corner added below the armor atlas
        big = Image.new('RGBA', (tex.width, tex.height + 4 * S), (0, 0, 0, 0))
        big.paste(tex, (0, 0))
        ImageDraw.Draw(big).rectangle([0, tex.height, tex.width, big.height], fill=(196, 150, 120, 255))
        gbig = None
        if glow:
            gbig = Image.new('RGBA', big.size)
            gbig.paste(glow, (0, 0))
        parts = []
        body = {'head': (-4, 24, -4, 8, 8, 8), 'body': (-4, 12, -2, 8, 12, 4), 'right_arm': (-8, 12, -2, 4, 12, 4),
                'left_arm': (4, 12, -2, 4, 12, 4), 'right_leg': (-3.9, 0, -2, 4, 12, 4), 'left_leg': (-0.1, 0, -2, 4, 12, 4)}
        total = th + 4
        for part, pivot in PIVOT.items():
            skin = C(*body[part], None)
            skin.uv = (0, th)
            skin.s_override = True
            cubes = [c for s in SLOTS for c in a.parts[s][part]]
            parts.append(P(part, pivot, cubes + [skin]))
        for col, yaw in enumerate((0, 35, 180)):
            im = _render(parts, big, gbig, tw, total, th, yaw)
            sheet.paste(im, (col * 400, row * 520))
    sheet.save(path)


def _render(parts, tex, glow, tw, th, skin_row, yaw):
    # the mannequin samples a flat patch: give it a tiny box so every face stays inside that patch
    import gen_models
    original = gen_models.face_rects

    def rects(u, v, w, h, d):
        if v == skin_row and u == 0:
            return {k: (1, skin_row + 1, 2, 2) for k in ('top', 'bottom', 'right', 'front', 'left', 'back')}
        return original(u, v, w, h, d)
    gen_models.face_rects = rects
    try:
        return render(parts, tex, glow, tw, th, yaw, size=(400, 520))
    finally:
        gen_models.face_rects = original


if __name__ == '__main__':
    preview(sys.argv[1])
