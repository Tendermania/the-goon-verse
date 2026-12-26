"""32x32 block textures.  Each is a colour map plus a height map; the height map is lit from the top left,
so stones bulge, grooves sink and gems stand proud."""
import numpy as np
from PIL import Image, ImageDraw

N = 32
rng = np.random.default_rng(11)


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def noise(scale):
    """Tileable value noise in -0.5..0.5."""
    n = N // scale
    g = rng.random((n, n)) - 0.5
    x = np.arange(N) / scale
    i = x.astype(int)
    f = (x - i)
    f = f * f * (3 - 2 * f)
    a, b = g[i % n], g[(i + 1) % n]
    rows = a + (b - a) * f[:, None]
    c, d = rows[:, i % n], rows[:, (i + 1) % n]
    return c + (d - c) * f[None, :]


class Tex:
    def __init__(self, colour, grain=18, rough=1.0):
        self.c = np.zeros((N, N, 3), np.float32) + rgb(colour)
        mix = noise(8) * 1.1 + noise(4) * 0.7 + noise(2) * 0.5
        self.c += mix[..., None] * grain + (rng.random((N, N, 1)) - 0.5) * grain * 0.6
        self.h = (noise(8) * 1.4 + noise(4) * 0.8 + noise(1) * 0.35) * rough
        self.lit = np.zeros((N, N), bool)

    def paint(self, fn, colour, height=None, glow=False, var=14):
        m = Image.new('L', (N, N))
        fn(ImageDraw.Draw(m))
        m = np.asarray(m) > 127
        self.c[m] = rgb(colour) + (rng.random((int(m.sum()), 1)) - 0.5) * var
        if height is not None:
            self.h[m] = height
        if glow:
            self.lit |= m
        return self

    def pebble(self, x, y, rx, ry, colour, height=1.0):
        yy, xx = np.mgrid[0:N, 0:N]
        dx = ((xx - x + N / 2) % N - N / 2) / rx
        dy = ((yy - y + N / 2) % N - N / 2) / ry
        d = dx * dx + dy * dy
        m = d <= 1
        self.c[m] = rgb(colour) + (rng.random((int(m.sum()), 1)) - 0.5) * 16
        self.h[m] = height * np.sqrt(1 - d[m]) + 0.25
        return self

    def image(self, strength=62, frame=False):
        slope = (self.h - np.roll(self.h, 1, 0)) + (self.h - np.roll(self.h, 1, 1))
        out = self.c + np.clip(slope, -1.2, 1.2)[..., None] * strength
        out += np.where(self.lit, 0, np.clip(self.h, -0.8, 1) * 10)[..., None]
        out[self.lit] = self.c[self.lit] + np.clip(slope[self.lit], -0.5, 0.8)[:, None] * 40
        if frame:
            out[0] += 36
            out[:, 0] += 24
            out[-1] *= 0.62
            out[:, -1] *= 0.72
        a = np.full((N, N, 4), 255, np.uint8)
        a[..., :3] = np.clip(out, 0, 255)
        return Image.fromarray(a, 'RGBA')


def scatter(n, fn):
    for _ in range(n):
        fn(int(rng.integers(0, N)), int(rng.integers(0, N)))


def stone(base='7b7a80'):
    t = Tex(base, 24)
    scatter(9, lambda x, y: t.pebble(x, y, rng.integers(3, 7), rng.integers(2, 5), base, 0.8))
    for _ in range(3):  # cracks
        x, y = rng.integers(2, 30, 2)
        pts = [(x, y)]
        for _ in range(4):
            x, y = x + rng.integers(-3, 4), y + rng.integers(1, 4)
            pts.append((x, y))
        t.paint(lambda d: d.line(pts, fill=255), '4a4950', -0.9)
    return t


def ore(gem, hi, base='7b7a80'):
    t = stone(base)
    for x, y, s in ((7, 7, 5), (22, 5, 4), (15, 17, 6), (6, 25, 4), (25, 24, 5)):
        t.paint(lambda d: d.polygon([(x, y - s), (x + s, y), (x, y + s), (x - s, y)], fill=255), '23202a', -0.8)
        s -= 1
        t.paint(lambda d: d.polygon([(x, y - s), (x + s, y), (x, y + s), (x - s, y)], fill=255), gem, 1.4, glow=True)
        t.paint(lambda d: d.polygon([(x, y - s), (x, y), (x - s, y)], fill=255), hi, 1.6, glow=True)
        t.paint(lambda d: d.point((x - 1, y - 1), fill=255), 'ffffff', 1.7, glow=True, var=0)
    return t.image()


