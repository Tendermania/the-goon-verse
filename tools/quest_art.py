"""Hand-pixelled art and layered geometry for MurphyQuest, in the same language as the Murphy Stalker.

Every face is painted from model coordinates, so nothing is stretched and stripes run unbroken from
one box to the next.  The skeleton (part names and pivots) matches the old model, so his attacks play
as before."""
import os
import numpy as np
from PIL import Image, ImageEnhance
from scipy import ndimage

from models import C, P, quest_gauntlet
from stalker_art import PPU, pix, tone, lit, speckle, rim, rgba, _separate, _neighbours, MURPHY_TAN

HERE = os.path.dirname(os.path.abspath(__file__))
FACE_PPU = 4
LIKENESS_PPU = 5                        # the face itself, finer, to stay close to the artist's

# sampled from the artist's sheet
SKIN, HAIR, SUIT, BLACK = '8b5439', '0d0c0e', '4a484e', '101012'
BOOT, SOLE, BOOTSTRAP, BUCKLE = '48474e', '66656c', '26252b', '8e8c94'
PANTS, TRIM = '141416', '2b2b30'
BLUE = '1650a8'
LIFT = 4                                # how much longer the legs are than the old skeleton's
DROP = 1.0                              # the head sits straight on the torso, with no neck


def _above(fn):
    """Upper-body painters are drawn in the old coordinates, before the legs were lengthened."""
    def painted(f):
        f.y = f.y - LIFT + f.cube.mat.get('drop', 0)     # the head is painted where it was built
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
    oy += f.cube.mat.get('drop', 0)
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


