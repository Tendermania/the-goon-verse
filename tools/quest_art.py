"""Hand-pixelled art and layered geometry for MurphyQuest, in the same language as the Murphy Stalker.

Every face is painted from model coordinates, so nothing is stretched and stripes run unbroken from
one box to the next.  The skeleton (part names and pivots) matches the old model, so his attacks play
as before."""
import os
import numpy as np
from PIL import Image, ImageEnhance
from scipy import ndimage

import weapons
from models import C, P
from stalker_art import pix, tone, lit, speckle, rim, rgba, _separate, _neighbours

HERE = os.path.dirname(os.path.abspath(__file__))
FACE_PPU = 4
LIKENESS_PPU = 6                        # the face itself, finer, to stay close to the artist's

# sampled from the artist's sheet
SKIN, HAIR, SUIT, BLACK = '885842', '0d0c0e', '37353c', '09090b'
PANTS, TRIM, BEARD = '0f0f11', '25252a', '17100f'
BLUE = '1650a8'
LIFT = 4                                # how much longer the legs are than the old skeleton's


def _above(fn):
    """Upper-body painters are drawn in the old coordinates, before the legs were lengthened."""
    def painted(f):
        f.y = f.y - LIFT
        return fn(f)
    return painted


def _raise(part):
    part.pivot = (part.pivot[0], part.pivot[1] + LIFT, part.pivot[2])
    for c in part.cubes:
        c.o = (c.o[0], c.o[1] + LIFT, c.o[2])
    for child in part.children:
        _raise(child)


# ------------------------------------------------------------------ materials
def curl(f):
    """One tight curl: dark crevices, a small lit crescent, each clump its own shade."""
    (ox, oy, oz) = (float(v) for v in f.cube.o)
    shade = (int(abs(ox * 7 + oy * 13 + oz * 5)) % 3 - 1) * 0.38
    level = np.full((f.h, f.w), 1.35 + shade) + speckle(f, 0.4)
    step = 3
    for gy in range(0, f.h + step, step):
        for gx in range(0, f.w + step, step):
            cx, cy = gx + int(f.rng.integers(-1, 2)), gy + int(f.rng.integers(-1, 2))
            for dx, dy, k in ((0, 0, 1.6), (1, 0, 1.0), (-1, 1, 0.6), (1, 1, -1.3), (0, 1, -0.9)):
                if 0 <= cx + dx < f.w and 0 <= cy + dy < f.h:
                    level[cy + dy, cx + dx] += k
    if max(float(v) for v in f.cube.s) < 2 and f.h > 3:      # a single curl: catch the light on its crown
        level[0] += 1.1
        level[1, 1:-1] += 0.4
        level[-1] -= 0.8
        level[:, 0] += 0.35
    if f.side == 'top':
        level += 0.35
    if f.side == 'bottom':
        level -= 0.8
    return rgba(tone('111013', level))


def cloth(level):
    """The tunic's colour, shaded without drifting pale."""
    base = np.array([int(SUIT[k:k + 2], 16) for k in (0, 2, 4)], np.float32)
    return base * np.interp(level, (0, 1, 2, 3, 4), (0.4, 0.66, 1.0, 1.17, 1.34))[..., None]


