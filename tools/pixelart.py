"""32x32 inventory icons: layered shapes, each auto-lit from the top left and outlined."""
import numpy as np
from PIL import Image, ImageDraw

N = 32


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def tone(c, k):
    """k > 0 lightens toward a warm white, k < 0 darkens toward a cool shadow."""
    target = np.array((255, 248, 224) if k > 0 else (14, 6, 34), np.float32)
    return c + (target - c) * abs(k)


def mirror(pts):
    """A left half outline (top to bottom) made symmetric."""
    return list(pts) + [(N - 1 - x, y) for x, y in reversed(pts)]


class Icon:
    def __init__(self):
        self.a = np.zeros((N, N, 4), np.float32)

    def _mask(self, fn):
        m = Image.new('L', (N, N))
        fn(ImageDraw.Draw(m))
        return np.asarray(m) > 127

    def layer(self, fn, colour, edge=True, flat=False, light=1.0):
        m = self._mask(fn)
        if not m.any():
            return self
        c = rgb(colour)
        ys = np.nonzero(m)[0]
        lo, hi = ys.min(), max(ys.max(), ys.min() + 1)
        grad = np.linspace(0, 1, N)
        grad = np.clip((np.arange(N) - lo) / (hi - lo), 0, 1)
        pad = np.pad(m, 1)
        up, down = pad[:-2, 1:-1], pad[2:, 1:-1]
        left, right = pad[1:-1, :-2], pad[1:-1, 2:]
        for y, x in zip(*np.nonzero(m)):
            k = 0.0 if flat else (0.20 - 0.46 * grad[y]) * light
            if not flat:
                if not up[y, x] or not left[y, x]:
                    k += 0.32 * light
                elif not down[y, x] or not right[y, x]:
                    k -= 0.30
                elif (x + y) % 7 == 0:
                    k += 0.07
            self.a[y, x, :3] = tone(c, max(-0.75, min(0.8, k)))
            self.a[y, x, 3] = 255
        if edge:  # a coloured outline, only where the layer borders other paint or air
            ring = (up | down | left | right) & ~m
            self.a[ring, :3] = tone(c, -0.72)
            self.a[ring, 3] = 255
        return self

    def poly(self, pts, colour, **kw):
        return self.layer(lambda d: d.polygon(pts, fill=255), colour, **kw)

    def sym(self, pts, colour, **kw):
        return self.poly(mirror(pts), colour, **kw)

    def rect(self, x0, y0, x1, y1, colour, **kw):
        return self.layer(lambda d: d.rectangle([x0, y0, x1, y1], fill=255), colour, **kw)

    def oval(self, x0, y0, x1, y1, colour, **kw):
        return self.layer(lambda d: d.ellipse([x0, y0, x1, y1], fill=255), colour, **kw)

    def ring(self, x0, y0, x1, y1, width, colour, **kw):
        return self.layer(lambda d: d.ellipse([x0, y0, x1, y1], outline=255, width=width), colour, **kw)

    def line(self, pts, colour, width=1, **kw):
        kw.setdefault('edge', False)
        kw.setdefault('flat', True)
        return self.layer(lambda d: d.line(pts, fill=255, width=width), colour, **kw)

    def dot(self, x, y, colour):
        self.a[y, x, :3] = rgb(colour)
        self.a[y, x, 3] = 255
        return self

    def dots(self, pts, colour):
        for x, y in pts:
            self.dot(x, y, colour)
        return self

    def both(self, pts, colour):
        return self.dots(list(pts) + [(N - 1 - x, y) for x, y in pts], colour)

    def gem(self, x, y, r, colour):
        self.layer(lambda d: d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=255), colour)
        return self.dot(x - (r > 1), y - (r > 1), 'ffffff')

    def image(self):
        return Image.fromarray(np.clip(self.a, 0, 255).astype(np.uint8), 'RGBA')


# ================================================================ armor
# ---- Nico Cockroach: glossy amber chitin, antennae, green pixel eyes
def roach_helmet():
    i = Icon()
    i.line([(12, 9), (9, 4), (4, 2), (2, 5)], '8a4a22', 2, edge=True)
    i.line([(19, 9), (22, 4), (27, 2), (29, 5)], '8a4a22', 2, edge=True)
    i.sym([(15, 7), (10, 9), (7, 13), (6, 20), (8, 26), (11, 27), (11, 20), (15, 19)], '8b4a20')
    i.sym([(15, 8), (12, 10), (11, 15), (15, 18)], 'b26a30')
    i.sym([(15, 20), (12, 20), (12, 24), (15, 22)], '2a1208', edge=False)
    i.poly([(8, 16), (13, 17), (13, 19), (9, 19)], '3ae07a').poly([(23, 16), (18, 17), (18, 19), (22, 19)], '3ae07a')
    i.poly([(9, 25), (12, 25), (14, 30), (11, 29)], 'd8a060').poly([(22, 25), (19, 25), (17, 30), (20, 29)], 'd8a060')
    return i.both([(10, 11), (9, 12)], 'ffe0b0')


