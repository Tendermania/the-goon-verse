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


# ------------------------------------------------------------------ Nico Cockroach
def roach():
    a = Set()
    shell, dark, tan = M('8b4a20', 'chitin'), M('3a1a0a', 'chitin'), M('d8a060')
    eye = M('3ae07a', 'glow')
    base_helmet(a, shell, dark)
    a.mirror('helmet', 'head', -3.8, 30, -5.2, 2.4, 1.4, 0.7, eye, glow=True)
    a.mirror('helmet', 'head', -5.2, 24.6, -4.8, 1.3, 3.4, 1.8, tan)  # mandibles
    a.mirror('helmet', 'head', -4.4, 24, -5.4, 1.4, 1.2, 1.4, tan)
    for s in (-1, 1):
        a.horn('helmet', 'head', [(s * 2, 33, -3, 1.3), (s * 5, 37, -3, 1.1), (s * 9, 39, -1, 0.9),
                                  (s * 12, 36, 1, 0.8), (s * 13, 31, 2, 0.7)], shell, tip=eye)
    base_chest(a, shell)
    for i, y in enumerate((15.2, 17.8, 20.4)):
        a.box('chestplate', 'body', -3.4 - i * 0.4, y, -3.4, 6.8 + i * 0.8, 2.2, 1, tan if i == 1 else dark)
    a.box('chestplate', 'body', -1.2, 20.8, -3.8, 2.4, 2.4, 0.6, eye, glow=True)
    a.mirror('chestplate', 'body', -4.2, 12, 2.6, 3.9, 12, 1.2, dark)   # folded wing cases
    a.mirror('chestplate', 'body', -3.4, 9.6, 2.8, 2.4, 2.6, 0.9, shell)
    a.pair('chestplate', 'arm', -9.6, 22.4, -3.2, 5.6, 2.8, 6.4, shell)
    a.pair('chestplate', 'arm', -10.4, 21.6, -2.4, 2, 2, 4.8, dark)
    a.pair('chestplate', 'arm', -10.8, 24, -0.6, 1.2, 2.6, 1.2, tan)
    a.pair('chestplate', 'arm', -8.5, 12.6, -2.6, 4.9, 4.6, 5.2, shell)
    for y in (13, 15.2):
        a.pair('chestplate', 'arm', -10, y, -0.6, 1.6, 0.9, 1.2, tan)  # leg spines
    base_legs(a, shell, dark, eye)
    a.pair('leggings', 'leg', -4.7, 6, -3, 4.4, 2.6, 1, dark)
    for y in (5, 7.4, 9.8):
        a.pair('leggings', 'leg', -5.4, y, -0.5, 1.2, 0.9, 1, tan)
    base_boots(a, shell, dark, tan)
    a.pair('boots', 'leg', -4, -0.2, -4.6, 1.1, 1.1, 1.3, tan)
    a.pair('boots', 'leg', -1.6, -0.2, -4.6, 1.1, 1.1, 1.3, tan)
    return a


# ------------------------------------------------------------------ Comedy Professor
def buttons(d, w, h):
    for y in range(int(h * 0.55), h - 4, max(1, int(h * 0.14))):
        d.ellipse([w / 2 + 2, y, w / 2 + 7, y + 5], fill=(242, 200, 80, 255))


def shirt_front(d, w, h):
    d.polygon([(w * 0.24, 0), (w * 0.76, 0), (w * 0.5, h * 0.55)], fill=(232, 224, 208, 255))
    d.line([(w * 0.24, 0), (w * 0.5, h * 0.55), (w * 0.76, 0)], fill=(154, 112, 80, 255), width=3)
    d.rectangle([w * 0.12, h * 0.7, w * 0.34, h * 0.73], fill=(46, 28, 18, 255))
    buttons(d, w, h)


