"""16x16 block textures in the vanilla manner: a short hand-picked ramp per material, clumped noise for the
body, and small details shaded from the top left.  No embossing, no black outlines."""
import numpy as np
from PIL import Image

N = 16


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class Tex:
    def __init__(self, ramp, seed, shares=None, stretch=1):
        """Fill with the ramp (dark to light) in clumps.  stretch > 1 draws the clumps out sideways, like stone."""
        self.rng = np.random.default_rng(seed)
        n = len(ramp)
        coarse = self.rng.random((N, N // (2 * stretch))).repeat(2 * stretch, 1)
        coarse = np.roll(coarse, int(self.rng.integers(N)), 1)
        field = (coarse + np.roll(coarse, 1, 0)) * 0.35 + self.rng.random((N, N)) * 0.6
        shares = shares or [1, 2.4, 2.4, 1][:n] + [1] * max(0, n - 4)
        cuts = np.quantile(field, np.cumsum(shares)[:-1] / sum(shares))
        self.a = np.array([rgb(c) for c in ramp], np.uint8)[np.searchsorted(cuts, field)]

    def put(self, x, y, c):
        self.a[y % N, x % N] = rgb(c)

    def rect(self, x, y, w, h, c):
        for j in range(y, y + h):
            for i in range(x, x + w):
                self.put(i, j, c)

    def stamp(self, x, y, rows, colours):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != '.':
                    self.put(x + i, y + j, colours[ch])

    def scatter(self, n, *colours):
        for _ in range(n):
            x, y = self.rng.integers(N, size=2)
            self.put(x, y, colours[int(self.rng.integers(len(colours)))])

    def image(self):
        return Image.fromarray(np.dstack([self.a, np.full(self.a.shape[:2], 255, np.uint8)]), 'RGBA')


# ------------------------------------------------------------------ stone and ores
STONE = ['686868', '747474', '7f7f7f', '8f8f8f']
DREAM = ['45405c', '504a68', '5a5474', '6a6386']
BASALT = ['35353b', '404047', '4a4a52', '57575f']


def ore(seed, ramp, gem):
    """gem: shadow, mid, light, glint.  Irregular clusters sitting in the stone, as vanilla ores do."""
    t = Tex(ramp, seed, stretch=2)
    colours = dict(zip('dmlw', gem))
    colours['s'] = ramp[0]
    big = ['.ll.', 'lwmm', 'mmmd', '.dds']
    mid = ['.lm', 'lwd', 'mds']
    small = ['lm.', 'mdd', '.ss']
    for x, y, shape in ((2, 1, big), (10, 2, mid), (6, 7, mid), (11, 9, big), (1, 10, small), (6, 12, small)):
        t.stamp(x, y, shape, colours)
    return t.image()


# ------------------------------------------------------------------ ground
def soil(ramp, seed, pebble):
    t = Tex(ramp, seed)
    for x, y in ((2, 9), (11, 3), (7, 13), (13, 11)):
        t.stamp(x, y, ['ll', '.d'], {'l': pebble, 'd': ramp[0]})
    return t


def side(top, under, seed, pebble):
    """Vanilla grass-block side: soil with the surface hanging over it in an uneven fringe."""
    body = soil(under, seed, pebble)
    rng = np.random.default_rng(seed + 1)
    depth = [3, 4, 3, 2, 3, 5, 4, 3, 2, 3, 3, 4, 2, 3, 4, 3]
    for x in range(N):
        body.a[:depth[x], x] = top.a[:depth[x], x]
        body.a[depth[x], x] = (body.a[depth[x], x] * 0.62).astype(np.uint8)
        if rng.random() < 0.2:
            body.a[depth[x] - 1, x] = (body.a[depth[x] - 1, x] * 0.8).astype(np.uint8)
    return body.image()


def confetti_top():
    t = Tex(['4a9a3c', '57ab45', '63ba4f', '74c95c'], 21)
    for i, (x, y) in enumerate(((2, 1), (9, 2), (13, 5), (5, 6), (11, 9), (1, 11), (7, 13), (14, 13), (4, 3), (8, 10))):
        c = ('ff6a9a', 'ffd84a', '5ac8ff', 'c87aff', 'f4f4f4')[i % 5]
        t.put(x, y, c)
        if i % 2:
            t.put(x + 1, y + 1, c)
    return t


def decay_top():
    t = Tex(['5c5030', '6c5f38', '7b6e41', '8e8250'], 22)
    for x, y in ((3, 2), (10, 4), (6, 9), (13, 11), (1, 13), (9, 14), (14, 1)):  # dry blades
        t.put(x, y, 'a2965c')
        t.put(x, y + 1, '8e8250')
    for x, y in ((2, 6), (3, 7), (4, 7), (5, 8), (10, 10), (11, 11), (11, 12), (12, 13)):  # cracks
        t.put(x, y, '3c3220')
    return t


def circuit_top():
    t = Tex(['143a2a', '184532', '1c4e38', '215a41'], 23)
    trace, node = '35b87a', '9affd0'
    for x in range(N):
        t.put(x, 7, trace)
    for y in range(N):
        t.put(12, y, trace)
    for x, y in ((3, 8), (3, 9), (4, 10), (5, 10), (6, 10), (12, 3), (11, 2), (10, 1)):
        t.put(x, y, trace)
    for x, y in ((12, 7), (3, 7), (6, 10), (10, 1)):
        t.put(x, y, node)
    for x, y in ((3, 2), (7, 12)):  # two chips
        t.stamp(x, y, ['.g.g.', 'lllld', 'lkkkd', 'ddddd', '.g.g.'],
                {'g': 'd8b85a', 'l': '4a505c', 'k': '2c303a', 'd': '1a1d24'})
    return t


def gym_top():
    t = Tex(['2e2f35', '34353c', '3a3b43', '42434b'], 24)
    for i in range(N):  # the seam between mats
        t.put(i, 0, '27282d')
        t.put(0, i, '27282d')
        t.put(i, 1, '474850')
        t.put(1, i, '474850')
    t.put(1, 1, '55565e')
    t.scatter(11, 'b8443a')
    t.scatter(8, '9a9ba4')
    return t


def nightmare_top():
    t = Tex(['221733', '2a1d3e', '33244a', '40305a'], 25)
    for x, y in ((2, 3), (10, 12)):
        t.stamp(x, y, ['.ll', 'll.', 'd..'], {'l': '7a54a0', 'd': '1a1028'})
    t.stamp(9, 3, ['w.b', '.bb', 'b.d'], {'w': 'd8cfba', 'b': 'b0a692', 'd': '6a6256'})
    for x, y in ((5, 9), (14, 7), (3, 14)):
        t.put(x, y, 'd8a8ff')
        t.put(x + 1, y, '8a58c0')
    return t


# ------------------------------------------------------------------ decorative
def bevel(t, light, dark, inset=0):
    a, b = inset, N - 1 - inset
    for i in range(a, b + 1):
        t.put(i, a, light)
        t.put(a, i, light)
        t.put(i, b, dark)
        t.put(b, i, dark)


def fools_gold():
    t = Tex(['d89a14', 'e8ac1c', 'f2bc28', 'fccc3c'], 31)
    bevel(t, 'ffee8a', 'a86a0a')
    bevel(t, 'b87a0e', 'ffe060', 2)
    for x, y in ((4, 6), (5, 5), (6, 4), (9, 12), (10, 11), (11, 10), (12, 9)):  # shine
        t.put(x, y, 'ffe878')
    t.stamp(6, 6, ['.ll.', 'lwmd', 'lmmd', '.dd.'], {'l': 'd8506a', 'w': 'ffc0c8', 'm': 'a82040', 'd': '6a0c28'})
    return t.image()


def neon():
    t = Tex(['4a1466', '561a74', '621f82'], 32)
    bevel(t, '8a3aaa', '2a0a3c')
    t.rect(3, 3, 10, 10, 'b040d8')
    bevel(t, 'd060f0', '8a28b0', 3)
    t.rect(5, 5, 6, 6, 'ee88ff')
    t.rect(6, 6, 4, 4, 'f8c0ff')
    t.rect(7, 7, 2, 2, 'ffffff')
    for x, y in ((1, 1), (14, 1), (1, 14), (14, 14)):
        t.put(x, y, 'e0a8f4')
    return t.image()


def crystal():
    t = Tex(['1c7a92', '2290a8', '28a4bc'], 33)
    for x, y in ((1, 1), (8, 0), (4, 7), (11, 6), (0, 10), (9, 11)):
        t.stamp(x, y, ['..wl..', '.wlmm.', 'wllmmd', '.llmdd', '..mdd.'][:5],
                {'w': 'd8fcff', 'l': '7ae8f4', 'm': '3cc4dc', 'd': '146078'})
    return t.image()


def scales():
    t = Tex(['6e3416', '6e3416'], 34)
    plate = ['dmllmmmd', 'dmlmmmmd', 'dmmmmmsd', '.dmmmsd.', '..dddd..']
    for row in range(4):
        for col in range(2):
            t.stamp(col * 8 + (row % 2) * 4, row * 4, plate,
                    {'d': '3c1a0a', 's': '6e3416', 'm': '96511f', 'l': 'c27a36'})
    return t.image()


def void(ramp, speck, seed, n):
    t = Tex(ramp, seed)
    t.scatter(n, speck)
    return t.image()


# ------------------------------------------------------------------ props: sides use the top-left w x h
def arcade():
    t = Tex(['1c1c28', '222230', '272736'], 41)
    bevel(t, '3c3c52', '101018')
    t.rect(2, 1, 12, 3, 'c82458')
    for x in (3, 6, 9, 12):
        t.put(x, 2, 'ffe860')
    t.rect(2, 5, 12, 6, '6a6a7c')
    t.rect(3, 6, 10, 4, '0c2448')
    for x, y, c in ((4, 7, 'ffe040'), (9, 8, 'ff5a5a'), (7, 8, '5cff78'), (11, 7, '5ac8ff')):
        t.put(x, y, c)
    t.rect(2, 12, 12, 3, '3a3a52')
    t.rect(3, 12, 2, 2, 'e83a3a')
    t.put(3, 12, 'ff9a9a')
    for x, c in ((8, 'ffe040'), (10, '5ac8ff'), (12, '5cff78')):
        t.put(x, 13, c)
    return t.image()


def can():
    """6 x 9."""
    t = Tex(['14141c', '14141c'], 42)
    for x, c in enumerate(('101018', '1c1c28', '2e2e40', '1c1c28', '181822', '101018')):
        t.rect(x, 0, 1, 9, c)
    for x, c in enumerate(('7a7e8c', 'b4b8c6', 'e4e8f0', 'b4b8c6', '9a9eac', '7a7e8c')):
        t.put(x, 0, c)
        t.put(x, 8, c)
    t.stamp(1, 2, ['..ll', '.lm.', 'llmm', '.mm.', 'md..'], {'l': 'b0ff6a', 'm': '6ce828', 'd': '3a9a14'})
    top = Tex(['9a9eac', 'a8acba'], 43)
    top.rect(5, 5, 6, 6, '8a8e9c')
    top.rect(6, 6, 4, 4, 'c4c8d4')
    top.rect(7, 7, 2, 1, '50545e')
    return t.image(), top.image()


def tub():
    """10 x 12."""
    t = Tex(['d8d4ca', 'e2ded6', 'e2ded6'], 44)
    for x in range(10):
        t.rect(x, 0, 1, 3, '34343e' if x % 2 else '23232b')
        t.put(x, 0, '50505c')
        t.rect(x, 4, 1, 6, 'b42c26')
        t.put(x, 4, 'd8483c')
        t.put(x, 9, '82181a')
    t.rect(2, 6, 6, 1, 'f4f0e8')
    for x in (2, 7):
        t.rect(x, 5, 1, 3, 'f4f0e8')
    t.rect(9, 0, 1, 12, '8a8680')
    t.rect(0, 11, 10, 1, 'b8b4aa')
    top = Tex(['23232b', '2a2a34'], 45)
    top.rect(4, 4, 8, 8, '34343e')
    bevel(top, '50505c', '18181e', 4)
    top.rect(6, 7, 4, 2, 'b42c26')
    return t.image(), top.image()


def mattress():
    """16 x 9 sides; the top is stained ticking with tufted buttons."""
    def cloth(seed):
        return Tex(['807a6c', '8a8476', '938d7f', '9c9688'], seed)

    s = cloth(46)
    s.rect(0, 0, 16, 1, 'b0aa9c')
    s.rect(0, 2, 16, 1, '645e50')
    s.rect(0, 6, 16, 1, '645e50')
    s.rect(0, 8, 16, 1, '524c40')
    s.stamp(9, 3, ['.ss.', 'sssS', '.sS.'], {'s': '7a6842', 'S': '6a5834'})
    top = cloth(47)
    for x, y in ((2, 2), (9, 8)):
        top.stamp(x, y, ['.sss.', 'sSSSs', 'sSSSs', '.sss.'], {'s': '766440', 'S': '857250'})
    for x in (3, 8, 13):
        for y in (4, 11):
            top.put(x, y, '4e483a')
            top.put(x, y - 1, 'b0aa9c')
    bevel(top, 'aaa496', '5c5648')
    return s.image(), top.image()


def textures():
    """name -> image; turfs add _side and _bottom, fitted props add _top."""
    T = {}
    tops = {'circuit_turf': (circuit_top(), ['2a2620', '34302a', '3e3a32', '4a453c'], '6a6456'),
            'nightmare_soil': (nightmare_top(), ['1a1024', '22162e', '2b1c3a', '362446'], '54406c'),
            'gym_turf': (gym_top(), ['4a3426', '593f2e', '6a4c37', '795a42'], '9a7a5e'),
            'confetti_turf': (confetti_top(), ['593d29', '6c4a32', '79553a', '8a6446'], 'a4896c'),
            'decay_grass': (decay_top(), ['382c20', '43362a', '504132', '5e4e3c'], '7c6c56')}
    for i, (name, (top, under, pebble)) in enumerate(tops.items()):
        T[name] = top.image()
        T[name + '_side'] = side(top, under, 60 + i * 3, pebble)
        T[name + '_bottom'] = soil(under, 70 + i, pebble).image()
    T['pixel_ore'] = ore(1, STONE, ('1a7a44', '2ec46a', '7af0a8', 'e8fff0'))
    T['rgb_ore'] = ore(2, STONE, ('8a1a6c', 'd83aaa', 'ff84d4', 'ffe4f6'))
    T['dreamstone_ore'] = ore(3, DREAM, ('452c9a', '7a5ae8', 'ac94ff', 'ece4ff'))
    T['titan_ore'] = ore(4, BASALT, ('8a1c14', 'd8402c', 'ff8a5a', 'ffe0c8'))
    T.update(fools_gold=fools_gold(), neon_block=neon(), rgb_crystal=crystal(), roach_scale_block=scales(),
             arcade_cabinet=arcade(),
             void_white=void(['e6e6ee', 'ededf4', 'f2f2f8'], 'ffffff', 35, 8),
             void_black=void(['07070c', '0a0a11', '0d0d16'], '6a5a9a', 36, 7))
    for name, fn in (('energy_can', can), ('protein_tub', tub), ('hotel_bed', mattress)):
        T[name], T[name + '_top'] = fn()
    return T
