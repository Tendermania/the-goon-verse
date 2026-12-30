"""Geek Squad: a pocket MurphyQuest. He wears the big man's head (same curls, skin and square spectacles), with the
goatee, blue electric eyes, badge suit and purple cape of the artist's Geek Squad sheet, painted in the same manner."""
import os

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
from scipy import ndimage

import quest_art as q
import stalker_art
from models import C, P
from stalker_art import PPU, pix, tone, lit, rim, speckle, rgba, _separate, _neighbours

SUIT, PLATE, CAPE, METAL, BADGE = '212333', '363a56', '3c137e', '6e6d78', '0f0d18'
BLUE, VIOLET = np.array((54, 150, 255), np.float32), np.array((140, 60, 236), np.float32)
SHIFT = 7                                   # his head sits this much lower than it does in quest_art's numbers

# ------------------------------------------------------------------ the artist's armour, at a hard pixel grain
SHEET = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sheets', 'geek_squad.png')
ART_PPU = PPU                                # the same pixel size as MurphyQuest
_CACHE = {}


def _crop(box, w, h):
    """A piece of the sheet brought down to w x h hard pixels, its bevels and seams kept sharp."""
    key = (box, w, h)
    if key not in _CACHE:
        src = Image.open(SHEET).convert('RGB').crop(box).resize((w, h), Image.LANCZOS)
        src = src.filter(ImageFilter.UnsharpMask(radius=1.0, percent=80, threshold=3))
        src = ImageEnhance.Contrast(src).enhance(1.08)
        a = np.asarray(ImageEnhance.Brightness(src).enhance(1.16), np.float32)
        if min(w, h) >= 6:                            # calmer stone: fewer tones, less speckle; the lights stay sharp
            calm = np.round(ndimage.median_filter(a, size=(3, 3, 1)) / 14) * 14
            stone = (a.max(axis=2) - a.min(axis=2) < 60) & (a.max(axis=2) < 150)
            a = np.where(stone[..., None], a * 0.2 + calm * 0.8, a)
        _CACHE[key] = a
    return _CACHE[key]


def _lights(out):
    """The blue and violet on the sheet shine in the dark."""
    r, g, b = out[..., 0], out[..., 1], out[..., 2]
    on = (b > 170) & (b - g > 50)
    glow = np.zeros(out.shape[:2] + (4,), np.float32)
    glow[on, :3], glow[on, 3] = out[on], 255
    return glow


# MurphyQuest paints in a few flat tones; so does the suit: deep gap, plate, raised plate, lit bevel
DARK = 0.6                                   # how deep the whole stone suit sits; the grain scales with it
TONES = np.array(((17, 19, 34), (25, 27, 49), (36, 40, 71), (56, 61, 106)), np.float32) * DARK     # close steps: darks blend
BOLT = np.array(((24, 70, 170), (46, 150, 255), (150, 226, 255), (58, 24, 130), (146, 62, 240), (214, 160, 255)),
                np.float32)                                # dim, lit and hot, in blue then violet


def _plates(box, w, h):
    """The sheet box at w x h pixels, sorted: which tone of armour each pixel is, where the lightning runs and
    whether it is violet or blue."""
    key = ('plates', box, w, h)
    if key not in _CACHE:
        src = Image.open(SHEET).convert('RGB').crop(box)
        big = np.asarray(src.resize((w * 3, h * 3), Image.LANCZOS), np.float32)
        r, g, b = big[..., 0], big[..., 1], big[..., 2]
        on = (b > 140) & (b - g > 45)
        cells = lambda a: a.reshape((h, 3, w, 3) + a.shape[2:]).swapaxes(1, 2).reshape((h, w, 9) + a.shape[2:])
        lit_cells = cells(on)
        count = lit_cells.sum(axis=2)
        violet = (cells(r) * lit_cells).sum(axis=2) > (cells(g) * lit_cells).sum(axis=2) + 15 * count
        stone = np.median(cells(np.where(on, 18.0, big.mean(axis=2))), axis=2)      # armour alone
        stone = ndimage.median_filter(stone, 3)
        _CACHE[key] = (np.digitize(stone, (13, 27, 50)), count >= 3, violet)
    return _CACHE[key]


def stone(f):
    """Stone grain on the suit's own pixels: mottled blocks, fine speckle, chipped pits with a lit edge under each."""
    pit = f.rng.random((f.h, f.w)) < 0.06
    grain = 1.0 + q._patches(f, 3, 0.2) + q._patches(f, 1, 0.1)
    grain = np.where(pit, grain * 0.74, grain)
    under = np.roll(pit, 1, 0)
    under[0] = False
    return np.where(under & ~pit, grain * 1.24, grain)


def current(f, out, bolt_):
    """The lightning in the seams: a white-hot spine, short forks, a two-step glow bleeding into the stone, and a
    colour that slides between blue and violet as it travels."""
    along = f.y + np.abs(f.x if f.side in ('front', 'back') else f.z) * 0.6
    v = np.clip(np.sin(along * np.pi / 2.6) * 1.7, -1, 1)[..., None] * 0.5 + 0.5          # 0 blue .. 1 violet
    dim, mid, hot = (BOLT[i] * (1 - v) + BOLT[i + 3] * v for i in range(3))

    def shifted(m, dy, dx):
        r = np.zeros_like(m)
        h, w = m.shape
        r[max(dy, 0):h + min(dy, 0), max(dx, 0):w + min(dx, 0)] = m[max(-dy, 0):h + min(-dy, 0), max(-dx, 0):w + min(-dx, 0)]
        return r

    pick = f.rng.random(bolt_.shape)
    fork = np.zeros_like(bolt_)                      # no loose twigs: they read as stray purple bumps
    lit_ = bolt_ | fork
    near = ndimage.binary_dilation(lit_) & ~lit_
    far = ndimage.binary_dilation(lit_, iterations=2) & ~lit_ & ~near
    out[far] = out[far] * 0.82 + dim[far] * 0.18
    out[near] = out[near] * 0.52 + dim[near] * 0.48
    out[fork] = (dim * 0.35 + mid * 0.65)[fork]
    out[bolt_] = mid[bolt_]
    spine = bolt_ & ~shifted(bolt_, 0, 1)                                  # one bright thread along each seam
    out[spine] = (hot * 0.55 + mid * 0.45)[spine]
    node = spine & (pick > 0.86)
    out[node] = (hot * 0.6 + 255 * 0.4)[node]


