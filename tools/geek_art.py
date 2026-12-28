"""Geek Squad: a pocket MurphyQuest. He wears the big man's head (same curls, skin and square spectacles), with the
goatee, blue electric eyes, badge suit and purple cape of the artist's Geek Squad sheet, painted in the same manner."""
import numpy as np

import quest_art as q
from models import C, P
from stalker_art import PPU, pix, tone, lit, rim, speckle, rgba, _separate, _neighbours

SUIT, PLATE, CAPE, METAL, BADGE = '24232b', '3d3c46', '3c137e', '6e6d78', '0f0d18'
BLUE, VIOLET = np.array((54, 150, 255), np.float32), np.array((140, 60, 236), np.float32)
SHIFT = 7                                   # his head sits this much lower than it does in quest_art's numbers

FONT = {'G': ('01110', '10001', '10000', '10111', '10001', '10001', '01110'),
        'E': ('11111', '10000', '10000', '11110', '10000', '10000', '11111'),
        'K': ('10001', '10010', '10100', '11000', '10100', '10010', '10001'),
        'S': ('01111', '10000', '10000', '01110', '00001', '00001', '11110'),
        'Q': ('01110', '10001', '10001', '10001', '10101', '10010', '01101'),
        'U': ('10001', '10001', '10001', '10001', '10001', '10001', '01110'),
        'A': ('01110', '10001', '10001', '11111', '10001', '10001', '10001'),
        'D': ('11110', '10001', '10001', '10001', '10001', '10001', '11110')}


# ------------------------------------------------------------------ cloth, seams and plate
def _seams(f, out, paths):
    """Jagged circuits of light down the suit: blue above, turning violet toward the foot."""
    glow = np.zeros((f.h, f.w, 4), np.float32)
    u = f.x if f.side in ('front', 'back') else f.z
    for points in paths:
        points = [(a, b) for a, b in points]
        d = q._polyline(u, f.y, points)
        core = d < 0.55 / PPU
        halo = ~core & (d < 1.1 / PPU)
        ys = [b for _, b in points]
        t = np.clip((f.y - min(ys)) / max(max(ys) - min(ys), 1e-6) * 2.2 - 0.3, 0, 1)[..., None]
        colour = VIOLET + (BLUE - VIOLET) * t
        out[halo] = (out * 0.7 + colour * 0.3)[halo]
        out[core] = (colour + (255 - colour) * 0.3)[core]
        glow[core, :3], glow[core, 3] = out[core], 255
    return out, glow


def suit(front=(), back=(), side=(), mirror=False, top=2.3):
    """Charcoal tech weave; paths are [(across, height), ...] for the faces they run over."""
    def fn(f):
        level = lit(f, top, 0.5) + speckle(f, 0.22) + q._patches(f, 2, 0.16)
        level = level + np.where((f.i + 2 * f.j) % 5 == 0, -0.3, 0.0)
        out = tone(SUIT, level)
        paths = {'front': front, 'back': back, 'left': side, 'right': side}.get(f.side, ())
        out, glow = _seams(f, out, paths)
        return rgba(out, glow=glow if paths else None)
    return pix(fn)


def plate(colour=PLATE, top=2.5):
    def fn(f):
        level = rim(f, lit(f, top, 0.5) + speckle(f, 0.22), 0.9, 1.0)
        return rgba(tone(colour, level))
    return pix(fn)


def cloth(folds=False, top=2.2):
    """The purple: a soft weave, and on the cape deep V folds falling from the shoulders."""
    def fn(f):
        level = lit(f, top, 0.7 if f.wall else 0.0) + speckle(f, 0.2) + q._patches(f, 2, 0.14)
        if folds and f.side in ('front', 'back'):
            v = np.abs(f.x) * 1.25 - (f.y - 3) * 0.42
            level = level + np.select((np.mod(v, 3.4) < 0.8, np.mod(v, 3.4) > 2.5), (0.75, -0.8), 0.0)
        else:
            level = level + np.where(np.abs(np.mod(f.y + np.abs(f.x) * 0.35, 1.5) - 0.2) < 0.2, -0.7, 0.0)
        return rgba(tone(CAPE, level))
    return pix(fn)


