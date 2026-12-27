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


def circuit_top(seed=23, chip=None):
    """Mossy circuit board: grainy green all over, broken copper runs, and the odd part soldered on."""
    t = Tex(['0f2b1f', '143627', '19422f', '1f5038', '265e42', '30704d'], seed, shares=[1, 3, 4, 4, 2, 1])
    rng = t.rng
    for _ in range(9):  # short bent runs of track, shadowed underneath
        x, y = (int(v) for v in rng.integers(N, size=2))
        dx, dy = ((1, 0), (0, 1))[int(rng.integers(2))]
        for i in range(int(rng.integers(2, 5))):
            t.put(x, y + 1, '0b2016')
            t.put(x, y, '3f9468' if i else '58b886')
            if i == 1:
                dx, dy = dy, dx
            x, y = x + dx, y + dy
    for c, under, n in (('d2b25a', '5a4a1c', 4), ('a8f4cc', '1f5038', 3), ('8a94a0', '2a3038', 3)):
        for _ in range(n):  # solder, lit nodes, metal flecks
            x, y = (int(v) for v in rng.integers(N, size=2))
            t.put(x, y + 1, under)
            t.put(x, y, c)
    if chip:
        t.stamp(*chip, ['g.g.', 'llld', 'lkkd', 'dddd', 'g.g.'], {'g': 'c8a850', 'l': '525866', 'k': '2c303a', 'd': '181b22'})
    return t


CIRCUIT_VARIANTS = (('circuit_turf', 10), ('circuit_turf_b', 8), ('circuit_turf_c', 8), ('circuit_turf_chip', 3))


def gym_top():
    """Crumb-rubber flooring: no seams, so it runs on unbroken from block to block."""
    t = Tex(['202126', '292a30', '31323a', '3a3b43', '45464f', '53545e'], 24, shares=[1, 2, 3, 3, 2, 1])
    for x, y in ((1, 2), (8, 1), (13, 5), (4, 7), (10, 9), (2, 12), (7, 14), (14, 13)):  # raised crumbs
        t.stamp(x, y, ['ll.', 'lmd', '.dd'], {'l': '5e606b', 'm': '42434c', 'd': '18191d'})
    for x, y in ((5, 3), (11, 2), (1, 8), (8, 6), (13, 10), (4, 13), (11, 14)):  # red rubber chips
        t.put(x, y, 'd8584a')
        t.put(x + 1, y, 'a8342c')
        t.put(x, y + 1, '6e201c')
    for x, y in ((3, 0), (10, 4), (15, 8), (6, 10), (12, 12), (0, 15)):  # pale chips
        t.put(x, y, 'b8bac4')
        t.put(x + 1, y + 1, '6c6e78')
    t.scatter(14, '16171b', '5e606b')
    return t


def nightmare_ground(seed):
    """Churned grave earth: dead roots and sunken holes, different for every variant."""
    t = Tex(['0e0816', '181024', '221733', '2d1f42', '3a2a54', '4a3668'], seed, shares=[1, 3, 4, 3, 2, 1])
    rng = t.rng
    for _ in range(3):  # twisted roots
        x, y = (int(v) for v in rng.integers(N, size=2))
        for _ in range(int(rng.integers(5, 9))):
            t.put(x, y, '6a3c8c')
            t.put(x, y + 1, '0b0612')
            x, y = x + 1, y + int(rng.integers(-1, 2))
    for _ in range(2):
        x, y = (int(v) for v in rng.integers(N, size=2))
        t.stamp(x, y, ['.dd.', 'dddl', '.ll.'], {'d': '08040e', 'l': '4a3668'})
    return t


BONE = {'w': 'e8e2cc', 'b': 'bab2a0', 'd': '6e6678', 'k': '08040e', 'g': 'c060ff', 'e': '7affd8'}


def nightmare_top():
    t = nightmare_ground(25)
    t.stamp(9, 10, ['wb...d', '.dbbw.', '...d..'], BONE)
    for x, y in ((3, 3), (12, 4), (5, 13)):  # spores
        t.put(x, y, 'e8c0ff')
        t.put(x, y + 1, '8a48bc')
    return t