# ------------------------------------------------------------------ the lightning on his front
# One connected set, as seen from the front: (x, y) points, the colour at each height (0 blue, 1 violet, rising) and
# the half width. Each line starts on another, so nothing is left loose.
ARC = ((4.3, 17.1), (3.4, 16.3), (2.5, 16.55), (1.7, 16.0), (0.85, 16.15), (0.0, 15.9))


def _side(m, inner, lower):
    """The lines of one half of him; m is -1 for his right (negative x) and 1 for his left."""
    flip = lambda pts: tuple((m * x, y) for x, y in pts)
    trunk = ((8.4, 22.2), (8.4, 19.9), (9.15, 19.05), (8.6, 18.4), (9.2, 17.75), (8.7, 16.9), (9.35, 16.15), (10.3, 15.75),
             (11.2, 14.6))                                             # down the arm, pauldron to cuff
    outer = ((8.4, 20.5), (9.6, 19.85), (10.6, 20.2), (11.9, 21.2))     # a fork to the arm's outer edge
    across = ((8.4, 20.5), (7.2, 20.45), (6.4, 20.3), (5.8, 19.5), (5.2, 18.5), (4.75, 17.8), (4.3, 17.1),
              (3.85, 16.5)) + lower                  # over to the chest, wide of the badge, and down to the belt
    return ((flip(trunk), ((16.4, 1), (18.6, 0)), 0.21),
            (flip(outer), ((20.0, 0), (20.9, 1)), 0.21),
            (flip(across), inner, 0.21),
            (flip(ARC), None, 0.29))                                    # the thick arc, meeting its twin in the middle


BOLTS = (_side(-1, ((12.6, 1), (15.0, 1), (16.8, 0), (18.0, 0), (19.2, 1), (20.6, 0)),
               ((3.5, 16.5), (3.5, 14.8), (4.45, 13.85), (4.85, 13.4), (4.85, 12.1)))
         + _side(1, ((12.6, 1), (15.0, 1), (16.8, 0), (18.0, 0), (19.2, 1), (20.6, 0)),
                 ((3.2, 16.4), (2.85, 15.8), (2.85, 15.0), (3.85, 14.2), (4.5, 13.3), (4.5, 12.1)))
         + ((((0.0, 15.9), (0.35, 15.35), (-0.3, 14.7), (0.2, 14.1), (0.0, 13.3)), None, 0.21),))


def _back(m):
    """The back of one arm: one bolt, shoulder to cuff, every branch joined to it. m as in _side."""
    flip = lambda pts: tuple((m * x, y) for x, y in pts)
    return ((flip(((8.4, 22.3), (8.4, 20.6), (8.9, 19.5), (9.7, 18.7))), ((19.2, 0), (20.8, 1)), 0.21),
            (flip(((8.4, 20.6), (7.4, 20.9), (6.4, 21.6))), ((19.2, 0), (20.8, 1)), 0.21),
            (flip(((9.7, 18.7), (10.5, 19.5), (11.9, 20.2))), ((19.2, 0), (20.8, 1)), 0.21),   # out to the arm's edge
            (flip(((9.7, 18.7), (9.3, 17.6), (9.0, 16.5), (10.1, 15.9), (11.4, 14.5))), ((16.0, 1), (18.2, 0)), 0.21))


BACK_BOLTS = _back(-1) + _back(1)

# the outer side of each arm, pauldron to cuff, unbroken
ARM_SIDE = ((((-0.6, 22.3), (-0.6, 20.8), (0.5, 20.0), (1.6, 19.5), (1.9, 18.6), (0.8, 17.9), (-0.5, 17.3),
              (-1.3, 16.4), (-0.8, 15.5), (-1.6, 14.4)),
             ((14.0, 1), (16.2, 0), (19.4, 0), (21.6, 1)), 0.21),)
# the outer side of each leg, belt to boot
LEG_SIDE = ((((-0.3, 12.3), (-0.8, 10.7), (0.3, 9.5), (0.8, 8.2), (0.0, 7.0), (0.6, 5.8), (-0.4, 4.6), (0.3, 3.4),
              (0.0, 2.7)), ((4.4, 0), (6.4, 1), (7.8, 1), (9.8, 0)), 0.21),)


def _leg_front(m):
    pts = (((2.2, 12.3), (1.8, 11.2), (3.2, 10.5), (2.6, 9.7), (4.1, 8.6), (2.4, 8.0), (3.6, 6.9), (1.5, 5.9),
            (2.4, 5.4), (1.7, 4.5), (3.6, 3.8), (2.6, 2.7)) if m < 0 else
           ((2.2, 12.3), (3.0, 11.5), (1.6, 10.3), (3.3, 9.2), (2.7, 8.6), (4.2, 7.3), (2.1, 6.5), (2.9, 5.8),
            (1.4, 4.7), (3.3, 4.0), (2.2, 3.4), (2.6, 2.7)))                   # each leg strikes its own way
    calm = ((2.2, 12.3), (2.2, 10.6), (3.0, 9.4), (3.6, 8.0), (3.1, 6.8), (2.5, 5.6), (3.1, 4.4), (2.5, 3.3), (2.6, 2.7))
    cx, cy = np.array(calm[::-1]).T
    pts = tuple((float(np.interp(y, cy, cx)) * 0.55 + x * 0.45, y) for x, y in pts)         # kinked, not frantic
    return ((tuple((m * x, y) for x, y in pts), ((4.4, 0), (6.4, 1), (7.8, 1), (9.8, 0)), 0.21),)


def limb(paint, front=None, back=None, side=None):
    """A limb's painter with its front, back and outer-side lines."""
    for faces, bolts in ((('front',), front), (('back',), back), (('left', 'right'), side)):
        if bolts:
            paint = linked(paint, faces, bolts)
    return paint


def _jag(at, seed):
    """Sharp, irregular kinks between -1 and 1 along an axis, the same every build."""
    knots = np.arange(0.0, 44.0, 0.9)
    kinks = np.random.default_rng(seed).uniform(0.4, 1.0, knots.size) * np.where(np.arange(knots.size) % 2, 1, -1)
    return np.interp(at, knots, kinks)


_DRAWN = {}


THICK = 0.21                                  # half the width of an ordinary bolt, in model units