def _patches(f, size, amount):
    """Soft blotches a few pixels wide: cloth that has been worn, not flat colour."""
    small = f.rng.choice((-amount, 0.0, amount), (f.h // size + 2, f.w // size + 2), p=(0.3, 0.4, 0.3))
    return np.repeat(np.repeat(small, size, 0), size, 1)[:f.h, :f.w]


def _weave(f, level):
    """A knit you can see: twill, speckle and a little wear."""
    twill = np.where((f.i + 2 * f.j) % 5 == 0, -0.3, np.where((f.i + 2 * f.j) % 5 == 2, 0.22, 0.0))
    return level + twill + speckle(f, 0.22) + _patches(f, 2, 0.16)


def _stitched(f, level, line, horizontal=True):
    """A seam: one soft groove."""
    d = (f.y - line) if horizontal else (np.abs(f.x) - line)
    return level - np.where(np.abs(d) < 0.55 / PPU, 0.5, 0.0)


def _cloth_level(f, top=2.25, span=(8.0, 32.0)):
    level = np.full((f.h, f.w), top)
    if f.wall:
        level = top - 0.8 * np.clip((span[1] - f.y) / (span[1] - span[0]), 0, 1)
    if f.side == 'top':
        level = level - 0.3                                        # tops sit a shade deeper
    elif f.wall:
        level = np.where(f.y > 29.6, level - 0.6, level)           # and so does the rim of cloth below them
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


def _coarse(a, fine):
    """Repeat every fine-th pixel, so a finely painted face keeps the usual grain."""
    return a if fine == 1 else np.repeat(np.repeat(a[::fine, ::fine], fine, 0), fine, 1)[:a.shape[0], :a.shape[1]]


def suit_front(f):
    return suit(f, fine=2)


def suit(f, fine=1):
    """The grey tunic: shoulder stripes, the round slit emblem in front, two hooked stripes behind."""
    level = _cloth_level(f)
    ink = np.zeros((f.h, f.w), bool)
    ax = np.abs(f.x)
    if f.side == 'front':
        stripe = 29.2 + 0.09 * np.clip(ax - 1.2, 0, 9)                    # droops a little to the middle
        ink |= np.abs(f.y - stripe) < 0.6                                  # runs right into the centre strip
        ink |= (ax < 0.7) & (f.y > 17.0) & (f.y < 31.2)                    # the centre strip
        disc = (f.x ** 2 + (f.y - 24.65) ** 2 < 2.8 ** 2) & (f.y > 22.0)
        ink |= disc
        slit = (np.abs(f.x + 1.18) < 0.25) & (f.y > 24.8)                  # cut down from the top
        slit |= (np.abs(f.x - 0.2) < 0.25) & (np.abs(f.y - 24.5) < 0.95)    # the middle slot
        slit |= (np.abs(f.x - 1.42) < 0.25) & (f.y < 24.1)                  # cut up from the foot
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
            level = level - np.where(on & (np.abs(d) < 0.2), 0.52, 0.0)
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
            level = level - np.where(on & (np.abs(d) < 0.2), 0.48, 0.0)
        level = level - np.where((np.abs(f.y - 17.6 - 0.25 * ax) < 0.2) & (ax < 4), 0.6, 0.0)
    elif f.side in ('left', 'right'):
        ink |= np.abs(f.y - 29.6) < 0.6
    elif f.side == 'top':
        ink |= (ax < 0.7) & (f.z < -3)
    black = tone(BLACK, 2.1 + _coarse(speckle(f, 0.2), fine))
    level = _coarse(level, fine)
    out = tone(SUIT, level)
    out[ink] = black[ink]
    edge = ink & ~np.roll(ink, fine, axis=0)                                  # a lit lip on every strap
    out[edge] = tone(BLACK, np.full((f.h, f.w), 3.3))[edge]
    under = ~ink & np.roll(ink, fine, axis=0)                              # and its shadow on the cloth
    under[:fine] = False
    out[under] = tone(SUIT, level - 0.8)[under]
    if f.side == 'front':                                  # every strap and the emblem in one style
        grain = _coarse(speckle(f, 0.55), fine)
        openings = slit & (f.x ** 2 + (f.y - 24.65) ** 2 < 3.2 ** 2)       # the emblem's slots stay clean
        mid = (f.x ** 2 + (f.y - 24.65) ** 2 < 3.6 ** 2) | ((ax < 1.0) & (f.y < 28.6))
        out[mid & ink] = tone(BLACK, 2.0 + grain)[mid & ink]               # worn, grainy black
        out[mid & ~ink] = tone(SUIT, level)[mid & ~ink]
        edge = mid & ndimage.binary_dilation(ink) & ~ink & ~openings       # a one-pixel dark edge
        out[edge] = tone(SUIT, 0.55 + 0.9 * grain)[edge]
    return rgba(out)


def lower_front(f):
    """The foot of the tunic, painted finely so the strip and its edge match the chest's."""
    base = lower_suit(f, strip=False)[0][..., :3]
    ax = np.abs(f.x)
    grain = _coarse(speckle(f, 0.55), 2)
    ink = ax < 0.7
    base[ink] = tone(BLACK, 2.0 + grain)[ink]
    edge = ~ink & (ax < 0.7 + 1.0 / (PPU * 2))
    base[edge] = tone(SUIT, 0.55 + 0.9 * grain)[edge]
    return rgba(base)


def lower_suit(f, strip=True):
    level = _cloth_level(f, 2.05)
    if f.side in ('front', 'back'):
        level = level - np.where(strip & (np.abs(f.x) < 0.65), 1.5, 0.0)
        level = _stitched(f, level, 1.0, False)
        for y0 in (14.2, 15.9):
            d = f.y - y0 - np.abs(f.x) * 0.18
            level = level - np.where(np.abs(d) < 0.2, 0.45, 0.0)
    return rgba(tone(SUIT, level))


def plain_suit(f):
    return rgba(tone(SUIT, rim(f, _cloth_level(f), 0.45, 0.55)))


def sleeve(f):
    """Grey sleeve: a few soft folds at the elbow and a stitched cuff."""
    level = _cloth_level(f, 2.3, (10.0, 31.0))
    if f.wall:
        for seam in (26.2, 13.6):
            level = _stitched(f, level, seam)
        for fold in (19.3, 14.8):
            wave = f.y - fold - 0.3 * np.sin(f.x * 1.3 + f.z * 1.7)
            level = level - np.where(np.abs(wave) < 0.2, 0.5, 0.0)
    if f.side in ('left', 'right') and f.w > 6:
        level[:, f.w // 2] -= 0.6
    out = tone(SUIT, level)
    if f.wall:
        band = np.abs(f.y - 29.2) < 0.6
        out[band] = tone(BLACK, 2.1 + speckle(f, 0.2))[band]
    return rgba(out)


def strap(f):
    """A raised black band with lit edges and a line of stitching."""
    level = rim(f, lit(f, 2.15, 0.3) + speckle(f, 0.14), 1.0, 0.6)
    return rgba(tone(BLACK, level))


def cuff(f):
    return rgba(tone(SUIT, rim(f, _cloth_level(f, 1.7), 1.0, 0.8)))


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
    level = rim(f, lit(f, 2.2, 0.4) + speckle(f, 0.14), 1.0, 0.6)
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
    level = lit(f, 2.3, 0.0) - 0.45 * np.clip((17 - f.y) / 17, 0, 1) + speckle(f, 0.14) if f.wall \
        else lit(f, 2.3, 0.0) + speckle(f, 0.14)

    if f.wall:
        for crease, lean in ((16.0, 0.3), (12.4, -0.2), (7.9, 0.22), (4.0, -0.15)):
            d = f.y - crease - np.sin((f.x + f.z) * 1.7) * 0.22 - lean * (np.abs(f.x) - 3.5)
            level = level - np.where(np.abs(d) < 0.18, 0.52, 0.0)
    trim = np.zeros((f.h, f.w), bool)
    if f.wall:
        across = np.abs(f.x) if f.side in ('front', 'back') else np.full((f.h, f.w), 7.0)
        for base in (14.0, 9.9, 4.8):
            line = base + np.clip(across - 2.9, 0, 0.9)                 # steps up toward the outside
            trim |= np.abs(f.y - line) < 0.27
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
_SHEET = {}
HAIRBLACK = np.array((24, 20, 19), np.float32)


def scar_x(y):
    """Where the scar runs at each height, so face, lens and frame carry one line."""
    return -2.3 + 0.09 * (y - 34.5)


def _portrait(geek=False):
    """The artist's face at six pixels to the unit: his brows, scar, nose, mouth and beard as drawn.
    Only the painted spectacles come off (they are built in 3D), and the scraps of afro round the edge."""
    key = 'geek' if geek else 'face'
    if key not in _SHEET:
        src = np.asarray(Image.open(os.path.join(HERE, 'sheets', 'murphyquest.png')).convert('RGB')
                         .crop((84, 110, 222, 263))).astype(np.float32)
        yy, xx = np.mgrid[0:src.shape[0], 0:src.shape[1]]
        sy, sx = yy + 110, xx + 84
        total = src.sum(axis=2)
        spec = (sy >= 159) & (sy <= 200) & (sx >= 86) & (sx <= 222)
        nose = (sx >= 143) & (sx <= 168) & (sy >= 172)
        frames = spec & ~(nose & (total > 170) & (total < 560))
        hair = ((sy < 122) | (((sx < 96) | (sx > 208)) & (sy < 212))) & (total < 230)
        bad = frames | hair
        bad |= (sy < 138) & ((sx < 108) | (sx > 198)) & (total < 260)
        warm = (src[..., 0] - src[..., 2] > 38) & (total > 260) & (total < 540)
        good = ~bad & warm
        _, (iy, ix) = ndimage.distance_transform_edt(~good, return_indices=True)
        out = src.copy()
        out[bad] = src[iy, ix][bad]
        soft = ndimage.gaussian_filter(out, (3, 3, 0))
        out[bad] = soft[bad]                                       # no streaks where the fill was stretched
        rng = np.random.default_rng(21)
        small = Image.fromarray(out.astype(np.uint8)).resize((8 * LIKENESS_PPU, 9 * LIKENESS_PPU), Image.LANCZOS)
        art = np.asarray(ImageEnhance.Sharpness(small).enhance(1.4), np.float32) * 0.93
        h, w = art.shape[:2]
        row, col = np.mgrid[0:h, 0:w]
        edge = np.minimum(col, w - 1 - col)
        tan = np.median(art[3:8, 12:28].reshape(-1, 3), axis=0)
        dim = art.sum(axis=2) / tan.sum()                                # how dark against plain skin
        tan = MURPHY_TAN                                               # the tone every Murphy shares
        # the skin is repainted smooth, so none of the sheet's blotches or bands come through
        shade = np.choose(np.minimum(edge, 3), (0.9, 0.95, 0.98, 1.0))
        shade = shade * np.where(row < 3, 0.76, 1.0) * np.where((row >= 4) & (row < 8), 1.04, 1.0)
        shade = shade * np.where((row >= 14) & (row < 17) & (edge < 17), 0.9, 1.0)          # under the brows
        nose = (row >= 15) & (row < 26)
        shade = shade * np.where(nose & (edge >= 19), 1.11, 1.0) * np.where(nose & (edge == 17), 0.85, 1.0)
        shade = shade * np.where((row >= 22) & (row < 27) & (edge >= 5) & (edge < 12), 1.05, 1.0)   # cheekbones
        a = tan * shade[..., None] * skin_grain((col + 0.5) / LIKENESS_PPU - 4, 40 - (row + 0.5) / LIKENESS_PPU, -4.0)
        # the artist's own features on top
        brows = (row >= 10) & (row < 16) & (dim < 0.55)      # nothing stray above them
        nostril = (row >= 24) & (row < 27) & (edge >= 16) & (dim < 0.6)
        mouth = (row >= 26) & (row < 37) & (edge >= 12)
        a[brows] = art[brows]                          # the nose and mouth are drawn clean below
        a[(row == 25) & (edge >= 16) & (edge < 18)] = tan * 0.66          # two nostrils
        # one beard shape for both Murphys: a slim line up the jaw, moustache and goatee
        import geek_art  # late: geek_art builds on this module
        geek_art._portrait()
        # inside the goatee the mouth is drawn clean: none of the Geek's own parted-lip lines
        inside = (row >= 30) & (row < 37) & (edge >= 15)
        for r, lo, colour in ((30, 18, (138, 74, 64)), (31, 16, (58, 28, 26)), (32, 17, (174, 102, 84)),
                              (33, 18, (148, 84, 66))):
            a[r, lo:40 - lo] = colour                                    # lips tapering to the corners
        a[30, 19:21] = (112, 58, 52)                                     # the dip in the upper lip
        lips = (row >= 30) & (row < 34) & (edge >= np.select((row == 31, row == 32), (16, 17), 18))
        soul = (row >= 35) & (row < 37) & (edge >= 18)
        # one thick moustache sitting on the lip, its ends drooping straight into the goatee
        tache = (((row == 27) & (edge >= 14)) | ((row >= 28) & (row < 30) & (edge >= 13))      # flat, not arched
                 | ((row >= 30) & (row < 34) & (edge >= 13) & (edge < 16))        # full round the mouth corners
                 | ((row >= 34) & (row < 36) & (edge >= 13) & (edge < 15)))
        inside |= (row >= 26) & (row < 30) & (edge >= 12)                # and none of the Geek's tufts above it
        beard = (geek_art._CACHE['beard'] & ~inside) | tache | soul
        beard &= ~lips
        if geek:                                  # moustache, a line round each corner of the mouth, goatee
            beard = ((row >= 28) & (row < 30) & (edge >= 13)) | ((row >= 29) & (row < 38) & (edge >= 12) & (edge < 15))
            beard |= (row >= 34) & (row < 36) & (edge >= 18)
            beard |= (row >= 37) & (row < 44) & (edge >= np.where(row < 41, 11, 12))
            strap = np.select((edge < 3, edge < 6, edge < 9), (31, 35, 39), 42)    # a slim line along the jaw
            beard |= row >= strap
        a[beard] = beard_colour((col + 0.5) / LIKENESS_PPU - 4, 40 - (row + 0.5) / LIKENESS_PPU, -4.0)[beard]
        for r in range(6, 6 if geek else 30):
            y = 40 - (r + 0.5) / LIKENESS_PPU
            c = int((scar_x(y) + 4) * LIKENESS_PPU)
            # raised pink tissue: a mottled core with a pale lip
            a[r, c] = ((150, 58, 82), (126, 44, 68), (166, 70, 94))[(r * 7) % 3]
            a[r, c - 1] = ((184, 96, 112), (166, 80, 100), (196, 110, 124))[(r * 5) % 3]
            if r % 4 == 1:
                a[r, c + 1] = (108, 46, 54)
        _SHEET[key] = np.clip(a, 0, 255)
        _SHEET['tan'] = MURPHY_TAN
    return _SHEET[key]


def plain_skin(tan, n=LIKENESS_PPU):
    """A Murphy face with no features yet, 8 x 9 units: MurphyQuest's soft light and freckled grain."""
    row, col = np.mgrid[0:9 * n, 0:8 * n]
    edge = np.minimum(col, 8 * n - 1 - col)
    shade = np.choose(np.minimum(edge, 3), (0.9, 0.95, 0.98, 1.0))
    shade = shade * np.where(row < 3, 0.76, 1.0) * np.where((row >= 4) & (row < 8), 1.04, 1.0)
    shade = shade * np.where((row >= 14) & (row < 17) & (edge < 17), 0.9, 1.0)          # under the brows
    nose = (row >= 15) & (row < 26)
    shade = shade * np.where(nose & (edge >= 19), 1.11, 1.0) * np.where(nose & (edge == 17), 0.85, 1.0)
    shade = shade * np.where((row >= 22) & (row < 27) & (edge >= 5) & (edge < 12), 1.05, 1.0)   # cheekbones
    return tan * shade[..., None] * skin_grain((col + 0.5) / n - 4, 40 - (row + 0.5) / n, -4.0)


def skin_grain(x, y, z):
    """Pores, freckled shadow and warmer patches, keyed to the model so it runs round the corners."""
    u, v = np.floor((x + z) * 5), np.floor(y * 5)

    def noise(a, b, seed):
        return np.mod(np.abs(np.sin(a * 12.9898 + b * 78.233 + seed) * 43758.5453), 1.0)
    fine = noise(u, v, 1.0)
    patch = noise(np.floor(u / 3), np.floor(v / 3), 7.0)
    shade = np.select((fine < 0.09, fine < 0.3, fine < 0.78, fine < 0.93), (0.84, 0.94, 1.0, 1.055), 1.1)
    shade = shade * np.select((patch < 0.3, patch < 0.75), (0.95, 1.0), 1.045)
    warm = noise(np.floor(u / 2), np.floor(v / 2), 3.0)
    tint = np.where((warm < 0.2)[..., None], np.array((1.04, 0.95, 0.93)), np.array((1.0, 1.0, 1.0)))
    return (shade[..., None] * tint).astype(np.float32)


def beard_colour(x, y, z):
    """One beard for the front and sides, keyed to the model so it meets at the corners: short wiry
    strands in several dark browns, with a lit hair here and there."""
    along = np.floor((x + z) * 5)
    down = np.floor(y * 2.5 + 0.9 * np.sin(along * 2.3))
    h = np.mod(np.abs(np.sin(along * 12.9898 + down * 78.233) * 43758.5453), 1.0)
    level = np.select((h < 0.24, h < 0.62, h < 0.86, h < 0.96), (0.6, 1.8, 2.6, 3.0), 3.3)
    return tone('0f0e10', level)


def face(f, geek=False):
    img = _portrait(geek)
    cols = np.clip(((f.x + 4) * LIKENESS_PPU).astype(int), 0, img.shape[1] - 1)
    rows = np.clip(((40 - f.y) * LIKENESS_PPU).astype(int), 0, img.shape[0] - 1)
    out = img[rows, cols].copy()
    if f.side == 'bottom':
        out *= 0.7
    return rgba(out)


def profile(f, line=(33.8, 34.55, 35.45, 36.2, 36.2)):
    """Side of the head: temple and cheek in skin, a short sideburn into the front of the beard, the afro
    from the temple back, clean neck skin beneath it."""
    hair = curl(f)[0][..., :3]
    level = 2.2 - 0.55 * np.clip((36 - f.y) / 6, 0, 1) + speckle(f, 0.22)
    cheek = 34.0 - np.clip(f.z + 4, 0, 4) * 0.2
    level = level + np.where(np.abs(f.y - cheek) < 0.3, 0.4, 0.0) - np.where(np.abs(f.y - cheek + 1.2) < 0.55, 0.35, 0.0)
    _portrait()                                                          # the front's own skin colour
    out = (_SHEET['tan'] * np.clip(0.9 + (level - 2.2) * 0.14, 0.72, 1.0)[..., None]
           * skin_grain(f.x, f.y, f.z)).astype(np.float32)
    ragged = 0.22 * np.sin(f.z * 5.1 + f.y * 2.3)
    # the beard sweeps up from the chin into the sideburn on a curve, and falls away behind it on another
    jaw = np.interp(f.z, (-4.0, -3.0, -2.0, -1.2, -0.55, -0.3, 1.5),
                    line + (34.4, 34.4))
    beard = (f.y < jaw + 0.25 * ragged) & (f.z < 1.3 + ragged)
    sideburn = (np.abs(f.z + 1.15) < 0.62) & (f.y >= jaw - 0.3) & (f.y < 37.6)
    under = np.interp(f.z, (-2.8, -2.0, -1.3, -0.7, -0.2, 0.2, 0.6),
                      (30.0, 31.2, 31.9, 32.6, 33.4, 34.0, 35.0))        # bare neck below this curve
    beard &= (f.y >= under) | (f.z < -2.8)
    sideburn &= f.y >= under
    # high at the front corner, then down into the afro: no lock hanging beside the brow
    hairline = np.interp(f.z, (-4.0, -2.6, -1.6, -1.0, 0.0), (39.4, 39.0, 37.8, 36.8, 36.35))
    hairline = hairline + np.where(f.z > -1.4, ragged, 0.0)
    back = 1.55 + 0.3 * np.clip(36.0 - f.y, 0, 4) + 0.15 * np.sin(f.y * 2.9)
    afro = (f.y > hairline) | ((f.z > back) & (f.y > 33.6))
    black = tone(HAIR, 1.5 + speckle(f, 0.6))
    out[sideburn] = black[sideburn]
    out[beard] = beard_colour(f.x, f.y, f.z)[beard]
    out[afro] = hair[afro]
    return rgba(out)


def nape(f):
    """Back of the head: hair down to where the curls end, then bare neck, the same skin as the sides."""
    _portrait()
    level = 2.2 - 0.55 * np.clip((36 - f.y) / 6, 0, 1) + speckle(f, 0.22)
    out = (_SHEET['tan'] * np.clip(0.9 + (level - 2.2) * 0.14, 0.72, 1.0)[..., None]
           * skin_grain(f.x, f.y, f.z)).astype(np.float32)
    hair = f.y > np.interp(np.abs(f.x), (0.0, 1.0, 2.2, 3.2, 4.0), (31.7, 32.2, 32.6, 33.0, 33.6))
    out[hair] = curl(f)[0][..., :3][hair]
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
def _ease_behind_ears(cubes, hair):
    """Set the low hair back from the ears on a curve: further back the lower it sits, and finer at the edge."""
    def front(y):
        return 1.6 + 0.32 * max(0.0, min(4.0, 36.0 - y))
    out = []
    for c in cubes:
        if c.mat is not hair:
            out.append(c)
            continue
        (x, y, z), (w, h, d) = [float(v) for v in c.o], [float(v) for v in c.s]
        if y >= 36.5 or z >= front(y) or max(x + w, -x) < 3.9:
            out.append(c)
        elif d > 2.1:                                   # a solid block: trim its front face back
            end = z + d
            if end - front(y) > 0.4:
                out.append(C(x, y, front(y), w, h, end - front(y), hair))
        else:                                           # a single curl: slide it back, a little smaller
            k = min(1.0, 1.35 / w)
            out.append(C(x + w * (1 - k) / 2, y + h * (1 - k) / 2, front(y), w * k, h * k, d * k, hair))
    for y, z, size in ((36.3, 1.55, 1.1), (35.35, 1.8, 1.05), (34.4, 2.15, 1.0), (33.5, 2.45, 0.95),
                       (32.8, 2.85, 0.85), (35.8, 2.3, 1.2), (34.6, 2.9, 1.15), (33.6, 3.3, 1.0)):
        out += [C(4.05, y, z, size, size, size, hair), C(-4.05 - size, y, z, size, size, size, hair)]
    return out


def _taper_nape(cubes, hair):
    """Draw the back of the afro in from high up, so it narrows steadily into the point at the nape."""
    top, t = 36.5, 1 / 12
    out = []
    for i, c in enumerate(cubes):
        (x, y, z), (w, h, d) = [float(v) for v in c.o], [float(v) for v in c.s]
        if c.mat is not hair or y >= top or z + d / 2 <= 1.2:
            out.append(c)
            continue
        if y + h > top:
            out.append(C(x, top, z, w, y + h - top, d, hair))
        low = y
        while low < min(y + h, top) - 1e-6:
            tall = min(9 * t, min(y + h, top) - low)
            half = float(np.interp(low + tall / 2, (31.2, 32.2, 33.3, 34.6, 35.8, 36.5),
                                   (1.3, 2.9, 4.2, 5.1, 5.5, 5.6)))
            half = round(half * 12) * t - (i % 4) * t      # a ragged edge, and no two faces share a plane
            a, b = max(x, -half), min(x + w, half)
            if b - a >= 0.5:
                deep = d
                if low < 33.0:            # the point lies against the neck, or it trails a line in profile
                    deep = max(0.3, 4.0 + (1 + i % 3) * 0.025 - z)
                out.append(C(a, low, z, b - a, tall, deep, hair))
            low += tall
    return out


def _no_strays(cubes, hair):
    """Drop small curls that barely touch the rest: from some angles they float."""
    boxes = [([float(v) for v in c.o], [float(o) + float(d) for o, d in zip(c.o, c.s)]) for c in cubes]

    def shared(i, j):
        span = [max(0.0, min(boxes[i][1][k], boxes[j][1][k]) - max(boxes[i][0][k], boxes[j][0][k]))
                for k in range(3)]
        return span[0] * span[1] * span[2]
    cubes = [c for c in cubes
             if not (c.mat is hair and any(all(abs(float(a) - b) < 0.06 for a, b in zip(c.o, odd))
                                           for odd in ((-2.0, 46.25 - LIFT, 3.25), (-0.01, 46.74 - LIFT, 1.24))))]
    boxes = [([float(v) for v in c.o], [float(o) + float(d) for o, d in zip(c.o, c.s)]) for c in cubes]
    out = []
    for i, c in enumerate(cubes):
        if c.mat is hair and max(float(v) for v in c.s) <= 1.5:
            own = float(c.s[0]) * float(c.s[1]) * float(c.s[2])
            held = sum(shared(i, j) for j, other in enumerate(cubes) if j != i and other.mat is hair)
            if held < 0.3 * own:
                continue
        out.append(c)
    return out


def _head(front_fn=face, side_fn=profile, lens_fn=lens, frame_fn=frame):
    hair = pix(curl)
    m = [C(-4, 31, -4, 8, 9, 8, skin_art(side_fn, LIKENESS_PPU), front=skin_art(front_fn, LIKENESS_PPU), bottom=pix(_above(neck)),
           top=hair, back=skin_art(nape, LIKENESS_PPU), left=skin_art(side_fn, LIKENESS_PPU), right=skin_art(side_fn, LIKENESS_PPU))]
    spec = pix(frame_fn)
    # square 3D spectacles, pressed to the face, each frame one piece with its lens set inside
    t = 5 / 12                        # every size a whole number of texels, or skin shows through the edges
    for x0 in (-3.75, 0.5):
        m += [C(x0, 36.75, -4.4, 3.25, 0.5, 0.5, spec), C(x0, 34.55, -4.4, 3.25, 0.5, 0.5, spec),
              C(x0, 35.0, -4.39, t, 1.75, t, spec), C(x0 + 3.25 - t, 35.0, -4.39, t, 1.75, t, spec),
              C(x0 + 0.375, 35.0, -4.22, 2.5, 1.75, 0.25, pix(lens_fn, FACE_PPU))]
    m += [C(-0.5, 36.2, -4.38, 1.0, 0.5, t, spec),
          C(-4.25, 36.45, -4.37, 0.5, 0.5, 3.0, spec), C(3.75, 36.45, -4.37, 0.5, 0.5, 3.0, spec)]
    # the nose stands a little proud
    m.append(C(-0.6, 33.7, -4.35, 1.2, 1.3, 0.4, skin_art(front_fn, LIKENESS_PPU)))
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
    # a loose fringe tumbling over the forehead, uneven, higher over the scar
    for x, y, z, sz in ((-4.2, 39.15, -4.8, 1.2), (-2.4, 39.6, -4.7, 1.1), (-1.6, 38.85, -4.9, 1.2),
                        (-0.55, 38.45, -5.0, 1.15), (0.35, 38.85, -4.8, 1.35), (1.55, 38.3, -4.9, 1.2),
                        (2.6, 38.75, -4.75, 1.5), (1.0, 39.5, -5.05, 1.2), (-1.0, 39.6, -5.1, 1.1),
                        (0.15, 37.95, -4.75, 0.7), (2.4, 37.85, -4.7, 0.65)):
        m.append(C(x, y, z, sz, sz, sz, hair))
    # curls framing the face, down past the temples
    for x, y, z, s in ((4.0, 37.7, -3.2, 1.5), (4.0, 38.9, -3.9, 1.45),
                       (2.5, 39.6, -4.7, 1.4), (0.7, 39.9, -4.8, 1.3)):
        m += [C(x, y, z, s, s, s, hair), C(-x - s, y, z, s, s, s, hair)]
    m = _no_strays(_ease_behind_ears(m, hair), hair)
    for c in m[1:]:                          # one straight line along the nape: no curl hanging under it
        (x, y, z), (w, h, d) = c.o, c.s
        if c.mat is hair and y < 32.9 and z + d > 3.0 and abs(x + w / 2) < 3.0:
            c.o = (x, 32.9, z)
    # ... then feathered into a rough triangle: columns of curls overlapping side by side, longest in the
    # middle of the nape and climbing toward each side
    t = 1 / 12
    for i, (x, low) in enumerate(((-4.35, 397), (-3.45, 391), (-2.55, 386), (-1.6, 381), (-0.65, 377),
                                  (0.3, 379), (1.25, 384), (2.2, 389), (3.1, 395))):
        low, z = low * t, 3.3 + (i * 5 % 9) * 0.07
        m.append(C(x, low, z, 15 * t, 15 * t, 15 * t, hair))
        m.append(C(x + t, low + 9 * t, z - 0.3 + (i % 2) * 0.13, 14 * t, max(8 * t, 33.4 - low - 9 * t),
                   17 * t, hair))
    # a few strays dropping out of the point, unevenly, each still buried in the row above
    for x, low, z, sz in ((-3.25, 385, 3.56, 11), (-1.95, 378, 3.9, 10), (0.7, 373, 3.61, 12),
                          (2.5, 381, 3.98, 11), (-4.15, 392, 3.46, 9)):
        m.append(C(x, low * t, z, sz * t, sz * t, sz * t, hair))
    m = _taper_nape(m, hair)
    m += [C(x, 34.1, -0.55, 0.7, 2.4, 1.45, pix(ear, FACE_PPU)) for x in (-4.6, 3.9)]
    return P('head', (0, 31, 0), m)


def _gauntlet_cubes(parts):
    for p in parts:
        yield from (c for c in p.cubes if c.mat['kind'] == 'item')
        yield from _gauntlet_cubes(p.children)


def _lower(part):
    """Set the head down on the shoulders."""
    part.pivot = (part.pivot[0], part.pivot[1] - DROP, part.pivot[2])
    for c in part.cubes:
        c.o = (c.o[0], c.o[1] - DROP, c.o[2])
        c.mat['drop'] = DROP
    for child in part.children:
        _lower(child)


def skin_art(fn, ppu):
    out = pix(_above(fn), ppu)
    out['exact'] = True
    return out


def quest():
    tunic, black = pix(_above(suit)), pix(_above(strap))
    chest = pix(_above(suit_front), PPU * 2)
    body = [C(-10, 22, -5, 20, 8, 10, tunic, inflate=0.2, front=chest),
            C(-7.5, 17, -4, 15, 5, 8, tunic, front=chest), C(-6.1, 13.05, -3.62, 12.2, 3.95, 7.24, pix(_above(lower_suit)), front=pix(_above(lower_front), PPU * 2))]
    # belt, with a pouch and a blue stone at each hip, front and back
    body.append(C(-6.35, 14.9, -3.95, 12.7, 2.3, 7.9, pix(_above(belt))))
    for x in (-6.7, 4.3):
        for z, depth in ((-4.55, 0.9), (3.65, 0.9)):
            body.append(C(x, 14.3, z, 2.4, 3.5, depth, pix(_above(belt))))
        body += [C(x + 0.6, 15.6, -4.85, 1.2, 1.5, 0.35, pix(gem)),
                 C(x + 0.6, 15.6, 4.5, 1.2, 1.5, 0.35, pix(gem))]

    arms = []
    for side, sx in (('right', -1), ('left', 1)):
        def at(x, w):
            return x if sx > 0 else -x - w
        up = [C(at(9.5, 8), 23, -4.5, 8, 8, 9, pix(_above(sleeve)), inflate=0.4),
              C(at(10.1, 6.8), 18, -3.4, 6.8, 6, 6.8, pix(_above(sleeve))),
              C(at(9.0, 9), 23.3, -5.1, 9, 1.8, 10.2, black),                 # the black armband
        ]
        digits = []
        if sx < 0:
            low, digits = quest_gauntlet(-13.5)
        else:
            low = [C(at(10, 7), 12, -3.5, 7, 7, 7, pix(_above(sleeve))),
                   C(at(9.75, 7.5), 12.0, -3.75, 7.5, 1.1, 7.5, black),
                   C(at(10.5, 6), 7, -3, 6, 5, 6, pix(_above(hand_skin))),
                   C(at(9.6, 1.2), 9.2, -2.6, 1.2, 2.6, 2.0, pix(_above(hand_skin)))]     # thumb
        arms.append(P(f'{side}_arm', (sx * 11, 28, 0), up, [P(f'{side}_forearm', (sx * 13.5, 19, 0), low, digits)]))

    parts = [P('body', (0, 13, 0), body, [_head()] + arms)]
    _raise(parts[0])
    _lower(next(c for c in parts[0].children if c.name == 'head'))
    legs = pix(pants)
    for side, sx in (('right', -1), ('left', 1)):
        def at(x, w):
            return x if sx > 0 else -x - w
        thigh = [C(at(0.3, 7), 8.5, -3.5, 7, 9.5, 7, legs)]
        shin = [C(at(1, 6), 2, -3, 6, 7.5, 6, legs),
                # tall boots: trousers tucked into a shaft that climbs the shin, strapped and cuffed
                C(at(0.6, 7), 0.9, -4.5, 7, 2.6, 8, plate(BOOT, 2.1)),               # foot
                C(at(0.65, 6.9), 3.5, -3.55, 6.9, 3.9, 7.1, plate(BOOT, 2.1)),       # shaft
                C(at(0.4, 7.4), 7.4, -3.85, 7.4, 1.2, 7.7, plate(BOOT, 3.2)),        # turned-over cuff
                C(at(0.52, 7.16), 4.25, -3.7, 7.16, 0.65, 7.4, plate(BOOTSTRAP, 2.2)),    # straps
                C(at(0.52, 7.16), 5.8, -3.7, 7.16, 0.65, 7.4, plate(BOOTSTRAP, 2.2)),
                C(at(0.45, 7.3), 0, -4.7, 7.3, 0.95, 8.4, plate(SOLE, 2.3)),         # sole
                C(at(0.9, 6.4), 0.95, -4.85, 6.4, 1.3, 0.45, plate(BOOT, 3.0))]      # toe cap
        parts.append(P(f'{side}_leg', (sx * 3.5, 13 + LIFT, 0), thigh, [P(f'{side}_shin', (sx * 4, 9.5, 0), shin)]))
    weapon = {id(c): (c.o, c.s) for c in _gauntlet_cubes(parts)}
    for d in parts[0].children[1].children[0].children:
        if d.name == 'thumb':
            for c in d.cubes:
                c.o = (c.o[0], float(c.o[1]) + 0.04, c.o[2])
    weapon = {id(c): (c.o, c.s) for c in _gauntlet_cubes(parts)}
    _separate(parts)
    for c in _gauntlet_cubes(parts):                             # its boxes keep the weapon's exact sizes
        c.o, c.s = weapon[id(c)]
    _neighbours(parts)
    return parts
