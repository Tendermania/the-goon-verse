"""Jagg's worn armor, frozen in the look it has: armor.py draws the other sets.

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
from weapons import M, paint  # noqa: E402

ROOT = os.path.dirname(HERE)
S = 4  # texels per model unit
PIVOT = {'head': (0, 24, 0), 'body': (0, 24, 0), 'right_arm': (-5, 22, 0), 'left_arm': (5, 22, 0),
         'right_leg': (-1.9, 12, 0), 'left_leg': (1.9, 12, 0)}
SLOTS = ('helmet', 'chestplate', 'leggings', 'boots')


class Set:
    def __init__(self):
        self.parts = {s: {p: [] for p in PIVOT} for s in SLOTS}

    def box(self, slot, part, x, y, z, w, h, d, mat, decal=None, glow=False):
        c = C(x, y, z, w, h, d, mat)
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

    def horn(self, slot, part, pts, mat, tip=None, glow=False):
        """A chain of shrinking blocks along points (x, y, z, size)."""
        cubes = []
        for i, ((ax, ay, az, asz), (bx, by, bz, bsz)) in enumerate(zip(pts, pts[1:])):
            for k in range(6):
                t = k / 6
                sz = asz + (bsz - asz) * t
                last = tip and i == len(pts) - 2 and k == 5
                self.box(slot, part, ax + (bx - ax) * t - sz / 2, ay + (by - ay) * t - sz / 2,
                         az + (bz - az) * t - sz / 2, sz, sz, sz, tip if last else mat, glow=glow or bool(last))
        return cubes


def base_helmet(a, mat, trim, brow=True):
    a.box('helmet', 'head', -4.7, 31, -4.7, 9.4, 1.9, 9.4, mat)
    a.box('helmet', 'head', -4.7, 25, 3.2, 9.4, 6, 1.5, mat)
    a.mirror('helmet', 'head', -4.7, 25, -2.2, 1.5, 6, 5.4, mat)
    if brow:
        a.box('helmet', 'head', -4.8, 29.8, -4.9, 9.6, 1.5, 1.6, trim)


def base_chest(a, mat, sleeve=None):
    a.box('chestplate', 'body', -4.6, 14.6, -2.7, 9.2, 9.9, 5.4, mat)
    a.pair('chestplate', 'arm', -8.6, 19, -2.7, 5, 5.4, 5.4, sleeve or mat)


def base_legs(a, mat, belt, buckle):
    a.box('leggings', 'body', -4.45, 11.6, -2.5, 8.9, 3.2, 5, belt)
    a.box('leggings', 'body', -1.2, 11.8, -2.9, 2.4, 2.4, 0.5, buckle)
    a.pair('leggings', 'leg', -4.35, 4.4, -2.4, 4.6, 7.6, 4.8, mat)


def base_boots(a, mat, sole, cuff):
    a.pair('boots', 'leg', -4.45, 0.6, -2.6, 4.9, 4.4, 5.2, mat)
    a.pair('boots', 'leg', -4.45, -0.2, -3.5, 4.9, 1, 6.2, sole)
    a.pair('boots', 'leg', -4.6, 4.6, -2.75, 5.2, 1.2, 5.5, cuff)


# ------------------------------------------------------------------ Jagg
def sigil(d, w, h):
    red = (176, 28, 20, 255)
    cx = w / 2
    d.arc([cx - w * 0.2, h * 0.06, cx + w * 0.2, h * 0.5], 0, 180, fill=red, width=5)
    d.rectangle([cx - 3, h * 0.1, cx + 2, h * 0.62], fill=red)


def regalia():
    a = Set()
    white, red, deep = M('e4e0d8'), M('b8241a', 'cloth'), M('8a100c', 'cloth')
    gold, ruby, eye = M('e8c860'), M('ff3030', 'glow'), M('ff6040', 'glow')
    base_helmet(a, white, gold)
    for x, h in ((-4.6, 3.4), (-2.4, 2.2), (-0.8, 4.6), (1.2, 2.2), (3.4, 3.4)):
        a.box('helmet', 'head', x, 32.4, -4.8, 1.3, h, 1.3, gold)
    a.mirror('helmet', 'head', -4.9, 32.4, -1, 1.1, 3, 1.3, gold)
    a.mirror('helmet', 'head', -4.9, 32.4, 3, 1.1, 2.4, 1.3, gold)
    a.box('helmet', 'head', -1.1, 30.4, -5.3, 2.2, 2.2, 0.6, ruby, glow=True)
    a.mirror('helmet', 'head', -4.8, 24.6, -4.8, 1.8, 4.6, 1.6, white)  # cheek guards
    a.box('helmet', 'head', -0.6, 26.4, -5, 1.2, 3.6, 0.6, gold)
    base_chest(a, red)
    a.box('chestplate', 'body', -4.8, 18.4, -3.4, 9.6, 6.2, 0.9, white, decal=sigil)
    a.box('chestplate', 'body', -5, 17.6, -3.6, 10, 0.9, 1, gold)
    a.pair('chestplate', 'arm', -11, 21.4, -3.6, 7.4, 3.8, 7.2, white)
    a.pair('chestplate', 'arm', -11.4, 20.8, -3.9, 7.8, 0.8, 7.8, gold)
    a.pair('chestplate', 'arm', -10.2, 25, -2.6, 5.2, 1.6, 5.2, white)
    a.pair('chestplate', 'arm', -8.5, 15.6, -2.55, 4.9, 3.6, 5.1, red)
    a.pair('chestplate', 'arm', -8.7, 12.4, -2.8, 5.3, 3.4, 5.6, white)
    a.box('chestplate', 'body', -6, 21.6, 2.8, 12, 2.6, 1.2, red)
    a.box('chestplate', 'body', -6.4, 7, 3.2, 12.8, 14.8, 0.8, red)     # the cape
    a.box('chestplate', 'body', -7, 3, 3.6, 14, 4.2, 0.8, deep)
    base_legs(a, red, gold, ruby)
    a.box('leggings', 'body', -2.4, 6, -3.2, 4.8, 6, 0.6, M('b8b0a0', 'wrap'))
    a.pair('leggings', 'leg', -4.55, 4.4, -2.65, 4.9, 2.6, 5.3, white)
    base_boots(a, white, M('8a8274'), red)
    a.pair('boots', 'leg', -3.1, 2.2, -2.9, 2.2, 2.2, 0.4, ruby, glow=True)
    return a


SETS = {'regalia': regalia}


# ------------------------------------------------------------------ atlas + java
# the glowing inlay or trim each set carries on its larger plates
ACCENT = {'pixel': (90, 255, 150), 'tweed': (222, 184, 110), 'dreamweave': (255, 70, 80), 'titan': (90, 176, 255),
          'regalia': (238, 196, 84)}


def inlay(tile, name, mat, rng):
    """Boss-themed ornament: chitin circuit veins, stitched seams, stone runes, gilt filigree."""
    col = ACCENT[name]
    h, w = tile.shape[:2]
    if col is None or w < 14 or h < 14 or mat[1] in ('glow', 'stripes') or name == 'dreamweave' and w < 20:
        return tile
    im = Image.fromarray(tile.copy(), 'RGBA')
    d = ImageDraw.Draw(im)
    c = col + (255,)
    if name == 'regalia':
        d.rectangle([2, 2, w - 3, h - 3], outline=c)
        for x, y, sx, sy in ((2, 2, 1, 1), (w - 3, 2, -1, 1), (2, h - 3, 1, -1), (w - 3, h - 3, -1, -1)):
            d.line([(x, y + 4 * sy), (x + 4 * sx, y)], fill=c)
            d.point((x + 3 * sx, y + 3 * sy), fill=c)
    elif name == 'tweed':
        for y in range(4, h - 4, 5):
            d.line([(3, y), (3, y + 2)], fill=c)
            d.line([(w - 4, y), (w - 4, y + 2)], fill=c)
    else:  # runes and veins that run in right angles and end in a node
        x, y = int(rng.integers(3, w // 2)), 2
        pts = [(x, y)]
        while y < h - 6:
            y += int(rng.integers(3, 7))
            pts.append((x, y))
            x = int(np.clip(x + rng.integers(-5, 6), 3, w - 4))
            pts.append((x, y))
        d.line(pts, fill=c)
        d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=c)
    return np.asarray(im)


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


def build(name):
    a = SETS[name]()
    cubes = [c for s in SLOTS for p in PIVOT for c in a.parts[s][p]]
    width = 128
    pos, height = pack(cubes, width)
    while height > width:
        width *= 2
        pos, height = pack(cubes, width)
    atlas = np.zeros((height * S, width * S, 4), np.uint8)
    glow = np.zeros_like(atlas)
    rng = np.random.default_rng(zlib.crc32(name.encode()))
    home = {id(c): [o for s in SLOTS for o in a.parts[s][p]] for s in SLOTS for p in PIVOT for c in a.parts[s][p]}
    for c, (u, v) in zip(cubes, pos):
        c.uv = (u, v)
        for side, (fx, fy, fw, fh) in face_rects(u, v, *c.s).items():
            x0, y0 = int(round(fx * S)), int(round(fy * S))
            w, h = int(round((fx + fw) * S)) - x0, int(round((fy + fh) * S)) - y0
            if w <= 0 or h <= 0:
                continue
            tile = paint(c.mat, w, h, rng)
            if c.mat[1] != 'glow':
                tile = occlusion(tile, c, side, home[id(c)])
            tile = inlay(tile, name, c.mat, rng)
            if c.decal and side == 'front':
                im = Image.fromarray(tile, 'RGBA')
                c.decal(ImageDraw.Draw(im), w, h)
                tile = np.asarray(im)
            atlas[y0:y0 + h, x0:x0 + w] = tile
            if c.lit:
                glow[y0:y0 + h, x0:x0 + w] = tile
            elif name in ('pixel', 'titan', 'dreamweave'):  # the inlays themselves burn
                m = (tile[..., :3] == ACCENT[name]).all(-1)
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