def roach_chestplate():
    i = Icon()
    i.sym([(15, 7), (11, 5), (7, 4), (2, 7), (1, 13), (4, 15), (8, 13), (8, 24), (11, 28), (15, 29)], '8b4a20')
    i.sym([(10, 7), (6, 5), (3, 7), (2, 11), (6, 12), (10, 10)], 'a85c28')
    i.sym([(15, 9), (10, 11), (10, 16), (15, 18)], 'c07a3a')
    for y in (19, 22, 25):
        i.sym([(15, y), (11, y - 1), (11, y + 1), (15, y + 2)], 'a05a28')
    i.line([(15, 9), (15, 27)], '2a1208').line([(16, 9), (16, 27)], '2a1208')
    i.gem(15, 13, 3, '3ae07a')
    return i.both([(4, 6), (3, 8), (11, 12)], 'ffe0b0')


def roach_leggings():
    i = Icon()
    i.sym([(15, 3), (8, 3), (7, 9), (6, 28), (12, 29), (13, 16), (15, 14)], '7a3c1a')
    i.sym([(15, 3), (8, 3), (8, 6), (15, 7)], 'b26a30')
    i.sym([(12, 14), (7, 13), (7, 19), (10, 22), (12, 19)], 'a05a28')
    i.sym([(6, 22), (3, 20), (6, 25)], 'd8a060')
    i.gem(15, 5, 2, '3ae07a')
    return i.both([(9, 15), (8, 16)], 'ffe0b0')


def roach_boots():
    i = Icon()
    for x0, f in ((3, 1), (18, -1)):
        i.rect(x0 + 1, 8, x0 + 9, 22, '7a3c1a')
        i.poly([(x0 + 1, 21), (x0 + 9, 21), (x0 + (11 if f < 0 else 10), 27), (x0 - (0 if f < 0 else 1), 27)], 'a05a28')
        i.rect(x0, 7, x0 + 10, 10, 'b26a30')
        i.line([(x0 + 2, 15), (x0 + 8, 15)], '2a1208')
    i.poly([(3, 14), (0, 11), (3, 18)], 'd8a060').poly([(28, 14), (31, 11), (28, 18)], 'd8a060')
    return i.both([(3, 27), (6, 27), (9, 27)], '3ae07a')


# ---- Comedy Professor: tweed, bow tie, mortarboard
def tweed_helmet():
    i = Icon()
    i.sym([(15, 14), (9, 15), (8, 24), (15, 22)], '4a2a18')
    i.sym([(15, 4), (1, 11), (15, 18)], '2c2430')
    i.sym([(15, 17), (9, 14), (9, 19), (15, 22)], '1c1620')
    i.line([(16, 11), (26, 13), (27, 22)], 'f2b830', 1)
    i.rect(25, 22, 29, 27, 'f2b830').line([(26, 24), (26, 28)], 'a8741a').line([(28, 24), (28, 28)], 'a8741a')
    i.gem(15, 11, 2, 'c0282c')
    i.ring(17, 20, 25, 28, 2, 'f2c850')
    return i.dot(20, 22, 'e0f8ff').dot(19, 23, 'e0f8ff')


def tweed_chestplate():
    i = Icon()
    i.sym([(15, 6), (10, 3), (5, 5), (1, 14), (2, 24), (7, 24), (8, 15), (8, 28), (15, 29)], '6a4630')
    i.sym([(15, 5), (11, 5), (15, 21)], 'e8e0d0')
    i.sym([(11, 4), (8, 6), (10, 9), (8, 11), (14, 21)], '815638')
    i.sym([(15, 8), (10, 5), (10, 12), (15, 9)], 'c0282c')
    i.rect(14, 7, 17, 10, '8a1418')
    i.both([(4, 9), (3, 15), (10, 19), (11, 25), (6, 6), (12, 15)], '9a7050')
    i.rect(1, 22, 7, 24, 'e8e0d0').rect(24, 22, 30, 24, 'e8e0d0')
    i.rect(9, 22, 12, 23, '3a2418').rect(19, 16, 22, 18, 'c0282c')
    return i.dots([(15, 23), (15, 26)], 'f2c850')


def tweed_leggings():
    i = Icon()
    i.sym([(15, 3), (9, 3), (8, 9), (7, 29), (13, 29), (14, 15), (15, 14)], '5a3c2a')
    i.rect(8, 3, 23, 6, '2e1c12').rect(14, 3, 17, 6, 'f2c850')
    i.line([(10, 9), (10, 27)], '7a543a').line([(21, 9), (21, 27)], '7a543a')
    i.both([(12, 12), (9, 18), (11, 22)], '8a6448')
    return i.line([(15, 8), (15, 13)], '2e1c12')