def circuit_top():
    t = Tex('12402c', 16, 0.5)
    for x, y in ((2, 2), (18, 4), (6, 18), (20, 20)):  # chips
        t.paint(lambda d: d.rectangle([x, y, x + 8, y + 7], fill=255), '1c2028', 1.3)
        for k in range(x + 1, x + 8, 2):
            t.paint(lambda d: d.point([(k, y - 1), (k, y + 8)], fill=255), 'e8c860', 0.8)
        t.paint(lambda d: d.rectangle([x + 2, y + 2, x + 4, y + 3], fill=255), '3a4050', 1.5)
    for line in ([(0, 13), (10, 13), (14, 17), (31, 17)], [(14, 0), (14, 10), (17, 13), (31, 13)],
                 [(0, 29), (8, 29), (12, 25), (17, 25), (17, 31)], [(31, 2), (28, 5), (28, 10)]):
        t.paint(lambda d: d.line(line, fill=255, width=1), '39d98a', 0.9, glow=True)
    for p in ((10, 13), (17, 13), (28, 10), (8, 29)):
        t.paint(lambda d: d.ellipse([p[0] - 1, p[1] - 1, p[0] + 1, p[1] + 1], fill=255), 'b8ffd8', 1.2, glow=True)
    return t


def nightmare_top():
    t = Tex('2a1c3c', 24)
    scatter(10, lambda x, y: t.pebble(x, y, rng.integers(2, 6), rng.integers(2, 4), '362650', 0.9))
    for _ in range(7):  # roots
        x, y = rng.integers(2, 28, 2)
        pts = [(x, y), (x + rng.integers(2, 6), y + rng.integers(-3, 4)), (x + rng.integers(5, 10), y + rng.integers(-4, 5))]
        t.paint(lambda d: d.line(pts, fill=255), '6a448e', 1.0)
    scatter(5, lambda x, y: t.paint(lambda d: d.point([(x, y), (x + 1, y)], fill=255), 'c090ff', 0.6, glow=True))
    for x, y in ((8, 22), (23, 9)):  # half-buried bone
        t.paint(lambda d: d.line([(x, y), (x + 5, y - 2)], fill=255, width=2), 'b8ae9c', 1.2)
    return t


def gym_top():
    t = Tex('34353c', 14, 0.4)
    for y in range(0, N, 16):
        for x in range(0, N, 16):  # rubber mats with sunk seams
            t.paint(lambda d: d.line([(x, y), (x + 15, y)], fill=255), '1c1d22', -1.2)
            t.paint(lambda d: d.line([(x, y), (x, y + 15)], fill=255), '1c1d22', -1.2)
            for dx, dy in ((3, 3), (12, 3), (3, 12), (12, 12)):
                t.paint(lambda d: d.ellipse([x + dx - 1, y + dy - 1, x + dx + 1, y + dy + 1], fill=255), '55565f', 1.1)
    scatter(60, lambda x, y: t.paint(lambda d: d.point((x, y), fill=255), 'c0392b', 0.5))
    return t


def side(top, under, underlight):
    """The top material hanging over a packed subsoil."""
    body = Tex(under, 24)
    scatter(12, lambda x, y: body.pebble(x, y, rng.integers(2, 5), rng.integers(1, 4), underlight, 0.8))
    edge = [int(v) for v in np.clip(7 + noise(4)[0] * 9 + rng.integers(-1, 2, N), 4, 13)]
    for x in range(N):
        body.c[:edge[x], x] = top.c[:edge[x], x]
        body.h[:edge[x], x] = top.h[:edge[x], x] * 0.6 + 0.9
        body.lit[:edge[x], x] = top.lit[:edge[x], x]
        body.h[edge[x]:edge[x] + 2, x] = -1.0
    return body.image()


def confetti_top():
    t = Tex('5cc850', 22, 0.6)
    scatter(14, lambda x, y: t.pebble(x, y, rng.integers(2, 5), rng.integers(2, 4), '52b848', 0.7))
    for colour in ('ff5a8a', 'ffd84a', '4ac8ff', 'c86aff', 'ffffff'):
        scatter(9, lambda x, y: t.paint(lambda d: d.line([(x, y), (x + 2, y + int(rng.integers(-1, 2)))], fill=255), colour, 1.0))
    return t


