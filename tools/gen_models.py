"""Paints texture atlases, emits ModelData*.java, and renders preview images.

usage: python3 gen_models.py [--preview OUTDIR]"""
import os
import sys
import zlib
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from models import MODELS  # noqa: E402
import weapons  # noqa: E402
import stalker_art  # noqa: E402
import quest_art  # noqa: E402
import geek_art  # noqa: E402

MODELS['night_stalker'] = (stalker_art.stalker,) + MODELS['night_stalker'][1:]
MODELS['murphyquest'] = (quest_art.quest,) + MODELS['murphyquest'][1:]
MODELS['geek_squad'] = (geek_art.geek,) + MODELS['geek_squad'][1:]

ROOT = os.path.dirname(HERE)
ASSETS = os.path.join(ROOT, 'src/main/resources/assets/nicoverse')
JAVA = os.path.join(ROOT, 'src/main/java/com/nicoverse/client/model')


def iter_parts(parts):
    for p in parts:
        yield p
        yield from iter_parts(p.children)


# ------------------------------------------------------------------ painting
def arr(w, h, c):
    a = np.zeros((h, w, 4), np.float32)
    a[..., :3] = c[:3]
    a[..., 3] = 255
    return a


def noise(a, rng, amt, scale):
    h, w = a.shape[:2]
    n = rng.random((h // scale + 2, w // scale + 2)).astype(np.float32) - 0.5
    n = np.kron(n, np.ones((scale, scale), np.float32))[:h, :w]
    a[..., :3] += n[..., None] * amt


def shade(a, top=1.1, bottom=0.82):
    h = a.shape[0]
    a[..., :3] *= np.linspace(top, bottom, h, dtype=np.float32)[:, None, None]


def bevel(a, k, light=1.25, dark=0.65):
    a[:k, :, :3] *= light
    a[-k:, :, :3] *= dark
    a[:, :k, :3] *= (light + 1) / 2
    a[:, -k:, :3] *= (dark + 1) / 2


def img(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')


def to_arr(im):
    return np.asarray(im.convert('RGBA'), np.float32).copy()


def font(size):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def ellipses(a, rng, color, n, rx, ry, alpha=255, width=0):
    im = img(a)
    layer = Image.new('RGBA', im.size)
    d = ImageDraw.Draw(layer)
    for _ in range(n):
        x, y = rng.integers(0, im.width), rng.integers(0, im.height)
        box = [x - rx, y - ry, x + rx, y + ry]
        c = tuple(int(v) for v in color) + (alpha,)
        if width:
            start = int(rng.integers(0, 360))
            d.arc(box, start, start + 250, fill=c, width=width)
        else:
            d.ellipse(box, fill=c)
    im.alpha_composite(layer)
    return to_arr(im)


SHEETS = {}


def sheet(name):
    """The sheet with its see-through gaps filled from the nearest painted pixel, so no face has holes."""
    if name not in SHEETS:
        a = np.asarray(Image.open(os.path.join(HERE, 'sheets', name + '.png')).convert('RGBA'))
        solid = a[..., 3] > 200
        _, (iy, ix) = ndimage.distance_transform_edt(~solid, return_indices=True)
        SHEETS[name] = Image.fromarray(a[iy, ix, :3])
    return SHEETS[name]


def paint_sheet(mat, side, w, h, S, cube):
    src = sheet(mat['sheet'])
    x0, y0, x1, y1 = mat['box']
    if mat.get('ppu'):
        swatch = src.crop((x0, y0, x1, y1))
        k = S / mat['ppu']
        swatch = swatch.resize((max(1, round(swatch.width * k)), max(1, round(swatch.height * k))), Image.LANCZOS)
        t = np.asarray(swatch)
        # mirrored tiling hides the seams
        t = np.concatenate([t, t[:, ::-1]], 1)
        t = np.concatenate([t, t[::-1]], 0)
        out = t[np.arange(h) % t.shape[0]][:, np.arange(w) % t.shape[1]]
    elif mat.get('region') and side not in ('top', 'bottom'):
        a0, a1, b0, b1 = mat['region']
        (cx, cy, cz), (cw, ch, cd) = cube.o, cube.s
        lo, hi = {'front': (cx, cx + cw), 'back': (-(cx + cw), -cx),
                  'right': (-(cz + cd), -cz), 'left': (cz, cz + cd)}[side]
        if side in ('back', 'right'):
            a0, a1 = -a1, -a0
        u = np.clip((np.linspace(lo, hi, w * 2 + 1)[1::2] - a0) / (a1 - a0), 0, 1)
        v = np.clip((b1 - np.linspace(cy + ch, cy, h * 2 + 1)[1::2]) / (b1 - b0), 0, 1)
        sw, sh = max(1, round((x1 - x0) * S * (a1 - a0) / max(1, x1 - x0))), max(1, round(S * (b1 - b0)))
        t = src.crop((x0, y0, x1, y1))
        if mat.get('flip'):
            t = t.transpose(Image.FLIP_LEFT_RIGHT)
        t = np.asarray(t.resize((sw, sh), Image.NEAREST if mat.get('nearest') else Image.LANCZOS))
        out = t[np.round(v * (sh - 1)).astype(int)][:, np.round(u * (sw - 1)).astype(int)]
    else:
        t = src.crop((x0, y0, x1, y1))
        if mat.get('flip'):
            t = t.transpose(Image.FLIP_LEFT_RIGHT)
        out = np.asarray(t.resize((w, h), Image.LANCZOS))
    a = np.zeros((h, w, 4), np.float32)
    a[..., :3] = out[..., :3]
    a[..., 3] = mat.get('alpha') or 255
    return a


def neon_mask(a):
    """Bright blue and violet pixels: the lightning seams and lit lenses."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (b > 150) & (b - np.minimum(r, g) > 90)


def pixels(kind, c, side, w, h, S, rng):
    """Chunky hand-pixelled cloth or hair: painted at three texels per model unit, then blown up."""
    k = max(1, S // 3)
    tw, th = max(1, -(-w // k)), max(1, -(-h // k))
    a = np.zeros((th, tw), np.float32) + 1.0
    yy, xx = np.mgrid[0:th, 0:tw]
    if kind == 'weave':
        a += np.round(np.sin(xx * 1.15 + np.sin(yy * 0.5) * 1.3) * 1.3) * 0.09      # folds
        a += (((xx + yy) % 2) * 0.07 - 0.035) + rng.integers(-1, 2, (th, tw)) * 0.035  # weave
        for _ in range(max(1, tw * th // 40)):                                       # creases
            x, y, n = rng.integers(0, tw), rng.integers(0, th), rng.integers(2, 5)
            for i in range(n):
                if x + i < tw and y + i // 2 < th:
                    a[y + i // 2, x + i] = 0.72
                    if y + i // 2 + 1 < th:
                        a[y + i // 2 + 1, x + i] = 1.22
        if th > 4 and tw > 3 and side not in ('top', 'bottom'):
            a[th - 2, 1::2] = 1.24                                                   # stitching
            a[0] *= 1.22
            a[-1] *= 0.62
            a[:, 0] *= 0.78
            a[:, -1] *= 0.78
    else:  # streak: strands running the length of a lock
        a *= np.array([1.0, 1.16, 0.84, 1.0, 1.28])[(np.arange(tw) + rng.integers(0, 5)) % 5][None, :]
        a += (rng.integers(0, 6, (th, tw)) == 0) * 0.16
        a *= np.linspace(1.14, 0.86, th)[:, None]
        if tw > 2:
            a[:, 0] *= 0.74
    out = np.zeros((h, w, 4), np.float32)
    big = np.repeat(np.repeat(a, k, 0), k, 1)[:h, :w]
    out[..., :3] = c[None, None, :3] * big[..., None]
    out[..., 3] = 255
    return out


def paint(mat, side, w, h, S, rng, cube=None):
    """Return an RGBA float array for one cube face."""
    kind, cols = mat['kind'], mat['colors']
    if kind == 'pix':  # hand-pixelled on its own whole-pixel grid, then blown up
        face = stalker_art.Face(side, cube, mat['ppu'], rng)
        tile, lit = mat['fn'](face)
        tile[..., :3] *= stalker_art.contact_shadow(face)[..., None]
        ys, xs = (np.arange(h) * face.h) // h, (np.arange(w) * face.w) // w
        if lit is not None:
            mat['_glow'] = lit[ys][:, xs]
        return tile[ys][:, xs]
    c = np.array(cols[0] if cols else (128, 128, 128), np.float32)
    if kind == 'sheet':
        return paint_sheet(mat, side, w, h, S, cube)
    if kind == 'item':  # painted by the dropped item's own painter, at the item's pixel size
        k = max(1, round(S / weapons.S))
        tw, th = max(1, -(-w // k)), max(1, -(-h // k))
        if mat['style'] == 'glow':
            yy, xx = np.mgrid[0:th, 0:tw].astype(np.float32)
            p = np.stack([xx / weapons.S + cube.o[0], yy / weapons.S + cube.o[1], np.zeros_like(xx) + cube.o[2]], -1)
            edge = np.maximum(np.abs((xx + 0.5) / tw * 2 - 1), np.abs((yy + 0.5) / th * 2 - 1))
            tile = np.zeros((th, tw, 4), np.float32) + 255
            tile[..., :3] = np.clip(weapons.energy(weapons.hexc(mat['hex']), p, 0.0, edge)[0], 0, 255)
        else:
            tile = weapons.paint((mat['hex'], mat['style']), tw, th, rng).astype(np.float32)
        return np.repeat(np.repeat(tile, k, 0), k, 1)[:h, :w]
    a = arr(w, h, c)
    if kind in ('weave', 'streak'):
        return pixels(kind, c, side, w, h, S, rng)
    if kind == 'matte':  # soft, no edge lines, so neighbouring blocks read as one mass
        noise(a, rng, 7, S)
        shade(a, 1.04, 0.93)
        return a
    if kind == 'flat':
        noise(a, rng, 10, max(1, S // 2))
        bevel(a, max(1, S // 6), 1.15, 0.8)
    elif kind == 'skin':
        noise(a, rng, 14, S // 3 or 1)
        shade(a)
    elif kind == 'head':  # sides/back/top of a head: hair over skin, ear on the sides
        hr = np.array(cols[1], np.float32)
        noise(a, rng, 14, S // 3 or 1)
        shade(a)
        cut = h if side in ('top', 'back') else 0 if side == 'bottom' else int(h * 0.34)
        if cut:
            hh = paint(dict(kind='hair', colors=(cols[1],)), side, w, cut, S, rng)
            a[:cut] = hh
        if side in ('left', 'right'):
            backx = slice(int(w * 0.55), w) if side == 'right' else slice(0, int(w * 0.45))
            a[:int(h * 0.62), backx, :3] = hr
            ex = int(w * (0.42 if side == 'right' else 0.45))
            a[int(h * 0.45):int(h * 0.68), ex:ex + max(2, w // 7), :3] *= 0.82
    elif kind == 'hair':
        noise(a, rng, 26, max(1, S // 2))
        n = max(4, w * h // (S * S * 2))
        a = ellipses(a, rng, np.clip(c * 1.9 + 18, 0, 255), n, S // 2 + 1, S // 2 + 1, 130, max(1, S // 5))
        a = ellipses(a, rng, c * 0.45, n, S // 2 + 1, S // 2 + 1, 170, max(1, S // 5))
    elif kind in ('cloth', 'tweed', 'suit', 'motley', 'stripes', 'bolt', 'emblem', 'sneaker', 'tracks', 'ink'):
        noise(a, rng, 16 if kind == 'tweed' else 9, max(1, S // 3 if kind == 'tweed' else S // 4))
        if kind == 'motley':
            c2 = np.array(cols[1], np.float32)
            yy, xx = np.mgrid[0:h, 0:w]
            cell = S * 2.5
            m = ((np.floor((xx + yy) / cell) + np.floor((xx - yy) / cell)) % 2) == 0
            a[..., :3][m] = c2
        elif kind == 'stripes':
            c2 = np.array(cols[1], np.float32)
            if side not in ('top', 'bottom'):
                for y in range(0, h, S * 3):
                    a[y:y + int(S * 1.2), :, :3] = c2 + rng.random((min(int(S * 1.2), h - y), w, 1)) * 14 - 20
            a = ellipses(a, rng, (10, 6, 10), w // S, S // 2, S // 4, 140)
        elif kind == 'bolt':
            im = img(a)
            d = ImageDraw.Draw(im)
            for _ in range(max(1, w // (S * 3))):
                x, y = float(rng.integers(0, w)), 0.0
                while y < h:
                    nx, ny = x + float(rng.integers(-S, S + 1)), y + S * 1.2
                    d.line([(x, y), (nx, ny)], fill=tuple(cols[1]) + (255,), width=max(1, S // 3))
                    x, y = nx, ny
            a = to_arr(im)
        elif kind == 'emblem' and side == 'front':
            im = img(a)
            d = ImageDraw.Draw(im)
            text = mat['text']
            size = int(min(h * 0.85, w / max(1, len(text)) * 1.35))
            f = font(max(6, size))
            d.text((w / 2, h / 2), text, font=f, anchor='mm', fill=tuple(cols[1]) + (255,))
            d.rectangle([0, 0, w - 1, h - 1], outline=tuple(cols[1]) + (255,), width=max(1, S // 4))
            a = to_arr(im)
        elif kind == 'suit' and side == 'front':
            im = img(a)
            d = ImageDraw.Draw(im)
            d.polygon([(w * 0.28, 0), (w * 0.72, 0), (w * 0.5, h * 0.9)], fill=tuple(cols[1]) + (255,))
            if mat.get('skin'):
                d.polygon([(w * 0.38, 0), (w * 0.62, 0), (w * 0.5, h * 0.55)], fill=tuple(mat['skin']) + (255,))
            else:
                for y in range(1, 4):
                    d.ellipse([w / 2 - 2, y * h / 5 - 2, w / 2 + 2, y * h / 5 + 2], fill=(150, 140, 130, 255))
            d.line([(w * 0.28, 0), (w * 0.5, h * 0.9), (w * 0.72, 0)], fill=(20, 14, 10, 255), width=max(1, S // 3))
            a = to_arr(im)
        elif kind == 'sneaker':
            a[int(h * 0.72):, :, :3] = cols[2]
            a[:int(h * 0.35), :, :3] = cols[1]
            if side == 'front':
                a[int(h * 0.3):int(h * 0.72), w // 5:w - w // 5, :3] = cols[1]
        elif kind == 'tracks' and side in ('left', 'right'):
            for i in range(3):
                x = w // 3 + i * S
                a[:, x:x + max(1, S // 3), :3] = cols[1]
        elif kind == 'ink' and side == 'front':
            a = ellipses(a, rng, cols[1], 7, S, S // 2 + 1, 210, max(1, S // 4))
        if mat.get('folds'):
            x = np.arange(w, dtype=np.float32)
            a[..., :3] *= (1 + 0.16 * np.sin(x / (S * 0.9)))[None, :, None]
        shade(a, 1.08, 0.8)
    elif kind in ('plate', 'metal', 'bun', 'patty'):
        noise(a, rng, 22 if kind == 'patty' else 11, max(1, S // 2))
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        u, v = xx / max(1, w - 1), yy / max(1, h - 1)
        dome = 1.22 - 0.55 * ((u - 0.4) ** 2 + (v - 0.3) ** 2) - 0.2 * v
        a[..., :3] *= dome[..., None]
        if kind == 'metal':
            a[..., :3] *= (1 + 0.22 * np.sin((u * 3 + v * 2) * 3.1))[..., None]
        if mat.get('gloss') or kind in ('metal', 'bun'):
            spot = np.exp(-(((u - 0.3) * 4) ** 2 + ((v - 0.2) * 5) ** 2))
            a[..., :3] += spot[..., None] * 75
        if mat.get('seg'):
            step = max(3, int(S * 2))
            for y in range(step, h, step):
                a[y - max(1, S // 4):y, :, :3] *= 0.5
                a[y:y + max(1, S // 5), :, :3] *= 1.25
        if mat.get('veins'):
            a = ellipses(a, rng, c * 1.8, w * h // (S * S * 8) + 2, S, S * 3, 110, max(1, S // 6))
        if kind == 'patty':
            a = ellipses(a, rng, (28, 12, 6), w * h // (S * S), S // 2, S // 2, 200)
            a = ellipses(a, rng, (130, 70, 38), w * h // (S * S * 2), S // 3 + 1, S // 3 + 1, 200)
        if kind in ('plate', 'metal'):
            bevel(a, max(1, S // 5))
    elif kind == 'lettuce':
        noise(a, rng, 55, max(1, S // 2))
        a = ellipses(a, rng, (150, 200, 70), w * h // (S * S * 2) + 1, S, S // 2, 180, max(1, S // 4))
    elif kind == 'fur':
        noise(a, rng, 60, max(1, S // 4))
        a = ellipses(a, rng, (90, 76, 60), w * h // S, 1, S // 2 + 1, 120)
        shade(a)
    elif kind in ('muscle', 'pecs', 'abs'):
        noise(a, rng, 10, max(1, S // 3))
        shade(a, 1.1, 0.85)
        im = img(a)
        d = ImageDraw.Draw(im)
        dk = tuple(int(v * 0.6) for v in c) + (255,)
        lw = max(1, S // 3)
        if kind == 'pecs' and side == 'front':
            for x0 in (0.04, 0.52):
                d.arc([x0 * w, -h * 0.5, (x0 + 0.44) * w, h * 0.82], 20, 160, fill=dk, width=lw)
            d.line([(w / 2, 0), (w / 2, h)], fill=dk, width=lw)
        elif kind == 'abs' and side == 'front':
            d.line([(w / 2, 0), (w / 2, h * 0.9)], fill=dk, width=lw)
            for i in (0.28, 0.58, 0.88):
                d.line([(w * 0.24, h * i), (w * 0.76, h * i)], fill=dk, width=lw)
        elif kind == 'muscle' and side in ('front', 'back'):
            d.arc([-w * 0.2, -h * 0.5, w * 1.2, h * 0.75], 30, 150, fill=dk, width=lw)
        a = to_arr(im)
    elif kind == 'glass':
        solid = mat.get('solid')
        a[..., 3] = 165 if solid else 85
        noise(a, rng, 20, max(1, S))
        k = max(1, S // 3)
        rim = np.array(cols[1], np.float32)
        for sl in ((slice(0, k), slice(None)), (slice(-k, None), slice(None)),
                   (slice(None), slice(0, k)), (slice(None), slice(-k, None))):
            a[sl[0], sl[1], :3] = rim
            a[sl[0], sl[1], 3] = 220
        if not solid and side not in ('top', 'bottom'):
            x0 = max(1, w // 6)
            a[S // 2:h - S // 2, x0:x0 + max(2, w // 12), :] = (255, 255, 255, 190)
        if solid:
            a = ellipses(a, rng, (230, 248, 255), w // S + 2, S // 3 + 1, S // 3 + 1, 220, max(1, S // 6))
    else:
        raise ValueError(kind)
    return a


# ------------------------------------------------------------------ atlas
def face_rects(u, v, w, h, d):
    """Minecraft box-UV layout, in texture units: name -> (x, y, w, h)."""
    return {'top': (u + d, v, w, d), 'bottom': (u + d + w, v, w, d),
            'right': (u, v + d, d, h), 'front': (u + d, v + d, w, h),
            'left': (u + d + w, v + d, d, h), 'back': (u + 2 * d + w, v + d, w, h)}


def pack(cubes, width):
    sizes = []
    for c in cubes:
        w, h, d = c.s
        sizes.append((int(np.ceil(2 * (w + d))) + 1, int(np.ceil(h + d)) + 1))
    order = sorted(range(len(cubes)), key=lambda i: -sizes[i][1])
    x = y = row = 0
    pos = [None] * len(cubes)
    for i in order:
        w, h = sizes[i]
        if x + w > width:
            x, y, row = 0, y + row, 0
        pos[i] = (x, y)
        x += w
        row = max(row, h)
    height = 16
    while height < y + row:
        height *= 2
    return pos, height


def build(name):
    builder, S, anims = MODELS[name]
    parts = builder()
    cubes = [c for p in iter_parts(parts) for c in p.cubes]
    width = 128
    pos, height = pack(cubes, width)
    if height > 256:
        width = 256
        pos, height = pack(cubes, width)
    atlas = np.zeros((height * S, width * S, 4), np.float32)
    glow = np.zeros_like(atlas)
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    for c, (u, v) in zip(cubes, pos):
        c.uv = (u, v)
        for side, (fx, fy, fw, fh) in face_rects(u, v, *c.s).items():
            x0, y0 = int(round(fx * S)), int(round(fy * S))
            pw, ph = int(round((fx + fw) * S)) - x0, int(round((fy + fh) * S)) - y0
            if pw <= 0 or ph <= 0:
                continue
            mat = c.faces.get(side, c.mat)
            tile = paint(mat, side, pw, ph, S, rng, c)
            atlas[y0:y0 + ph, x0:x0 + pw] = tile
            if mat['kind'] == 'item' and mat['style'] == 'glow':
                glow[y0:y0 + ph, x0:x0 + pw] = tile
            if mat.get('glow') == 'neon':
                m = neon_mask(tile)
                glow[y0:y0 + ph, x0:x0 + pw][m] = tile[m]
            if mat['kind'] == 'pix' and '_glow' in mat:
                glow[y0:y0 + ph, x0:x0 + pw] = mat.pop('_glow')
            if c.glow:
                glow[y0:y0 + ph, x0:x0 + pw] = arr(pw, ph, c.glow)
    if name == 'geek_squad':
        glow[..., :3] *= 0.1             # the game adds the glow on top of the armour: full strength washes it out
    return parts, anims, width, height, img(atlas), (img(glow) if glow.any() else None)


# ------------------------------------------------------------------ java
def jf(v):
    return f'{v:.4f}'.rstrip('0').rstrip('.') + 'F' if v % 1 else f'{int(v)}.0F'


def class_name(n):
    return ''.join(p.title() for p in n.split('_')) + 'Data'


def java_model(name, parts, anims, tw, th, has_glow):
    cls = class_name(name)
    out = ['package com.nicoverse.client.model;', '',
           '// Generated by tools/gen_models.py - edit tools/models.py instead.',
           'import net.minecraft.client.animation.AnimationChannel;',
           'import net.minecraft.client.animation.AnimationDefinition;',
           'import net.minecraft.client.animation.Keyframe;',
           'import net.minecraft.client.animation.KeyframeAnimations;',
           'import net.minecraft.client.model.geom.PartPose;',
           'import net.minecraft.client.model.geom.builders.*;', '',
           'import java.util.Map;', '',
           f'public final class {cls} {{',
           f'    public static final boolean GLOW = {str(has_glow).lower()};', '',
           '    public static LayerDefinition layer() {',
           '        MeshDefinition mesh = new MeshDefinition();',
           '        PartDefinition root = mesh.getRoot().addOrReplaceChild("root", CubeListBuilder.create(), PartPose.offset(0.0F, 24.0F, 0.0F));']
    counter = [0]
    names = set()

    def emit(p, parent_var, parent_pivot):
        assert p.name not in names, f'duplicate part {p.name} in {name}'
        names.add(p.name)
        counter[0] += 1
        var = f'p{counter[0]}'
        px, py, pz = p.pivot
        builder = 'CubeListBuilder.create()'
        for c in p.cubes:
            (x, y, z), (w, h, d) = c.o, c.s
            deform = f', new CubeDeformation({jf(c.inflate)})' if c.inflate else ''
            builder += (f'\n                .texOffs({c.uv[0]}, {c.uv[1]}).addBox({jf(x - px)}, {jf(-(y + h - py))}, '
                        f'{jf(z - pz)}, {jf(w)}, {jf(h)}, {jf(d)}{deform})')
        qx, qy, qz = parent_pivot
        pose = f'PartPose.offset({jf(px - qx)}, {jf(-(py - qy))}, {jf(pz - qz)})'
        if any(p.rot):
            turn = ', '.join(jf(round(float(np.radians(a)), 4)) for a in p.rot)
            pose = f'PartPose.offsetAndRotation({jf(px - qx)}, {jf(-(py - qy))}, {jf(pz - qz)}, {turn})'
        out.append(f'        PartDefinition {var} = {parent_var}.addOrReplaceChild("{p.name}", {builder}, {pose});')
        for ch in p.children:
            emit(ch, var, p.pivot)

    for p in parts:
        emit(p, 'root', (0, 0, 0))
    out += [f'        return LayerDefinition.create(mesh, {tw}, {th});', '    }', '']

    for an, (length, loop, tracks) in anims.items():
        out.append(f'    private static AnimationDefinition anim_{an}() {{')
        chain = f'AnimationDefinition.Builder.withLength({jf(length)})' + ('.looping()' if loop else '')
        for part, kfs in tracks.items():
            if part not in names:
                continue
            for kind, target, fn in (('rot', 'ROTATION', 'degreeVec'), ('pos', 'POSITION', 'posVec')):
                sel = [k for k in kfs if k[1] == kind]
                if not sel:
                    continue
                made, last = [], None
                for t, _, x, y, z in sel:
                    # very short steps are strikes and impacts: keep them sharp
                    how = 'LINEAR' if last is not None and t - last <= 0.151 else 'CATMULLROM'
                    made.append(f'new Keyframe({jf(t)}, KeyframeAnimations.{fn}({jf(x)}, {jf(y)}, {jf(z)}), '
                                f'AnimationChannel.Interpolations.{how})')
                    last = t
                frames = ', '.join(made)
                chain += (f'\n            .addAnimation("{part}", new AnimationChannel(AnimationChannel.Targets.{target},\n'
                          f'                {frames}))')
        out += [f'        return {chain}', '            .build();', '    }', '']
    entries = ', '.join(f'Map.entry("{a}", anim_{a}())' for a in anims)
    out += ['    public static final Map<String, AnimationDefinition> ANIMATIONS = '
            + (f'Map.ofEntries({entries});' if anims else 'Map.of();'), '}', '']
    return '\n'.join(out)


# ------------------------------------------------------------------ preview renderer
def rot_matrix(rx, ry, rz):
    cx, sx, cy, sy, cz, sz = np.cos(rx), np.sin(rx), np.cos(ry), np.sin(ry), np.cos(rz), np.sin(rz)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Z @ Y @ X


def quads(parts, tw, th, pose):
    """Yield (corners[4x3] in up-positive space, uv[4x2] in 0..1, side)."""
    def walk(p, parent_m, parent_t, parent_pivot):
        px, py, pz = p.pivot
        qx, qy, qz = parent_pivot
        rx, ry, rz, dx, dy, dz = pose.get(p.name, (0, 0, 0, 0, 0, 0))
        rx, ry, rz = rx + p.rot[0], ry + p.rot[1], rz + p.rot[2]
        local = np.array([px - qx + dx, -(py - qy) - dy, pz - qz + dz], float)  # MC space, y down
        m = parent_m @ rot_matrix(np.radians(rx), np.radians(ry), np.radians(rz))
        t = parent_t + parent_m @ local
        for c in p.cubes:
            (x, y, z), (w, h, d) = c.o, c.s
            i = c.inflate
            x0, x1 = x - px - i, x - px + w + i
            y0, y1 = -(y + h - py) - i, -(y - py) + i
            z0, z1 = z - pz - i, z - pz + d + i
            corners = {  # order: top-left, top-right, bottom-right, bottom-left as seen from outside
                'front': [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)],
                'back': [(x1, y0, z1), (x0, y0, z1), (x0, y1, z1), (x1, y1, z1)],
                'right': [(x0, y0, z1), (x0, y0, z0), (x0, y1, z0), (x0, y1, z1)],
                'left': [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)],
                'top': [(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)],
                'bottom': [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]}
            for side, (fx, fy, fw, fh) in face_rects(c.uv[0], c.uv[1], *c.s).items():
                pts = np.array([t + m @ np.array(q) for q in corners[side]])
                pts[:, 1] *= -1
                uv = np.array([(fx, fy), (fx + fw, fy), (fx + fw, fy + fh), (fx, fy + fh)], float)
                uv[:, 0] /= tw
                uv[:, 1] /= th
                yield pts, uv, side
        for ch in p.children:
            yield from walk(ch, m, t, p.pivot)

    for p in parts:
        yield from walk(p, np.eye(3), np.zeros(3), (0, 0, 0))


def render(parts, tex, glow, tw, th, yaw, size=(420, 520), pose=None):
    W, H = size
    tex_a = np.asarray(tex, np.float32)
    glow_a = np.asarray(glow, np.float32) if glow else None
    cy, sy = np.cos(np.radians(yaw)), np.sin(np.radians(yaw))
    pitch = np.radians(8)
    faces = []
    for pts, uv, side in quads(parts, tw, th, pose or {}):
        x, y, z = pts[:, 0], pts[:, 1], pts[:, 2]
        xr, zr = x * cy + z * sy, -x * sy + z * cy
        yr = y * np.cos(pitch) + zr * np.sin(pitch)
        zz = zr * np.cos(pitch) - y * np.sin(pitch)
        faces.append((np.stack([xr, yr, zz], 1), uv, side))
    allp = np.concatenate([f[0] for f in faces])
    lo, hi = allp.min(0), allp.max(0)
    k = min((W - 20) / (hi[0] - lo[0]), (H - 20) / (hi[1] - lo[1]))
    buf = np.zeros((H, W, 3), np.float32) + (58, 62, 74)
    zbuf = np.full((H, W), 1e9)
    light = {'top': 1.05, 'front': 1.0, 'back': 0.75, 'left': 0.82, 'right': 0.82, 'bottom': 0.6}
    for pts, uv, side in faces:
        sx = W / 2 + (pts[:, 0] - (lo[0] + hi[0]) / 2) * k
        sy_ = H / 2 - (pts[:, 1] - (lo[1] + hi[1]) / 2) * k
        for tri in ((0, 1, 2), (0, 2, 3)):
            ax, ay = sx[list(tri)], sy_[list(tri)]
            x0, x1 = max(0, int(ax.min())), min(W - 1, int(np.ceil(ax.max())))
            y0, y1 = max(0, int(ay.min())), min(H - 1, int(np.ceil(ay.max())))
            if x1 < x0 or y1 < y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            den = (ay[1] - ay[2]) * (ax[0] - ax[2]) + (ax[2] - ax[1]) * (ay[0] - ay[2])
            if abs(den) < 1e-9:
                continue
            l0 = ((ay[1] - ay[2]) * (gx - ax[2]) + (ax[2] - ax[1]) * (gy - ay[2])) / den
            l1 = ((ay[2] - ay[0]) * (gx - ax[2]) + (ax[0] - ax[2]) * (gy - ay[2])) / den
            l2 = 1 - l0 - l1
            inside = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
            if not inside.any():
                continue
            z = l0 * pts[tri[0], 2] + l1 * pts[tri[1], 2] + l2 * pts[tri[2], 2]
            u = l0 * uv[tri[0], 0] + l1 * uv[tri[1], 0] + l2 * uv[tri[2], 0]
            v = l0 * uv[tri[0], 1] + l1 * uv[tri[1], 1] + l2 * uv[tri[2], 1]
            tx = np.clip((u * tex_a.shape[1]).astype(int), 0, tex_a.shape[1] - 1)
            ty = np.clip((v * tex_a.shape[0]).astype(int), 0, tex_a.shape[0] - 1)
            sample = tex_a[ty, tx]
            col = sample[..., :3] * light[side]
            if glow_a is not None:
                g = glow_a[ty, tx]
                col = np.minimum(col + g[..., :3] * (g[..., 3:] / 255), 255)      # as in game: the eyes layer adds its light
            sub_z = zbuf[y0:y1 + 1, x0:x1 + 1]
            vis = inside & (z < sub_z) & (sample[..., 3] > 20)
            alpha = sample[..., 3:] / 255
            sub = buf[y0:y1 + 1, x0:x1 + 1]
            sub[vis] = (col * alpha + sub * (1 - alpha))[vis]
            opaque = vis & (sample[..., 3] > 200)
            sub_z[opaque] = z[opaque]
    return Image.fromarray(np.clip(buf, 0, 255).astype(np.uint8))


def main():
    preview = sys.argv[sys.argv.index('--preview') + 1] if '--preview' in sys.argv else None
    only = sys.argv[sys.argv.index('--only') + 1].split(',') if '--only' in sys.argv else None
    os.makedirs(os.path.join(ASSETS, 'textures/entity'), exist_ok=True)
    os.makedirs(JAVA, exist_ok=True)
    for name in MODELS:
        if only and name not in only:
            continue
        parts, anims, tw, th, tex, glow = build(name)
        tex.save(os.path.join(ASSETS, f'textures/entity/{name}.png'), optimize=True)
        if name == 'crashout':  # the stone version Jagg throws
            grey = ImageEnhance.Contrast(tex.convert('L')).enhance(0.75).point(lambda v: min(255, int(v * 0.9 + 30)))
            Image.merge('RGBA', (grey, grey, grey, tex.getchannel('A'))).save(
                os.path.join(ASSETS, 'textures/entity/crashout_statue.png'), optimize=True)
        if glow:
            glow.save(os.path.join(ASSETS, f'textures/entity/{name}_glow.png'), optimize=True)
        with open(os.path.join(JAVA, class_name(name) + '.java'), 'w') as f:
            f.write(java_model(name, parts, anims, tw, th, glow is not None))
        if preview:
            os.makedirs(preview, exist_ok=True)
            sheet = Image.new('RGB', (840, 520))
            sheet.paste(render(parts, tex, glow, tw, th, 0), (0, 0))
            sheet.paste(render(parts, tex, glow, tw, th, 35), (420, 0))
            sheet.save(os.path.join(preview, name + '.png'))
        print(name, tw, th, tex.size)


if __name__ == '__main__':
    main()