def tweed_boots():
    i = Icon()
    for x0, toe in ((3, -2), (18, 2)):
        i.rect(x0 + 1, 10, x0 + 9, 21, 'e8e0d0')
        i.poly([(x0 + 1, 20), (x0 + 9, 20), (x0 + 10 + max(toe, 0), 27), (x0 + min(toe, 0), 27)], '6a3018')
        i.rect(x0, 9, x0 + 10, 11, '2e1c12')
        i.dots([(x0 + 4, 13), (x0 + 4, 16), (x0 + 4, 19)], 'f2c850')
    return i.both([(4, 23), (5, 23)], 'ffd8b0')


# ---- Night Stalker: beanie and glasses, red and green sweater, claws
def stalker_helmet():
    i = Icon()
    i.sym([(15, 3), (9, 5), (6, 11), (6, 16), (15, 16)], '23222c')
    i.sym([(15, 14), (5, 15), (5, 20), (15, 20)], '34323e')
    for x in range(7, 26, 3):
        i.line([(x, 16), (x, 19)], '18171f')
    i.line([(13, 11), (15, 7)], 'e8e8f0').line([(16, 11), (18, 7)], 'e8e8f0').line([(19, 11), (20, 9)], 'e8e8f0')
    i.rect(5, 22, 14, 28, '15141a').rect(17, 22, 26, 28, '15141a')
    i.rect(7, 24, 12, 26, '5a1018', edge=False).rect(19, 24, 24, 26, '5a1018', edge=False)
    i.line([(14, 23), (17, 23)], '15141a')
    return i.both([(8, 24), (9, 25)], 'ff4050')


def stalker_chestplate():
    i = Icon()
    body = [(15, 6), (11, 3), (6, 5), (1, 15), (1, 25), (7, 25), (8, 15), (9, 29), (15, 29)]
    i.sym(body, 'a01c22')
    m = i.a[..., 3] > 0
    stripes = np.zeros_like(m)
    for y in range(9, 30, 6):
        stripes[y:y + 3] = True
    for y, x in zip(*np.nonzero(m & stripes)):
        k = -0.05 if x < 16 else -0.2
        i.a[y, x, :3] = tone(rgb('1f5a34'), k)
    i.sym([(15, 7), (11, 3), (12, 7), (15, 9)], '23222c')
    i.line([(20, 10), (25, 17)], '12060a').line([(22, 9), (27, 16)], '12060a').line([(18, 12), (22, 18)], '12060a')
    i.rect(1, 24, 7, 27, 'b88860')
    i.rect(24, 24, 30, 27, '6a5030')
    for x in (24, 26, 28, 30):
        i.line([(x, 27), (x, 31)], 'd8dce8')
    return i


def stalker_leggings():
    i = Icon()
    i.sym([(15, 3), (9, 3), (8, 9), (6, 29), (12, 29), (14, 15), (15, 14)], '24232e')
    i.rect(8, 3, 23, 5, '15141a').rect(14, 3, 17, 5, 'a8acb8')
    i.line([(9, 7), (12, 11), (9, 12)], '6a6a80').line([(22, 7), (19, 11), (22, 12)], '6a6a80')
    i.line([(8, 20), (12, 21)], 'a01c22').line([(19, 23), (23, 22)], '1f5a34')
    return i


def stalker_boots():
    i = Icon()
    for x0, toe in ((3, -2), (18, 2)):
        i.rect(x0 + 1, 8, x0 + 9, 22, '23222c')
        i.poly([(x0 + 1, 20), (x0 + 9, 20), (x0 + 10 + max(toe, 0), 27), (x0 + min(toe, 0), 27)], '2e2c38')
        i.rect(x0 + min(toe, 0), 26, x0 + 10 + max(toe, 0), 28, 'c8ccd8')
        for y in (11, 14, 17):
            i.line([(x0 + 3, y), (x0 + 7, y + 1)], 'a01c22')
    return i


# ---- MurphyQuest: grey stone, black drip mark, blue lenses
def quest_helmet():
    i = Icon()
    i.sym([(15, 4), (9, 5), (5, 10), (5, 24), (10, 27), (11, 21), (15, 21)], '80808a')
    i.sym([(15, 2), (12, 4), (11, 11), (15, 12)], '34343e')
    i.sym([(15, 12), (6, 12), (7, 19), (14, 17), (15, 18)], '16161e')
    i.rect(8, 14, 13, 16, 'f0f8ff').rect(18, 14, 23, 16, 'f0f8ff')
    i.sym([(15, 22), (12, 22), (12, 28), (15, 29)], '55555f')
    i.gem(7, 22, 2, '48a0ff').gem(24, 22, 2, '48a0ff')
    return i.line([(15, 23), (15, 27)], '16161e')