def _segments(bolts, front):
    """One set of bolts as short straight pieces with their kinks in: start, step, half width, colour mix."""
    key = (id(bolts), front)
    if key not in _DRAWN:
        rows = []
        for points, stops, half in bolts:
            pts = np.array(points, float)
            line = []
            for a, b in zip(pts, pts[1:]):
                line.extend(np.linspace(a, b, max(2, int(np.hypot(*(b - a)) / 0.3) + 1), endpoint=False))
            px, py = np.array(line + [pts[-1]]).T
            calm = np.where(front & (py < 14.2) & (np.abs(px) < 1.3), 0.0, 1.0)          # hold the buckle end
            qx, qy = px + _jag(py, 1) * 0.3 * calm, py + _jag(px + 20.0, 2) * 0.18 * calm
            if front:       # round the badge his right-hand bolt is the exact mirror of the left, clear of its corner
                twin = np.clip((6.6 - np.abs(px)) / 0.8, 0, 1) * np.clip((py - 16.8) / 0.8, 0, 1) * (px < 0)
                qx = qx * (1 - twin) + (px - _jag(py, 1) * 0.3) * twin
                qy = qy * (1 - twin) + (py + _jag(-px + 20.0, 2) * 0.18) * twin
            v = np.clip(0.5 + px / 3.0, 0, 1) if stops is None else np.interp(py, *np.array(stops, float).T)
            wide = THICK if half <= 0.21 else THICK * 1.35                                # the arc by the badge
            for i in range(len(px) - 1):
                rows.append((qx[i], qy[i], qx[i + 1] - qx[i], qy[i + 1] - qy[i], wide, v[i]))
        _DRAWN[key] = np.array(rows).T
    return _DRAWN[key]


CELL = 4                                      # lightning pixels per model unit: a little finer than the armor's 3
U0, U1, Y1 = -16, 16, 28
_GRID = {}


def _path(r0, c0, r1, c1):
    """An unbroken run of cells from one to the next, never touching only at a corner."""
    cells = [(r0, c0)]
    n = max(abs(r1 - r0), abs(c1 - c0))
    for i in range(1, n + 1):
        r = r0 + int(np.floor((r1 - r0) * i / n + 0.5))
        c = c0 + int(np.floor((c1 - c0) * i / n + 0.5))
        if r != cells[-1][0] and c != cells[-1][1]:
            cells.append((r, cells[-1][1]))
        cells.append((r, c))
    return cells


def _lattice(bolts, front):
    """A set of bolts drawn once on the grid every piece of armor reads from. Per cell: how many cells it is from
    the line (0 on it) and the colour mix."""
    key = (id(bolts), front)
    if key not in _GRID:
        shape = (Y1 * CELL, (U1 - U0) * CELL)
        core, mix = np.zeros(shape, bool), np.zeros(shape)
        for ax, ay, dx, dy, wide, v in _segments(bolts, front).T:
            c0, c1 = (int(np.floor((x - U0) * CELL)) for x in (ax, ax + dx))
            r0, r1 = (int(np.floor((Y1 - y) * CELL)) for y in (ay, ay + dy))
            thick = 2 if wide > THICK else 1                                              # the arc by the badge
            for r, c in _path(r0, c0, r1, c1):
                core[r:r + thick, c:c + thick] = True
                mix[r:r + thick, c:c + thick] = v
        away, near = ndimage.distance_transform_edt(~core, return_indices=True)
        _GRID[key] = away, mix[near[0], near[1]]
    return _GRID[key]


def linked(paint, faces=('front',), bolts=None):
    """The painter with the lightning over it: a white thread, colour round it and a soft glow. The plate keeps
    its own pixels; the lightning is laid on a grid twice as fine, measured where the plate really is."""
    base = paint.get('base', paint)
    lines = dict(paint.get('lines', {}))
    for face in faces:
        lines[face] = BOLTS if bolts is None else bolts

    def fn(f):
        coarse = stalker_art.Face(f.side, f.cube, base['ppu'], f.rng)
        tile, lit_ = base['fn'](coarse)
        ys, xs = (np.arange(f.h) * coarse.h) // f.h, (np.arange(f.w) * coarse.w) // f.w
        out = tile[ys][:, xs].copy()
        glow = np.zeros(out.shape[:2] + (4,), np.float32) if lit_ is None else lit_[ys][:, xs].astype(np.float32)
        if f.side not in lines:
            return out, glow
        pad = f.cube.inflate or 0.0
        true = [o - pad + (at - o) * (s + 2 * pad) / max(s, 1e-6)          # padded boxes stretch their texture
                for at, o, s in zip((f.x, f.y, f.z), f.cube.o, f.cube.s)]
        y = true[1]
        u = true[2] if f.side in ('left', 'right') else true[0]
        dist, mix = _lattice(lines[f.side], f.side == 'front')
        cols = np.clip(np.floor((u - U0) * CELL).astype(int), 0, dist.shape[1] - 1)
        rows = np.clip(np.floor((Y1 - y) * CELL).astype(int), 0, dist.shape[0] - 1)
        away, v = dist[rows, cols], mix[rows, cols][..., None]
        thread = away <= 0
        buried = y < 2.9                              # behind the ankle strap and boot: nothing to leak out
        away, thread = np.where(buried, 99.0, away), thread & ~buried
        core = away <= 0
        dim, mid, hot = (BOLT[i] * (1 - v) + BOLT[i + 3] * v for i in range(3))
        lift = mid * 0.55 + dim * 0.45
        bu, by = ((np.floor(a * CELL) + 0.5) / CELL for a in (u, y))         # whole pixels only
        grain = np.clip(out[..., :3].mean(axis=2) / 14.0, 0.7, 1.35)[..., None]       # the stone under the glow
        for lo, hi, share, shine in ((2.5, 3.6, 0.05, 0.0), (1.5, 2.5, 0.13, 0.08), (0.0, 1.5, 0.32, 0.22)):
            ring = (away > lo) & (away <= hi) & (out[..., :3].max(axis=2) < 170)    # never dim the laptop
            out[ring, :3] = out[ring, :3] * (1 - share) + (lift * grain)[ring] * share
            if shine:                                   # the halo lights up in the dark too, so it reads as glow
                glow[ring, :3], glow[ring, 3] = (lift * grain)[ring] * shine, 255
        roll = np.mod(np.sin(bu * 12.9898 + by * 78.233) * 43758.5453, 1.0)   # each pixel its own strength
        flare = np.sin(by * 3.1 + bu * 1.7)                                   # and slow swells along the bolt
        power = roll * 0.65 + (flare + 1) * 0.175
        under = out[..., :3].copy()
        for least, colour in ((0.0, mid * 0.75 + hot * 0.25), (0.22, mid * 0.4 + hot * 0.6), (0.42, hot),
                              (0.66, hot * 0.6 + 255 * 0.4), (0.86, hot * 0.2 + 255 * 0.8)):
            now = core & (power >= least)
            out[now, :3] = colour[now]
        out[core, :3] = out[core, :3] * 0.76 + under[core] * 0.24             # a little see-through, same grain
        glow[core, :3], glow[core, 3] = out[core, :3], 255
        out[..., :3] = np.clip(out[..., :3], 0, 255)
        return out, glow
    return dict(base, fn=fn, ppu=base['ppu'] * 4, base=base, lines=lines)      # 12: holds both pixel sizes exactly


