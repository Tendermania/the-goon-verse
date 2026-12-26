"""Real 3D item models for every weapon, built from boxes standing upright (grip at the bottom).

Display transforms turn them into the usual diagonal held / inventory pose."""
import json
import os
import zlib
import numpy as np
from PIL import Image

S = 3  # texels per model unit
ATLAS = 128


def hexc(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


class Model:
    def __init__(self):
        self.els = []

    def box(self, x, y, z, w, h, d, mat, rot=None, glow=False):
        """x/z are offsets of the box centre from the weapon's axis; y is its bottom."""
        self.els.append(dict(lo=(8 + x - w / 2, y, 8 + z - d / 2), hi=(8 + x + w / 2, y + h, 8 + z + d / 2),
                             mat=mat, rot=rot, glow=glow))
        return self

    def tilt(self, x, y, w, h, d, mat, angle, axis='z', glow=False, z=0, pivot=None):
        px, py = pivot if pivot else (x, y + h / 2)
        return self.box(x, y, z, w, h, d, mat, rot=(axis, angle, (8 + px, py, 8 + z)), glow=glow)


def M(colour, style='metal'):
    return (colour, style)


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
    atlas = np.zeros((size, size, 4), np.uint8)
    for (i, face), (x, y, w, h) in pos.items():
        atlas[y:y + h, x:x + w] = paint(model.els[i]['mat'], w, h, rng)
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
    return {'gui': entry(GUI_ROT, gt, gk), 'fixed': entry((0, 180, -45), ft, fk),
            'ground': entry((0, 0, 0), [0, 2, 0], 0.45),
            'thirdperson_righthand': entry((0, -90, 10), [0, 4.0, 0.5], 0.85),
            'thirdperson_lefthand': entry((0, 90, -10), [0, 4.0, 0.5], 0.85),
            'firstperson_righthand': entry((0, -90, -20), [1.13, 3.2, 1.13], 0.68),
            'firstperson_lefthand': entry((0, 90, 20), [1.13, 3.2, 1.13], 0.68)}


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
    with open(os.path.join(assets, 'models/item', name + '.json'), 'w') as f:
        json.dump({'gui_light': 'front', 'textures': {'t': 'nicoverse:item/' + name, 'particle': 'nicoverse:item/' + name},
                   'elements': elements, 'display': display(model)}, f, separators=(',', ':'))


# ------------------------------------------------------------------ the weapons
def pixel_sword():
    m = Model()
    hilt, neon, pink, dark = M('22242e', 'wrap'), M('2ee878', 'circuit'), M('ff48c8', 'glow'), M('123a2a', 'metal')
    m.box(0, -3, 0, 2.6, 2.4, 2.6, pink, glow=True).box(0, -0.6, 0, 1.6, 5.6, 1.6, hilt)
    m.box(0, 5, 0, 8, 1.6, 2.4, dark).box(-4.6, 4.6, 0, 1.6, 2.4, 2.6, pink, glow=True)
    m.box(4.6, 4.6, 0, 1.6, 2.4, 2.6, pink, glow=True).box(0, 5.2, 0, 2, 1.4, 3, M('e8fff4', 'glow'), glow=True)
    m.box(0, 6.6, 0, 3.6, 15, 1, neon).box(0, 6.6, 0, 1.2, 14, 1.6, dark)
    for i, (x, y, w) in enumerate(((-2.2, 8, 1), (2.2, 11, 1), (-2.2, 14, 1), (2.2, 17, 1), (-2.2, 19.6, 1))):
        m.box(x, y, 0, w, 2, 0.8, neon, glow=True)
    m.box(0, 21.6, 0, 2.6, 2, 1, neon).box(0, 23.6, 0, 1.4, 1.6, 1, neon, glow=True)
    m.box(4, 20, 0, 1.2, 1.2, 1.2, neon, glow=True).box(-3.8, 23, 0, 0.9, 0.9, 0.9, pink, glow=True)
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
    chitin, dark, tan, eye = M('9a4e20', 'chitin'), M('3a1a0a', 'chitin'), M('d8a060'), M('3ae07a', 'glow')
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
    for i, x in enumerate((-2.9, -1, 1, 2.9)):
        lift = (0, 1.4, 1.4, 0.2)[i]
        m.box(x, 7, 0, 1.4, 2, 1.8, brass).box(x, 9, 0, 1, 7 + lift, 1.2, steel)
        m.tilt(x, 16 + lift, 0.9, 5, 1, steel, -22.5, axis='x', pivot=(x, 16 + lift))
        m.tilt(x, 20.4 + lift, 0.5, 3, 0.6, M('ffffff', 'glow'), -45, axis='x', z=-2.3, pivot=(x, 20.4 + lift))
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


def pickaxe(head, edge, gem, style):
    def build():
        m = Model()
        main, lit, core = M(head, style), M(edge), M(gem, 'glow')
        m.box(0, -3, 0, 2, 2, 2, main).box(0, -1.2, 0, 1.4, 19, 1.4, M('4a2e1a', 'wood'))
        m.box(0, 0, 0, 1.9, 4.6, 1.9, M('26202c', 'wrap'))
        m.box(0, 16.4, 0, 5, 4, 2.6, main).box(0, 17.4, 0, 2, 2, 3.4, core, glow=True)
        for s in (-1, 1):
            m.box(s * 4.2, 17.4, 0, 3.8, 2.8, 2, main).tilt(s * 7.6, 15.6, 4, 2.4, 1.6, main, -s * 22.5)
            m.tilt(s * 9.8, 12.4, 1.6, 3.6, 1.2, lit, s * 22.5)
            m.box(s * 3.4, 20, 0, 2.4, 0.8, 1.4, lit)
        return m
    return build


def energy_scythe():
    """Pure energy: every part burns at full brightness."""
    m = Model()
    core, pink, deep = M('ffe0f4', 'glow'), M('ff48b8', 'glow'), M('c8187c', 'glow')

    def b(x, y, w, h, d, mat, z=0):
        m.box(x, y, z, w, h, d, mat, glow=True)
    b(0, -10, 2.4, 2.4, 2.4, pink)
    b(0, -7.6, 1.1, 31, 1.1, core)
    for y in range(-6, 22, 4):
        b(0, y, 1.8, 1.4, 1.8, pink)
    b(0, 22, 4, 4.6, 2.2, deep)
    b(0, 23.2, 2, 2, 3, core)
    # crescent blade sweeping out and down: (x, y, width, height)
    for x, y, w, h in ((-3.6, 24.6, 4, 4), (-7, 23.8, 3.6, 4.2), (-10, 22, 3.2, 4.4), (-12.4, 19.4, 2.6, 4.4),
                       (-14, 16.4, 2, 4.2), (-14.9, 13.4, 1.2, 3.8)):
        b(x, y, w, h * 0.55, 0.9, pink)
        b(x, y + h * 0.55, w, h * 0.45, 0.7, core)
        b(x + 0.8, y - 1, w * 0.7, 1.2, 0.5, deep)
    b(3.4, 24, 3, 2.4, 1.2, pink)
    b(5.8, 25, 2, 1.4, 0.9, core)
    return m


WEAPONS = {'pixel_sword': pixel_sword, 'dream_blade': dream_blade, 'joker_dagger': joker_dagger,
           'antenna_blade': antenna_blade, 'punchline_staff': punchline_staff, 'nightmare_claw': nightmare_claw,
           'murphy_gauntlet': murphy_gauntlet, 'titan_hammer': titan_hammer,
           'pixel_pickaxe': pickaxe('2ec46a', 'b0ffd0', 'ff48c8', 'circuit'),
           'dream_pickaxe': pickaxe('7a58e8', 'e0d8ff', '48e0e8', 'crystal'),
           'titan_pickaxe': pickaxe('55565f', 'b8bcc8', 'ff5030', 'stone'), 'energy_scythe': energy_scythe}


# ------------------------------------------------------------------ preview
def preview(path, cell=220):
    sheet = Image.new('RGBA', (cell * 4, cell * ((len(WEAPONS) + 3) // 4)), (139, 139, 139, 255))
    for n, (name, fn) in enumerate(WEAPONS.items()):
        sheet.alpha_composite(render(fn(), name, cell), (n % 4 * cell, n // 4 * cell))
    sheet.save(path)


def render(model, name, cell):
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
            col = tex[ty + np.clip((b * th).astype(int), 0, th - 1), tx + np.clip((a * tw).astype(int), 0, tw - 1)]
            light = 1.0 if e['glow'] else {'south': 0.95, 'north': 0.95, 'east': 0.7, 'west': 0.7, 'up': 1.1, 'down': 0.55}[face]
            sub = zbuf[ay:by + 1, ax:bx + 1]
            vis = inside & (z > sub)
            sub[vis] = z[vis]
            out = col.astype(float)
            out[..., :3] = np.clip(out[..., :3] * light, 0, 255)
            img[ay:by + 1, ax:bx + 1][vis] = out[vis].astype(np.uint8)
    return Image.fromarray(img, 'RGBA')


if __name__ == '__main__':
    import sys
    preview(sys.argv[1])