def band(colour=CAPE, top=2.6):
    return pix(lambda f: rgba(tone(colour, rim(f, lit(f, top, 0.4) + speckle(f, 0.15), 1.0, 0.8))))


def badge(f):
    """The GEEK SQUAD shield, lettered pixel by pixel, over a little lit laptop."""
    h, w = f.h, f.w
    j, i = np.mgrid[0:h, 0:w]
    out = tone(BADGE, lit(f, 2.0, 0.6) + speckle(f, 0.15))
    cut = np.minimum(i, w - 1 - i) - np.abs(j - h * 0.42) * 0.42 + 8        # a six-sided shield
    inside = cut >= 0
    edge = inside & ((cut < 2.2) | (j < 2) | (j >= h - 2))
    out[edge] = tone(CAPE, np.full((h, w), 3.4))[edge]
    out[~inside] = tone(SUIT, lit(f, 2.0, 0.4))[~inside]
    glow = np.zeros((h, w, 4), np.float32)

    def word(text, top, size=2):
        x = (w - (len(text) * 6 - 1) * size) // 2
        for n, ch in enumerate(text):
            for row, bits in enumerate(FONT[ch]):
                for col, on in enumerate(bits):
                    if on == '1':
                        y0, x0 = top + row * size, x + (n * 6 + col) * size
                        out[y0 + 1:y0 + size + 1, x0 + 1:x0 + size + 1] = (44, 40, 66)      # drop shadow
                        out[y0:y0 + size, x0:x0 + size] = (232, 232, 242) if row < 4 else (180, 180, 200)
    word('GEEK', 4)
    word('SQUAD', 19)
    mid = w // 2
    screen = np.zeros((h, w), bool)
    screen[34:43, mid - 9:mid + 9] = True
    screen[36:41, mid - 7:mid + 7] = False
    screen[43:45, mid - 13:mid + 13] = True
    out[screen] = (90, 190, 255)
    glow[screen, :3], glow[screen, 3] = (90, 190, 255), 255
    return rgba(out, glow=glow)


def ring(f):
    """The wrist gadget: a bolted steel ring round a lit blue lens."""
    cx, cy = (f.w - 1) / 2, (f.h - 1) / 2
    r = np.hypot((f.i - cx) / (f.w / 2), (f.j - cy) / (f.h / 2))
    out = tone(METAL, 2.2 + np.where(f.j < cy, 0.8, -0.5) + speckle(f, 0.2))
    out[r > 1.02] = tone(SUIT, lit(f, 2.4, 0.4))[r > 1.02]
    out[(r < 0.68)] = (16, 14, 30)
    eye = r < 0.5
    out[eye] = (BLUE + (255 - BLUE) * np.clip(0.75 - r * 1.8, 0, 1)[..., None])[eye]
    glow = np.zeros((f.h, f.w, 4), np.float32)
    glow[eye, :3], glow[eye, 3] = out[eye], 255
    return rgba(out, glow=glow if f.side == 'front' else None)


def fist(f):
    f.y = f.y + 1.0                                  # q's hand has its knuckle lines around y 9.7
    level = 2.3 + speckle(f, 0.22) - (0.9 if f.side == 'bottom' else 0.0)
    if f.side == 'front':
        for k in (-1.4, 0.0, 1.4):
            level = level - ((np.abs(f.x - (np.mean(f.x) + k)) < 0.17) & (f.y < 12.7)) * 0.6
        level = level + np.where(np.abs(f.y - 13.0) < 0.2, 0.6, 0.0)
    return rgba(tone(q.SKIN, level))


# ------------------------------------------------------------------ his face
def face(f):
    return q.face(f, geek=True)


def lens(f):
    """Electric eyes: deep blue glass, a white-hot spark with a flare running across it, violet below."""
    u = (f.i + 0.5) / f.w - 0.5
    v = (f.j + 0.5) / f.h - 0.5
    out = np.zeros((f.h, f.w, 3), np.float32) + (30, 36, 150)
    out[v > 0.12] = (92, 52, 190)
    out[((f.i + f.j) % 4 == 0)] += 16
    halo = (u * u * 6 + v * v * 14 < 0.55) | (np.abs(v) < 0.13)
    out[halo] = (60, 130, 255)
    core = (u * u * 14 + v * v * 22 < 0.42) | ((np.abs(v) < 0.1) & (np.abs(u) < 0.34))
    out[core] = (140, 225, 255)
    heart = u * u * 40 + v * v * 40 < 0.5
    out[heart] = (244, 252, 255)
    glow = np.zeros((f.h, f.w, 4), np.float32)
    glow[..., :3], glow[..., 3] = out, 255
    return rgba(out, glow=glow if f.side == 'front' else None)