def art(box, u0, u1, y0, y1, sides=None, edge=(1.12, 0.9), ppu=ART_PPU, shine=True, quiet=False):
    """Lay a sheet box over u0..u1 across, y0..y1 up. Side faces take `sides`; tops and bottoms are plate."""
    def fn(f):
        if f.side in ('top', 'bottom'):
            level = rim(f, lit(f, 2.2, 0.0) + speckle(f, 0.2), 0.9, 0.9)
            return rgba(tone(SUIT, level))
        b, a0, a1 = box, u0, u1
        u = f.x
        if f.side in ('left', 'right'):
            b, a0, a1 = sides or (box, -3.0, 3.0)
            u = f.z
        wide, high = max(1, round((a1 - a0) * ppu)), max(1, round((y1 - y0) * ppu))
        cols = np.clip(((u - a0) * ppu).astype(int), 0, wide - 1)
        rows = np.clip(((y1 - f.y) * ppu).astype(int), 0, high - 1)
        if not shine:
            out = _crop(b, wide, high)[rows, cols].copy()
            out = np.where(out.mean(axis=2, keepdims=True) < 30, out * 0.5 + TONES[1] / DARK * 0.5, out) * stone(f)[..., None] * DARK
            grey = (out.max(axis=2) - out.min(axis=2) < 22)[..., None]               # bare stone only
            out = np.where(grey, out * np.array((0.9, 0.96, 1.27), np.float32), out)
        else:
            tones, on, violet = _plates(b, wide, high)
            grain = speckle(f, 1.0)
            out = TONES[tones[rows, cols]] * (np.where(grain > 0.45, 1.06, np.where(grain < -0.45, 0.94, 1.0)) * stone(f))[..., None]
            bolt_ = on[rows, cols]
            if f.side not in (('front',) if quiet is True else quiet or ()):   # those are lit by `linked` instead
                current(f, out, bolt_)
        if edge and f.h > 3:                                   # a lit top lip and a dark foot: crisp slabs
            out[0] *= edge[0]
            out[-1] *= edge[1]
        out = np.clip(out, 0, 255)
        return rgba(out, glow=_lights(out) if shine else None)
    return pix(fn, ppu)


# ------------------------------------------------------------------ the emblem, part of the chest itself
FONT = {'G': ('111', '100', '101', '101', '111'), 'E': ('111', '100', '110', '100', '111'),
        'K': ('101', '101', '110', '101', '101'), 'S': ('111', '100', '111', '001', '111'),
        'Q': ('111', '101', '101', '111', '001'), 'U': ('101', '101', '101', '101', '111'),
        'A': ('111', '101', '111', '101', '101'), 'D': ('110', '101', '101', '101', '110')}
def emblem(paint):
    """The badge on top of a chest painter. Under lightning it is still drawn on the plate's own, coarser pixels."""
    if 'base' not in paint:
        return _emblem(paint)
    badge = _emblem({'fn': lambda f: (np.zeros((f.h, f.w, 4), np.float32), None), 'ppu': paint['base']['ppu']})

    def fn(f):
        out, glow = paint['fn'](f)
        if f.side != 'front':
            return out, glow
        coarse = stalker_art.Face(f.side, f.cube, paint['base']['ppu'], f.rng)
        art_, lit_ = badge['fn'](coarse)
        ys, xs = (np.arange(f.h) * coarse.h) // f.h, (np.arange(f.w) * coarse.w) // f.w
        art_, lit_ = art_[ys][:, xs], lit_[ys][:, xs]
        on = art_[..., :3].any(axis=2)
        out[on, :3], glow[on] = art_[on, :3], lit_[on]
        return out, glow
    return dict(paint, fn=fn)


def _emblem(paint):
    """The chest painter with the badge worked into its own pixels: a violet hexagon stitched into the plate,
    GEEK SQUAD lettered inside it, all on the suit's grid."""
    def fn(f):
        out, glow = paint['fn'](f)
        if f.side != 'front':
            return out, glow
        h, w = out.shape[:2]
        glow = np.zeros((h, w, 4), np.float32) if glow is None else glow
        row, col = np.mgrid[0:h, 0:w]
        mid = (w - 1) / 2
        dx = np.abs(col - mid)
        half = np.minimum(13.5, 9.5 + np.minimum(row - 1, h - 1 - row))    # chamfered corners
        field = (dx <= half) & (row >= 1)                  # the top row hides under his beard
        # solid, so none of the old art shows through, but worked like the stone about it: mottled, with a fine
        # cross weave and chipped pits catching the light underneath
        weave_ = np.where((row + col) % 4 == 0, 0.8, 1.0) * np.where(((row - col) % 4 == 0) & (row % 2 == 0), 1.22, 1.0)
        grain = (stone(f) * weave_)[..., None]
        out[field, :3] = np.clip(np.array((23, 20, 38)) * grain, 0, 255)[field]
        inner = field & ~((dx > half - 3) | (row < 4) | (row > h - 4))
        seam = field & ~inner & ~((dx > half - 2) | (row < 3) | (row > h - 3))  # a groove inside the frame
        out[seam, :3] *= 0.55
        glow[field] = 0
        rim_ = field & ~ndimage.binary_erosion(field, iterations=2)        # two pixels on every side and corner
        tint = np.clip(row / (h - 1), 0, 1)[..., None]
        frame = (np.array((150, 70, 240)) * (1 - tint) + np.array((66, 30, 140)) * tint)
        worn = f.rng.choice((0.88, 1.0, 1.08), (h, w), p=(0.24, 0.54, 0.22))            # hammered, not flat
        out[rim_, :3] = np.clip(frame * worn[..., None], 0, 255)[rim_]
        glow[rim_, :3], glow[rim_, 3] = out[rim_, :3], 255

        def stamp(glyphs, top, colours):
            wide = sum(len(g[0]) + 1 for g in glyphs) - 1
            left = (w - wide) // 2
            for g in glyphs:
                for j, line in enumerate(g):
                    for i, bit in enumerate(line):
                        if bit == '1':
                            shade = (1.0, 0.9, 1.0, 0.95, 1.04)[(i * 3 + j * 5 + left) % 5]    # brushed metal
                            ink = tuple(min(255.0, v * shade) for v in colours[min(j, len(colours) - 1)])
                            out[top + j, left + i, :3] = ink
                            glow[top + j, left + i] = ink + (255,)
                            sy, sx = top + j + 1, left + i + 1                           # a shadow under each stroke
                            if sy < h and sx < w and not glow[sy, sx, 3]:
                                out[sy, sx, :3] = (6, 4, 14)
                left += len(g[0]) + 1

        white = ((244, 246, 255), (232, 236, 252), (212, 218, 244), (186, 192, 226), (164, 170, 210))
        top = 4                                                              # the two words, centred in the badge
        stamp([FONT[c] for c in 'GEEK'], top, white)
        stamp([FONT[c] for c in 'SQUAD'], top + 6, white)
        return out, glow
    return pix(fn)