def tweed():
    a = Set()
    wool, lapel, board = M('6a4630', 'tweed'), M('815638', 'tweed'), M('2a2432', 'cloth')
    gold, red, white = M('f2c040'), M('c0282c'), M('e8e0d0', 'cloth')
    a.box('helmet', 'head', -4.6, 31, -4.6, 9.2, 2, 9.2, board)
    a.box('helmet', 'head', -7, 33, -7, 14, 1, 14, board)
    a.box('helmet', 'head', -1, 34, -1, 2, 0.8, 2, gold)
    a.box('helmet', 'head', 0, 34, -0.4, 6.6, 0.4, 0.8, gold)
    a.box('helmet', 'head', 6.4, 29, -0.6, 1, 5.4, 1, gold)
    a.box('helmet', 'head', 6.1, 27, -0.9, 1.6, 2.2, 1.6, gold)
    for x, y, w, h in ((0.6, 29.6, 3.2, 0.5), (0.6, 26.8, 3.2, 0.5), (0.6, 27.3, 0.5, 2.3), (3.3, 27.3, 0.5, 2.3)):
        a.box('helmet', 'head', x, y, -4.8, w, h, 0.5, gold)  # the monocle
    a.box('helmet', 'head', 3.6, 24, -4.8, 0.35, 3, 0.35, gold)
    base_chest(a, wool)
    a.box('chestplate', 'body', -4.65, 14.6, -2.85, 9.3, 9.9, 0.4, wool, decal=shirt_front)
    a.mirror('chestplate', 'body', -3, 22.6, -3.5, 2.6, 2, 0.8, red)
    a.box('chestplate', 'body', -0.8, 22.8, -3.7, 1.6, 1.6, 0.8, M('8a1418'))
    a.mirror('chestplate', 'body', -4.8, 20, -3.1, 1.6, 4.4, 0.5, lapel)
    a.box('chestplate', 'body', -3.6, 10.6, 2.2, 7.2, 4.2, 0.6, wool)  # coat tail
    a.pair('chestplate', 'arm', -8.4, 14, -2.45, 4.8, 5.2, 4.9, wool)
    a.pair('chestplate', 'arm', -8.55, 12.8, -2.6, 5.1, 1.3, 5.2, white)
    a.pair('chestplate', 'arm', -8.9, 17, -1.2, 0.5, 2.4, 2.4, lapel)  # elbow patch
    base_legs(a, M('5a3c2a', 'tweed'), M('2e1c12', 'leather'), gold)
    base_boots(a, M('6a3018', 'leather'), M('2e1c12'), white)
    a.pair('boots', 'leg', -3.2, 3, -2.85, 2.4, 0.6, 0.4, gold)
    return a


# ------------------------------------------------------------------ Night Stalker
def scratches(d, w, h):
    for i in range(3):
        d.line([(w * 0.55 + i * 8, h * 0.15), (w * 0.8 + i * 8, h * 0.6)], fill=(20, 6, 8, 255), width=3)


def stalker():
    a = Set()
    knit, band = M('23222c', 'wrap'), M('34323e', 'cloth')
    sweater, black = M('a01c22', 'stripes'), M('15141a', 'leather')
    lens, steel, brass = M('ff4050', 'glow'), M('dce2ee'), M('6a5030')
    a.box('helmet', 'head', -4.6, 30.6, -4.6, 9.2, 3, 9.2, knit)
    a.box('helmet', 'head', -4, 33.4, -3.6, 8, 2, 8, knit)
    a.box('helmet', 'head', -2.6, 35.2, -1, 5.2, 1.6, 5.6, knit)
    a.box('helmet', 'head', -4.9, 29.8, -4.9, 9.8, 2, 9.8, band)
    a.box('helmet', 'head', -4.7, 26, 3.2, 9.4, 4, 1.5, M('16121a', 'cloth'))
    for x in (-3.8, 0.6):  # square glasses
        for dx, dy, w, h in ((0, 2.3, 3.2, 0.5), (0, 0, 3.2, 0.5), (0, 0.4, 0.5, 2), (2.7, 0.4, 0.5, 2)):
            a.box('helmet', 'head', x + dx, 26.6 + dy, -4.75, w, h, 0.5, black)
        a.box('helmet', 'head', x + 0.6, 27.2, -4.35, 2, 1.6, 0.2, lens, glow=True)
    a.box('helmet', 'head', -0.7, 28.2, -4.75, 1.4, 0.4, 0.5, black)
    a.mirror('helmet', 'head', -4.8, 28.2, -4.6, 0.5, 0.5, 5, black)
    base_chest(a, sweater)
    a.box('chestplate', 'body', -4.65, 14.6, -2.8, 9.3, 9.9, 0.3, sweater, decal=scratches)
    a.box('chestplate', 'body', -3, 23.4, -3, 6, 1.6, 6, band)
    a.pair('chestplate', 'arm', -8.35, 16.4, -2.35, 4.7, 2.8, 4.7, sweater)
    a.pair('chestplate', 'arm', -8.35, 12.8, -2.35, 4.7, 3.6, 4.7, M('6a2028', 'wrap'))
    # the bladed glove, right hand only
    a.box('chestplate', 'right_arm', -8.6, 11.2, -2.6, 5.2, 3, 5.2, brass)
    for z in (-2, -0.6, 0.8, 2):
        a.box('chestplate', 'right_arm', -8, 8.6, z - 0.3, 0.7, 2.8, 0.7, brass)
        a.box('chestplate', 'right_arm', -8, 3.6, z - 0.2, 0.5, 5, 0.5, steel)
    base_legs(a, M('24232e', 'cloth'), black, steel)
    a.pair('leggings', 'leg', -4.45, 6.6, -2.55, 4.8, 0.7, 5.1, M('a01c22'))
    base_boots(a, M('2e2c38', 'leather'), M('c8ccd8'), black)
    for y in (1.6, 3):
        a.pair('boots', 'leg', -3.6, y, -2.85, 3.2, 0.5, 0.4, M('a01c22'))
    return a