def frame(f):
    return rgba(tone('171a3c', rim(f, lit(f, 2.0, 0.3), 1.3, 0.5)))


# ------------------------------------------------------------------ geometry
def _head():
    head = q._head(face, q.profile, lens, frame)
    head.pivot = (head.pivot[0], head.pivot[1] - SHIFT, head.pivot[2])
    for c in head.cubes:                       # painted in the big man's coordinates, worn seven lower
        c.o = (c.o[0], c.o[1] - SHIFT, c.o[2])
        c.mat['drop'] = q.LIFT + SHIFT
    for c in head.cubes:                       # the nose stops above the lip, so no red shows in profile
        if [round(float(v), 2) for v in c.s] == [1.2, 1.3, 0.4]:
            c.o, c.s = (c.o[0], 34.45 - SHIFT, c.o[2]), (1.2, 0.75, 0.4)
    for c in head.cubes:                       # the spectacles sit right against him, nothing jutting out
        fn = c.mat.get('fn')
        if fn in (lens, frame):
            (x, y, z), (w, h, d) = c.o, c.s
            if float(d) > 2:                   # the arms, hugging the side of the head
                x = x + 0.14 if float(x) < 0 else x - 0.14
            c.o = (x, y, float(z) + (0.15 if fn is lens else 0.26))
    return head