def nightmare_hand():
    t = nightmare_ground(44)
    t.stamp(3, 2, ['..w...w...', '..b.w.b...', '..b.b.d.w.', 'w.d.b.b.b.', 'b..bd.d.d.', '.b..bbbbd.', '.dbbwwbd..',
                   '....bwbd..', '.....bd...', '....ddd...'], BONE)
    return t


def nightmare_fissure():
    t = nightmare_ground(57)
    path = ((1, 2), (2, 3), (3, 3), (4, 4), (4, 5), (5, 6), (6, 6), (7, 7), (8, 8), (8, 9), (9, 10), (10, 10),
            (11, 11), (12, 12), (12, 13), (13, 14), (5, 7), (4, 8), (3, 9), (9, 7), (10, 6), (11, 6))
    for x, y in path:
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            t.put(x + dx, y + dy, '2c1648')
    for x, y in path:
        t.put(x, y, '5e3292')
    for x, y in ((4, 4), (7, 7), (9, 10), (11, 11)):
        t.put(x, y, '8a5cc0')
    return t


def nightmare_eyes():
    t = nightmare_ground(63)
    t.stamp(4, 5, ['..kkkk..', '.kkkkkk.', 'kkekkekk', 'kkkkkkkk', '.kkkkkk.', '..llll..'], {**BONE, 'l': '4a3668'})
    return t


NIGHTMARE_VARIANTS = (('nightmare_soil', 34), ('nightmare_soil_hand', 2),
                      ('nightmare_soil_fissure', 3), ('nightmare_soil_eyes', 2))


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
    """A lamp like glowstone: hot clumps in a violet crust, inside a soft rim."""
    t = Tex(['6a1e90', '8a2cb0', 'a63ccc', 'c455e4', 'dc78f4', 'eea4ff'], 32, shares=[1, 2, 4, 4, 3, 1])
    rng = t.rng
    for x, y in ((3, 3), (10, 2), (7, 7), (2, 11), (12, 9), (8, 13)):
        t.stamp(x, y, ['.hh.', 'hwwh', 'hwh.', '.h..'], {'h': 'f4c0ff', 'w': 'fff2ff'})
        t.put(x + 2, y + 3, '7a24a0')
    for i in range(N):
        for x, y in ((i, 0), (0, i), (i, N - 1), (N - 1, i)):
            t.put(x, y, ('3e0e5a', '561678', '561678', '701c94')[int(rng.integers(4))])
    return t.image()


def crystal():
    t = Tex(['0d3f52', '11506a', '17647e'], 33)
    tones = {'w': 'eaffff', 'h': 'a4f4fa', 'l': '5cdcec', 'm': '34bcd6', 'd': '2090b0', 's': '146886', 'k': '0a3346'}
    big = ['..wk..', '.whlk.', '.hlmdk', 'whlmdk', 'hllmdk', 'hlmmsk', 'llmdsk', '.mdsk.', '..kk..']
    mid = ['.wk..', 'whlk.', 'hlmdk', 'llmsk', 'mmdsk', '.dsk.']
    small = ['.wk', 'hlk', 'mdk', '.k.']
    for x, y, shape in ((0, 9, mid), (6, 11, mid), (12, 8, big), (8, 2, mid), (1, 1, big), (6, 5, big),
                        (13, 0, small), (4, 13, small), (11, 14, small), (14, 6, small)):
        t.stamp(x, y, shape, tones)
    for x, y in ((3, 3), (9, 7), (14, 10)):  # glints
        t.put(x, y, 'ffffff')
    return t.image()