LAPTOP = ('01111110', '01000010', '01111110', '11111111')
LAPTOP_TONES = ((70, 210, 255), (60, 180, 255), (50, 150, 255), (36, 110, 236))


def unprinted(paint):
    """The sheet art's smudged laptop is painted over with plain plate, and the crisp little one stamped there."""
    def fn(f):
        out, glow = paint['fn'](f)
        if f.side != 'front':
            return out, glow
        patch = (np.abs(f.x) < 1.7) & (f.y > 15.9)
        plain = TONES[1] * np.where(speckle(f, 1.0) > 0.45, 1.09, 1.0)[..., None]
        out[patch, :3] = plain[patch]
        glow = np.zeros(out.shape[:2] + (4,), np.float32) if glow is None else glow
        glow[patch] = 0
        return out, glow
    return pix(fn)


def belt():
    """The belt in the suit's own language: black stone between two violet rails, with a current zigzagging from
    each hip into the buckle, violet at the hips and blue where it arrives."""
    def fn(f):
        h, w = f.h, f.w
        out = np.zeros((h, w, 4), np.float32)
        grain = f.rng.choice((0.9, 1.0, 1.1), (h, w), p=(0.25, 0.5, 0.25))                  # chipped stone
        out[..., :3] = np.array((52, 50, 61)) * (stone(f) * grain)[..., None]
        out[..., 3] = 255
        glow = np.zeros((h, w, 4), np.float32)
        if f.side in ('top', 'bottom'):
            return out, glow
        out[0, :, :3], out[-1, :, :3] = (66, 58, 84), (34, 32, 42)                           # the rails, barely violet
        for i in range(w):
            far = abs(i - (w - 1) / 2) / ((w - 1) / 2) if f.side in ('front', 'back') else 1.0
            v = float(np.clip((far - 0.3) / 0.6, 0, 1))
            colour = BOLT[1] * (1 - v) + BOLT[4] * v
            step = int(abs(i - (w - 1) / 2))
            row = 1 + (0, 0, 1, 2, 2, 1)[step % 6] if h > 4 else 1                          # long, jagged steps
            bright = colour * 0.55 + (BOLT[2] * (1 - v) + BOLT[5] * v) * 0.45
            out[1:-1, i, :3] *= 0.72                                                          # darker behind, so it reads
            out[row, i, :3] = np.clip(bright * 1.12, 0, 255)
            glow[row, i] = tuple(bright * 0.8) + (255,)
        for x in range(5, w - 2, 6):                                                          # plate joints
            out[1:-1, x, :3] *= 0.62
            out[1:-1, x + 1, :3] *= 1.18
        return out, glow
    return pix(fn)


def buckle():
    """The belt buckle: a violet frame like the badge's, round a dark face with the laptop lit on it."""
    def fn(f):
        h, w = f.h, f.w
        out = np.zeros((h, w, 4), np.float32)
        tint = np.linspace(0, 1, h)[:, None, None]
        out[..., :3] = np.array((104, 88, 132)) * (1 - tint) + np.array((54, 46, 74)) * tint
        out[..., 3] = 255
        glow = np.zeros((h, w, 4), np.float32)
        if f.side != 'front':
            return out, glow
        out[1:-1, 1:-1, :3], glow[1:-1, 1:-1] = (12, 10, 22), 0
        for j, (line, colour) in enumerate(zip(LAPTOP, LAPTOP_TONES)):
            for i, bit in enumerate(line):
                if bit == '1':
                    out[1 + j, 1 + i, :3] = colour
                    glow[1 + j, 1 + i] = colour + (255,)
        return out, glow
    return pix(fn)


# ------------------------------------------------------------------ the cape
# the bolt on the back, as corners in cape pixels: x from the middle, y from its top
BOLT_SHAPE = ((2, 0), (10, 0), (3, 12), (9, 12), (-7, 33), (-2, 18), (-8, 18))


def _inside(x, y, shape):
    hit = np.zeros(x.shape, bool)
    for (x0, y0), (x1, y1) in zip(shape, shape[1:] + shape[:1]):
        if y0 != y1:
            hit ^= ((y0 > y) != (y1 > y)) & (x < x0 + (y - y0) * (x1 - x0) / (y1 - y0))
    return hit


