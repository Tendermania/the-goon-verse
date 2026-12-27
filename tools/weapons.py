"""Real 3D item models for every weapon, built from boxes standing upright (grip at the bottom).

Display transforms turn them into the usual diagonal held / inventory pose."""
import json
import os
import zlib
import numpy as np
from PIL import Image

S = 3  # texels per model unit
ATLAS = 128
FRAMES = 8  # energy textures are animated
TAU = 2 * np.pi


def hexc(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


class Model:
    first_person = 0.68
    interpolate = True
    hands = {}

    def __init__(self):
        self.els = []

    def box(self, x, y, z, w, h, d, mat, rot=None, glow=False):
        """x/z are offsets of the box centre from the weapon's axis; y is its bottom."""
        self.els.append(dict(lo=(8 + x - w / 2, y, 8 + z - d / 2), hi=(8 + x + w / 2, y + h, 8 + z + d / 2),
                             mat=mat, rot=rot, glow=glow))
        return self

    def orb(self, x, y, size, colour, z=0, depth=None):
        return self.box(x, y - size / 2, z, size, size, depth or size, M(colour, 'glow'), glow=True)

    def halo(self, x, y, z, w, h, d, colour):
        self.els.append(dict(lo=(8 + x - w / 2, y, 8 + z - d / 2), hi=(8 + x + w / 2, y + h, 8 + z + d / 2),
                             mat=(colour, 'halo'), rot=None, glow=True))
        return self

    def arc(self, x, y, side, phase, colour='d8ffe8'):
        """A little zig-zag of lightning leaping off a blade edge."""
        points = ((0.0, 0.0), (1.1, 0.7), (0.5, 1.5), (1.7, 2.3))
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            for i in range(4):
                dx, dy = ax + (bx - ax) * i / 4, ay + (by - ay) * i / 4
                cx = 8 + x + side * dx
                self.els.append(dict(lo=(cx - 0.2, y + dy, 7.78), hi=(cx + 0.2, y + dy + 0.4, 8.22),
                                     mat=(colour, 'arc%d' % phase), rot=None, glow=True))
        return self

    def flame(self, x, y, z, w, h, d, colour):
        """Like a halo, but dense and dark."""
        self.halo(x, y, z, w, h, d, colour)
        self.els[-1]['mat'] = (colour, 'flame')
        return self

    def shells(self, pad=0.55):
        """Give every sizeable glowing box its own soft shell of light (drawn last, so it blends)."""
        out = []
        for e in self.els:
            size = [e['hi'][i] - e['lo'][i] for i in range(3)]
            if e['mat'][1] == 'glow' and size[0] * size[1] * size[2] > 1.6:
                out.append(dict(lo=tuple(v - pad for v in e['lo']), hi=tuple(v + pad for v in e['hi']),
                                mat=(e['mat'][0], 'halo'), rot=e['rot'], glow=True))
        self.els += out
        return self

    def tilt(self, x, y, w, h, d, mat, angle, axis='z', glow=False, z=0, pivot=None):
        px, py = pivot if pivot else (x, y + h / 2)
        return self.box(x, y, z, w, h, d, mat, rot=(axis, angle, (8 + px, py, 8 + z)), glow=glow)


def M(colour, style='metal'):
    return (colour, style)


def waves(p, ph, k):
    """Looping 3D turbulence in -1..1, sampled in model space so it flows across neighbouring boxes."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    x2 = x + 0.9 * np.sin(y * 0.8 * k + ph) + 0.4 * np.sin(z * 1.7 * k - ph)
    y2 = y + 0.9 * np.sin(x * 0.9 * k - ph) + 0.5 * np.sin(z * 1.3 * k + ph)
    return (np.sin(y2 * 1.25 * k + x2 * 0.55 * k - ph) + np.sin(x2 * 1.5 * k - y2 * 0.7 * k + z * k + 2 * ph)
            + np.sin((y2 + z) * 2.3 * k - x2 * 1.1 * k - 2 * ph)) / 3


def plasma(c, p, ph, edge):
    """Smooth blazing light with a slow shimmer: no veins or bands, for things made of nothing but energy."""
    swell = waves(p, ph, 0.45)
    hot = c + (255 - c) * 0.85
    lift = np.clip(0.3 * swell + 0.34 * (1 - edge) + np.clip(waves(p, -ph, 1.6) - 0.62, 0, 1) * 1.6, 0, 1)
    return c + (hot - c) * lift[..., None]


def bolt(y, seed, step, reach):
    """A jagged line: sideways offset at height y, with a kink every `step` units."""
    knots = np.random.default_rng(seed).uniform(-reach, reach, 64)
    return np.interp(y / step + 16, np.arange(64), knots)


def electric(c, p, frame):
    """Bare lightning, clear everywhere else: a thick main bolt with thinner forks, coming to a point."""
    x, y, z = p[..., 0] - 8, p[..., 1], p[..., 2]
    u = x + (z - 8) * 0.7  # so the narrow sides carry the current too
    taper = np.clip((30.8 - y) / 9.0, 0.04, 1.0)
    hot = c + (255 - c) * 0.82
    rgb = np.zeros(p.shape[:2] + (3,), np.float32) + c
    alpha = np.zeros(p.shape[:2], np.float32)
    for k, (step, reach, width) in enumerate(((2.2, 1.2, 0.8), (1.6, 3.0, 0.3), (1.1, 2.4, 0.24))):
        d = np.abs(u - bolt(y, 91 * frame + k + 1, step, reach) * taper)
        wide = width * (0.45 + 0.55 * taper)
        glow_ = np.clip(1 - d / (wide * 2.6), 0, 1)
        core = np.clip(1.7 - d / wide, 0, 1)
        rgb = rgb + (hot - rgb) * np.clip(1.15 - d / wide, 0, 1)[..., None]  # white only at the very heart
        alpha = np.maximum(alpha, np.maximum(glow_ * 185, core * 255))
    # the point: forks splitting upward off the main bolt, so it crackles out instead of just stopping
    tip_rng = np.random.default_rng(700 + frame)
    for i, (sy, ex, ey) in enumerate(((27.0, -2.5, 30.2), (27.8, 2.4, 30.8), (28.6, -1.7, 31.7),
                                       (29.2, 1.3, 31.9), (29.6, -0.3, 31.9))):
        knots_y = np.linspace(sy, ey, 5) + np.r_[0, tip_rng.uniform(-0.3, 0.3, 3), 0]
        knots_x = np.linspace(0, ex, 5) + np.r_[0, tip_rng.uniform(-0.8, 0.8, 3), 0]
        d = np.full(y.shape, 99.0)
        along = np.zeros(y.shape)
        for k in range(4):
            ax, ay, bx, by = knots_x[k], knots_y[k], knots_x[k + 1], knots_y[k + 1]
            t = np.clip(((u - ax) * (bx - ax) + (y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
            dk = np.hypot(u - ax - t * (bx - ax), y - ay - t * (by - ay))
            along = np.where(dk < d, (k + t) / 4, along)
            d = np.minimum(d, dk)
        wide = 0.34 * (1 - 0.6 * along)  # thinning to a needle
        glow_ = np.clip(1 - d / (wide * 2.6), 0, 1)
        core = np.clip(1.7 - d / wide, 0, 1)
        rgb = rgb + (hot - rgb) * np.clip(1.15 - d / wide, 0, 1)[..., None]
        alpha = np.maximum(alpha, np.maximum(glow_ * 185, core * 255))
    return rgb, np.where(y < 31.95, alpha, 0)


def energy(c, p, ph, edge, halo=False):
    """Plasma: a deep body, rolling bright cells and white-hot filaments that crawl every frame."""
    v = waves(p, ph, 1.0)
    fine = waves(p, -ph, 2.3)
    filament = np.clip(1 - np.abs(v) * 4.2, 0, 1)[..., None]
    spark = np.clip((fine - 0.72) * 5, 0, 1)[..., None]
    hot = c + (255 - c) * 0.82
    if halo:  # a soft, ragged shell of light around the solid core
        wisp = np.clip(waves(p, ph, 0.9) * 0.9 + fine * 0.5 + 0.2, 0, 1)
        rgb = c + (hot - c) * filament * 0.7
        return rgb, 14 + 96 * wisp * (1 - 0.45 * edge)
    deep = c * np.array([0.5, 0.36, 0.55], np.float32)
    t = np.clip(v * 0.9 + 0.55, 0, 1)[..., None]
    rgb = deep + (c - deep) * t
    rgb = rgb + (hot - rgb) * np.maximum(filament * 0.85, spark)
    rgb = rgb + (hot - rgb) * np.clip(1 - edge * 1.7, 0, 1)[..., None] * 0.28  # hot heart
    return rgb, None


def cells(p, size):
    """3D Voronoi: (distance to the nearest seed, gap to the second, a random number per cell)."""
    q = p / size
    base = np.floor(q)
    d1 = np.full(q.shape[:-1], 9.0)
    d2 = d1.copy()
    pick = d1.copy()
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                n = base + (dx, dy, dz)
                h = np.modf(np.abs(np.sin(n @ np.array([[127.1, 269.5, 113.5], [311.7, 183.3, 271.9],
                                                          [74.7, 246.1, 124.6]])) * 43758.5453))[0]
                d = np.linalg.norm(q - (n + h), axis=-1)
                near = d < d1
                d2 = np.where(near, d1, np.minimum(d2, d))
                pick = np.where(near, h[..., 0], pick)
                d1 = np.where(near, d, d1)
    return d1, d2 - d1, pick


def positional(mat, p, rng):
    """Materials drawn from model-space position: handles and pick heads, with no seams between boxes."""
    colour, style = mat
    c = hexc(colour)
    h, w = p.shape[:2]
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    grain = (rng.random((h, w)) - 0.5) * 14
    if style == 'grip':  # leather straps wound round the handle, each lit on top and stitched
        t = np.mod(y * 0.62 + (x + z) * 0.34, 1.0)
        k = np.where(t < 0.14, 0.42, np.where(t < 0.34, 1.5, np.where(t < 0.72, 1.04, 0.74)))
        k = np.where((np.abs(t - 0.52) < 0.09) & (np.mod((x - z) * 2.2, 2) < 0.8), 1.55, k)
        a = c * k[..., None]
    elif style == 'sleek':  # polished crystal: one colour, a soft sheen and the odd glint
        sheen = 0.96 + 0.09 * np.sin(y * 0.42 + x * 0.7)
        glint = np.clip(1 - np.abs(np.mod(y + x * 1.3, 7.0) - 3.5) * 2.4, 0, 1) * 0.3
        a = c * sheen[..., None]
        a = a + (255 - a) * glint[..., None]
        grain *= 0.3
    elif style == 'shaft':  # polished wood: long grain and the odd knot
        g = np.sin((x * 3.1 + z * 2.3) * 1.9 + np.sin(y * 0.55) * 2.4) + 0.5 * np.sin(y * 1.7 + x * 5)
        _, _, pick = cells(p * (1, 0.35, 1), 1.3)
        a = c * (1 + 0.17 * g + (pick - 0.5) * 0.24)[..., None]
    else:  # 'facet' cut crystal plates or 'rock' hewn stone
        d1, gap, pick = cells(p * ((1, 0.55, 1) if style == 'facet' else 1), 2.7 if style == 'facet' else 2.0)
        tone = 0.72 + pick * 0.62 if style == 'facet' else 0.8 + pick * 0.42
        a = c * (tone + np.clip(0.55 - d1, 0, 1) * 0.55)[..., None]
        a = np.where((gap < 0.09)[..., None], c * (0.4 if style == 'facet' else 0.6), a)
        lit = (gap >= 0.09) & (gap < 0.2)
        a = np.where(lit[..., None], a + (255 - a) * (0.34 if style == 'facet' else 0.16), a)
        if style == 'facet':  # fine traces running inside the plates
            trace = ((np.abs(np.mod(x + z * 0.5, 3.1) - 1.5) < 0.18) & (pick > 0.5)) | \
                    ((np.abs(np.mod(y, 3.7) - 1.8) < 0.18) & (pick < 0.3))
            a = np.where(trace[..., None], c + (255 - c) * 0.66, a)
        else:
            a = np.where((np.sin(x * 4.1 + y * 2.9) * np.sin(y * 3.7 - z * 5.3) > 0.62)[..., None], a * 0.68, a)
    return a + grain[..., None]


POSITIONAL = {'grip', 'shaft', 'facet', 'rock', 'sleek'}
ALIASES = {'wrap': 'grip', 'wood': 'shaft', 'circuit': 'facet'}


def paint(mat, w, h, rng):
    colour, style = mat
    c = hexc(colour)
    a = np.zeros((h, w, 3), np.float32) + c
    yy, xx = np.mgrid[0:h, 0:w]
    a += (rng.random((h, w, 1)) - 0.5) * (18 if style in ('wood', 'leather', 'stone') else 9)
    if style == 'wrap':
        a[((xx + yy) % 4) < 2] *= 0.68
    elif style == 'wood':
        a[:, ::3] *= 0.8
    elif style == 'stone':
        a[rng.random((h, w)) < 0.12] *= 0.66
    elif style == 'circuit':
        a[(xx % 5 == 2) | ((yy % 7 == 3) & (xx % 5 < 3))] = (190, 255, 220)
    elif style == 'crystal':
        a[((xx * 2 + yy) % 9) < 2] += 62
    elif style == 'chitin':
        a[yy % 5 == 4] *= 0.55
        a[yy % 5 == 0] *= 1.28
    elif style == 'tweed':
        a += (rng.random((h, w, 1)) - 0.5) * 34
        a[(xx + yy) % 6 == 0] *= 0.82
        a[(xx - yy) % 9 == 0] += 14
    elif style == 'stripes':
        a[(yy // 4) % 2 == 1] = hexc('1f5a34')
        a += (rng.random((h, w, 1)) - 0.5) * 26
    elif style == 'cloth':
        a[:, (xx[0] % 5 == 2)] *= 0.9
    elif style == 'metal':
        a *= (1.12 - 0.26 * xx / max(1, w - 1))[..., None]
        a[((xx + yy) % 11) == 3] += 40
    if style != 'glow':
        a *= np.linspace(1.08, 0.86, h)[:, None, None]
        if w > 2 and h > 2:  # bevel: lit top and left edges, shaded bottom and right
            a[0] += 48
            a[:, 0] += 26
            a[-1] *= 0.62
            a[:, -1] *= 0.74
    if style != 'glow':
        detail(a, style, c, rng)
        a = depth(a, style)
    out = np.zeros((h, w, 4), np.uint8)
    out[..., :3] = np.clip(a, 0, 255)
    out[..., 3] = 255
    return out


def line(a, x, y, dx, dy, n, k):
    """A short stroke: k > 1 catches the light, k < 1 is a groove."""
    h, w = a.shape[:2]
    for _ in range(n):
        if 0 <= x < w and 0 <= y < h:
            a[y, x] = a[y, x] * k if k < 1 else a[y, x] + (255 - a[y, x]) * (k - 1)
        x, y = x + dx, y + dy


def detail(a, style, c, rng):
    """Wear and ornament: scratches, nicks, rivets, cracks, veins, stitches."""
    h, w = a.shape[:2]
    if w < 5 or h < 5:
        return
    area = w * h
    for _ in range(area // 260):  # scratches: a dark cut with a lit lip under it
        x, y, n = int(rng.integers(0, w)), int(rng.integers(0, h)), int(rng.integers(2, 6))
        line(a, x, y, 1, -1, n, 0.68)
        line(a, x, y + 1, 1, -1, n, 1.35)
    for _ in range(area // 60):  # nicks along the edges
        x = int(rng.integers(0, w))
        a[0 if rng.random() < 0.5 else h - 1, x] *= 0.6
    if style in ('stone', 'chitin'):
        for _ in range(max(1, area // 260)):
            x, y = int(rng.integers(0, w)), int(rng.integers(0, h))
            for _ in range(int(rng.integers(4, 10))):
                line(a, x, y, 0, 0, 1, 0.5)
                line(a, x + 1, y, 0, 0, 1, 1.3)
                x, y = x + int(rng.integers(-1, 2)), y + 1
    if style in ('metal', 'stone') and w >= 9 and h >= 9:
        for x, y in ((2, 2), (w - 4, 2), (2, h - 4), (w - 4, h - 4)):  # rivets
            a[y:y + 2, x:x + 2] = np.clip(c * 1.5 + 40, 0, 255)
            a[y + 2, x:x + 2] *= 0.45
    if style in ('metal', 'crystal') and w >= 12 and h >= 12:  # an engraved inner frame
        for y in (4, h - 5):
            a[y, 4:w - 4] *= 0.66
            a[y + 1, 4:w - 4] += 45
        for x in (4, w - 5):
            a[4:h - 4, x] *= 0.66
    if style in ('cloth', 'tweed', 'leather', 'wrap') and w >= 8 and h >= 8:  # stitching
        for x in range(2, w - 2, 4):
            a[2, x:x + 2] += 52
            a[h - 3, x:x + 2] += 52


def depth(a, style):
    """Layered forging: a sunken panel inside a lit rim, dark edges, and cool shadows against warm highlights."""
    h, w = a.shape[:2]
    soft = style in ('cloth', 'tweed', 'stripes', 'wrap', 'leather')
    if w >= 10 and h >= 10:
        m = max(2, min(w, h) // 6)
        if not soft:
            inner = a[m:h - m, m:w - m]
            inner *= np.linspace(0.62, 1.18, inner.shape[0])[:, None, None]
            a[m - 1, m - 1:w - m + 1] *= 0.42
            a[m - 1:h - m + 1, m - 1] *= 0.5
            a[h - m, m - 1:w - m + 1] += 62
            a[m - 1:h - m + 1, w - m] += 34
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
        a *= (0.74 + 0.26 * np.clip(edge / m, 0, 1))[..., None] if soft else 1
        dome = 1 - ((xx / (w - 1) - 0.36) ** 2 + (yy / (h - 1) - 0.3) ** 2)
        a *= (0.72 + 0.4 * np.clip(dome, 0, 1))[..., None]
        a[0] = a[0] * 0.5 + 128 * 0.5 + a[0] * 0.2
    # ramp: push contrast, tint shadows violet and highlights warm
    lum = (a @ np.array([0.3, 0.55, 0.15], np.float32))[..., None] / 255
    a = (a - 118) * 1.16 + 114
    shadow = np.clip(0.45 - lum, 0, 0.45) / 0.45
    light = np.clip(lum - 0.55, 0, 0.45) / 0.45
    a += shadow * (np.array([30, 8, 52], np.float32) - a) * 0.34
    a += light * (np.array([255, 240, 205], np.float32) - a) * 0.28
    return a


def face_quad(e, face):
    """Top-left, top-right and bottom-left corners of a face, in the order its texture is read."""
    (x0, y0, z0), (x1, y1, z1) = e['lo'], e['hi']
    pts = {'south': [(x0, y1, z1), (x1, y1, z1), (x0, y0, z1)], 'north': [(x1, y1, z0), (x0, y1, z0), (x1, y0, z0)],
           'east': [(x1, y1, z1), (x1, y1, z0), (x1, y0, z1)], 'west': [(x0, y1, z0), (x0, y1, z1), (x0, y0, z0)],
           'up': [(x0, y1, z0), (x1, y1, z0), (x0, y1, z1)], 'down': [(x0, y0, z1), (x1, y0, z1), (x0, y0, z0)]}[face]
    p = np.array(pts, float)
    if e['rot']:
        axis, angle, origin = e['rot']
        p = (p - origin) @ rot(axis, angle).T + origin
    return p


def faces_of(lo, hi):
    w, h, d = (hi[i] - lo[i] for i in range(3))
    return {'north': (w, h), 'south': (w, h), 'east': (d, h), 'west': (d, h), 'up': (w, d), 'down': (w, d)}


def build_atlas(model, name):
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    tiles = []
    for i, e in enumerate(model.els):
        for face, (w, h) in faces_of(e['lo'], e['hi']).items():
            tiles.append((i, face, max(1, int(round(w * S))), max(1, int(round(h * S)))))
    size = ATLAS
    while True:
        x = y = row = 0
        pos = {}
        for i, face, w, h in sorted(tiles, key=lambda t: -t[3]):
            if x + w > size:
                x, y, row = 0, y + row, 0
            pos[i, face] = (x, y, w, h)
            x += w
            row = max(row, h)
        if y + row <= size:
            break
        size *= 2
    atlas = np.zeros((size * FRAMES, size, 4), np.uint8)
    for (i, face), (x, y, w, h) in pos.items():
        e = model.els[i]
        colour, style = e['mat']
        style = ALIASES.get(style, style)
        tl, tr, bl = face_quad(e, face)
        u = ((np.arange(w) + 0.5) / w)[None, :, None]
        v = ((np.arange(h) + 0.5) / h)[:, None, None]
        p = tl + (tr - tl) * u + (bl - tl) * v
        edge = np.maximum(np.abs(u[..., 0] * 2 - 1), np.abs(v[..., 0] * 2 - 1))
        if style in ('glow', 'halo', 'plasma', 'flame'):
            for f in range(FRAMES):
                ph = TAU * f / FRAMES
                rgb, alpha = (plasma(hexc(colour), p, ph, edge), None) if style == 'plasma' else \
                    energy(hexc(colour), p, ph, edge, style in ('halo', 'flame'))
                if style == 'flame':
                    rgb, alpha = np.zeros_like(rgb) + hexc(colour), alpha * 2.1
                tile = atlas[f * size + y:f * size + y + h, x:x + w]
                tile[..., :3] = np.clip(rgb, 0, 255)
                tile[..., 3] = 255 if alpha is None else np.clip(alpha, 0, 255)
            continue
        if style == 'electric' or style.startswith('arc'):
            for f in range(FRAMES):
                tile = atlas[f * size + y:f * size + y + h, x:x + w]
                if style == 'electric':
                    rgb, alpha = electric(hexc(colour), p, f)
                    tile[..., :3] = np.clip(rgb, 0, 255)
                    tile[..., 3] = np.clip(alpha, 0, 255)
                else:  # a stray arc: only there on some frames
                    tile[..., :3] = hexc(colour)
                    tile[..., 3] = 255 if (f + int(style[3:])) % 4 < 2 else 0
            continue
        if style in POSITIONAL:
            tile = np.zeros((h, w, 4), np.uint8)
            tile[..., :3] = np.clip(positional((colour, style), p, rng), 0, 255)
            tile[..., 3] = 255
        else:
            tile = paint((colour, style), w, h, rng)
        for f in range(FRAMES):
            atlas[f * size + y:f * size + y + h, x:x + w] = tile
    return Image.fromarray(atlas, 'RGBA'), pos


# ------------------------------------------------------------------ display
def rot(axis, deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    if axis == 'x':
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == 'y':
        return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def euler(r):
    return rot('x', r[0]) @ rot('y', r[1]) @ rot('z', r[2])


def corners(e):
    lo, hi = e['lo'], e['hi']
    pts = np.array([(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])], float)
    if e['rot']:
        axis, angle, origin = e['rot']
        pts = (pts - origin) @ rot(axis, angle).T + origin
    return pts


GUI_ROT = (12, -28, -45)


def entry_for(rotation, translation, scale):
    return {'rotation': list(rotation), 'translation': translation, 'scale': [round(scale, 3)] * 3}


def display(model):
    pts = np.concatenate([corners(e) for e in model.els]) - 8

    def fit(rotation, room):
        p = pts @ euler(rotation).T
        lo, hi = p.min(0), p.max(0)
        k = min(1.0, room / max(hi[0] - lo[0], hi[1] - lo[1]))
        mid = (lo + hi) / 2 * k
        return k, [round(float(-mid[0]), 2), round(float(-mid[1]), 2), 0]

    def entry(rotation, translation, scale):
        return {'rotation': list(rotation), 'translation': translation, 'scale': [round(scale, 3)] * 3}

    gk, gt = fit(GUI_ROT, 16.0)
    fk, ft = fit((0, 180, -45), 15.0)
    # vanilla's "handheld" pose for a diagonal sprite, with the model's own 45 degrees taken out
    out = {'gui': entry(GUI_ROT, gt, gk), 'fixed': entry((0, 180, -45), ft, fk),
            'ground': entry((0, 0, 0), [0, 2, 0], 0.45),
            'thirdperson_righthand': entry((0, -90, 10), [0, 4.0, 0.5], 0.85),
            'thirdperson_lefthand': entry((0, 90, -10), [0, 4.0, 0.5], 0.85),
            'firstperson_righthand': entry((0, -90, -20), [1.13, 3.2, 1.13], model.first_person),
            'firstperson_lefthand': entry((0, 90, 20), [1.13, 3.2, 1.13], model.first_person)}
    out.update(model.hands)
    return out


def write(model, name, assets):
    atlas, pos = build_atlas(model, name)
    size = atlas.width
    elements = []
    for i, e in enumerate(model.els):
        faces = {}
        for face in faces_of(e['lo'], e['hi']):
            x, y, w, h = pos[i, face]
            k = 16 / size
            faces[face] = {'texture': '#t', 'uv': [round(x * k, 4), round(y * k, 4), round((x + w) * k, 4),
                                                  round((y + h) * k, 4)]}
        el = {'from': [round(v, 3) for v in e['lo']], 'to': [round(v, 3) for v in e['hi']], 'faces': faces}
        if e['rot']:
            axis, angle, origin = e['rot']
            el['rotation'] = {'axis': axis, 'angle': angle, 'origin': [round(v, 3) for v in origin]}
        if e['glow']:
            el['shade'] = False
            for f in faces.values():
                f['forge_data'] = {'block_light': 15, 'sky_light': 15}
        elements.append(el)
    atlas.save(os.path.join(assets, 'textures/item', name + '.png'))
    with open(os.path.join(assets, 'textures/item', name + '.png.mcmeta'), 'w') as f:
        json.dump({'animation': {'frametime': 2, 'interpolate': model.interpolate}}, f)
    with open(os.path.join(assets, 'models/item', name + '.json'), 'w') as f:
        json.dump({'render_type': 'minecraft:translucent', 'gui_light': 'front', 'textures': {'t': 'nicoverse:item/' + name, 'particle': 'nicoverse:item/' + name},
                   'elements': elements, 'display': display(model)}, f, separators=(',', ':'))


# ------------------------------------------------------------------ the weapons
def pixel_sword():
    m = Model()
    steel, gold, leather = M('b9c4d4'), M('d8a840'), M('5a3426', 'grip')
    neon = M('2fe08a', 'electric')
    m.interpolate = False  # lightning snaps, it does not fade
    for i, (x, y, side) in enumerate(((-3.9, 9.5, -1), (3.9, 14, 1), (-3.7, 19.5, -1), (2.8, 25, 1))):
        m.arc(x, y, side, i)
    # pommel: a steel cup holding a pink energy stone
    m.box(0, -1.5, 0, 2.4, 0.9, 2.4, steel).orb(0, -2.6, 2.2, 'ff48c8')
    m.box(-1.35, -2.8, 0, 0.6, 2.2, 1, steel).box(1.35, -2.8, 0, 0.6, 2.2, 1, steel)
    m.box(0, -0.6, 0, 1.6, 5.6, 1.6, leather)
    m.box(0, -0.5, 0, 2.1, 0.6, 2.1, gold).box(0, 4.4, 0, 2.1, 0.6, 2.1, gold)
    # crossguard: forged steel with gold trim and claws gripping the end stones
    m.box(0, 5, 0, 7.6, 1.8, 2.2, steel).box(0, 6.8, 0, 6.4, 0.5, 2.5, gold).box(0, 4.5, 0, 5, 0.5, 2.5, gold)
    for s in (-1, 1):
        m.box(s * 4.3, 5.2, 0, 1, 1.4, 2.6, gold).orb(s * 5.8, 5.9, 2.1, 'ff48c8')
        m.box(s * 5.7, 7.0, 0, 2.2, 0.6, 1.2, steel).box(s * 5.7, 4.2, 0, 2.2, 0.6, 1.2, steel)
    m.orb(0, 5.9, 1.6, 'ff48c8', depth=3.2)
    m.box(0, 7.3, 0, 7.2, 24.65, 0.8, neon, glow=True)  # the blade: lightning and nothing else
    return m


def dream_blade():
    m = Model()
    gold, violet, pale, wrap = M('e8c860'), M('7a58e8', 'crystal'), M('d8ccff', 'glow'), M('2c1e48', 'wrap')
    m.box(0, -2.6, 0, 2.4, 2, 2.4, gold).box(0, -0.6, 0, 1.5, 5.4, 1.5, wrap)
    m.box(0, 4.8, 0, 4, 2.4, 2.6, gold)
    for s in (-1, 1):  # crescent guard
        m.tilt(s * 3.4, 4.9, 3.4, 1.6, 1.8, gold, s * 22.5).box(s * 5.2, 6, 0, 1.2, 2.6, 1.2, gold)
        m.tilt(s * 2.4, 8, 1.6, 6, 0.8, violet, -s * 22.5, glow=True)
    m.box(0, 5.2, 0, 1.8, 1.8, 3.2, M('48e0e8', 'glow'), glow=True)
    m.box(0, 7.2, 0, 3, 13, 1, violet).box(0, 7.2, 0, 0.8, 14, 1.4, pale, glow=True)
    m.box(0, 20.2, 0, 4, 2, 0.9, violet).box(0, 22.2, 0, 2.4, 2, 0.9, violet).box(0, 24.2, 0, 1, 2, 0.9, pale, glow=True)
    return m


def joker_dagger():
    m = Model()
    steel, grip, orange, purple = M('c8d0dc'), M('147d68', 'wrap'), M('e86c18'), M('6a28b8')
    m.box(0, -1.8, 0, 2.2, 1.8, 2.2, orange).box(0, 0, 0, 1.5, 5, 1.5, grip)
    m.box(0, 5, 0, 6, 1.4, 2, purple).box(-3.2, 4, 0, 1.2, 2, 1.4, orange).box(3.2, 5.6, 0, 1.2, 2, 1.4, orange)
    m.box(0.2, 6.4, 0, 2.8, 9, 0.9, steel)
    for y in (8, 10.4, 12.8):
        m.tilt(1.8, y, 1, 1.8, 0.7, steel, -22.5)
    m.box(-0.2, 15.4, 0, 2, 2, 0.9, steel).box(-0.6, 17.4, 0, 1, 1.8, 0.9, steel)
    m.box(0, 8, 0, 0.6, 6, 1.2, M('50e060', 'glow'), glow=True)
    return m


def antenna_blade():
    m = Model()
    chitin, dark, tan, eye = M('9a4e20', 'chitin'), M('3a1a0a', 'chitin'), M('d8a060'), M('28d8ff', 'glow')
    m.box(0, -2.4, 0, 2.6, 2.4, 2.6, dark).box(0, 0, 0, 1.6, 5, 1.6, M('2a1208', 'wrap'))
    m.box(0, 5, 0, 5, 2.6, 2.8, chitin).box(0, 5.6, 0, 1.6, 1.4, 3.4, eye, glow=True)
    for s in (-1, 1):
        m.tilt(s * 3.4, 6, 1.6, 3.4, 1.4, tan, -s * 45)
        # the two antennae curling up beside the blade
        m.box(s * 3, 8, 0, 0.9, 6, 0.9, chitin).tilt(s * 3.8, 13.6, 0.9, 5, 0.9, tan, -s * 22.5)
        m.box(s * 4.8, 18.2, 0, 0.9, 5, 0.9, chitin).tilt(s * 3.9, 22.6, 0.9, 3.6, 0.9, tan, s * 45)
        m.box(s * 2.8, 25, 0, 1.5, 1.5, 1.5, eye, glow=True)
    m.box(0, 7.6, 0, 2.4, 14, 1, dark).box(0, 21.6, 0, 1.6, 2.4, 0.9, chitin).box(0, 24, 0, 0.8, 1.8, 0.8, tan)
    return m


def punchline_staff():
    m = Model()
    wood, gold, orange, red = M('5a3018', 'wood'), M('f2c030'), M('ff9828', 'glow'), M('d02030')
    m.box(0, -10, 0, 2, 1.8, 2, gold).box(0, -8.4, 0, 1.3, 27, 1.3, wood)
    m.box(0, -1, 0, 1.8, 6, 1.8, M('2a1a3a', 'wrap'))
    for y in (7, 14):
        m.box(0, y, 0, 2, 1, 2, gold)
    m.box(0, 18.4, 0, 4, 1.4, 2, gold)
    for s in (-1, 1):
        m.tilt(s * 2.8, 19.4, 1.3, 3.4, 1.6, gold, -s * 45).box(s * 3.8, 21.8, 0, 1.3, 3.6, 1.6, gold)
        m.tilt(s * 2.8, 24.4, 1.3, 3.4, 1.6, gold, s * 45)
        m.tilt(s * 2, 16.6, 3, 2, 1.2, red, s * 22.5)  # the bow tie
    m.box(0, 26.4, 0, 3.6, 1.3, 1.6, gold).box(0, 22, 0, 3.2, 3.2, 3.2, orange, glow=True)
    m.box(0, 21.4, 0, 2, 4.4, 2, M('ffe860', 'glow'), glow=True).box(0, 16.9, 0, 1.4, 1.6, 2, red)
    return m


def nightmare_claw():
    m = Model()
    leather, brass, steel = M('6a4a2c', 'leather'), M('b08840'), M('e8ecf4')
    m.box(0, -3, 0, 4.4, 3, 3.6, M('3a2818', 'wrap')).box(0, 0, 0, 5.4, 4.6, 4, leather)
    m.box(0, 4.6, 0, 7.2, 2.4, 3.2, leather)
    for y in (-0.4, 4.4):
        m.box(0, y, 0, 6, 0.8, 4.4, brass)
    # worn on the fist, not held: the blades run on from the knuckles and hook towards the back
    worn = entry_for((-90, 0, 0), [0, -1.3, -3.7], 0.85)
    ahead = entry_for((-55, 0, 0), [1.13, 3.2, 1.13], 0.62)
    m.hands = {'thirdperson_righthand': worn, 'thirdperson_lefthand': worn,
               'firstperson_righthand': ahead, 'firstperson_lefthand': ahead}
    for i, x in enumerate((-2.9, -1, 1, 2.9)):
        lift = (0, 1.4, 1.4, 0.2)[i]
        m.box(x, 7, 0, 1.4, 2, 1.8, brass).box(x, 9, 0, 1, 7 + lift, 1.2, steel)
        m.tilt(x, 16 + lift, 0.9, 5, 1, steel, -22.5, axis='x', pivot=(x, 16 + lift))
        m.tilt(x, 20.4 + lift, 0.5, 3, 0.6, M('f4f8ff'), -45, axis='x', z=-2.3, pivot=(x, 20.4 + lift))
    return m


def murphy_gauntlet():
    m = Model()
    stone, dark, gem, pale = M('8a8a96', 'stone'), M('34343f', 'stone'), M('48a0ff', 'glow'), M('d8f0ff', 'glow')
    m.box(0, -3, 0, 5.4, 5, 5.4, dark).box(0, 0.4, 0, 6.2, 1.2, 6.2, stone)
    m.box(0, 2, 0, 8, 7, 6, stone).box(0, 9, 0, 9, 1.4, 6.6, dark)
    for x in (-3.3, -1.1, 1.1, 3.3):
        m.box(x, 10.4, 0, 2, 4.4, 5, stone).box(x, 14.8, 0, 2, 1.6, 4.4, dark)
        m.box(x, 11.6, 0, 1, 1, 5.6, gem, glow=True)
    m.box(-5, 3, 0, 2.4, 3, 3.6, stone).tilt(-5.4, 6, 2, 3.6, 3, stone, 22.5)
    for z in (-3.2, 3.2):
        m.box(0, 3.4, z, 4.2, 4.2, 0.8, dark).box(0, 4.2, z * 1.12, 2.6, 2.6, 0.8, gem, glow=True)
        m.box(-0.5, 5.6, z * 1.2, 0.8, 0.8, 0.6, pale, glow=True)
    return m


def titan_hammer():
    m = Model()
    iron, dark, core, wrap = M('6a6c78', 'stone'), M('2e2e38'), M('ff5030', 'glow'), M('5a2018', 'wrap')
    m.box(0, -7, 0, 2.8, 2.4, 2.8, iron).box(0, -4.6, 0, 1.8, 22, 1.8, M('33241c', 'wood'))
    m.box(0, -1.6, 0, 2.3, 8, 2.3, wrap)
    m.box(0, 16, 0, 5, 9, 7, dark)
    for s in (-1, 1):
        m.box(s * 4.6, 15.4, 0, 4.4, 10.2, 8, iron).box(s * 7.4, 16.6, 0, 1.4, 7.8, 6.4, dark)
        m.box(s * 8.4, 18.4, 0, 0.8, 4.2, 3.2, core, glow=True)
    for z in (-3.7, 3.7):
        m.box(0, 18.2, z, 3.4, 4.6, 0.8, core, glow=True).box(0, 19.4, z * 1.12, 1.4, 2.2, 0.6, M('ffe0a0', 'glow'), glow=True)
    m.box(0, 25, 0, 3, 2.6, 3, iron).box(0, 27.6, 0, 1.4, 2.2, 1.4, core, glow=True)
    return m


def mix(colour, k):
    """Lighten (k > 0) or darken (k < 0) a hex colour."""
    c = hexc(colour)
    c = c + ((255 - c) * k if k > 0 else c * k)
    return ''.join('%02x' % int(v) for v in np.clip(c, 0, 255))


def pickaxe(head, edge, gem, style):
    """One continuous, mirrored arc built column by column, so no piece of the head ever floats."""
    def build():
        m = Model()
        body, rim, under = M(head, style), M(mix(head, 0.38), style), M(mix(head, -0.42), style)
        tip, metal_, dark = M(edge, style), M('9aa0ac'), M(mix(head, -0.55), 'rock')
        # handle: capped, banded, leather-wound
        m.box(0, -1.6, 0, 1.5, 20, 1.5, M('6a4428', 'shaft')).box(0, -0.4, 0, 2.0, 5.6, 2.0, M('4a2a2c', 'grip'))
        m.box(0, -2.8, 0, 2.3, 1.4, 2.3, metal_).orb(0, -3.3, 1.1, gem)
        for y in (-0.9, 5.2, 13.6):
            m.box(0, y, 0, 2.3, 0.7, 2.3, metal_)
        for side in (-1, 1):
            # three straight runs, each turned further than the last: a smooth, overlapping arc
            at_x, at_y = 0.0, 20.6
            for angle, length, tall, depth, last in ((0, 4.2, 4.2, 2.8, False), (22.5, 4.6, 3.4, 2.4, False),
                                                     (45, 4.4, 2.6, 2.0, False), (45, 2.6, 1.4, 1.4, True)):
                pivot = (at_x, at_y)
                x = at_x + side * (length / 2 - 0.15)
                turn = -side * angle

                def bar(dy, h, d, mat):
                    m.tilt(x, at_y + dy, length + 0.3, h, d, mat, turn, pivot=pivot) if angle else \
                        m.box(x, at_y + dy, 0, length + 0.3, h, d, mat)
                if last:
                    bar(-tall / 2, tall, depth, tip)
                else:
                    bar(-tall / 2, 0.7, depth * 0.8, under)
                    bar(-tall / 2 + 0.7, tall - 1.4, depth, body)
                    bar(tall / 2 - 0.7, 0.75, depth + 0.25, rim)
                at_x += side * length * np.cos(np.radians(angle))
                at_y -= length * np.sin(np.radians(angle))
        # the eye: a forged socket with a stone set in each face
        m.box(0, 17.2, 0, 3.8, 5.4, 3.4, dark).box(0, 16.6, 0, 2.8, 0.7, 3.0, metal_)
        m.box(0, 22.5, 0, 2.8, 0.7, 3.0, metal_).box(0, 23.1, 0, 1.4, 1.3, 1.6, rim)
        m.orb(0, 19.9, 2.2, gem, depth=4.2)
        return m
    return build


def bezier(points, t):
    a, b, c, d = (np.array(p, float) for p in points)
    u = 1 - t
    return a * u ** 3 + b * 3 * u * u * t + c * 3 * u * t * t + d * t ** 3


# the great crescent: its back and its cutting edge share one needle point far below the head
BLADE_BACK = ((1.0, 29.6), (-13, 33.4), (-23.5, 19), (-17.0, -2.0))
BLADE_EDGE = ((0.2, 23.4), (-10, 25.6), (-18.5, 16), (-17.0, -2.0))


def inside(poly, x, y):
    hit = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            hit = not hit
    return hit


def energy_scythe():
    """A towering crescent of violet light on a slender barbed staff, wreathed in dark red."""
    m = Model()
    m.first_person = 0.45
    white, rim, body, stem = 'f8e8ff', 'e49aff', 'b445ee', 'dcb0ff'

    def lit(x, y, w, h, d, colour, z=0):
        m.box(x, y, z, w, h, d, M(colour, 'plasma'), glow=True)
    # the staff, with pointed collars and a spiked butt
    lit(0, -10, 0.85, 37, 0.85, stem)
    m.halo(0, -10, 0, 2.2, 37, 1.6, body)
    for y in (-8, 3, 19):
        lit(0, y, 1.7, 0.8, 1.2, white)
        lit(0, y + 0.8, 1.2, 0.8, 1.0, rim)
    for i in range(4):
        lit(0, -10.8 - i * 0.8, 1.5 - i * 0.38, 0.8, 1.0 - i * 0.2, white if i > 1 else rim)
    # the head: a slim socket and a horn running on past it
    lit(0.2, 24.2, 2.2, 5.0, 1.4, rim)
    for i in range(5):
        lit(1.4 + i * 0.95, 27.6 + i * 0.6, 1.2, 1.8 - i * 0.33, 0.8 - i * 0.1, white if i > 2 else rim)
    back = [tuple(bezier(BLADE_BACK, t / 40)) for t in range(41)]
    edge = [tuple(bezier(BLADE_EDGE, t / 40)) for t in range(41)]
    poly = back + edge[::-1][1:]
    cell = 0.7
    cells_ = set()
    for gx in range(-36, 4):
        for gy in range(-5, 46):
            if inside(poly, (gx + 0.5) * cell, (gy + 0.5) * cell):
                cells_.add((gx, gy))
    for t in range(61):  # keep the needle point unbroken where it is thinner than a cell
        for curve in (BLADE_BACK, BLADE_EDGE):
            x, y = bezier(curve, t / 60)
            if y < 12:
                cells_.add((int(np.floor(x / cell)), int(np.floor(y / cell))))

    def depth_of(c):
        for ring in (1, 2):
            if any((c[0] + dx, c[1] + dy) not in cells_ for dx in (-ring, 0, ring) for dy in (-ring, 0, ring)):
                return ring
        return 3
    looks = {1: (white, 0.45), 2: (rim, 0.65), 3: (body, 0.85)}
    for gy in sorted({c[1] for c in cells_}):
        row = sorted(c[0] for c in cells_ if c[1] == gy)
        start = prev = row[0]
        kind = depth_of((start, gy))
        for gx in row[1:] + [None]:
            next_kind = depth_of((gx, gy)) if gx is not None else None
            if gx is None or gx != prev + 1 or next_kind != kind:
                colour, d = looks[kind]
                lit((start + prev + 1) / 2 * cell, gy * cell, (prev - start + 1) * cell, cell, d, colour)
                start, kind = gx, next_kind
            prev = gx
    # violet glow hugging the blade, and torn crimson flame trailing off its back
    for i in range(14):
        t = (i + 0.5) / 15
        a, b = bezier(BLADE_BACK, t), bezier(BLADE_EDGE, t)
        mid, wide = (a + b) / 2, np.linalg.norm(a - b)
        m.halo(mid[0], mid[1] - 1.4, 0, min(wide + 1.0, 8), 2.8, 1.5, body)
        out = (a - mid) / max(0.1, np.linalg.norm(a - mid))
        size = (2.8, 1.6, 2.2)[i % 3]
        at = a + out * (size * 0.55)
        x, y = float(np.clip(at[0], -23, 23)), float(min(at[1], 30.4))
        m.flame(x, y - size / 2, 0.01 * i, size, size * 0.6, 0.8, '8c0830')
        tip = a + out * (size * 1.25)
        m.flame(float(np.clip(tip[0], -23, 23)), float(min(tip[1], 31.0)), 0, size * 0.4, size * 0.4, 0.6, 'b00c3c')
    return m


WEAPONS = {'pixel_sword': pixel_sword, 'dream_blade': dream_blade, 'joker_dagger': joker_dagger,
           'antenna_blade': antenna_blade, 'punchline_staff': punchline_staff, 'nightmare_claw': nightmare_claw,
           'murphy_gauntlet': murphy_gauntlet, 'titan_hammer': titan_hammer,
           'pixel_pickaxe': pickaxe('2a9a5e', 'c4f4d8', 'ff48c8', 'rock'),
           'dream_pickaxe': pickaxe('6a50c0', 'e0d8fa', '40e0f0', 'rock'),
           'titan_pickaxe': pickaxe('5c5e68', 'cfd4e0', 'ff5424', 'rock'), 'energy_scythe': energy_scythe}


def build(name):
    model = WEAPONS[name]()
    return model if name == 'energy_scythe' else model.shells()


# ------------------------------------------------------------------ preview
def preview(path, cell=220):
    sheet = Image.new('RGBA', (cell * 4, cell * ((len(WEAPONS) + 3) // 4)), (139, 139, 139, 255))
    for n, (name, fn) in enumerate(WEAPONS.items()):
        sheet.alpha_composite(render(build(name), name, cell), (n % 4 * cell, n // 4 * cell))
    sheet.save(path)


def render(model, name, cell, frame=0):
    atlas, pos = build_atlas(model, name)
    tex = np.asarray(atlas)
    disp = display(model)['gui']
    R, k, t = euler(disp['rotation']), disp['scale'][0], np.array(disp['translation'])
    px = cell / 17.0
    img = np.zeros((cell, cell, 4), np.uint8)
    zbuf = np.full((cell, cell), -1e9)
    for i, e in enumerate(model.els):
        (x0, y0, z0), (x1, y1, z1) = e['lo'], e['hi']
        quads = {'south': [(x0, y1, z1), (x1, y1, z1), (x0, y0, z1)], 'north': [(x1, y1, z0), (x0, y1, z0), (x1, y0, z0)],
                 'east': [(x1, y1, z1), (x1, y1, z0), (x1, y0, z1)], 'west': [(x0, y1, z0), (x0, y1, z1), (x0, y0, z0)],
                 'up': [(x0, y1, z0), (x1, y1, z0), (x0, y1, z1)], 'down': [(x0, y0, z1), (x1, y0, z1), (x0, y0, z0)]}
        for face, pts in quads.items():
            p = np.array(pts, float)
            if e['rot']:
                axis, angle, origin = e['rot']
                p = (p - origin) @ rot(axis, angle).T + origin
            p = ((p - 8) @ R.T) * k + t
            sx, sy = cell / 2 + p[:, 0] * px, cell / 2 - p[:, 1] * px
            u = np.array([sx[1] - sx[0], sy[1] - sy[0]])
            v = np.array([sx[2] - sx[0], sy[2] - sy[0]])
            det = u[0] * v[1] - u[1] * v[0]
            if det <= 1e-6:
                continue
            xs = [sx[0], sx[1], sx[2], sx[1] + v[0]]
            ys = [sy[0], sy[1], sy[2], sy[1] + v[1]]
            ax, bx = max(0, int(min(xs))), min(cell - 1, int(max(xs)) + 1)
            ay, by = max(0, int(min(ys))), min(cell - 1, int(max(ys)) + 1)
            gx, gy = np.meshgrid(np.arange(ax, bx + 1) + 0.5 - sx[0], np.arange(ay, by + 1) + 0.5 - sy[0])
            a = (gx * v[1] - gy * v[0]) / det
            b = (gy * u[0] - gx * u[1]) / det
            inside = (a >= 0) & (a <= 1) & (b >= 0) & (b <= 1)
            z = p[0, 2] + a * (p[1, 2] - p[0, 2]) + b * (p[2, 2] - p[0, 2])
            tx, ty, tw, th = pos[i, face]
            col = tex[frame * atlas.width + ty + np.clip((b * th).astype(int), 0, th - 1), tx + np.clip((a * tw).astype(int), 0, tw - 1)]
            light = 1.0 if e['glow'] else {'south': 0.95, 'north': 0.95, 'east': 0.7, 'west': 0.7, 'up': 1.1, 'down': 0.55}[face]
            sub = zbuf[ay:by + 1, ax:bx + 1]
            vis = inside & (z > sub) & (col[..., 3] > 0)
            out = col.astype(float)
            out[..., :3] = np.clip(out[..., :3] * light, 0, 255)
            dest = img[ay:by + 1, ax:bx + 1]
            if e['mat'][1] in ('halo', 'flame'):  # blend over what is there, without hiding anything
                al = out[..., 3:4] / 255
                under = dest.astype(float)
                out = np.concatenate([out[..., :3] * al + under[..., :3] * (1 - al),
                                      255 * al + under[..., 3:4] * (1 - al)], -1)
                fresh = dest[..., 3] == 0
                out[fresh, :3] = col[fresh][:, :3]
                out[fresh, 3] = col[fresh][:, 3]
            else:
                sub[vis] = z[vis]
            dest[vis] = out[vis].astype(np.uint8)
    return Image.fromarray(img, 'RGBA')


if __name__ == '__main__':
    import sys
    preview(sys.argv[1])