def scales():
    t = Tex(['2a1006', '3a180a'], 34)
    tones = {'h': 'e09a4e', 'l': 'c0732f', 'm': '9c541f', 'n': '844216', 's': '663010', 'd': '3c1808', 'k': '230c04'}
    plate = ['klhhllnk', 'klhmlmnk', 'kmlmnmsk', 'kmnmsnsk', '.knssdk.', '..kddk..']
    for row in range(4):
        for col in range(2):
            x, y = col * 8 + (row % 2) * 4, row * 4
            t.stamp(x, y, plate, tones)
            t.put(x + 3, y + 1, 'f4bc70' if (row + col) % 2 == 0 else 'e09a4e')   # the ridge glint
    for _ in range(22):  # pits and wear
        x, y = t.rng.integers(N, size=2)
        t.a[y, x] = (t.a[y, x] * (0.76 if t.rng.random() < 0.6 else 1.18)).clip(0, 255).astype(np.uint8)
    return t.image()


def void_black():
    t = Tex(['050509', '08080f', '0c0a16', '100d1e'], 36, shares=[2, 3, 2, 1])
    for x, y in ((1, 3), (2, 2), (3, 2), (4, 3), (5, 4), (6, 4), (3, 3), (9, 10), (10, 9), (11, 9), (12, 10), (13, 11),
                 (10, 10), (11, 10), (14, 12)):  # wisps
        t.put(x, y, '1a1232')
    for x, y in ((3, 2), (11, 9), (12, 10)):
        t.put(x, y, '2a1a4a')
    for x, y in ((12, 3), (4, 11)):  # near stars, with a halo
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            t.put(x + dx, y + dy, '3a2a68')
        t.put(x, y, 'e4dcff')
    for x, y in ((7, 1), (1, 8), (14, 7), (8, 14)):
        t.put(x, y, '8a76c8')
    t.scatter(9, '2e2650', '453a70')
    return t.image()


def void(ramp, speck, seed, n):
    t = Tex(ramp, seed)
    t.scatter(n, speck)
    return t.image()


# ------------------------------------------------------------------ props: sides use the top-left w x h
def arcade():
    t = Tex(['16161f', '1c1c28', '222231', '29293a'], 41)
    bevel(t, '46466a', '0c0c14')
    for y in range(1, 15):  # side rails with pin stripes
        t.put(1, y, '7a2ab8' if y % 4 else 'b05ae8')
        t.put(14, y, '1c8ab0' if y % 4 else '4ac8ec')
    t.rect(2, 1, 12, 3, 'c82458')  # marquee
    t.rect(2, 1, 12, 1, 'ee4a7c')
    t.rect(2, 3, 12, 1, '8a123a')
    for x, c in zip((3, 5, 7, 9, 11), ('fff6a0', 'ffd83a', 'fff6a0', 'ffd83a', 'fff6a0')):
        t.put(x, 2, c)
        t.put(x + 1, 2, 'e07820')
    t.rect(2, 4, 12, 7, '5c5c70')  # bezel
    t.rect(2, 4, 12, 1, '8a8aa0')
    t.rect(3, 5, 10, 5, '0a1c3c')  # screen, scanlined
    for y in (6, 8):
        t.rect(3, y, 10, 1, '10284e')
    for x, y, c in ((4, 5, '5cff78'), (6, 5, '5cff78'), (8, 5, '5cff78'), (10, 5, '5cff78'), (5, 6, 'ff5aa0'),
                    (9, 6, 'ff5aa0'), (8, 7, 'ffffff'), (7, 9, '5ac8ff'), (6, 9, '3a8ac8'), (8, 9, '3a8ac8'), (7, 8, '9ae0ff')):
        t.put(x, y, c)
    t.put(3, 5, '2a4a80')
    t.put(4, 5, '8aff9e')
    t.rect(2, 11, 12, 2, '4a4a66')  # control deck
    t.rect(2, 11, 12, 1, '6c6c8c')
    t.put(4, 10, 'ff7a6a')
    t.put(4, 11, 'b0b0c0')
    t.put(4, 12, '2a2a38')
    for x, c, d in ((8, 'ffe040', 'a88a10'), (10, '5ac8ff', '1a6a9a'), (12, '5cff78', '1a8a34')):
        t.put(x, 11, c)
        t.put(x, 12, d)
    t.rect(2, 13, 5, 2, '101018')  # speaker grille
    for x in (2, 4, 6):
        t.put(x, 13, '3a3a50')
        t.put(x, 14, '26263a')
    t.rect(9, 13, 4, 2, '8a8e9c')  # coin door
    t.put(10, 13, '1a1a22')
    t.put(11, 13, 'ffb030')
    t.rect(9, 14, 4, 1, '5a5e6c')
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