def quest_chestplate():
    i = Icon()
    i.sym([(15, 6), (10, 4), (8, 8), (8, 26), (11, 29), (15, 29)], '8a8a94')
    i.sym([(10, 2), (4, 3), (0, 8), (0, 15), (8, 15), (11, 8)], '65656f')
    i.sym([(9, 4), (4, 5), (2, 9), (8, 10)], '9a9aa4')
    i.oval(12, 10, 19, 17, '17171d')
    i.rect(12, 15, 13, 21, '17171d', edge=False).rect(18, 15, 19, 19, '17171d', edge=False)
    i.rect(15, 16, 16, 23, '17171d', edge=False)
    i.sym([(15, 24), (8, 23), (8, 26), (15, 27)], '23232b')
    i.gem(4, 12, 2, '48a0ff').gem(27, 12, 2, '48a0ff')
    return i.both([(4, 5), (10, 10)], 'e0e4f0')


def quest_leggings():
    i = Icon()
    i.sym([(15, 3), (8, 3), (7, 9), (6, 29), (13, 29), (14, 16), (15, 15)], '2a2a34')
    i.sym([(15, 3), (7, 3), (7, 7), (15, 8)], '80808a')
    i.sym([(13, 12), (7, 11), (6, 19), (12, 20)], '75757f')
    i.sym([(12, 22), (7, 22), (7, 28), (12, 28)], '4a4a55')
    i.gem(9, 15, 2, '48a0ff').gem(22, 15, 2, '48a0ff')
    return i.gem(15, 5, 2, '48a0ff')


def quest_boots():
    i = Icon()
    for x0, toe in ((3, -2), (18, 2)):
        i.rect(x0, 8, x0 + 10, 22, '3a3a45')
        i.poly([(x0, 20), (x0 + 10, 20), (x0 + 10 + max(toe, 0), 28), (x0 + min(toe, 0), 28)], '75757f')
        i.rect(x0, 7, x0 + 10, 11, '8a8a94')
        i.gem(x0 + 5, 16, 3, '48a0ff')
        i.line([(x0, 25), (x0 + 10, 25)], '23232b')
    return i


# ---- Jagg: white armor, red mantle
def regalia_helmet():
    i = Icon()
    i.sym([(15, 12), (8, 12), (6, 18), (6, 27), (10, 28), (11, 20), (15, 19)], 'd8d4cc')
    i.sym([(15, 3), (12, 9), (9, 5), (8, 11), (4, 6), (6, 15), (15, 15)], 'e8c860')
    i.sym([(15, 13), (7, 13), (7, 16), (15, 17)], 'a41c14')
    i.gem(15, 9, 3, 'e02828')
    i.rect(9, 18, 22, 21, '2a1010', edge=False)
    i.rect(10, 19, 13, 20, 'ff5030', edge=False).rect(18, 19, 21, 20, 'ff5030', edge=False)
    return i.sym([(15, 17), (14, 24), (15, 25)], 'd8d4cc').both([(7, 24), (7, 25)], 'a41c14')


def regalia_chestplate():
    i = Icon()
    i.sym([(12, 4), (6, 8), (2, 29), (8, 27), (11, 31), (15, 27)], '8a100c')
    i.sym([(15, 6), (10, 4), (8, 8), (9, 25), (12, 28), (15, 28)], 'b8241a')
    i.sym([(15, 7), (10, 5), (9, 13), (15, 18)], 'e4e0d8')
    i.sym([(10, 2), (3, 4), (0, 10), (2, 15), (9, 12), (11, 6)], 'e4e0d8')
    i.sym([(9, 4), (4, 6), (3, 9), (9, 8)], 'fbf8f2')
    i.sym([(2, 12), (9, 10), (9, 12), (2, 15)], 'e8c860')
    i.line([(13, 9), (13, 13), (15, 15), (17, 13), (17, 9)], 'b01c14', 1)
    i.line([(15, 8), (15, 14)], 'b01c14').line([(16, 8), (16, 14)], 'b01c14')
    i.sym([(15, 21), (9, 21), (9, 23), (15, 24)], 'e8c860')
    return i.gem(15, 22, 2, 'e02828')


def regalia_leggings():
    i = Icon()
    i.sym([(15, 3), (8, 3), (6, 29), (12, 29), (14, 16), (15, 15)], 'a41c14')
    i.sym([(15, 3), (8, 3), (8, 7), (15, 8)], 'd8d4cc')
    i.poly([(11, 7), (20, 7), (19, 24), (15, 28), (12, 24)], 'b8b0a0')
    for x in (13, 16, 18):
        i.line([(x, 9), (x, 23)], '8a8274')
    i.sym([(10, 20), (6, 20), (6, 28), (10, 28)], 'e4e0d8')
    return i.gem(15, 5, 3, 'e8c860')


def regalia_boots():
    i = Icon()
    for x0, toe in ((3, -2), (18, 2)):
        i.rect(x0 + 1, 8, x0 + 9, 22, 'e4e0d8')
        i.poly([(x0 + 1, 20), (x0 + 9, 20), (x0 + 10 + max(toe, 0), 28), (x0 + min(toe, 0), 28)], 'c8c0b0')
        i.rect(x0, 6, x0 + 10, 10, 'a41c14')
        i.line([(x0, 11), (x0 + 10, 11)], 'e8c860')
        i.gem(x0 + 5, 16, 3, 'e02828')
    return i