def weave(f, row, col):
    """Cloth grain on the cape's own pixels: a twill, worn patches and a few short creases."""
    twill = np.where(np.mod(row + col, 4) == 0, -0.3, 0.0) + np.where((np.mod(row - col, 4) == 0) & (row % 2 == 0), 0.18, 0.0)
    crease = (np.mod(row * 3 + (col // 5) * 17, 37) == 0) & (np.mod(col, 5) != 0)
    return twill + q._patches(f, 3, 0.18) + np.where(crease, -0.42, 0.0) + np.where(np.roll(crease, 1, 0), 0.24, 0.0)


def cape(f, inside=False):
    """Violet cloth with three soft folds, one glowing trim running round the sides and hem, and a single bolt that
    shades from blue to violet."""
    h, w = f.h, f.w
    row, col = np.mgrid[0:h, 0:w]
    edge = np.minimum(col, w - 1 - col)
    hem = h - 1 - row
    across = (col - (w - 1) / 2) / max(w / 2, 1)
    fold = np.cos(across * np.pi * 2.5)                                  # a ridge down the middle and near each side
    level = 2.15 + np.select((fold > 0.6, fold < -0.6), (0.5, -0.6), 0.0) - 0.7 * (row / h) + speckle(f, 0.13)
    level = level + weave(f, row, col)
    if inside:
        return rgba(tone('1c0b48', level - 0.3))
    out = np.array(tone(CAPE, level)[..., :3], np.float32)
    glow = np.zeros((h, w, 4), np.float32)

    def lay(mask, colour, shine=True):
        out[mask] = colour
        if shine:
            glow[mask] = np.concatenate([colour[mask] if np.ndim(colour) == 3 else np.broadcast_to(colour, (mask.sum(), 3)),
                                         np.full((mask.sum(), 1), 255)], 1)

    if w > 20 and h > 40:
        lay((edge == 0) | (hem == 0), (16, 8, 36), False)                # a dark rolled edge
        down = np.clip(row / h, 0, 1)[..., None]
        trim = np.array((72, 140, 255)) * (1 - down) + np.array((150, 62, 240)) * down
        frame = ((edge == 2) & (hem >= 2)) | ((hem == 2) & (edge >= 2))
        out[frame] = trim[frame]
        glow[frame, :3] = trim[frame]
        glow[frame, 3] = 255
        x, y = col + 0.5 - w / 2, row + 0.5 - 15
        bolt = _inside(x, y, BOLT_SHAPE)
        rim_ = np.zeros((h, w), bool)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            rim_ |= np.roll(bolt, (dy, dx), (0, 1))
        lay(rim_ & ~bolt, (14, 8, 32), False)                            # hard dark outline
        t = np.clip(y / 33, 0, 1)
        fill = np.stack([np.interp(t, (0.0, 0.5, 1.0), c) for c in ((88, 78, 150), (214, 142, 84), (255, 255, 255))],
                        axis=2).astype(np.float32)               # one smooth fade: pale blue, blue, violet
        lit_ = bolt & ~np.roll(bolt, 1, 1)                               # a bright left edge
        # charged texture: grain, blocky mottling, slanted streaks of current and a shaded right side
        grain = speckle(f, 1.0)
        shade = np.where(grain > 0.4, 1.07, np.where(grain < -0.4, 0.91, 1.0))
        shade = shade * (1.0 + q._patches(f, 2, 0.07))
        shade = np.where(np.mod(row + col // 2, 6) == 0, shade * 0.9, shade)
        fill = np.clip(fill * shade[..., None], 0, 255)
        streak = (np.mod(col * 2 + row, 11) == 0) & (np.mod(row, 7) < 4)
        fill[streak] = fill[streak] * 0.75 + 62
        fill[bolt & ~np.roll(bolt, -1, 1)] *= 0.8
        out[bolt] = fill[bolt]
        out[lit_] = np.minimum(fill[lit_] * 0.45 + 150, 255)
        glow[bolt, :3] = out[bolt]
        glow[bolt, 3] = 255
    return rgba(out, glow=glow)


def mantle(f):
    """The fold of cloth over the shoulders: plain, darker towards its foot, with the trim along the bottom."""
    row = np.mgrid[0:f.h, 0:f.w][0]
    level = 2.35 - 0.8 * row / max(f.h - 1, 1) + speckle(f, 0.22) + weave(f, row, np.mgrid[0:f.h, 0:f.w][1])
    if f.side == 'top':
        level = level + 0.25
    out = np.array(tone(CAPE, level)[..., :3], np.float32)
    if f.wall and f.h > 4:
        out[f.h - 2] = (122, 66, 220)
        out[f.h - 1] = (16, 8, 36)
    return rgba(out)


# ------------------------------------------------------------------ cloth, seams and plate
def plate(colour=PLATE, top=2.5):
    def fn(f):
        level = rim(f, lit(f, top, 0.5) + speckle(f, 0.22), 0.9, 1.0)
        out = np.array(tone(colour, level)[..., :3], np.float32) * stone(f)[..., None] * DARK
        return rgba(np.clip(out, 0, 255))
    return pix(fn)


def cloth(folds=False, top=2.2):
    """The purple: a soft weave, and on the cape deep V folds falling from the shoulders."""
    def fn(f):
        level = lit(f, top, 0.7 if f.wall else 0.0) + speckle(f, 0.2) + q._patches(f, 2, 0.14)
        if folds and f.side in ('front', 'back'):
            v = np.abs(f.x) * 1.25 - (f.y - 3) * 0.42
            level = level + np.select((np.mod(v, 3.4) < 0.8, np.mod(v, 3.4) > 2.5), (0.75, -0.8), 0.0)
        else:
            level = level + np.where(np.abs(np.mod(f.y + np.abs(f.x) * 0.35, 1.5) - 0.2) < 0.2, -0.7, 0.0)
        return rgba(tone(CAPE, level))
    return pix(fn)


def band(colour=CAPE, top=2.6):
    return pix(lambda f: rgba(tone(colour, rim(f, lit(f, top, 0.4) + speckle(f, 0.15), 1.0, 0.8))))


def fist(f):
    """His bare hands, in the very skin his face is painted with: same tone, same freckled grain."""
    y = f.y + 1.0                                    # the knuckle lines sit around y 13 in q's hand
    shade = np.full((f.h, f.w), 0.82 if f.side == 'bottom' else 1.0)
    if f.side == 'front':
        for k in (-1.4, 0.0, 1.4):
            shade = np.where((np.abs(f.x - (np.mean(f.x) + k)) < 0.17) & (y < 12.7), shade * 0.86, shade)
        shade = np.where(np.abs(y - 13.0) < 0.2, shade * 1.07, shade)
    tan = np.array(q.MURPHY_TAN, np.float32)
    return rgba(np.clip(tan * shade[..., None] * q.skin_grain(f.x, f.y, f.z), 0, 255))


# ------------------------------------------------------------------ his face
def _portrait():
    """The geek's own face off the sheet, five pixels to the unit: a step simpler than the art itself. The painted
    spectacles are cleared away (they are built in 3D) and the features are set where his sit."""
    if 'face' not in _CACHE:
        src = np.asarray(Image.open(SHEET).convert('RGB').crop((101, 90, 238, 262)), np.float32)
        yy, xx = np.mgrid[0:src.shape[0], 0:src.shape[1]]
        sy, sx = yy + 90, xx + 101
        total = src.sum(axis=2)
        blue = src[..., 2] - src[..., 0] > 25
        nose = (sx >= 155) & (sx <= 184) & (sy >= 158)
        specs = (sy >= 134) & (sy <= 176) & ~(nose & ~blue & (total > 200))
        hair = ((sy < 112) | (((sx < 110) | (sx > 229)) & (sy < 215))) & (total < 200)
        bad = specs | hair | blue
        warm = (src[..., 0] - src[..., 2] > 35) & (total > 230) & (total < 560)
        good = ~bad & warm
        _, (iy, ix) = ndimage.distance_transform_edt(~good, return_indices=True)
        out = src.copy()
        out[bad] = src[iy, ix][bad]
        out[bad] = ndimage.gaussian_filter(out, (3, 3, 0))[bad]
        # model height -> sheet row, so the brows ride above the frames and the mouth sits under the nose
        ys = np.array((31.0, 32.2, 33.0, 33.65, 34.25, 35.9, 37.75, 40.0))
        rows = np.array((250.0, 228.0, 200.0, 187.0, 178.0, 153.0, 128.0, 100.0))
        n = q.LIKENESS_PPU
        warped = np.stack([out[int(round(float(np.interp(40 - (r + 0.5) / n, ys, rows)))) - 90] for r in range(9 * n)])
        small = Image.fromarray(np.clip(warped, 0, 255).astype(np.uint8)).resize((8 * n, 9 * n), Image.BOX)
        a = np.asarray(ImageEnhance.Sharpness(small).enhance(1.7), np.float32) * 0.95
        row, col = np.mgrid[0:9 * n, 0:8 * n]
        edge = np.minimum(col, 8 * n - 1 - col)
        x, y = (col + 0.5) / n - 4, 40 - (row + 0.5) / n
        skin = (a.sum(axis=2) > 260) & (a[..., 0] - a[..., 2] > 35)
        tan = q.MURPHY_TAN                                             # the tone every Murphy shares
        # MurphyQuest's plain skin, with only his own nose shading, nostrils and lips laid on it
        drawn = a.copy()
        a = q.plain_skin(tan, n)
        dim = drawn.sum(axis=2) / tan.sum()
        features = ((row >= 24) & (row < 28) & (edge >= 15) & (dim < 0.65)) | ((row >= 29) & (row < 36) & (edge >= 13))
        a[features] = drawn[features]
        # facial hair is one black, keyed like the sides, so it meets them at the corners
        dark = (drawn.sum(axis=2) < 150) & (row >= 27)
        strap = np.where(edge < 12, np.round(np.interp(edge, (0, 4, 8, 11), (31, 35, 39, 42))), 46)
        hairy = dark | (row >= strap)
        a[hairy] = q.beard_colour(x, y, -4.0)[hairy]
        _CACHE['beard'] = hairy
        # thick brows drawn over clean skin: an arch with tapered ends, broken into a few shades of hair
        for r, lo, hi in ((10, 9, 15), (11, 6, 17), (12, 5, 17), (13, 5, 8)):
            on = (row == r) & (edge >= lo) & (edge < hi)
            a[on] = np.where(((col + r) % 3 == 0)[..., None], np.array((44, 31, 28)), np.array((20, 15, 16)))[on]
        _CACHE['face'] = np.clip(a, 0, 255)
        _CACHE['tan'] = tan
    return _CACHE['face']


def profile(f):
    """The big man's side of the head, its beard line starting a touch lower to meet the geek's slimmer jaw."""
    return q.profile(f, (33.8, 34.55, 35.45, 36.2, 36.2))


def face(f):
    img = _portrait()
    cols = np.clip(((f.x + 4) * q.LIKENESS_PPU).astype(int), 0, img.shape[1] - 1)
    rows = np.clip(((40 - f.y) * q.LIKENESS_PPU).astype(int), 0, img.shape[0] - 1)
    out = img[rows, cols].copy()
    if f.side == 'bottom':
        out *= 0.7
    return rgba(out)


def _own_skin(fn):
    """The big man's side and back painters, in this face's skin tone."""
    def painted(f):
        _portrait()
        q._portrait()
        keep, q._SHEET['tan'] = q._SHEET['tan'], _CACHE['tan']
        try:
            return fn(f)
        finally:
            q._SHEET['tan'] = keep
    return painted


def lens(f):
    """Electric eyes: the sheet's own cut-crystal lenses, a hot flare across each."""
    left = float(f.cube.o[0]) < -0.6
    box = (1131, 867, 1188, 899) if left else (1227, 867, 1284, 899)
    img = _crop(box, f.w, f.h) if f.side == 'front' else np.zeros((f.h, f.w, 3), np.float32) + (30, 60, 190)
    out = np.clip(img * 1.08, 0, 255)
    glow = np.zeros((f.h, f.w, 4), np.float32)
    glow[..., :3], glow[..., 3] = out, 255
    return rgba(out, glow=glow if f.side == 'front' else None)


def frame(f):
    return rgba(tone('171a3c', rim(f, lit(f, 2.0, 0.3), 1.3, 0.5)))


# ------------------------------------------------------------------ geometry
def _head():
    head = q._head(face, _own_skin(profile), lens, frame)
    head.pivot = (head.pivot[0], head.pivot[1] - SHIFT, head.pivot[2])
    for c in head.cubes:                       # painted in the big man's coordinates, worn seven lower
        c.o = (c.o[0], c.o[1] - SHIFT, c.o[2])
        c.mat['drop'] = q.LIFT + SHIFT
    for c in head.cubes:                       # the nose stops above the lip, so no red shows in profile
        if [round(float(v), 2) for v in c.s] == [1.2, 1.3, 0.4]:
            c.o, c.s = (c.o[0], 34.45 - SHIFT, c.o[2]), (1.2, 0.75, 0.4)
    for c in head.cubes:                       # the spectacles sit right against him, nothing jutting out
        fn = c.mat.get('fn')
        if fn in (lens, frame):
            (x, y, z), (w, h, d) = c.o, c.s
            if float(d) > 2:                   # the arms, hugging the side of the head
                x = x + 0.14 if float(x) < 0 else x - 0.14
            c.o = (x, y, float(z) + (0.15 if fn is lens else 0.26))
    # a few more curls over the middle of his crown, which dipped between the two sides
    hair = max(head.cubes, key=lambda c: c.o[1] + c.s[1]).mat
    for x, y, z, size in ((-2.2, 34.5, -3.55, 1.45), (-0.75, 34.7, -3.7, 1.5), (0.65, 34.45, -3.45, 1.4),
                          (-1.65, 35.35, -2.2, 1.65), (0.1, 35.55, -2.35, 1.7), (-0.8, 35.65, -0.85, 1.75),
                          (-2.3, 35.45, -0.3, 1.55), (0.75, 35.4, -0.55, 1.6), (-0.2, 35.5, 0.7, 1.6)):
        head.cubes.append(q.C(x, y, z, size, size, size, hair))
    return head


TORSO, BACK = (228, 325, 500, 640), (1180, 345, 1385, 640)
FLANK = ((562, 480, 650, 555), -3.0, 3.0)


def geek():
    chest = art(TORSO, -6, 6, 12, 24, sides=FLANK, quiet=('left', 'right'))
    back = art(BACK, -6, 6, 12, 24, sides=FLANK, quiet=('left', 'right'))
    bare = art(TORSO, -6, 6, 12, 24, sides=FLANK, quiet=('front', 'left', 'right'))
    body = [C(-6, 18, -3, 12, 6, 6, chest, front=emblem(linked(bare)), back=back),
            C(-5, 12, -2.75, 10, 6, 5.5, chest, front=linked(unprinted(bare)), back=back),
            C(-5.2, 11.75, -2.95, 10.4, 1.7, 5.9, belt()),                    # belt: black stone, violet rails, a live current
            C(-5 / 3, 11.6, -3.25, 10 / 3, 2.0, 0.5, buckle())]   # the buckle carries the laptop
    black = plate(SUIT, 1.3)                                 # the yoke over the shoulders, black like the suit
    for x, inner in ((-6.45, -6.1), (4.75, 4.75)):          # the draped collar, stopping short of the badge's edges
        body += [C(x, 22.6, -3.45, 1.7, 1.8, 6.9, black), C(inner, 21.7, -3.35, 1.35, 0.9, 6.7, black)]
    body += [C(-5.6, 21.6, 2.2, 11.2, 2.6, 1.5, black)]
    drape, lining = pix(cape), pix(lambda f: cape(f, inside=True))
    cape_ = P('cape', (0, 23, 3), [C(-6.6, 3, 3.05, 13.2, 19.45, 0.8, cloth(top=1.8), front=lining, back=drape),
                                   C(-6.9, 19.6, 2.95, 13.8, 3.3, 1.3, pix(mantle))])

    arms = []
    for side, sx in (('right', -1), ('left', 1)):
        def at(x, w):
            return x if sx > 0 else -x - w
        u0, u1 = (-12.0, -6.0) if sx < 0 else (6.0, 12.0)
        front = (552, 313, 662, 640)                   # both arms: the sheet's right has the gadget painted on
        flank = ((1421, 343, 1504, 642), -3.0, 3.0)
        wired = lambda paint: limb(paint, BOLTS, BACK_BOLTS, ARM_SIDE)
        every = ('front', 'back', 'left', 'right')
        sleeve = wired(art(front, u0, u1, 11, 24, sides=flank, quiet=every))
        cx = sx * 9.0
        stone = (505, 690, 618, 760)
        up = [C(at(6, 6), 18, -3, 6, 6, 6, sleeve, inflate=0.25),
              # pauldron: a broad stone plate on a purple rim, a smaller plate riding on it, a lit stud in front
              C(at(6.15, 6.8), 21.9, -3.9, 6.8, 0.8, 7.8, dict(band(), exact=True)),      # flush with the pad's ends
              C(at(6.15, 6.8), 22.7, -3.75, 6.8, 2.3, 7.5,
                art(stone, sx * 6.15 - (6.8 if sx < 0 else 0), sx * 6.15 + (0 if sx < 0 else 6.8), 22.7, 25.0)),
              C(at(7.0, 5.2), 25.0, -3.1, 5.2, 1.1, 6.2,
                art(stone, sx * 7.0 - (5.2 if sx < 0 else 0), sx * 7.0 + (0 if sx < 0 else 5.2), 25.0, 26.1)),
              C(at(8.9, 1.3), 23.2, -4.15, 1.3, 1.3, 0.45, pix(q.gem))]
        low = [C(at(6.25, 5.5), 14, -2.75, 5.5, 4, 5.5, sleeve),
               C(at(6.0, 6), 14.0, -3.0, 6, 1.0, 6, art((505, 768, 618, 786), u0, u1, 14, 15, shine=False)),
               C(at(6.4, 5.2), 11, -2.6, 5.2, 3, 5.2, dict(pix(fist, q.LIKENESS_PPU), exact=True)),  # no shadow from the cuff
               C(at(6.15, 5.7), 16.9, -2.95, 5.7, 0.9, 5.9, wired(art((505, 735, 618, 758), u0, u1, 16.9, 17.8, quiet=every)))]
        arms.append(P(f'{side}_arm', (sx * 7, 22, 0), up, [P(f'{side}_forearm', (cx, 18, 0), low)]))

    parts = [P('body', (0, 12, 0), body, [_head()] + arms + [cape_])]
    for side, sx in (('right', -1), ('left', 1)):
        def at(x, w):
            return x if sx > 0 else -x - w
        cx = sx * 2.6
        u0, u1 = (-5.1, -0.1) if sx < 0 else (0.1, 5.1)
        front = (36, 688, 182, 898) if sx < 0 else (252, 688, 398, 898)
        rear = (705, 690, 840, 896) if sx < 0 else (931, 690, 1058, 896)
        foot = (24, 927, 186, 990) if sx < 0 else (249, 927, 423, 990)
        shins = ('front', 'left', 'right')
        striped = lambda paint: limb(paint, _leg_front(sx), side=LEG_SIDE)
        every_side = ('front', 'back', 'left', 'right')
        trousers = striped(art(front, u0, u1, 2, 12, quiet=shins))
        behind = limb(art(rear, u0, u1, 2, 12, quiet=every_side), back=_leg_front(sx))
        shoe = art(foot, u0 - 0.3, u1 + 0.3, 0, 2.5, sides=(foot, -3.75, 3.1), quiet=every_side)   # plain boots, no current
        up = [C(at(0.1, 5), 6, -2.5, 5, 6, 5, trousers, back=behind)]
        low = [C(at(0.15, 4.9), 2, -2.45, 4.9, 4, 4.9, trousers, back=behind),
               C(at(0.0, 5.3), 2.5, -2.75, 5.3, 0.8, 5.5, art((505, 768, 618, 786), u0, u1, 2.5, 3.3, shine=False)),
               C(at(0.0, 5.3), 0.6, -3.5, 5.3, 1.9, 6.4, shoe),                                           # boot
               C(at(0.0, 5.35), 0, -3.75, 5.35, 0.7, 6.8, plate(PLATE, 2.0)),                             # sole
               ]
        parts.append(P(f'{side}_leg', (cx, 12, 0), up, [P(f'{side}_shin', (cx, 6, 0), low)]))
    _separate(parts)
    _neighbours(parts)
    return parts