def decay_top():
    t = Tex('6a5c34', 26, 0.7)
    scatter(12, lambda x, y: t.pebble(x, y, rng.integers(2, 6), rng.integers(2, 4), '574828', 0.8))
    scatter(40, lambda x, y: t.paint(lambda d: d.line([(x, y), (x + int(rng.integers(-2, 3)), y - 3)], fill=255), '8a8248', 0.8))
    for x, y in ((4, 9), (19, 22), (24, 6)):
        t.paint(lambda d: d.line([(x, y), (x + 4, y + 2), (x + 5, y + 6), (x + 9, y + 7)], fill=255), '1c140c', -1.4)
    return t


def fools_gold():
    t = Tex('d8a018', 26, 0.4)
    t.paint(lambda d: d.rectangle([0, 0, 31, 31], outline=255, width=3), 'ffe060', 1.2)
    t.paint(lambda d: d.rectangle([4, 4, 27, 27], outline=255, width=1), '8a5a08', -1.0)
    t.paint(lambda d: d.polygon([(16, 7), (25, 16), (16, 25), (7, 16)], fill=255), 'f0c030', 1.0)
    t.paint(lambda d: d.polygon([(16, 11), (21, 16), (16, 21), (11, 16)], fill=255), '7a1028', 1.4, glow=True)
    scatter(14, lambda x, y: t.paint(lambda d: d.point((x, y), fill=255), 'fff8c0', 0.9, glow=True))
    return t.image()


def neon():
    t = Tex('b030d0', 20, 0.3)
    t.paint(lambda d: d.rectangle([0, 0, 31, 31], outline=255, width=3), '2c0c40', 1.2)
    t.paint(lambda d: d.rectangle([3, 3, 28, 28], outline=255, width=2), '7a1c98', -0.6)
    t.paint(lambda d: d.rectangle([7, 7, 24, 24], outline=255, width=2), 'ffd8ff', 1.0, glow=True)
    t.paint(lambda d: d.rectangle([11, 11, 20, 20], fill=255), 'f070ff', 0.4, glow=True, var=30)
    for p in ((1, 1), (29, 1), (1, 29), (29, 29)):
        t.paint(lambda d: d.rectangle([p[0], p[1], p[0] + 1, p[1] + 1], fill=255), 'e8c8f8', 1.6)
    return t.image()


def crystal():
    t = Tex('1a6878', 30, 0.6)
    for x, y, w, h in ((1, 6, 9, 26), (9, 1, 10, 24), (19, 8, 9, 24), (25, 0, 6, 16), (13, 20, 8, 12), (0, 0, 6, 9)):
        mid = x + w // 2
        t.paint(lambda d: d.polygon([(x, y + 5), (mid, y), (mid, y + h), (x, y + h - 3)], fill=255), '5ae8f0', 1.2, glow=True)
        t.paint(lambda d: d.polygon([(mid, y), (x + w, y + 5), (x + w, y + h - 3), (mid, y + h)], fill=255), '1fa8c8', 0.7)
        t.paint(lambda d: d.line([(mid, y + 1), (mid, y + h - 2)], fill=255), 'e8ffff', 1.6, glow=True)
    return t.image()


def arcade():
    t = Tex('1a1a24', 10, 0.2)
    t.paint(lambda d: d.rectangle([2, 1, 29, 5], fill=255), 'd82860', 1.0)
    for x in range(5, 27, 4):
        t.paint(lambda d: d.rectangle([x, 2, x + 1, 4], fill=255), 'ffe860', 1.3, glow=True)
    t.paint(lambda d: d.rectangle([3, 7, 28, 20], fill=255), '6a6a7c', 1.2)
    t.paint(lambda d: d.rectangle([5, 9, 26, 18], fill=255), '0a2244', -0.8, var=6)
    for x, y, c in ((8, 11, 'ffe040'), (18, 14, 'ff5050'), (12, 15, '50ff70'), (22, 11, '50c0ff')):
        t.paint(lambda d: d.rectangle([x, y, x + 2, y + 1], fill=255), c, -0.4, glow=True)
    t.paint(lambda d: d.rectangle([2, 22, 29, 28], fill=255), '34344a', 1.0)
    t.paint(lambda d: d.ellipse([6, 23, 11, 27], fill=255), 'e02828', 1.8)
    for x, c in ((17, 'ffe040'), (21, '50c0ff'), (25, '50ff70')):
        t.paint(lambda d: d.ellipse([x, 24, x + 2, 26], fill=255), c, 1.6, glow=True)
    return t.image(frame=True)