ARMOR_SETS = ('pixel', 'tweed', 'dreamweave', 'titan', 'regalia')
_PREFIX = {'pixel': 'roach', 'tweed': 'tweed', 'dreamweave': 'stalker', 'titan': 'quest', 'regalia': 'regalia'}


# ================================================================ materials
def shard(main, hi, spark):
    i = Icon()
    i.poly([(5, 17), (9, 12), (12, 20), (10, 28), (6, 25)], main)
    i.poly([(20, 14), (26, 10), (28, 19), (22, 29), (19, 24)], main)
    i.poly([(14, 2), (20, 8), (19, 23), (14, 29), (10, 22), (11, 9)], main)
    i.poly([(14, 4), (14, 26), (11, 21), (12, 10)], hi, edge=False)
    i.line([(15, 4), (18, 9), (17, 20)], spark)
    return i.dots([(12, 11), (12, 12), (23, 15), (7, 17), (5, 7), (25, 4), (26, 4), (25, 3), (25, 5), (24, 4)], 'ffffff')


def rgb_dust():
    i = Icon()
    i.poly([(3, 26), (8, 19), (13, 17), (18, 14), (24, 20), (29, 26), (20, 29), (9, 29)], 'd840b0')
    i.poly([(13, 18), (18, 15), (22, 20), (17, 24), (11, 23)], '7a5af0', edge=False)
    i.poly([(17, 22), (24, 21), (27, 26), (19, 28)], '30c8f0', edge=False)
    i.dots([(8, 22), (12, 26), (20, 18), (15, 20), (23, 25)], 'ffffff')
    return i.gem(9, 9, 3, '60e8ff').gem(23, 7, 2, 'ff60c8').gem(16, 4, 1, 'ffe860')


def core(body, glow, shape):
    """The boss materials: a framed relic with its boss's colour burning inside."""
    i = Icon()
    if shape == 'roach':
        i.line([(12, 7), (8, 2), (4, 4)], '8a4a22', 2, edge=True).line([(19, 7), (23, 2), (27, 4)], '8a4a22', 2, edge=True)
        for y in (13, 18, 23):
            i.line([(8, y), (3, y - 2), (2, y + 2)], '5a2c10', 2, edge=True)
            i.line([(23, y), (28, y - 2), (29, y + 2)], '5a2c10', 2, edge=True)
        i.oval(7, 7, 24, 29, body).oval(11, 12, 20, 23, glow)
        i.line([(15, 8), (15, 28)], '2a1208').dots([(13, 14), (14, 14), (13, 15)], 'ffffff')
    elif shape == 'diploma':
        i.rect(5, 6, 26, 25, body).rect(2, 5, 6, 26, 'd8b878').rect(25, 5, 29, 26, 'd8b878')
        for y in (10, 13, 16):
            i.line([(9, y), (22, y)], '7a5a3a')
        i.poly([(17, 21), (15, 30), (18, 27), (20, 30), (21, 22)], '8a1418')
        i.oval(15, 17, 23, 25, glow).dot(18, 19, 'ffffff')
    elif shape == 'shroud':
        i.sym([(15, 2), (8, 6), (7, 14), (3, 24), (6, 29), (9, 24), (12, 30), (15, 25)], body)
        i.sym([(15, 7), (11, 9), (11, 16), (15, 19)], '0c0a14')
        i.both([(12, 12), (13, 12), (13, 13)], glow)
        i.line([(7, 20), (10, 16)], 'a01c22').line([(21, 16), (24, 20)], '1f5a34')
    else:
        i.sym([(15, 2), (6, 7), (4, 18), (8, 27), (15, 30)], body)
        i.sym([(15, 7), (10, 10), (9, 18), (15, 24)], '23232b')
        i.gem(15, 15, 6, glow)
        i.both([(7, 9), (6, 10), (9, 25)], 'e0e4f0')
    return i


def bottle(liquid, cap, label, kind):
    i = Icon()
    if kind == 'can':
        i.rect(9, 5, 22, 28, liquid).rect(9, 3, 22, 5, 'c8ccd8').rect(9, 27, 22, 29, 'a0a4b0')
        i.rect(9, 11, 22, 21, cap)
        i.poly([(18, 9), (12, 17), (15, 17), (13, 23), (20, 14), (16, 14)], label)
        i.line([(11, 6), (11, 26)], 'e8ffe0')
    elif kind == 'shaker':
        i.poly([(8, 9), (23, 9), (21, 29), (10, 29)], liquid).rect(8, 6, 23, 9, cap).rect(12, 2, 17, 5, cap)
        i.rect(10, 14, 21, 21, 'f0ece4')
        i.line([(12, 17), (19, 17)], label, 2).line([(12, 15), (12, 20)], label, 2).line([(19, 15), (19, 20)], label, 2)
        i.line([(10, 11), (11, 26)], 'fff0d8')
    else:
        i.oval(5, 11, 26, 30, 'b8e8f0').oval(7, 16, 24, 28, liquid, edge=False)
        i.rect(12, 5, 19, 13, 'd8f4f8').rect(11, 3, 20, 6, cap)
        i.dots([(12, 20), (18, 23), (15, 18), (20, 19)], label).line([(8, 18), (10, 14)], 'ffffff')
    return i