# ------------------------------------------------------------------ MurphyQuest
def drip(d, w, h):
    ink = (22, 22, 29, 255)
    d.ellipse([w * 0.3, h * 0.16, w * 0.7, h * 0.5], fill=ink)
    for x, end in ((0.34, 0.74), (0.46, 0.86), (0.6, 0.66)):
        d.rectangle([w * x, h * 0.36, w * (x + 0.06), h * end], fill=ink)
        d.ellipse([w * x - 1, h * end - 3, w * (x + 0.06) + 1, h * end + 3], fill=ink)


def quest():
    a = Set()
    grey, dark, stone = M('8a8a94', 'stone'), M('34343e', 'stone'), M('65656f', 'stone')
    gem, visor = M('48a0ff', 'glow'), M('f0f8ff', 'glow')
    base_helmet(a, grey, dark)
    a.box('helmet', 'head', -1.2, 30, -5.2, 2.4, 3.6, 10.2, dark)
    a.box('helmet', 'head', -4.6, 26.8, -5, 9.2, 2.4, 0.8, M('16161e'))
    a.mirror('helmet', 'head', -3.6, 27.4, -5.2, 2.8, 1.2, 0.4, visor, glow=True)
    a.box('helmet', 'head', -2.6, 24, -5, 5.2, 2.6, 1.2, stone)
    a.mirror('helmet', 'head', -5.4, 26.4, -1, 0.9, 3, 3, dark)
    a.mirror('helmet', 'head', -5.8, 27.2, -0.2, 0.5, 1.4, 1.4, gem, glow=True)
    base_chest(a, grey)
    a.box('chestplate', 'body', -4.7, 16, -3.3, 9.4, 8.6, 0.8, grey, decal=drip)
    a.box('chestplate', 'body', -5, 14, -3.1, 10, 2, 6.2, dark)
    a.box('chestplate', 'body', -3.6, 17, 2.6, 7.2, 6.4, 1.4, stone)
    a.pair('chestplate', 'arm', -11.2, 20.6, -3.9, 7.6, 5.4, 7.8, stone)   # the pauldrons
    a.pair('chestplate', 'arm', -11.6, 24.8, -3.2, 6.4, 1.8, 6.4, grey)
    a.pair('chestplate', 'arm', -11.8, 22, -1.4, 0.7, 2.8, 2.8, gem, glow=True)
    a.pair('chestplate', 'arm', -8.6, 12.4, -2.7, 5, 5, 5.4, dark)
    a.box('chestplate', 'right_arm', -10, 10.6, -3.6, 6.4, 5.4, 7.2, stone)  # the gauntlet
    a.box('chestplate', 'right_arm', -8.4, 12, -4, 3.2, 3.2, 0.5, gem, glow=True)
    a.box('chestplate', 'right_arm', -10.4, 12, -1.6, 0.5, 3.2, 3.2, gem, glow=True)
    base_legs(a, M('2a2a34', 'cloth'), dark, gem)
    a.pair('leggings', 'leg', -4.9, 7, -3.2, 5, 4.4, 1.2, grey)
    a.pair('leggings', 'leg', -5.1, 7.4, -2, 0.9, 4, 4, stone)
    a.pair('leggings', 'leg', -3.2, 8.4, -3.5, 1.6, 1.6, 0.4, gem, glow=True)
    base_boots(a, dark, M('23232b'), grey)
    a.pair('boots', 'leg', -4.7, 0.2, -4, 5.4, 2.6, 2, stone)
    a.pair('boots', 'leg', -3, 2.8, -3, 2, 2, 0.5, gem, glow=True)
    return a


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


SETS = {'pixel': roach, 'tweed': tweed, 'dreamweave': stalker, 'titan': quest, 'regalia': regalia}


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


def write(assets):
    out = ['package com.nicoverse.client.model;', '', '// Generated by tools/armor.py - edit that instead.',
           'import net.minecraft.client.model.HumanoidModel;', 'import net.minecraft.client.model.geom.PartPose;',
           'import net.minecraft.client.model.geom.builders.*;', '', 'public final class ArmorData {']
    cases, glowing = [], []
    for name in SETS:
        a, tw, th, tex, glow = build(name)
        tex.save(os.path.join(assets, f'textures/models/armor/{name}.png'), optimize=True)
        if glow:
            glow.save(os.path.join(assets, f'textures/models/armor/{name}_glow.png'), optimize=True)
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