def data_trunk():
    """Bark of bundled cable: ragged vertical ridges like a log, with light leaking from the splits."""
    tones = ['0b0d14', '141824', '1c2232', '262e42', '333d56', '44506c']
    side = Tex(tones[1:4], 51, stretch=4)
    rng = side.rng
    for x0 in (0, 3, 7, 10, 13):  # ridges that wander: a dark groove beside a lit edge
        x = x0
        for y in range(N):
            if rng.random() < 0.22:
                x = min(x0 + 1, max(x0 - 1, x + int(rng.integers(-1, 2))))
            side.put(x % N, y, tones[0])
            side.put((x + 1) % N, y, tones[int(rng.choice((3, 4, 4, 5)))])
            side.put((x + 2) % N, y, tones[int(rng.choice((2, 3, 3)))])
    for x, y0, n in ((3, 2, 5), (10, 9, 6), (13, 0, 3)):
        for y in range(y0, y0 + n):
            side.put(x, y % N, '1c8a80')
        side.put(x, y0 + n // 2, '8af8e8')
    for x, y, c in ((6, 4, 'e860c0'), (1, 11, 'e8c850'), (15, 7, '58b4f0')):
        side.put(x, y, c)
        side.put(x, y + 1, tones[0])
    end = Tex(tones[1:5], 52)
    for inset, c in ((0, tones[0]), (1, tones[4]), (3, '1c8a80'), (5, tones[4]), (6, '46d8c4')):
        for y in range(inset, N - inset):
            for x in range(inset, N - inset):
                if (x in (inset, N - 1 - inset) or y in (inset, N - 1 - inset)) and end.rng.random() < 0.82:
                    end.put(x, y, c)
    end.rect(7, 7, 2, 2, 'c8fff6')
    return side.image(), end.image()


def data_leaves():
    """Dense pixel foliage in the manner of vanilla leaves: speckled teals, ragged see-through holes."""
    t = Tex(['0c3f48', '11545c', '176c70', '219088', '34b8a8'], 53, shares=[2, 3, 4, 3, 1])
    rng = t.rng
    for _ in range(20):  # leaflets catching the light, each with its own shadow
        x, y = (int(v) for v in rng.integers(N, size=2))
        for dx, dy, c in ((0, 0, '9ef8e4'), (1, 0, '4cd8c4'), (0, 1, '2aa89c'), (1, 1, '0c3f48'), (2, 1, '082c34')):
            t.put((x + dx) % N, (y + dy) % N, c)
    for x, y in ((3, 4), (12, 2), (8, 12)):
        t.put(x, y, 'ff7ad8')
    im = np.array(t.image())
    for _ in range(30):
        x, y = (int(v) for v in rng.integers(N, size=2))
        im[y, x, 3] = 0
        if rng.random() < 0.6:
            im[y, (x + 1) % N, 3] = 0
    return Image.fromarray(im, 'RGBA')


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
             arcade_cabinet=arcade(), data_leaves=data_leaves(),
             void_white=void(['e6e6ee', 'ededf4', 'f2f2f8'], 'ffffff', 35, 8),
             void_black=void_black())
    T['data_trunk'], T['data_trunk_end'] = data_trunk()
    for name, seed, chip in (('b', 71, None), ('c', 88, None), ('chip', 97, (6, 5))):
        T['circuit_turf_' + name] = circuit_top(seed, chip).image()
    for name, fn in (('hand', nightmare_hand), ('fissure', nightmare_fissure), ('eyes', nightmare_eyes)):
        T['nightmare_soil_' + name] = fn().image()
    for name, fn in (('energy_can', can), ('protein_tub', tub), ('hotel_bed', mattress)):
        T[name], T[name + '_top'] = fn()
    return T