def chitin():
    i = Icon()
    i.poly([(4, 24), (6, 10), (14, 4), (23, 6), (28, 15), (24, 25), (16, 21), (10, 28)], '7a3c1a')
    i.line([(8, 22), (12, 10), (20, 7)], 'c07a3a').line([(14, 20), (18, 10), (25, 13)], '3a1808')
    i.line([(10, 25), (14, 16), (22, 14)], '3a1808')
    return i.dots([(11, 9), (12, 8), (13, 8)], 'ffe0b0')


def scale():
    i = Icon()
    i.poly([(6, 6), (16, 2), (26, 6), (25, 18), (16, 29), (7, 18)], '7a3c1a')
    i.line([(16, 4), (16, 26)], 'c07a3a').line([(8, 10), (16, 15), (24, 10)], '3a1808')
    i.line([(9, 17), (16, 22), (23, 17)], '3a1808')
    return i.dots([(10, 7), (11, 6), (12, 6)], 'ffe0b0')


def burger_bits():
    i = Icon()
    i.poly([(3, 10), (8, 5), (16, 7), (14, 13), (5, 14)], 'd8882c').dots([(7, 8), (10, 8), (12, 10)], 'fff0c0')
    i.poly([(14, 17), (24, 14), (29, 20), (25, 26), (16, 24)], '6a3418').dots([(18, 19), (23, 21), (21, 17)], 'b06838')
    i.poly([(3, 20), (9, 17), (11, 22), (15, 24), (9, 29), (6, 25)], '6ab02c')
    return i.poly([(19, 4), (28, 6), (24, 12), (20, 10)], 'f8b820').poly([(12, 27), (19, 26), (17, 30)], 'd02c20')


def effigy():
    i = Icon()
    i.sym([(15, 2), (11, 4), (11, 10), (15, 12)], '3a2a52')
    i.sym([(15, 12), (6, 14), (8, 18), (12, 17), (10, 29), (15, 29)], '2a1c40')
    for y in (14, 17, 20):
        i.line([(9, y), (22, y + 2)], 'c8b890')
    i.both([(13, 6), (13, 7)], 'ff3040')
    return i.line([(20, 8), (27, 2)], 'c8ccd8').gem(27, 3, 2, 'c02030')


def lucid_charm():
    i = Icon()
    i.line([(15, 1), (15, 7)], 'e8d890', 1).line([(11, 2), (15, 6), (19, 2)], 'e8d890', 1)
    i.ring(6, 6, 25, 25, 3, 'e8c860')
    i.line([(9, 10), (22, 21)], 'b8a8ff').line([(22, 10), (9, 21)], 'b8a8ff').line([(15, 9), (15, 22)], 'b8a8ff')
    i.gem(15, 15, 4, '7a5ae0')
    for x in (9, 15, 21):
        i.line([(x, 24), (x, 27)], 'c8b890')
        i.poly([(x - 2, 27), (x, 25), (x + 2, 27), (x, 31)], 'e8e4f8')
    return i


def geek_beacon():
    i = Icon()
    i.line([(15, 12), (15, 5)], 'c8ccd8', 2, edge=True).gem(15, 4, 3, '48a0ff')
    i.line([(9, 8), (11, 5), (9, 2)], '8a5af0').line([(22, 8), (20, 5), (22, 2)], '8a5af0')
    i.poly([(5, 15), (10, 11), (21, 11), (26, 15), (26, 27), (5, 27)], '2c2844')
    i.rect(9, 16, 22, 23, '8a3cf0').line([(11, 18), (14, 20), (11, 22)], 'e0ffff').line([(16, 22), (20, 22)], 'e0ffff')
    return i.both([(7, 25), (8, 25)], '30f0a0')


# ================================================================ trinkets
def glitch_die():
    i = Icon()
    i.poly([(15, 3), (27, 9), (15, 15), (3, 9)], '60f0d0')
    i.poly([(3, 9), (15, 15), (15, 29), (3, 22)], '8a3cf0')
    i.poly([(27, 9), (15, 15), (15, 29), (27, 22)], 'd840b0')
    i.dots([(14, 9), (15, 9), (16, 9), (15, 8), (15, 10)], '10142c')
    for x, y in ((6, 14), (11, 22), (19, 22), (23, 14), (21, 18)):
        i.rect(x, y, x + 1, y + 1, 'ffffff', edge=False, flat=True)
    return i.rect(26, 24, 29, 26, '60f0d0').rect(1, 3, 4, 5, 'd840b0')