def can():
    t = Tex('16161e', 8, 0.2)
    for y in (0, 28):
        t.paint(lambda d: d.rectangle([0, y, 31, y + 3], fill=255), 'b8bcc8', 1.0)
    t.paint(lambda d: d.polygon([(19, 5), (9, 18), (15, 18), (11, 27), (24, 13), (17, 13), (22, 5)], fill=255),
            '7cff30', 0.9, glow=True)
    for x in (4, 26):
        t.paint(lambda d: d.line([(x, 5), (x, 26)], fill=255), '3a3a4a', 0.5)
    return t.image(frame=True)


def tub():
    t = Tex('e4e0d8', 8, 0.2)
    t.paint(lambda d: d.rectangle([0, 0, 31, 6], fill=255), '23232b', 1.2)
    for x in range(1, 32, 3):
        t.paint(lambda d: d.line([(x, 1), (x, 5)], fill=255), '45454f', 1.5)
    t.paint(lambda d: d.rectangle([0, 11, 31, 25], fill=255), 'b83028', 0.7)
    t.paint(lambda d: d.rectangle([8, 17, 23, 18], fill=255), 'f4f0e8', 1.3)
    for x in (6, 23):
        t.paint(lambda d: d.rectangle([x, 14, x + 2, 21], fill=255), 'f4f0e8', 1.4)
    return t.image(frame=True)


def flower(petal, light, core, stem):
    im = Image.new('RGBA', (N, N))
    d = ImageDraw.Draw(im)

    def c(h):
        return tuple(int(v) for v in rgb(h)) + (255,)
    dark = tuple(int(v * 0.6) for v in rgb(stem)) + (255,)
    d.line([(15, 31), (15, 16), (16, 12)], fill=c(stem), width=2)
    d.line([(17, 31), (17, 17)], fill=dark)
    for leaf in ([(15, 25), (8, 20), (5, 21), (10, 26)], [(16, 27), (22, 22), (27, 22), (21, 28)]):
        d.polygon(leaf, fill=c(stem), outline=dark)
    edge = tuple(int(v * 0.55) for v in rgb(petal)) + (255,)
    for dx, dy in ((0, -6), (6, -2), (4, 5), (-4, 5), (-6, -2)):
        d.ellipse([11 + dx, 6 + dy, 21 + dx, 15 + dy], fill=c(petal), outline=edge)
        d.ellipse([13 + dx, 7 + dy, 17 + dx, 10 + dy], fill=c(light))
    d.ellipse([12, 7, 20, 14], fill=c(core), outline=edge)
    d.point([(14, 9), (15, 9), (14, 10)], fill=(255, 255, 255, 255))
    return im


def void(colour, speck):
    t = Tex(colour, 5, 0.12)
    scatter(14, lambda x, y: t.paint(lambda d: d.point((x, y), fill=255), speck, 0.3, glow=True))
    return t.image(30)


def mattress():
    t = Tex('8c8678', 16, 0.3)
    for x, y, r in ((8, 10, 6), (22, 21, 5), (25, 6, 2)):
        t.paint(lambda d: d.ellipse([x - r, y - r, x + r, y + r], fill=255), '6e5e3e', -0.3, var=24)
        t.paint(lambda d: d.ellipse([x - r + 2, y - r + 2, x + r - 2, y + r - 2], fill=255), '7a6a48', -0.2, var=24)
    for y in (0, 15, 30):
        t.paint(lambda d: d.line([(0, y), (31, y)], fill=255), '56503f', -1.2)
    for x in range(5, 32, 10):
        for y in (7, 23):
            t.paint(lambda d: d.ellipse([x - 1, y - 1, x + 1, y + 1], fill=255), '48422f', -1.4)
    return t.image()