def _patches(f, size, amount):
    """Soft blotches a few pixels wide: cloth that has been worn, not flat colour."""
    small = f.rng.choice((-amount, 0.0, amount), (f.h // size + 2, f.w // size + 2), p=(0.3, 0.4, 0.3))
    return np.repeat(np.repeat(small, size, 0), size, 1)[:f.h, :f.w]


def _weave(f, level):
    """Basket weave over a mottled ground, with the odd slub and scuff."""
    warp = np.where((f.i % 2 == 0) & (f.j % 4 < 2), 0.32, 0.0) - np.where((f.i % 2 == 1) & (f.j % 4 >= 2), 0.34, 0.0)
    twill = np.where((f.i + f.j) % 6 == 0, -0.28, 0.0)
    out = level + warp + twill + _patches(f, 3, 0.24) + speckle(f, 0.22)
    scuff = f.rng.random((f.h, f.w))
    out = out + np.where(scuff < 0.008, 0.5, 0.0) - np.where(scuff > 0.985, 0.8, 0.0)
    return out


def _stitched(f, level, line, horizontal=True):
    """A seam: a dark groove with a row of thread dashes above it."""
    px = 1.0 / FACE_PPU
    along = f.x + f.z if horizontal else f.y
    d = (f.y - line) if horizontal else (np.abs(f.x) - line)
    level = level - np.where(np.abs(d) < px * 0.55, 0.95, 0.0)
    dash = (np.abs(d - px * 1.1) < px * 0.55) & (np.mod(along, 0.75) < 0.45)
    return level + np.where(dash, 0.8, 0.0)


def _cloth_level(f, top=2.25, span=(8.0, 32.0)):
    level = np.full((f.h, f.w), top)
    if f.wall:
        level = top - 0.8 * np.clip((span[1] - f.y) / (span[1] - span[0]), 0, 1)
    if f.side == 'top':
        level = level + 0.2
    if f.side == 'bottom':
        level = level - 1.1
    if f.side in ('left', 'right'):
        level = level - 0.2
    return _weave(f, level)


def _polyline(x, y, points):
    """Distance from every pixel to a path."""
    best = np.full(x.shape, 1e9)
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        dx, dy = bx - ax, by - ay
        t = np.clip(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
        best = np.minimum(best, np.maximum(np.abs(x - ax - t * dx), np.abs(y - ay - t * dy)))
    return best


def suit(f):
    """The grey tunic: shoulder stripes, the round slit emblem in front, two hooked stripes behind."""
    level = _cloth_level(f)
    ink = np.zeros((f.h, f.w), bool)
    ax = np.abs(f.x)
    if f.side == 'front':
        stripe = 29.2 + 0.09 * np.clip(ax - 1.2, 0, 9)                    # droops a little to the middle
        ink |= (np.abs(f.y - stripe) < 0.6) & (ax > 1.15)
        ink |= (ax < 0.7) & (f.y > 17.0) & (f.y < 31.2)                    # the centre strip
        disc = (f.x ** 2 + (f.y - 25.5) ** 2 < 3.15 ** 2)
        disc |= (ax < 1.2) & (f.y > 21.9) & (f.y < 22.8)
        ink |= disc
        slit = (np.abs(f.x + 1.45) < 0.27) & (f.y > 25.5)                  # cut down from the top
        slit |= (np.abs(f.x - 0.25) < 0.27) & (np.abs(f.y - 25.1) < 1.2)    # the middle slot
        slit |= (np.abs(f.x - 1.75) < 0.27) & (f.y < 24.6)                  # cut up from the foot
        ink &= ~(slit & disc)
        for fold, lean in ((-4.6, 0.35), (4.4, -0.35)):                    # creases under the chest
            line = (np.abs(f.x - fold - (20 - f.y) * lean) < 0.2) & (f.y > 17.8) & (f.y < 22)
            level = level - line * 0.7
        level = level + np.where((np.abs(f.y - 27.6) < 0.8) & (ax > 1.4) & (ax < 6), 0.35, 0.0)   # pecs
        level = level - np.where((np.abs(f.y - 21.7 - 0.12 * ax) < 0.22) & (ax > 3.9) & (ax < 7.4), 0.8, 0.0)
        for line in (30.6, 17.6):
            level = _stitched(f, level, line)
        level = _stitched(f, level, 6.6, False)                            # side panels
        for y0, lean, x0, reach in ((21.2, 0.34, 2.6, 3.2), (19.4, 0.2, 1.4, 4.2), (24.0, -0.5, 6.0, 2.6),
                                    (17.9, -0.28, 2.0, 3.0)):              # pulls in the cloth
            d = f.y - y0 - (ax - x0) * lean
            on = (ax > x0) & (ax < x0 + reach)
            level = level - np.where(on & (np.abs(d) < 0.2), 0.75, 0.0) + np.where(on & (np.abs(d - 0.34) < 0.17), 0.5, 0.0)
    elif f.side == 'back':
        for s in (-1, 1):
            path = [(s * 12, 29.0), (s * 1.6, 29.0), (s * 1.6, 26.0), (s * 3.3, 24.3), (s * 3.3, 18.6)]
            ink |= _polyline(f.x, f.y, path) < 0.68
        level = level - np.where((ax < 0.2) & (f.y < 31), 0.7, 0.0)        # spine seam
        level = _stitched(f, level, 30.6)
        level = _stitched(f, level, 6.6, False)
        for y0, lean in ((22.4, 0.4), (20.2, 0.24), (18.8, -0.2)):
            d = f.y - y0 - (ax - 4.0) * lean
            on = (ax > 3.9) & (ax < 7.4)
            level = level - np.where(on & (np.abs(d) < 0.2), 0.7, 0.0) + np.where(on & (np.abs(d - 0.34) < 0.17), 0.45, 0.0)
        level = level - np.where((np.abs(f.y - 17.6 - 0.25 * ax) < 0.2) & (ax < 4), 0.6, 0.0)
    elif f.side in ('left', 'right'):
        ink |= np.abs(f.y - 29.6) < 0.6
    elif f.side == 'top':
        ink |= (ax < 0.7) & (f.z < -3)
    out = cloth(level)
    black = tone(BLACK, 2.1 + speckle(f, 0.2))
    out[ink] = black[ink]
    edge = ink & ~np.roll(ink, 1, axis=0)                                  # a lit lip on every strap
    out[edge] = tone(BLACK, np.full((f.h, f.w), 3.3))[edge]
    under = ~ink & np.roll(ink, 1, axis=0)                                 # and its shadow on the cloth
    under[0] = False
    out[under] = cloth(level - 0.8)[under]
    return rgba(out)


def lower_suit(f):
    level = _cloth_level(f, 2.05)
    if f.side in ('front', 'back'):
        level = level - np.where(np.abs(f.x) < 0.65, 1.5, 0.0)
        level = _stitched(f, level, 1.0, False)
        for y0 in (14.2, 15.9):
            d = f.y - y0 - np.abs(f.x) * 0.18
            level = level - np.where(np.abs(d) < 0.2, 0.6, 0.0) + np.where(np.abs(d - 0.34) < 0.17, 0.4, 0.0)
    return rgba(cloth(level))


def plain_suit(f):
    return rgba(cloth(rim(f, _cloth_level(f), 0.45, 0.55)))


def sleeve(f):
    """Grey sleeve: a few soft folds at the elbow and a stitched cuff."""
    level = _cloth_level(f, 2.3, (10.0, 31.0))
    if f.wall:
        for seam in (26.2, 13.6):
            level = _stitched(f, level, seam)
        for fold in (27.6, 21.4, 19.3, 17.4, 15.9, 14.8):
            wave = f.y - fold - 0.3 * np.sin(f.x * 1.3 + f.z * 1.7)
            level = level - np.where(np.abs(wave) < 0.2, 0.65, 0.0) + np.where(np.abs(wave - 0.4) < 0.18, 0.45, 0.0)
    if f.side in ('left', 'right') and f.w > 6:
        level[:, f.w // 2] -= 0.6
    out = cloth(level)
    if f.wall:
        band = np.abs(f.y - 29.2) < 0.6
        out[band] = tone(BLACK, 2.1 + speckle(f, 0.2))[band]
        lip = np.abs(f.y - 29.9) < 0.18
        out[lip] = cloth(level + 0.7)[lip]
    return rgba(out)


def strap(f):
    """A raised black band with lit edges and a line of stitching."""
    level = rim(f, lit(f, 2.15, 0.3) + speckle(f, 0.2), 1.3, 0.8)
    if f.wall and f.h > 3:
        level[f.h // 2, ::3] += 0.8
    return rgba(tone(BLACK, level))


def cuff(f):
    return rgba(cloth(rim(f, _cloth_level(f, 1.7), 1.0, 0.8)))


def hand_skin(f):
    level = 2.25 - 0.6 * np.clip((12 - f.y) / 5, 0, 1) + speckle(f, 0.22)
    if f.side == 'top':
        level = level + 0.3
    if f.side in ('left', 'right'):
        level = level - 0.2
    if f.side == 'front' and f.w > 8:
        for k in (-1.4, 0.0, 1.4):                                     # the gaps between fingers
            gap = (np.abs(f.x - (np.mean(f.x) + k)) < 0.14) & (f.y < 9.6)
            level = level - gap * 0.5
        level = level + np.where(np.abs(f.y - 9.9) < 0.2, 0.6, 0.0)     # knuckle ridge
        level = level - np.where(np.abs(f.y - 9.45) < 0.16, 0.45, 0.0)
    if f.side == 'bottom':
        level = level - 0.9
    return rgba(tone(SKIN, level))


def neck(f):
    return rgba(tone(SKIN, lit(f, 1.7, 0.5) + speckle(f, 0.2)))


def belt(f):
    level = rim(f, lit(f, 2.2, 0.4) + speckle(f, 0.2), 1.2, 0.8)
    if f.wall and f.h > 4:
        level[f.h // 2] -= 0.6
    return rgba(tone(BLACK, level))


def gem(f):
    """A round blue stone with a bright catch of light; it glows."""
    cx, cy = (f.w - 1) / 2, (f.h - 1) / 2
    r = np.hypot((f.i - cx) / (f.w / 2), (f.j - cy) / (f.h / 2))
    level = 2.9 - 1.3 * r + np.where((f.i < cx) & (f.j < cy), 0.7, 0.0)
    out = tone(BLUE, level)
    spark = np.hypot(f.i - cx * 0.55, f.j - cy * 0.55) < 0.9
    out[spark] = (214, 236, 255)
    glow = np.zeros((f.h, f.w, 4), np.float32)
    glow[..., :3], glow[..., 3] = out, 255
    if f.side not in ('front', 'back'):
        glow = None
    return rgba(out, glow=glow)


def pants(f):
    """Black armoured trousers with two stepped seams of grey plate."""
    level = lit(f, 2.3, 0.0) - 0.45 * np.clip((17 - f.y) / 17, 0, 1) + speckle(f, 0.22) if f.wall \
        else lit(f, 2.3, 0.0) + speckle(f, 0.2)
    level = level + np.where((f.i + f.j) % 4 == 0, 0.34, -0.1) + np.where((f.i % 3 == 0) & (f.j % 3 == 0), -0.45, 0.0) \
        + _patches(f, 3, 0.3)
    if f.wall:
        for crease, lean in ((16.0, 0.3), (12.4, -0.2), (7.9, 0.22), (4.0, -0.15)):
            d = f.y - crease - np.sin((f.x + f.z) * 1.7) * 0.22 - lean * (np.abs(f.x) - 3.5)
            level = level - np.where(np.abs(d) < 0.18, 0.8, 0.0) + np.where(np.abs(d - 0.32) < 0.16, 0.6, 0.0)
    trim = np.zeros((f.h, f.w), bool)
    if f.wall:
        across = np.abs(f.x) if f.side in ('front', 'back') else np.full((f.h, f.w), 7.0)
        for base in (14.0, 9.9, 4.8):
            line = base + np.clip(across - 2.9, 0, 0.9)                 # steps up toward the outside
            trim |= np.abs(f.y - line) < 0.27
            level = level + np.where((np.abs(f.y - line - 0.55) < 0.14) & (np.mod(f.x + f.z, 0.75) < 0.4), 0.9, 0.0)
            level = level - np.where(np.abs(f.y - line + 0.55) < 0.22, 0.8, 0.0)
        if f.side in ('front', 'back'):
            level = level + np.where(np.abs(np.abs(f.x) - 3.9) < 0.9, 0.3, 0.0) \
                - np.where(np.abs(f.x) < 0.9, 0.5, 0.0)
    out = tone(PANTS, level)
    out[trim] = tone(TRIM, 2.4 + speckle(f, 0.25))[trim]
    return rgba(out)


def plate(colour, top=2.5):
    """A bevelled slab: lit top and left, shaded foot, a chip or two."""
    def fn(f):
        level = lit(f, top, 0.6) + speckle(f, 0.28)
        level = rim(f, level, 1.0, 1.1)
        chips = f.rng.random((f.h, f.w)) < 0.035
        return rgba(tone(colour, level - chips * 0.9))
    return pix(fn)


# ------------------------------------------------------------------ the face
# Painted on a 32 x 36 grid (four pixels to the unit). Ranges are columns of the left half; the right mirrors.
BEARD_ROWS = {24: [(0, 0)], 25: [(0, 1), (11, 15)], 26: [(0, 1), (9, 15)], 27: [(0, 2), (8, 11)],
              28: [(0, 2), (8, 9)], 29: [(0, 3), (8, 9)], 30: [(0, 4), (8, 10), (14, 15)],
              31: [(0, 10), (13, 15)], 32: [(0, 15)], 33: [(0, 15)], 34: [(0, 15)], 35: [(0, 15)]}
BROW_ROWS = {7: [(6, 11)], 8: [(4, 13)], 9: [(3, 5), (11, 13)]}


def beard_colour(x, y, z):
    """One beard for the front, the sides and under the chin, keyed to the model so it meets at every corner."""
    strand = np.sin(np.floor((x + z) * 4) * 12.99 + np.floor(y * 2) * 4.14)
    return tone(BEARD, 2.0 + np.where(strand > 0.45, 0.8, 0.0) - np.where(strand < -0.6, 0.8, 0.0))


def _grid(rows):
    mask = np.zeros((36, 32), bool)
    for row, spans in rows.items():
        for first, last in spans:
            mask[row, first:last + 1] = True
            mask[row, 31 - last:32 - first] = True
    return mask


def face(f):
    level = np.full((36, 32), 2.35)
    level[:3] -= 0.7                                    # under the hair
    level[3] -= 0.3
    for col, shade in ((0, 0.7), (1, 0.35)):
        level[:, col] -= shade
        level[:, 31 - col] -= shade
    level[10, 3:14] -= 0.35                             # under the brows
    level[10, 18:29] -= 0.35
    level[22:25, 4:9] += 0.25                           # cheekbones
    level[22:25, 23:28] += 0.25
    level[14:24, 15:17] += 0.45                         # the nose: lit ridge, shaded flanks
    level[18:24, 13] -= 0.45
    level[18:24, 18] -= 0.45
    level[24, 13:15] -= 1.1                             # nostrils
    level[24, 17:19] -= 1.1
    img = tone(SKIN, level)
    img[16, 6:11] = img[16, 21:26] = (30, 18, 16)       # eyes, behind the glass
    for row, col in ((3, 23), (4, 23), (5, 23), (6, 24), (10, 24), (11, 24)):
        img[row, col] = (98, 46, 38)                    # the scar
    img[_grid(BROW_ROWS)] = tone(HAIR, np.array(2.0))
    img[27, 12:20] = (116, 66, 56)                      # lips
    img[28, 12:20] = (42, 22, 20)
    img[29, 12:20] = (146, 88, 70)
    cols = np.clip(((f.x + 4) * FACE_PPU).astype(int), 0, 31)
    rows = np.clip(((40 - f.y) * FACE_PPU).astype(int), 0, 35)
    out = img[rows, cols].astype(np.float32)
    hair = _grid(BEARD_ROWS)[rows, cols]
    out[hair] = beard_colour(f.x, f.y, f.z)[hair]
    if f.side == 'bottom':
        out *= 0.7
    return rgba(out)


def chin(f):
    """Under the head: beard beneath the jaw, neck behind it."""
    out = tone(SKIN, lit(f, 1.5, 0.5))
    hair = f.z < -1.0
    out[hair] = beard_colour(f.x, f.y, f.z)[hair]
    return rgba(out)


def profile(f):
    """Side of the head: temple and cheek in skin, a short sideburn into the front of the beard, the afro
    from the temple back, clean neck skin beneath it."""
    hair = curl(f)[0][..., :3]
    level = 2.2 - 0.55 * np.clip((36 - f.y) / 6, 0, 1) + speckle(f, 0.22)
    cheek = 34.0 - np.clip(f.z + 4, 0, 4) * 0.2
    level = level + np.where(np.abs(f.y - cheek) < 0.3, 0.4, 0.0) - np.where(np.abs(f.y - cheek + 1.2) < 0.55, 0.35, 0.0)
    out = tone(SKIN, level)
    ragged = 0.22 * np.sin(f.z * 5.1 + f.y * 2.3)
    beard = (f.y < 33.8 - np.clip(f.z + 4, 0, 3) * 0.42) & (f.z < -1.0)        # meets the front at the cheek
    taper = np.clip((f.y - 33.7) / 2.2, 0, 1)                             # a short, pointed sideburn
    sideburn = (f.z > -2.5 + 0.55 * (1 - taper)) & (f.z < -1.0) & (f.y > 33.7 + 0.5 * (f.z + 2.0)) & (f.y < 37.6)
    hairline = 37.7 - np.clip(f.z + 3.0, 0, 3.0) * 0.45 + ragged          # thick through the temple
    afro = (f.y > hairline) | ((f.z > 1.0 + 0.3 * np.sin(f.y * 2.9)) & (f.y > 32.4 + ragged))
    black = beard_colour(f.x, f.y, f.z)
    out[beard | sideburn] = black[beard | sideburn]
    out[afro] = hair[afro]
    return rgba(out)


def ear(f):
    level = np.full((f.h, f.w), 2.2) + speckle(f, 0.18)
    if f.side in ('left', 'right') and f.w > 3 and f.h > 4:
        u = f.i if f.side == 'left' else f.w - 1 - f.i
        level[0] += 0.7
        level[(u == f.w - 3) & (f.j > 1) & (f.j < f.h - 3)] -= 1.2
        level[(f.j == 2) & (u < f.w - 3) & (u > 1)] -= 1.0
        level[-2:] += 0.3
    return rgba(tone(SKIN, level))


def lens(f):
    """Glass with the white glare that hides his eyes."""
    out = np.zeros((f.h, f.w, 3), np.float32) + (150, 158, 170)
    out[:, :] += ((f.i + f.j) % 4 == 0)[..., None] * 14
    glare = np.zeros((f.h, f.w), bool)
    if f.side == 'front':
        glare[:max(1, f.h * 3 // 4), 1:-1] = True
    out[glare] = (244, 250, 255)
    glow = np.zeros((f.h, f.w, 4), np.float32)
    glow[glare] = (244, 250, 255, 255)
    return rgba(out, glow=glow)


def frame(f):
    level = rim(f, lit(f, 1.9, 0.3), 1.3, 0.5)
    return rgba(tone('16161c', level))


# ------------------------------------------------------------------ geometry
def _head():
    hair = pix(curl)
    m = [C(-4, 31, -4, 8, 9, 8, pix(_above(profile), FACE_PPU), front=pix(_above(face), FACE_PPU), bottom=pix(_above(chin), FACE_PPU),
           top=hair, back=hair, left=pix(_above(profile), FACE_PPU), right=pix(_above(profile), FACE_PPU))]
    spec = pix(frame)
    # square 3D spectacles, pressed to the face, each frame one piece with its lens set inside
    for x0 in (-3.75, 0.5):
        m += [C(x0, 36.75, -4.4, 3.25, 0.45, 0.45, spec), C(x0, 34.6, -4.4, 3.25, 0.4, 0.45, spec),
              C(x0, 35.0, -4.39, 0.4, 1.75, 0.43, spec), C(x0 + 2.85, 35.0, -4.39, 0.4, 1.75, 0.43, spec),
              C(x0 + 0.4, 35.0, -4.22, 2.45, 1.75, 0.25, pix(lens, FACE_PPU))]
    m += [C(-0.5, 36.2, -4.38, 1.0, 0.45, 0.4, spec),
          C(-4.28, 36.45, -4.37, 0.55, 0.45, 2.9, spec), C(3.73, 36.45, -4.37, 0.55, 0.45, 2.9, spec)]
    # the nose stands a little proud
    m.append(C(-0.6, 33.7, -4.35, 1.2, 1.3, 0.4, pix(_above(face), FACE_PPU)))
    # the afro: a solid rounded mass in steps ...
    m += [C(-5.5, 37.2, -2.0, 11, 3.3, 6.5, hair), C(-5.5, 34.5, 1.0, 11, 2.8, 3.5, hair),
          C(-4.3, 32.9, 1.4, 8.6, 1.8, 3.4, hair), C(-5.0, 39.5, -3.4, 10, 2.0, 7.4, hair),
          C(-3.8, 41.0, -2.6, 7.6, 1.2, 5.8, hair), C(-4.6, 33.0, 0.5, 9.2, 7.5, 4.6, hair),
          C(-3.4, 34.0, 4.6, 6.8, 6.0, 1.0, hair)]
    m += [C(-4.6, 39.55, -4.5, 9.2, 1.0, 1.4, hair)]                         # hairline over the forehead
    # ... broken up by curls of every size, standing out unevenly the way the original's did
    centre = np.array((0.0, 37.6, 0.9))
    radii = np.array((6.1, 5.1, 4.9))
    wild = np.random.default_rng(8)

    def clear(x, y, z, s):
        cx, cy, cz = x + s / 2, y + s / 2, z + s / 2
        if cz < -1.7 and cy < 39.9 and abs(cx) < 5.0:      # keep the face clear
            return False
        if cz < 1.6 and cy < 38.2 and abs(cx) > 3.0:        # temple, sideburn and ear stay in view
            return False
        return not (cy < 33.6 and cz < 2.2) and cy >= 32.6
    for count, sizes, reach in ((120, (1.4, 1.7, 2.0), (0.92, 1.08)), (46, (0.9, 1.15, 1.4), (1.08, 1.24))):
        for i in range(count):
            v = 1 - 2 * (i + 0.5) / count
            a = i * 2.39996 + (1.0 if reach[0] > 1 else 0.0)
            ring = np.sqrt(1 - v * v)
            p = centre + radii * np.array((ring * np.cos(a), v, ring * np.sin(a))) * wild.uniform(*reach)
            s = float(wild.choice(sizes))
            x, y, z = (float(t) for t in np.round((p - s / 2) * 4) / 4)
            if clear(x, y, z, s):
                m.append(C(x, y, z, s, s, s, hair))
    # curls framing the face, down past the temples
    for x, y, z, s in ((4.0, 37.7, -3.2, 1.5), (4.25, 36.9, -2.0, 1.4), (4.0, 38.9, -3.9, 1.45),
                       (2.5, 39.6, -4.7, 1.4), (0.7, 39.9, -4.8, 1.3)):
        m += [C(x, y, z, s, s, s, hair), C(-x - s, y, z, s, s, s, hair)]
    m += [C(x, 34.1, -0.55, 0.7, 2.4, 1.45, pix(ear, FACE_PPU)) for x in (-4.6, 3.9)]
    return P('head', (0, 31, 0), m)


def weapon_gauntlet(cx, k=1.05, top=19.6):
    """The Murphy Gauntlet item on his forearm: its own boxes and its own painted pixels."""
    model = weapons.build('murphy_gauntlet')
    atlas, pos = weapons.build_atlas(model, 'murphy_gauntlet')
    atlas = np.asarray(atlas).astype(np.float32)
    base = top - 3 * k                                  # the item's y = 0

    def mat(i, e):
        side_of = {'front': 'north', 'back': 'south', 'left': 'west', 'right': 'east', 'top': 'down',
                   'bottom': 'up'}

        def paint(f):
            name = side_of[f.side]
            tl, tr, bl = weapons.face_quad(dict(e, rot=None), name)
            x, y, z = 8 - (f.x - cx) / k, (base - f.y) / k, 8 + f.z / k
            u = sum((a - o) * (b - o) for a, o, b in zip((x, y, z), tl, tr)) / ((tr - tl) ** 2).sum()
            v = sum((a - o) * (b - o) for a, o, b in zip((x, y, z), tl, bl)) / ((bl - tl) ** 2).sum()
            tx, ty, tw, th = pos[i, name]
            col = atlas[ty + np.clip((v * th).astype(int), 0, th - 1), tx + np.clip((u * tw).astype(int), 0, tw - 1)]
            glow = col.copy() if e['glow'] else None
            return rgba(col[..., :3], glow=glow)
        out = pix(_above(paint), weapons.S / k)
        out['exact'] = True                             # no added shading: the item's look, unchanged
        return out

    def place(x, y, z=8):
        return (cx - (x - 8) * k, base - y * k, (z - 8) * k)

    cubes, lower, tips, thumb, thumbb, turn = [], [[], [], [], []], [[], [], [], []], [], [], None
    for i, e in enumerate(model.els):
        if e['mat'][1] == 'halo':
            continue
        (x0, y0, z0), (x1, y1, z1) = e['lo'], e['hi']
        ox, oy, oz = place(x1, y1, z0)
        cube = C(ox, oy, oz, (x1 - x0) * k, (y1 - y0) * k, (z1 - z0) * k, mat(i, e))
        mid = (x0 + x1) / 2 - 8
        if e['rot']:
            thumbb.append(cube)
            axis, turn, origin = e['rot']
            hinge = place(*origin)
        elif y0 >= 14.7:
            tips[int(np.argmin([abs(mid - x) for x in (3.3, 1.1, -1.1, -3.3)]))].append(cube)
        elif y0 >= 10.3 and y1 <= 14.9:
            lower[int(np.argmin([abs(mid - x) for x in (3.3, 1.1, -1.1, -3.3)]))].append(cube)
        elif mid < -4.5 and y1 <= 6.1:
            thumb.append(cube)
        else:
            cubes.append(cube)
    digits = []
    for n, x in enumerate((3.3, 1.1, -1.1, -3.3)):
        digits.append(P(f'finger{n}', place(8 + x, 10.4), lower[n],
                        [P(f'finger{n}b', place(8 + x, 14.8), tips[n])]))
    digits.append(P('thumb', place(3.8, 4.5), thumb, [P('thumbb', hinge, thumbb, rot=(0, 0, -turn))]))
    return cubes, digits


def quest():
    tunic, black = pix(_above(suit), FACE_PPU), pix(_above(strap), FACE_PPU)
    body = [C(-10, 22, -5, 20, 8, 10, tunic, inflate=0.2),
            C(-7.5, 17, -4, 15, 5, 8, tunic), C(-6.1, 13.05, -3.62, 12.2, 3.95, 7.24, pix(_above(lower_suit), FACE_PPU)),
            C(-6, 29, -3, 12, 3, 6.88, tunic),
            # collar: open at the throat
            C(-3.6, 31.4, -3.7, 2.7, 1.7, 1.0, pix(_above(plain_suit), FACE_PPU)), C(0.9, 31.4, -3.7, 2.7, 1.7, 1.0, pix(_above(plain_suit), FACE_PPU)),
            C(-3.6, 31.4, -2.7, 0.9, 1.6, 6.2, pix(_above(plain_suit), FACE_PPU)), C(2.7, 31.4, -2.7, 0.9, 1.6, 6.2, pix(_above(plain_suit), FACE_PPU)),
            C(-2.7, 31.4, 2.6, 5.4, 1.6, 0.9, pix(_above(plain_suit), FACE_PPU)),
            C(-2.2, 30.6, -3.2, 4.4, 1.6, 6.0, pix(_above(neck)))]
    # belt, with a pouch and a blue stone at each hip, front and back
    body.append(C(-6.35, 14.9, -3.95, 12.7, 2.3, 7.9, pix(_above(belt))))
    for x in (-6.7, 4.3):
        for z, depth in ((-4.55, 0.9), (3.65, 0.9)):
            body.append(C(x, 14.3, z, 2.4, 3.5, depth, pix(_above(belt))))
        body += [C(x + 0.6, 15.6, -4.85, 1.2, 1.5, 0.35, pix(gem, FACE_PPU)),
                 C(x + 0.6, 15.6, 4.5, 1.2, 1.5, 0.35, pix(gem, FACE_PPU))]

    arms = []
    for side, sx in (('right', -1), ('left', 1)):
        def at(x, w):
            return x if sx > 0 else -x - w
        up = [C(at(9.5, 8), 23, -4.5, 8, 8, 9, pix(_above(sleeve), FACE_PPU), inflate=0.4),
              C(at(10.5, 6), 18, -3, 6, 6, 6, pix(_above(sleeve), FACE_PPU)),
              C(at(9.0, 9), 23.3, -5.1, 9, 1.8, 10.2, black),                 # the black armband
              C(at(10.0, 7.4), 31.0, -4.2, 7.4, 1.0, 8.4, pix(_above(plain_suit), FACE_PPU))]
        digits = []
        if sx < 0:
            low, digits = weapon_gauntlet(-13.5)
            up.append(C(at(10.2, 6.6), 17.6, -3.3, 6.6, 0.9, 6.6, black))
        else:
            low = [C(at(10, 7), 12, -3.5, 7, 7, 7, pix(_above(sleeve), FACE_PPU)),
                   C(at(9.8, 7.4), 18.04, -3.7, 7.4, 1.2, 7.4, pix(_above(cuff))),
                   C(at(9.75, 7.5), 12.0, -3.75, 7.5, 1.1, 7.5, black),
                   C(at(10.5, 6), 7, -3, 6, 5, 6, pix(_above(hand_skin))),
                   C(at(9.6, 1.2), 9.2, -2.6, 1.2, 2.6, 2.0, pix(_above(hand_skin)))]     # thumb
        arms.append(P(f'{side}_arm', (sx * 11, 28, 0), up, [P(f'{side}_forearm', (sx * 13.5, 19, 0), low, digits)]))

    parts = [P('body', (0, 13, 0), body, [_head()] + arms)]
    _raise(parts[0])
    legs = pix(pants, FACE_PPU)
    for side, sx in (('right', -1), ('left', 1)):
        def at(x, w):
            return x if sx > 0 else -x - w
        thigh = [C(at(0.3, 7), 8.5, -3.5, 7, 9.5, 7, legs),
                 C(at(5.9, 2.0), 11.0, -4.0, 2.0, 3.6, 2.6, pix(belt)),       # hip pouch
                 C(at(6.3, 1.2), 12.3, -4.25, 1.2, 1.5, 0.3, pix(gem, FACE_PPU))]
        shin = [C(at(1, 6), 2, -3, 6, 7.5, 6, legs),
                C(at(0.75, 6.5), 7.0, -3.35, 6.5, 1.4, 6.7, plate(TRIM, 2.2)),   # shin band
                C(at(0.6, 7), 0.45, -4.5, 7, 2.55, 8, pix(strap)),              # boot
                C(at(0.5, 7.2), 0, -4.65, 7.2, 0.55, 8.3, plate(TRIM, 2.0)),     # sole
                C(at(1.2, 5.8), 1.5, -4.85, 5.8, 0.75, 0.4, plate(TRIM, 2.4))]   # toe plate
        parts.append(P(f'{side}_leg', (sx * 3.5, 13 + LIFT, 0), thigh, [P(f'{side}_shin', (sx * 4, 9.5, 0), shin)]))
    _separate(parts)
    _neighbours(parts)
    return parts