def loot_magnet():
    i = Icon()
    i.ring(5, 5, 26, 28, 7, 'd82830')
    i.a[17:] = 0
    i.rect(5, 16, 11, 23, 'd82830').rect(20, 16, 26, 23, '2860d8')
    i.rect(5, 23, 11, 28, 'd8dce8').rect(20, 23, 26, 28, 'd8dce8')
    i.line([(8, 10), (12, 7), (17, 7)], 'ff9090')
    return i.gem(15, 27, 2, '3ae07a').dots([(2, 30), (29, 30), (15, 21), (14, 31), (16, 31)], 'ffe860')


def warp_router():
    i = Icon()
    i.line([(8, 20), (5, 6)], '3a3a48', 2, edge=True).line([(23, 20), (26, 6)], '3a3a48', 2, edge=True)
    i.ring(9, 3, 22, 16, 2, '60f0ff').ring(12, 6, 19, 13, 2, 'd840b0')
    i.poly([(4, 20), (9, 17), (22, 17), (27, 20), (27, 27), (4, 27)], '2c3048')
    for x, c in ((8, '30f0a0'), (12, '30f0a0'), (16, 'ffe040'), (20, 'ff5050')):
        i.rect(x, 22, x + 1, 23, c, edge=False, flat=True)
    return i.dots([(5, 4), (26, 4)], 'ffffff')


def grave_bell():
    i = Icon()
    i.ring(12, 1, 19, 8, 2, '8a7a5a')
    i.sym([(15, 6), (11, 8), (9, 13), (8, 20), (4, 24), (15, 24)], '8a9a78')
    i.sym([(15, 24), (3, 23), (3, 26), (15, 27)], 'a8b890')
    i.oval(12, 26, 19, 31, '5a4a3a')
    i.line([(11, 13), (11, 18)], 'e0f0d0').line([(18, 9), (16, 14), (19, 17), (17, 22)], '2a3428')
    return i.dots([(2, 14), (1, 17), (2, 20), (29, 14), (30, 17), (29, 20)], '9a7bff')


def pocket_watch():
    i = Icon()
    i.line([(19, 6), (25, 3), (29, 7), (27, 14)], 'c8a848', 1)
    i.rect(13, 3, 18, 8, 'c8a848').oval(4, 7, 27, 30, 'd8b850').oval(7, 10, 24, 27, 'f0ead8')
    i.line([(15, 18), (15, 12)], '1c1620').line([(15, 18), (20, 21)], '1c1620').gem(15, 18, 1, 'a01c22')
    i.dots([(15, 11), (16, 26), (8, 18), (23, 18)], '1c1620')
    return i.line([(10, 12), (13, 15), (11, 18)], '8a8a98')


def dreamcatcher():
    i = Icon()
    i.ring(5, 1, 26, 22, 2, '8a5a38')
    for a, b in (((8, 5), (23, 18)), ((23, 5), (8, 18)), ((15, 2), (15, 21)), ((6, 11), (25, 11)), ((10, 3), (21, 20)),
                 ((21, 3), (10, 20))):
        i.line([a, b], 'c8c0e8')
    i.ring(11, 7, 20, 16, 1, 'c8c0e8', flat=True).gem(15, 11, 2, '48d8e0')
    for x, y in ((8, 20), (15, 23), (23, 20)):
        i.line([(x, y - 2), (x, y + 3)], 'd8a860').poly([(x - 2, y + 3), (x, y + 1), (x + 2, y + 4), (x, y + 8)], '9a7bff')
    return i


def cloud_jar():
    i = Icon()
    i.rect(10, 2, 21, 6, 'a8743c').rect(9, 6, 22, 9, 'c8d8e0')
    i.poly([(9, 9), (22, 9), (26, 14), (26, 26), (22, 29), (9, 29), (5, 26), (5, 14)], 'a8dcf0')
    i.oval(8, 17, 17, 25, 'ffffff').oval(13, 14, 23, 25, 'ffffff').oval(16, 19, 24, 26, 'e0ecff', edge=False)
    i.line([(8, 13), (8, 22)], 'ffffff')
    return i.dots([(12, 13), (20, 11), (23, 17)], 'fff0a0')


def bubble_wand():
    i = Icon()
    i.line([(5, 28), (16, 17)], 'e84898', 3, edge=True)
    i.ring(13, 6, 25, 18, 3, '48c8f0')
    i.ring(3, 4, 11, 12, 1, 'c0f4ff').ring(23, 1, 29, 7, 1, 'e0c8ff').ring(22, 20, 29, 27, 1, 'c0f4ff')
    return i.dots([(5, 6), (25, 3), (24, 22), (17, 10), (18, 9)], 'ffffff')