def enrich(t, name):
    """A second pass of small things, so no tile reads as flat."""
    dot = lambda x, y, c, h=0.8, glow=False: t.paint(lambda d: d.point((x % N, y % N), fill=255), c, h, glow=glow)
    if name == 'circuit_turf':
        scatter(26, lambda x, y: dot(x, y, 'c8a850'))
        scatter(5, lambda x, y: t.paint(lambda d: d.line([(x, y), (x + 4, y)], fill=255), '1f6a48', 0.6))
        scatter(4, lambda x, y: dot(x, y, 'ff60c0', glow=True))
    elif name == 'nightmare_soil':
        for c, cap in ((3, '7a3aa8'), (3, '3a78a8')):
            scatter(c, lambda x, y: (t.paint(lambda d: d.ellipse([x, y, x + 3, y + 2], fill=255), cap, 1.3), dot(x + 1, y, 'e8c8ff', 1.4, True)))
        scatter(30, lambda x, y: dot(x, y, '140c20', -0.6))
    elif name == 'gym_turf':
        scatter(40, lambda x, y: dot(x, y, 'd8d8e0', 0.3))
        scatter(5, lambda x, y: t.paint(lambda d: d.arc([x, y, x + 6, y + 6], 20, 200, fill=255), '6a6c78', 0.5))
    else:
        scatter(34, lambda x, y: (dot(x, y, '2f7a30', 1.0), dot(x, y + 1, '7ee06a', 0.6)))
        scatter(4, lambda x, y: [dot(x + dx, y + dy, 'ffffff', 1.2) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))] + [dot(x, y, 'ffd84a', 1.3)])
    return t


def textures():
    """name -> image; turfs add _side and _bottom."""
    T = {}
    tops = {'circuit_turf': (circuit_top(), '2a2620', '4a4436'), 'nightmare_soil': (nightmare_top(), '1e1428', '3a2a48'),
            'gym_turf': (gym_top(), '46342a', '6a5244'), 'confetti_turf': (confetti_top(), '5a3a2a', '7a5a40'),
            'decay_grass': (decay_top(), '3a2e22', '544432')}
    for name, (top, under, light) in tops.items():
        if name != 'decay_grass':
            enrich(top, name)
        T[name] = top.image()
        T[name + '_side'] = side(top, under, light)
        base = Tex(under, 24)
        scatter(12, lambda x, y: base.pebble(x, y, rng.integers(2, 6), rng.integers(2, 4), light, 0.8))
        T[name + '_bottom'] = base.image()
    T['fools_gold'] = fools_gold()
    T['pixel_ore'] = ore('2ec46a', 'a8ffc8')
    T['rgb_ore'] = ore('e040b0', 'ff9ae0')
    T['dreamstone_ore'] = ore('7a5ae8', 'c8b8ff', '4a4460')
    T['titan_ore'] = ore('e8402c', 'ff9a6a', '3c3c44')
    # overlapping roach plates, domed, each with a ridge down the middle
    scales = Tex('3a1c0c', 24)
    for row in range(5):
        for col in range(-1, 5):
            scales.pebble(col * 8 + (row % 2) * 4, row * 7 - 2, 5, 5, '8a4a20', 1.0)
            scales.pebble(col * 8 + (row % 2) * 4, row * 7 - 3, 1, 3, 'c07a3a', 1.0)
    T['roach_scale_block'] = scales.image()
    T.update(neon_block=neon(), rgb_crystal=crystal(), arcade_cabinet=arcade(), energy_can=can(), protein_tub=tub(),
             glitch_bloom=flower('28c8e8', 'b8f8ff', 'ff30c0', '2e9a68'),
             moonpetal=flower('a898e8', 'e8e0ff', 'ffe880', '54447a'),
             void_white=void('f0f0f6', 'ffffff'), void_black=void('08080e', '6a5a9a'), hotel_bed=mattress())
    return T


if __name__ == '__main__':
    import sys
    T = textures()
    sheet = Image.new('RGB', (8 * 208, ((len(T) + 7) // 8) * 208), (139, 139, 139))
    for i, (k, v) in enumerate(T.items()):
        tile = Image.new('RGBA', (64, 64))
        for x in (0, 32):
            for y in (0, 32):
                tile.paste(v, (x, y))
        sheet.paste(tile.resize((192, 192), Image.NEAREST), (i % 8 * 208 + 8, i // 8 * 208 + 8), tile.resize((192, 192), Image.NEAREST))
    sheet.save(sys.argv[1])