def geek():
    chest = suit(front=([(-3.6, 23.6), (-5.0, 21.4), (-4.3, 20.2), (-4.9, 18.0)],
                        [(3.6, 23.6), (5.0, 21.4), (4.3, 20.2), (4.9, 18.0)]),
                 back=([(-3.0, 23.6), (-4.6, 20.8), (-3.8, 19.6), (-4.6, 18.0)],
                       [(3.0, 23.6), (4.6, 20.8), (3.8, 19.6), (4.6, 18.0)]))
    waist = suit(front=([(-3.9, 18.0), (-3.0, 16.0), (-3.6, 14.6), (-2.6, 12.2)],
                        [(3.9, 18.0), (3.0, 16.0), (3.6, 14.6), (2.6, 12.2)],
                        [(-2.6, 17.0), (0.0, 14.8), (2.6, 17.0)]),
                 back=([(-3.9, 18.0), (-3.0, 16.0), (-3.6, 14.6), (-2.6, 12.2)],
                       [(3.9, 18.0), (3.0, 16.0), (3.6, 14.6), (2.6, 12.2)]), top=2.1)
    body = [C(-6, 18, -3, 12, 6, 6, chest), C(-5, 12, -2.75, 10, 6, 5.5, waist),
            C(-5.2, 16.9, -3.55, 10.4, 6, 0.8, plate(SUIT), front=pix(badge, 8)),
            C(-5.2, 11.9, -2.95, 10.4, 1.4, 5.9, plate()),                                   # belt
            C(-1.1, 11.75, -3.2, 2.2, 1.7, 0.45, band(METAL))]
    purple = cloth()
    for x in (-6.45, 3.85):                                                                  # the draped collar
        body += [C(x, 22.6, -3.45, 2.6, 1.8, 6.9, purple),
                 C(x + 0.35, 21.7, -3.35, 1.9, 0.9, 6.7, purple)]
    body += [C(-5.6, 21.6, 2.2, 11.2, 2.6, 1.5, purple)]
    cape = P('cape', (0, 23, 3), [C(-6.6, 3, 3.05, 13.2, 19.6, 0.8, cloth(folds=True, top=2.3)),
                                  C(-6.9, 20.8, 2.95, 13.8, 1.9, 1.3, cloth(top=2.7))])

    arms = []
    for side, sx in (('right', -1), ('left', 1)):
        def at(x, w):
            return x if sx > 0 else -x - w
        cx = sx * 9.0
        upper = suit(front=([(cx - 2.2 * sx, 23.6), (cx + 0.2 * sx, 22.0), (cx - 0.8 * sx, 20.6), (cx + 1.6 * sx, 18.4)],
                            [(cx + 0.2 * sx, 22.0), (cx + 2.4 * sx, 21.6)]),
                     back=([(cx - 1.8 * sx, 23.6), (cx + 0.6 * sx, 21.4), (cx - 0.4 * sx, 20.0), (cx + 1.4 * sx, 18.4)],),
                     side=([(-1.2, 23.6), (0.8, 21.4), (-0.4, 20.2), (1.4, 18.4)],))
        fore = suit(front=([(cx - 1.8, 17.8), (cx + 0.4, 16.2), (cx - 0.6, 15.2), (cx + 1.6, 14.2)],) if sx > 0 else (),
                    side=([(1.4, 17.8), (-0.6, 16.4), (0.6, 15.2), (-1.4, 14.2)],))
        up = [C(at(6, 6), 18, -3, 6, 6, 6, upper, inflate=0.25),
              C(at(6.5, 6), 22.7, -3.35, 6, 1.7, 6.7, plate()),                              # shoulder guard
              C(at(9.6, 3), 22.2, -3.45, 3, 0.55, 6.9, band())]
        low = [C(at(6.25, 5.5), 14, -2.75, 5.5, 4, 5.5, fore),
               C(at(6.0, 6), 14.0, -3.0, 6, 1.0, 6, band()),
               C(at(6.4, 5.2), 11, -2.6, 5.2, 3, 5.2, pix(fist)),
               C(at(6.15, 5.7), 16.9, -2.95, 5.7, 0.9, 5.9, plate())]
        if sx < 0:                                                                           # the gadget
            low += [C(at(6.2, 5.6), 13.6, -3.5, 5.6, 4.6, 0.8, plate(METAL, 1.9)),
                    C(at(7.0, 4.0), 13.9, -4.0, 4.0, 4.0, 0.55, plate(METAL), front=pix(ring, 6))]
        arms.append(P(f'{side}_arm', (sx * 7, 22, 0), up, [P(f'{side}_forearm', (cx, 18, 0), low)]))

    parts = [P('body', (0, 12, 0), body, [_head()] + arms + [cape])]
    for side, sx in (('right', -1), ('left', 1)):
        def at(x, w):
            return x if sx > 0 else -x - w
        cx = sx * 2.6
        thigh = suit(front=([(cx - 0.6 * sx, 12.0), (cx + 0.8 * sx, 10.2), (cx - 0.2 * sx, 8.8), (cx + 0.9 * sx, 6.0)],),
                     back=([(cx - 0.6 * sx, 12.0), (cx + 0.8 * sx, 9.6), (cx, 8.0), (cx + 0.9 * sx, 6.0)],))
        shin = suit(front=([(cx + 0.9 * sx, 6.0), (cx - 0.4 * sx, 4.4), (cx + 0.6 * sx, 3.2), (cx - 0.8 * sx, 2.0)],),
                    side=([(-0.8, 6.0), (0.6, 4.4), (-0.4, 3.2), (0.8, 2.0)],), top=2.1)
        up = [C(at(0.1, 5), 6, -2.5, 5, 6, 5, thigh)]
        low = [C(at(0.15, 4.9), 2, -2.45, 4.9, 4, 4.9, shin),
               C(at(0.55, 4.1), 4.6, -3.2, 4.1, 2.2, 1.0, plate()),                          # knee guard
               C(at(0.0, 5.3), 2.5, -2.75, 5.3, 0.8, 5.5, band()),
               C(at(0.0, 5.3), 0.6, -3.5, 5.3, 1.9, 6.4, plate(SUIT, 2.6)),                  # boot
               C(at(0.0, 5.35), 0, -3.75, 5.35, 0.7, 6.8, plate(PLATE, 2.0)),                # sole
               C(at(4.95, 0.7), 1.0, -1.0, 0.7, 1.3, 1.3, pix(q.gem))]                       # a stone at the ankle
        parts.append(P(f'{side}_leg', (cx, 12, 0), up, [P(f'{side}_shin', (cx, 6, 0), low)]))
    _separate(parts)
    _neighbours(parts)
    return parts