def lucky_clover():
    i = Icon()
    i.line([(16, 18), (19, 25), (24, 29)], '2a7a2a', 2, edge=True)
    for x0, y0 in ((8, 3), (16, 10), (8, 17), (1, 10)):
        i.oval(x0, y0, x0 + 12, y0 + 11, '40b838')
    i.line([(14, 8), (14, 22)], '8ae868').line([(6, 15), (22, 15)], '8ae868')
    return i.gem(14, 15, 2, 'f2c830').dots([(26, 4), (27, 3), (27, 4), (27, 5), (28, 4), (3, 26)], 'fff0a0')


def jump_rope():
    i = Icon()
    i.line([(7, 9), (2, 18), (6, 27), (15, 30), (25, 27), (29, 18), (24, 9)], 'e8e4dc', 2, edge=True)
    i.poly([(5, 2), (10, 4), (9, 14), (4, 12)], 'c0282c').poly([(21, 4), (26, 2), (27, 12), (22, 14)], 'c0282c')
    i.line([(4, 5), (10, 7)], '23222c', 2).line([(21, 7), (27, 5)], '23222c', 2)
    return i.dots([(15, 30), (3, 18), (28, 18)], 'c0282c')


def sweatband():
    i = Icon()
    i.ring(3, 7, 28, 25, 6, 'e8e4dc')
    i.line([(5, 20), (10, 23), (21, 23), (26, 20)], 'd82830', 2)
    i.line([(5, 14), (10, 9)], 'ffffff')
    i.rect(13, 20, 18, 25, '2860d8').line([(14, 22), (17, 22)], 'ffffff')
    return i.poly([(27, 25), (29, 29), (27, 31), (25, 29)], '60c8ff').poly([(4, 1), (6, 5), (4, 7), (2, 5)], '60c8ff')


def coach_whistle():
    i = Icon()
    i.line([(20, 12), (24, 3), (15, 1), (6, 6), (9, 15)], 'd82830', 2, edge=True)
    i.rect(2, 14, 14, 20, 'c8ccd8')
    i.oval(10, 12, 28, 29, 'c8ccd8').oval(15, 17, 23, 24, '5a5e6a')
    i.ring(17, 9, 23, 15, 2, 'a0a4b0')
    return i.line([(13, 18), (16, 14), (21, 14)], 'ffffff').dots([(1, 11), (3, 9), (1, 24), (3, 26)], 'ffe860')


def icons():
    g = globals()
    T = {}
    for mat in ARMOR_SETS:
        for piece in ('helmet', 'chestplate', 'leggings', 'boots'):
            T[f'{mat}_{piece}'] = g[f'{_PREFIX[mat]}_{piece}']()
    T.update({
        'pixel_shard': shard('28b860', '8affc0', 'e0fff0'), 'dream_shard': shard('6a48d8', 'b8a8ff', 'f0e8ff'),
        'titan_chunk': shard('55565f', '9a9ca8', 'ff6a40'), 'rgb_dust': rgb_dust(),
        'roach_core': core('8b4a20', '3ae07a', 'roach'), 'tenure_diploma': core('f0e4c0', 'f2b830', 'diploma'),
        'shadow_thread': core('3a2a52', 'ff3040', 'shroud'), 'quest_core': core('8a8a94', '48a0ff', 'core'),
        'roach_chitin': chitin(), 'roach_scale': scale(), 'burger_bits': burger_bits(),
        'energy_drink': bottle('58c828', '181820', 'b0ff40', 'can'),
        'protein_shake': bottle('c8905a', 'b02c24', 'b02c24', 'shaker'),
        'chill_tonic': bottle('40b8d0', '8a50e0', 'e0ffff', 'flask'),
        'stalker_effigy': effigy(), 'lucid_charm': lucid_charm(), 'geek_beacon': geek_beacon(),
        'glitch_die': glitch_die(), 'loot_magnet': loot_magnet(), 'warp_router': warp_router(),
        'grave_bell': grave_bell(), 'pocket_watch': pocket_watch(), 'dreamcatcher': dreamcatcher(),
        'cloud_jar': cloud_jar(), 'bubble_wand': bubble_wand(), 'lucky_clover': lucky_clover(),
        'jump_rope': jump_rope(), 'sweatband': sweatband(), 'coach_whistle': coach_whistle()})
    return {k: v.image() for k, v in T.items()}


def contact_sheet(images, path, cols=8, cell=160):
    rows = (len(images) + cols - 1) // cols
    out = Image.new('RGBA', (cols * cell, rows * cell), (139, 139, 139, 255))
    d = ImageDraw.Draw(out)
    for n, (name, im) in enumerate(images.items()):
        x, y = n % cols * cell, n // cols * cell
        out.alpha_composite(im.resize((128, 128), Image.NEAREST), (x + 16, y + 8))
        d.text((x + 6, y + 142), name, fill=(20, 20, 20, 255))
    out.save(path)


if __name__ == '__main__':
    import sys
    contact_sheet(icons(), sys.argv[1])
