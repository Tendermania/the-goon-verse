"""Geometry, materials and keyframe animations for every Nicoverse mob.

Coordinates: pixels (16 = one block), +y up from the ground, front = -z, the mob's
right hand side = -x. Pivots and cube origins are absolute (rest pose)."""


class P:
    def __init__(self, name, pivot, cubes=(), children=(), rot=(0, 0, 0)):
        self.name, self.pivot, self.cubes = name, pivot, list(cubes)
        self.children, self.rot = list(children), rot


class C:
    def __init__(self, x, y, z, w, h, d, mat, inflate=0.0, front=None, glow=None, **faces):
        self.o, self.s, self.mat, self.inflate = (x, y, z), (w, h, d), mat, inflate
        self.faces = dict(faces)
        if front:
            self.faces['front'] = front
        self.glow = glow  # None, or a colour: the whole cube is emissive


def M(kind, *colors, **kw):
    return dict(kind=kind, colors=colors, **kw)


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def skin(h):
    return M('skin', rgb(h))


def cloth(h, **kw):
    return M('cloth', rgb(h), **kw)


def plate(h, **kw):
    return M('plate', rgb(h), **kw)


def metal(h, **kw):
    return M('metal', rgb(h), **kw)


def hair(h):
    return M('hair', rgb(h))


def flat(h):
    return M('flat', rgb(h))


def face(name, **kw):
    return M('face', name=name, **kw)


# ------------------------------------------------------------------ head helpers
def head(who, skin_c, hair_c, y=24, curls=0, glasses=None, short_hair=True, extra=(), children=(),
         z=0, w=8, h=9, d=8, face_kw=None, eye=0.45):
    hw = w / 2
    cubes = [C(-hw, y, z - d / 2, w, h, d, M('head', rgb(skin_c), rgb(hair_c)),
               front=face(who, **(face_kw or {})))]
    hm = hair(hair_c)
    if short_hair:
        cubes += [C(-hw, y + h - 1, z - d / 2, w, 2, d, hm, inflate=0.25),
                  C(-hw, y + 3, z + d / 2 - 2, w, h - 3, 2, hm, inflate=0.3)]
    if curls:  # a cloud of chunky curls framing the face
        r = curls
        cubes += [C(-hw - r, y + 3, z - 2, r, h - 2, d - 1, hm),
                  C(hw, y + 3, z - 2, r, h - 2, d - 1, hm),
                  C(-hw - r + 1, y + h, z - 3, w + 2 * r - 2, r, d - 1, hm),
                  C(-hw - r + 1, y + 1, z + d / 2, w + 2 * r - 2, h, r, hm)]
        spots = [(-hw - r - 1, y + 5, -1), (-hw - r - 1, y + 9, 1), (hw + r - 1, y + 4, 0),
                 (hw + r - 1, y + 8, -2), (-hw - 1, y + h + r - 1, -1), (hw - 2, y + h + r - 1, 0),
                 (-1, y + h + r - 1, 2), (-hw - r, y + 1, 1), (hw + r - 2, y + 1, 1),
                 (-hw - 1, y + h - 1, -d / 2 - 0.5), (hw - 1, y + h - 1, -d / 2 - 0.5),
                 (-2, y + h, -d / 2 - 0.4)]
        for i, (sx, sy, sz) in enumerate(spots):
            cubes.append(C(sx, sy, z + sz, 2, 2, 2, hm, inflate=0.15 * (i % 3)))
    if glasses:
        g = flat(glasses)
        gz = z - d / 2 - 0.8
        gy = y + h * (1 - eye) - 1.2
        for x0 in (-3.9, 0.4):
            cubes += [C(x0, gy + 2.1, gz, 3.5, 0.45, 0.5, g), C(x0, gy, gz, 3.5, 0.45, 0.5, g),
                      C(x0, gy, gz, 0.45, 2.5, 0.5, g), C(x0 + 3.05, gy, gz, 0.45, 2.5, 0.5, g)]
        cubes += [C(-0.4, gy + 1.6, gz, 0.8, 0.45, 0.5, g),
                  C(-hw - 0.3, gy + 1.8, gz, 0.4, 0.4, d / 2 + 1, g),
                  C(hw - 0.1, gy + 1.8, gz, 0.4, 0.4, d / 2 + 1, g)]
    cubes += list(extra)
    return P('head', (0, y, z), cubes, children)


def limb(name, pivot, cubes, children=()):
    return P(name, pivot, cubes, children)


def humanoid(head_part, torso, arm, leg, hand=None, shoe=None, bulk=0, torso_front=None,
             torso_extra=(), arm_r_extra=(), arm_l_extra=(), body_children=(), bare_fore=None):
    """Proportions: legs 12, torso 12, head 9. bulk widens torso and limbs."""
    b = bulk
    hand = hand or skin('b07855')
    shoe = shoe or flat('15151a')
    tw, td, aw = 8 + 2 * b, 4 + b, 4 + b
    lw = 4 + b // 2
    body = [C(-tw / 2, 18, -td / 2, tw, 6, td, torso, front=torso_front[0] if torso_front else None),
            C(-tw / 2 + b / 2, 12, -td / 2 + 0.25, tw - b, 6, td - 0.5, torso,
              front=torso_front[1] if torso_front else None)]
    body += list(torso_extra)
    kids = [head_part]
    for side, sx, extra in (('right', -1, arm_r_extra), ('left', 1, arm_l_extra)):
        x0 = -tw / 2 - aw if sx < 0 else tw / 2
        cx = x0 + aw / 2
        upper = [C(x0, 18, -aw / 2, aw, 6, aw, arm, inflate=0.25 if b > 1 else 0)]
        fore_m = bare_fore or arm
        fore = [C(x0 + 0.25, 14, -aw / 2 + 0.25, aw - 0.5, 4, aw - 0.5, fore_m),
                C(x0, 11, -aw / 2, aw, 3, aw, hand)] + list(extra)
        kids.append(P(f'{side}_arm', (sx * (tw / 2 + 1), 22, 0), upper,
                      [P(f'{side}_forearm', (cx, 18, 0), fore)]))
    kids += list(body_children)
    parts = [P('body', (0, 12, 0), body, kids)]
    for side, x0 in (('right', -lw - 0.1), ('left', 0.1)):
        cx = x0 + lw / 2
        parts.append(P(f'{side}_leg', (cx, 12, 0), [C(x0, 6, -lw / 2, lw, 6, lw, leg)],
                       [P(f'{side}_shin', (cx, 6, 0),
                          [C(x0 + 0.2, 2, -lw / 2 + 0.2, lw - 0.4, 4, lw - 0.4, leg),
                           C(x0, 0, -lw / 2 - 1, lw, 2, lw + 1, shoe)])]))
    return parts


# ------------------------------------------------------------------ 1. nico cockroach
def roach():
    shell, dark, belly, black = plate('6e3418'), plate('35170d'), plate('a4602c', seg=True), plate('17100e')
    ant = plate('5a2a16', seg=True)

    def antenna(side, sx):
        base = (sx * 2.5, 45, -2)
        pts = [base, (sx * 8, 53, -2), (sx * 15, 58, -1), (sx * 21, 54, -1), (sx * 23, 44, -1)]
        widths = [2.2, 1.8, 1.4, 1.0]
        node = None
        for i in range(len(pts) - 1, 0, -1):
            (ax, ay, az), (bx, by, bz) = pts[i - 1], pts[i]
            n, w = 4, widths[i - 1]
            cubes = []
            for k in range(n * 2 + 1):
                t = k / (n * 2)
                s = w + (0.5 if k % 2 == 0 else 0)
                cubes.append(C(ax + (bx - ax) * t - s / 2, ay + (by - ay) * t - s / 2,
                               az + (bz - az) * t - s / 2, s, s, s, ant))
            node = P(f'{side}_antenna{i}', pts[i - 1], cubes, [node] if node else [])
        return node

    hd = head('roach', 'a86a45', '1c1210', y=32, z=-3, short_hair=False, extra=[
        C(-4, 39.5, -6.5, 8, 3, 8, hair('1c1210'), inflate=0.3),
        C(-5, 34, -4, 1, 7, 6, hair('1c1210')), C(4, 34, -4, 1, 7, 6, hair('1c1210')),
        C(-4, 33, 1, 8, 8, 2, hair('1c1210')),
        C(-3, 40.6, -7.8, 2.6, 0.9, 1, shell), C(0.4, 40.6, -7.8, 2.6, 0.9, 1, shell),
        C(-4.6, 36, -7.8, 0.9, 4.6, 1, shell), C(3.7, 36, -7.8, 0.9, 4.6, 1, shell),
        C(-3.6, 34.6, -7.8, 1, 1.6, 1, shell), C(2.6, 34.6, -7.8, 1, 1.6, 1, shell),
        C(-2.6, 30.8, -7.6, 1, 2, 1, dark), C(1.6, 30.8, -7.6, 1, 2, 1, dark),
        C(-1.9, 30.4, -7.6, 1, 0.9, 1, dark), C(0.9, 30.4, -7.6, 1, 0.9, 1, dark),
    ], children=[antenna('right', -1), antenna('left', 1)])
    chest = [C(-9, 24, -6, 9, 8, 9, belly if False else plate('9a5526', gloss=True)),
             C(0, 24, -6, 9, 8, 9, plate('9a5526', gloss=True)),
             C(-7, 20, -4.5, 14, 4, 7, belly), C(-5.5, 14, -4, 11, 6, 6, belly),
             C(-4, 12, -3.5, 8, 2, 5, dark),
             C(-7.5, 30, -3, 15, 4, 8, shell), C(-5, 33, -4, 10, 1.5, 3, dark),
             C(-8, 22, 3, 16, 11, 3, dark)]
    wings = []
    for side, sx in (('right', -1), ('left', 1)):
        x0 = -8 if sx < 0 else 0.2
        wings.append(P(f'{side}_wing', (sx * 3, 32, 6), [
            C(x0, 22, 5.6, 7.8, 12, 1, plate('4d2312', veins=True)),
            C(x0 + 1, 13, 6, 6, 9, 0.8, plate('3e1c10', veins=True)),
            C(x0 + 2.2, 8, 6.2, 3.6, 5, 0.6, plate('32160d', veins=True))]))
    arms = []
    for side, sx in (('right', -1), ('left', 1)):
        m = (lambda x, w: x) if sx > 0 else (lambda x, w: -x - w)
        upper = [C(m(8, 8), 25, -5, 8, 8, 8, plate('8a4a22', gloss=True), inflate=0.3),
                 C(m(10, 6), 18, -3.5, 6, 8, 6, shell)]
        fore = [C(m(10.5, 7), 13, -4.5, 7, 7, 7, plate('8a4a22', gloss=True)),
                C(m(11, 6), 9, -4, 6, 4, 6, dark)]
        claws = [C(m(11, 1.5), 3, -4.5, 1.5, 6, 1.5, black), C(m(13.2, 1.5), 2, -3.5, 1.5, 7, 1.5, black),
                 C(m(15.4, 1.5), 3, -2.5, 1.5, 6, 1.5, black), C(m(10, 1.5), 5, -1, 1.5, 4, 1.5, black)]
        arms.append(P(f'{side}_arm', (sx * 10, 30, -1), upper,
                      [P(f'{side}_forearm', (sx * 13, 19, -1), fore + claws)]))
    body = P('body', (0, 14, 0), chest, [hd] + arms + wings)
    legs = []
    for side, sx in (('right', -1), ('left', 1)):
        m = (lambda x, w: x) if sx > 0 else (lambda x, w: -x - w)
        thigh = [C(m(2.5, 6), 8, -5, 6, 8, 7, shell), C(m(5, 4), 6, -6.5, 4, 4, 4, black, inflate=0.2)]
        shin = [C(m(5.5, 5), 3, -5, 5, 5, 5, shell), C(m(7, 4), 1, -3, 4, 3, 4, dark),
                C(m(6, 7), 0, -6, 7, 2, 7, dark),
                C(m(5.5, 1.5), 0, -9, 1.5, 1.5, 3, black), C(m(8.7, 1.5), 0, -10, 1.5, 1.5, 4, black),
                C(m(11.8, 1.5), 0, -8.5, 1.5, 1.5, 3, black)]
        legs.append(P(f'{side}_leg', (sx * 4, 14, 0), thigh, [P(f'{side}_shin', (sx * 7, 7, -3), shin)]))
    return [body] + legs


# ------------------------------------------------------------------ 2. burger
def burger():
    bun, bun_in = M('bun', rgb('b8651f')), cloth('d99a4e')
    patty, cheese = M('patty', rgb('4a2414')), M('flat', rgb('f2a81d'))
    lettuce, tomato = M('lettuce', rgb('5a9a2a')), cloth('c2271c')
    crab = plate('9c3a12', gloss=True)
    black = plate('1a0f0c')
    top = [C(-9, 22, -7, 18, 3, 14, bun), C(-8, 25, -6, 16, 2, 12, bun), C(-6, 27, -5, 12, 2, 10, bun)]
    for i, (x, z) in enumerate([(-5, -3), (-1, -1), (3, -4), (1, 2), (-4, 2), (4, 1), (-2, -4)]):
        top.append(C(x, 29, z, 1.4, 0.5, 0.9, flat('f4e0b0')))
    mid = [C(-10, 20, -7.5, 20, 2, 15, lettuce), C(-9.5, 17, -7, 4, 3, 14, tomato),
           C(5.5, 17, -7, 4, 3, 14, tomato), C(-9, 12, -7, 18, 3, 14, patty),
           C(-9.5, 10.6, -7.5, 19, 1.6, 15, cheese), C(-8, 8, -7.4, 2, 3, 1, cheese),
           C(5, 8.5, -7.4, 2, 2.5, 1, cheese), C(-9, 9, -7, 18, 2, 14, patty),
           C(-9.6, 7.6, -7.4, 19.2, 1.4, 14.8, lettuce), C(-8.5, 4, -6.5, 17, 4, 13, bun_in),
           C(-5.5, 12, -5, 11, 10, 8, cloth('3b1a0c'))]
    head_p = P('head', (0, 16, -6), [
        C(-5, 10.5, -9, 10, 11.5, 4, M('head', rgb('c98a5c'), rgb('2b1a12')), front=face('burger')),
        C(-6, 19, -8.5, 2, 3, 3, hair('2b1a12')), C(4, 19, -8.5, 2, 3, 3, hair('2b1a12'))])
    body = P('body', (0, 8, 0), mid, [P('bun', (0, 22, 0), top), head_p])
    legs = []
    for side, sx in (('right', -1), ('left', 1)):
        m = (lambda x, w: x) if sx > 0 else (lambda x, w: -x - w)
        for i, z in enumerate((-5, 0, 5)):
            reach = [2, 1, 0][i]
            legs.append(P(f'{side}_leg{i}', (sx * 8, 11, z), [
                C(m(8, 6 + reach), 10, z - 1.5, 6 + reach, 3, 3, crab),
                C(m(13 + reach, 3), 5, z - 1.5, 3, 6, 3, crab, inflate=0.2),
                C(m(14 + reach, 2), 1.5, z - 1, 2, 4, 2, black),
                C(m(14.3 + reach, 1), 0, z - 0.5, 1, 1.6, 1, black)]))
    return [body] + legs


# ------------------------------------------------------------------ 3. professor
def professor():
    tweed, gold = M('tweed', rgb('4a3328')), metal('d8a832')
    mono = [C(-3.7, 31.9, -5, 3.8, 0.6, 0.6, gold), C(-3.7, 28.9, -5, 3.8, 0.6, 0.6, gold),
            C(-3.7, 28.9, -5, 0.6, 3.6, 0.6, gold), C(-0.5, 28.9, -5, 0.6, 3.6, 0.6, gold),
            C(-3.8, 21, -5, 0.35, 8.2, 0.35, gold)]
    hd = head('professor', 'd08a62', '24140e', curls=2, extra=mono)
    ex = [C(-3, 22.6, -2.9, 2.6, 2.2, 1, cloth('7c1523')), C(0.4, 22.6, -2.9, 2.6, 2.2, 1, cloth('7c1523')),
          C(-0.6, 23, -3.1, 1.2, 1.4, 1, cloth('59101a')),
          C(-4.3, 12, -2.7, 8.6, 1, 5.4, cloth('2a1d16'))]
    shirt = M('suit', rgb('4a3328'), rgb('eeeae4'))
    cane = [C(-7, 0.5, -4.5, 1.2, 15, 1.2, cloth('3a2012')), C(-7.6, 15.5, -5.1, 2.4, 2.4, 2.4, gold)]
    parts = humanoid(hd, tweed, tweed, cloth('2c2420'), hand=skin('d08a62'), shoe=cloth('3c2314'),
                     torso_front=(shirt, None), torso_extra=ex, arm_r_extra=cane)
    return parts


# ------------------------------------------------------------------ 4. jester minion
def jester():
    # An original clown: teal curls, orange/teal motley and diamond paint.
    teal, orange = cloth('147d78'), cloth('d86018')
    hd = head('jester', 'e8e4dc', '12695f', curls=2, face_kw={'paint': 'jester'}, extra=[
        C(-1, 27, -5.4, 2, 2, 1.4, flat('e02020'))])
    ex = [C(-5, 23, -3, 10, 1.4, 6, M('motley', rgb('f0e6c8'), rgb('d86018'))),
          C(-0.7, 21, -2.6, 1.4, 1.4, 0.8, flat('f2c230')), C(-0.7, 17, -2.6, 1.4, 1.4, 0.8, flat('f2c230')),
          C(-4.2, 11.6, -2.6, 8.4, 1.2, 5.2, flat('f2c230'))]
    motley = M('motley', rgb('147d78'), rgb('d86018'))
    dagger = [C(-6.6, 11, -3.2, 1.2, 2.6, 1.2, cloth('4a2a14')), C(-7.4, 11.4, -4.2, 2.8, 2, 1, metal('b8902c')),
              C(-6.5, 11.6, -11, 1, 1.6, 7, metal('d8dee6')), C(-6.3, 11.9, -12.4, 0.6, 1, 1.4, metal('f4f8ff'))]
    return humanoid(hd, motley, teal, orange, hand=flat('f4f4f4'), shoe=cloth('6a1a50'),
                    torso_extra=ex, arm_r_extra=dagger)


# ------------------------------------------------------------------ 5. golden king
def goldking():
    black, gold = M('tweed', rgb('1d1a18')), metal('e0a828')
    hd = head('goldking', 'b06a40', '15100c', extra=[
        C(-4.5, 34, -4.5, 9, 2, 9, gold),
        C(-4.5, 36, -4.5, 2, 3, 2, gold), C(2.5, 36, -4.5, 2, 3, 2, gold), C(-1, 36, -4.5, 2, 4, 2, gold),
        C(-4.5, 36, 2.5, 2, 3, 2, gold), C(2.5, 36, 2.5, 2, 3, 2, gold),
        C(-0.6, 37.5, -5, 1.2, 1.2, 0.6, flat('c01830'), glow=rgb('ff3050'))])
    chain = [C(-3, 21, -3.4, 0.8, 3, 0.8, gold), C(2.2, 21, -3.4, 0.8, 3, 0.8, gold),
             C(-2.4, 19, -3.4, 0.8, 2.4, 0.8, gold), C(1.6, 19, -3.4, 0.8, 2.4, 0.8, gold),
             C(-2, 16, -3.8, 4, 3.2, 1, gold, glow=rgb('ffc840')),
             C(-0.6, 17, -4.2, 1.2, 1.2, 0.5, flat('fff0a0'), glow=rgb('ffffd0'))]
    hood = [C(-6, 22, -0.5, 12, 3.5, 4, black)]
    ring = [C(-9, 12, -2.6, 1.6, 1.2, 0.8, gold)]
    watch = [C(5.3, 13.8, -2.7, 4.4, 1.6, 5.4, gold)]
    return humanoid(hd, black, black, cloth('151412'), hand=skin('b06a40'), shoe=cloth('0e0d0c'), bulk=2,
                    torso_extra=chain + hood, arm_r_extra=ring, arm_l_extra=watch)


# ------------------------------------------------------------------ 6. geek squad
def geek():
    suit, glow = plate('171425'), rgb('9040ff')
    neon = flat('8a3cf0')
    hd = head('geek', 'b07a52', '2a1a18', curls=3, glasses='10101a', eye=0.27)
    chest = [C(-5.2, 17, -3.4, 10.4, 6, 1, M('emblem', rgb('12101c'), rgb('c8ccd8'), text='GEEK')),
             C(-5.8, 22.8, -3.5, 11.6, 0.8, 1, neon, glow=glow), C(-5.2, 16.6, -3.5, 10.4, 0.6, 1, neon, glow=glow),
             C(-6, 22, -3, 2, 2.4, 6, cloth('5a1496')), C(4, 22, -3, 2, 2.4, 6, cloth('5a1496'))]
    cape = P('cape', (0, 23, 3), [C(-7, 3, 2.8, 14, 20, 1, cloth('5a1496', folds=True))])
    bolt = M('bolt', rgb('171425'), rgb('48a0ff'))
    return humanoid(hd, suit, bolt, bolt, hand=plate('22203a'), shoe=plate('3a1480'), bulk=2,
                    torso_extra=chest, body_children=[cape])


# ------------------------------------------------------------------ 7. night stalker
def stalker():
    # Original nightmare outfit: beanie, ribbed violet/bone jersey, long bone-needle fingers.
    jersey = M('stripes', rgb('2a1840'), rgb('b8ac8c'))
    ink = M('ink', rgb('9a6844'), rgb('2a2422'))
    beanie = cloth('101014', folds=True)
    hd = head('stalker', '7a5038', '140e0c', curls=1, glasses='0c0c0e', short_hair=False, eye=0.33, extra=[
        C(-4.5, 30.5, -4.5, 9, 4.5, 9, beanie), C(-3.5, 35, -3.5, 7, 1.5, 7, beanie),
        C(-1, 31.5, -4.8, 2, 1.6, 0.4, flat('e8e4d8'))])
    needles = []
    bone, steel = plate('6a5436'), metal('c8d0d8')
    for i in range(4):
        x = -9.6 + i * 1.15
        needles += [C(x, 8, -2.4 + i * 0.2, 0.7, 3.2, 0.7, bone),
                    C(x + 0.1, 1.5 + abs(i - 1.5), -2.3 + i * 0.2, 0.45, 6.5 - abs(i - 1.5), 0.45, steel)]
    needles += [C(-9.4, 10.8, -2.8, 4.6, 2.4, 5.6, plate('5a4628'))]
    logo = [C(-3, 19.5, -2.65, 6, 1.2, 0.3, M('emblem', rgb('2a1840'), rgb('d8b860'), text='SLEEP'))]
    return humanoid(hd, jersey, skin('9a6844'), cloth('0e0e12'), hand=skin('7a5038'),
                    shoe=flat('0a0a0c'), bulk=1, torso_extra=logo, arm_r_extra=needles, bare_fore=ink)


# ------------------------------------------------------------------ 8. headphone pup
def pup():
    fur, tan, curl = cloth('c47a2e'), cloth('e8b86a'), hair('3c2012')
    purple, black = plate('8a5ae0', gloss=True), flat('141418')
    hh = [C(-7, 16, -6, 14, 13, 11, fur, front=face('pup')),
          C(-8.5, 26, -5, 17, 5, 11, curl), C(-9.5, 17, -3, 3, 11, 8, curl), C(6.5, 17, -3, 3, 11, 8, curl),
          C(-7, 17, 4.5, 14, 13, 3, curl)]
    for i, (x, y, z) in enumerate([(-9, 29, -4), (-5, 30.5, -5), (0, 31, -3), (4, 30, -5), (7, 28, -2),
                                   (-10.5, 23, 0), (8, 22, 1), (-10, 18, -1), (8, 17, -2), (-2, 30, 2),
                                   (-7, 26.5, -7), (4.5, 26.5, -7)]):
        hh.append(C(x, y, z, 3, 3, 3, curl, inflate=0.2 * (i % 3)))
    head_p = P('head', (0, 16, 0), hh)
    body_c = [C(-6, 6, -4, 12, 10, 8, cloth('22242e')), C(-4, 9, -4.3, 8, 1.2, 0.4, flat('3a80d8')),
              C(-8.5, 14, -5, 4, 5, 4, purple), C(4.5, 14, -5, 4, 5, 4, purple),
              C(-9, 14.8, -4.3, 1, 3.4, 2.6, black), C(8, 14.8, -4.3, 1, 3.4, 2.6, black),
              C(-6, 15.5, 1, 12, 1.5, 4, purple)]
    arms = [P(f'{s}_arm', (sx * 7, 14, 0), [C(sx * 7.5 - 1.5, 9, -1.5, 3, 6, 3, cloth('22242e')),
                                          C(sx * 7.5 - 1.5, 6, -1.5, 3, 3, 3, fur)])
            for s, sx in (('right', -1), ('left', 1))]
    body = P('body', (0, 6, 0), body_c, [head_p] + arms + [
        P('tail', (0, 8, 4), [C(-1.5, 7, 4, 3, 3, 5, fur), C(-1, 8.5, 8, 2, 4, 2, tan)])])
    legs = [P(f'{s}_leg', (x, 6, 0), [C(x - 2, 0, -2, 4, 6, 4, fur), C(x - 2.2, 0, -3.5, 4.4, 2, 2, tan)])
            for s, x in (('right', -3), ('left', 3))]
    return [body] + legs


# ------------------------------------------------------------------ 9. bong walker
def bong():
    glass = M('glass', rgb('cfeef4'), rgb('8a50e0'))
    water = M('glass', rgb('5ab4e0'), rgb('5ab4e0'), solid=True)
    steel, purple = metal('a8aeb8'), plate('7a30c8', gloss=True)
    hd = head('bong', 'bc8660', '2e1c14', y=25, curls=3, glasses='0c0c10', short_hair=False, eye=0.27)
    chimney = P('chimney', (0, 34, 1), [C(-3, 34, -1, 6, 8, 6, glass), C(-4, 41, -2, 8, 2, 8, purple)])
    hd.children.append(chimney)
    flask = [C(-7, 14, -7, 14, 7, 14, glass), C(-6, 12.5, -6, 12, 1.5, 12, glass),
             C(-4.5, 21, -4.5, 9, 2, 9, glass), C(-3, 23, -3, 6, 2.5, 6, glass),
             C(-6.4, 14.4, -6.4, 12.8, 3.6, 12.8, water)]
    stem = [C(5, 17, -8, 2.2, 2.2, 3, steel), C(6, 18.5, -10, 2.2, 2.2, 3, steel),
            C(7, 20, -12, 2.2, 2.2, 3, steel), C(7, 21.5, -14, 3.6, 1.4, 3.6, purple),
            C(6.5, 22.9, -14.5, 4.6, 2, 4.6, purple), C(7.3, 24.9, -13.7, 3, 1.2, 3, M('lettuce', rgb('55702a')))]
    body = P('body', (0, 13, 0), flask + stem, [hd])
    legs = []
    for s, sx in (('right', -1), ('left', 1)):
        m = (lambda x, w: x) if sx > 0 else (lambda x, w: -x - w)
        flesh = skin('b07a50')
        legs.append(P(f'{s}_leg', (sx * 4, 13, 0), [C(m(3, 5), 8, -3, 5, 6, 6, flesh, inflate=0.4),
                                                 C(m(5, 4), 6, -3.5, 4, 3, 5, flesh)], [
            P(f'{s}_shin', (sx * 7, 7, 0), [
                C(m(5.8, 4), 3.5, -2, 4, 4, 4, flesh, inflate=0.2), C(m(5.8, 4), 2, -2, 4, 2, 4, flat('eeeeee')),
                C(m(5.3, 5), 0, -5, 5, 2.6, 8, M('sneaker', rgb('16141c'), rgb('7a30c8'), rgb('f0f0f0')))])]))
    return [body] + legs


# ------------------------------------------------------------------ 10. murphyquest
def muscle_boss(hd, suit, chest_extra, arm_r_extra=(), arm_l_extra=(), legs=None, hand=None, shoe=None,
                body_children=()):
    """Shared broad-shouldered frame for the two heavyweight bosses."""
    torso = [C(-10, 22, -5, 10, 8, 10, suit, inflate=0.2), C(0, 22, -5, 10, 8, 10, suit, inflate=0.2),
             C(-7.5, 17, -4, 15, 5, 8, suit), C(-6, 13, -3.5, 12, 4, 7, suit),
             C(-6, 29, -3, 12, 3, 7, suit)] + list(chest_extra)
    arms = []
    for s, sx in (('right', -1), ('left', 1)):
        m = (lambda x, w: x) if sx > 0 else (lambda x, w: -x - w)
        ex = arm_r_extra if sx < 0 else arm_l_extra
        arms.append(P(f'{s}_arm', (sx * 11, 28, 0), [C(m(9.5, 8), 23, -4.5, 8, 8, 9, suit, inflate=0.4),
                                                    C(m(10.5, 6), 18, -3, 6, 6, 6, suit)], [
            P(f'{s}_forearm', (sx * 13.5, 19, 0), [C(m(10, 7), 12, -3.5, 7, 7, 7, suit),
                                                   C(m(10.5, 6), 7, -3, 6, 5, 6, hand)] + list(ex))]))
    body = P('body', (0, 13, 0), torso, [hd] + arms + list(body_children))
    out = [body]
    for s, sx in (('right', -1), ('left', 1)):
        m = (lambda x, w: x) if sx > 0 else (lambda x, w: -x - w)
        out.append(P(f'{s}_leg', (sx * 3.5, 13, 0), [C(m(0.3, 7), 6, -3.5, 7, 8, 7, legs)], [
            P(f'{s}_shin', (sx * 4, 7, 0), [C(m(1, 6), 2, -3, 6, 5, 6, legs),
                                            C(m(0.6, 7), 0, -4.5, 7, 3, 8, shoe)])]))
    return out


def murphy():
    grey, black = cloth('6e6a6e'), flat('121216')
    hd = head('murphy', '8a5a40', '140e0e', y=31, curls=3, glasses='0a0a0e', short_hair=False, eye=0.37, extra=[
        C(-2.9, 36.1, -5.1, 1.6, 0.8, 0.4, flat('ffffff'), glow=rgb('ffffff')),
        C(1.3, 36.1, -5.1, 1.6, 0.8, 0.4, flat('ffffff'), glow=rgb('ffffff'))])
    chest = [C(-9, 28.2, -5.6, 18, 1, 1, black), C(-3.5, 21, -5.6, 7, 5, 1, black),
             C(-0.8, 18, -5, 1.6, 4, 1, black), C(-0.8, 25, -5.6, 1.6, 4, 1, black),
             C(-6.4, 12.6, -3.9, 12.8, 2, 7.8, black)]
    bronze = metal('6a5a44')
    gaunt = [C(-18, 11, -4.5, 9, 8, 9, bronze), C(-18.6, 14, -2, 1, 4, 4, metal('2868d8'), glow=rgb('4890ff')),
             C(-17.5, 6.5, -4, 8, 5, 8, bronze)]
    band = [C(9.6, 23.5, -5, 8.4, 1.4, 10, black)]
    return muscle_boss(hd, grey, chest, arm_r_extra=gaunt, arm_l_extra=band, legs=grey, hand=skin('8a5a40'),
                       shoe=cloth('2a282c'))


# ------------------------------------------------------------------ 11. jagg
def jagg():
    red, silver, white = M('muscle', rgb('a41c14')), metal('b8bcc4'), cloth('d8d4cc')
    fur = M('fur', rgb('c8bca8'))
    hd = head('jagg', 'c09070', '1c1410', y=31, extra=[C(-4, 40, -4.3, 8, 1.5, 6, hair('1c1410'), inflate=0.2)])
    chest = [C(-6, 24, -5.7, 12, 6, 0.8, white), C(-2.5, 24.5, -6.1, 5, 4.6, 0.6, M('emblem', rgb('d8d4cc'), rgb('b01c14'), text='J')),
             C(-13, 27.5, -6, 9, 5, 12, fur), C(4, 27.5, -6, 9, 5, 12, fur), C(-4, 29, 2, 8, 4, 5, fur),
             C(-6.6, 13, -4.2, 13.2, 3, 8.4, silver)]
    cape = P('cape', (0, 29, 5), [C(-11, 2, 5.4, 22, 28, 1, cloth('6a0e0a', folds=True))])
    skirt = P('skirt', (0, 13, 0), [C(-7, 2, -4.6, 7, 11, 1, cloth('84807a', folds=True)),
                                    C(-7, 4, 3.6, 14, 9, 1, cloth('6a0e0a', folds=True))])
    cuff_r = [C(-17.4, 11.6, -3.8, 7.6, 3.4, 7.6, silver)]
    cuff_l = [C(9.8, 11.6, -3.8, 7.6, 3.4, 7.6, silver)]
    return muscle_boss(hd, red, chest, cuff_r, cuff_l, legs=red, hand=skin('c09070'), shoe=cloth('b0aca6'),
                       body_children=[cape, skirt])


# ------------------------------------------------------------------ 12. crashout
def crashout():
    flesh = M('muscle', rgb('c4705a'))
    shorts = M('tracks', rgb('141216'), rgb('e8e8e8'))
    hd = head('crashout', 'c4705a', '30140e', y=24, extra=[C(-3.5, 33.5, -4.6, 7, 2, 5, hair('30140e'))])
    abs_front = (M('pecs', rgb('c4705a')), M('abs', rgb('c4705a')))
    return humanoid(hd, flesh, flesh, shorts, hand=skin('c4705a'), shoe=flat('201c20'), bulk=2,
                    torso_front=abs_front, torso_extra=[C(-4.6, 11.4, -2.9, 9.2, 2.4, 5.8, shorts)])


# ------------------------------------------------------------------ 13. high roller
def highroller():
    coat, gold, shirt = M('tweed', rgb('1a1410')), metal('dca024'), cloth('121010')
    hd = head('highroller', '9a5c38', '241408', extra=[C(-4, 33, -5, 7, 1.6, 3, hair('241408'), inflate=0.15)])
    chain = [C(-2.8, 20, -2.9, 0.9, 4, 0.9, gold), C(1.9, 20, -2.9, 0.9, 4, 0.9, gold),
             C(-2, 18.6, -2.9, 4, 1.4, 0.9, gold), C(-1.4, 15.6, -3.1, 2.8, 3, 1, gold, glow=rgb('d89820'))]
    rings = [C(-8.2, 11.8, -2.4, 1.4, 1.2, 0.8, gold), C(-6.4, 11.8, -2.4, 1.4, 1.2, 0.8, flat('6a30c0'))]
    watch = [C(3.8, 13.8, -2.4, 4.4, 1.6, 4.8, gold)]
    return humanoid(hd, coat, coat, cloth('100e0c'), hand=skin('9a5c38'), shoe=cloth('0a0806'),
                    torso_front=(M('suit', rgb('1a1410'), rgb('121010'), skin=rgb('9a5c38')), None),
                    torso_extra=chain, arm_r_extra=rings, arm_l_extra=watch)


# ------------------------------------------------------------------ passive critters
def roachling():
    shell, dark = plate('7a3c1a', gloss=True), plate('2c140a')
    hd = P('head', (0, 4, -4), [C(-2.5, 2.5, -7, 5, 4, 3, dark),
                                C(-2.2, 4.5, -7.3, 1.2, 1.2, 0.5, flat('f0e0c0')),
                                C(1, 4.5, -7.3, 1.2, 1.2, 0.5, flat('f0e0c0'))],
           [P(f'{s}_antenna1', (sx * 1.5, 6, -6), [C(sx * 1.5 - 0.3, 6, -6.3, 0.6, 5, 0.6, dark),
                                                   C(sx * 2.5 - 0.3, 10, -8, 0.6, 0.6, 2, dark)])
            for s, sx in (('right', -1), ('left', 1))])
    body = P('body', (0, 3, 0), [C(-4, 2, -4, 8, 4, 9, shell), C(-3, 6, -3, 6, 1, 8, shell)], [hd])
    legs = [P(f'{s}_leg{i}', (sx * 3.5, 3, z), [C(sx * 5 - 1.5, 2.2, z - 0.5, 3, 1, 1, dark),
                                                C(sx * 6.3 - 0.5, 0, z - 0.5, 1, 3, 1, dark)])
            for s, sx in (('right', -1), ('left', 1)) for i, z in enumerate((-3, 0, 3))]
    return [body] + legs


def slider():
    bun = M('bun', rgb('b8651f'))
    body = P('body', (0, 3, 0), [
        C(-4, 3, -4, 8, 2, 8, cloth('d99a4e')), C(-4.5, 5, -4.5, 9, 2, 9, M('patty', rgb('4a2414'))),
        C(-4.7, 7, -4.7, 9.4, 0.8, 9.4, flat('f2a81d')), C(-5, 7.8, -5, 10, 1, 10, M('lettuce', rgb('5a9a2a'))),
        C(-4, 8.8, -4, 8, 3, 8, bun), C(-3, 11.8, -3, 6, 1, 6, bun),
        C(-2.6, 9, -4.4, 1.4, 1.6, 0.5, flat('1a0c08')), C(1.2, 9, -4.4, 1.4, 1.6, 0.5, flat('1a0c08'))])
    legs = [P(f'{s}_leg', (x, 3, 0), [C(x - 1, 0, -1, 2, 3, 2, plate('9c3a12'))])
            for s, x in (('right', -2), ('left', 2))]
    return [body] + legs


# ------------------------------------------------------------------ animations
# name -> (length seconds, looping, {part: [(time, 'rot'|'pos', x, y, z)]})
def R(*kf):
    return [(t, 'rot', x, y, z) for t, x, y, z in kf]


def T(*kf):
    return [(t, 'pos', x, y, z) for t, x, y, z in kf]


def mirror(track):
    return [(t, k, x, -y, -z) for t, k, x, y, z in track]


def both_arms(track):
    return {'right_arm': track, 'left_arm': mirror(track)}


IDLE = (3.0, True, {
    'body': T((0, 0, 0, 0), (1.5, 0, 0.45, 0), (3, 0, 0, 0)),
    'head': R((0, 0, 0, 0), (1.5, 2, 0, 0), (3, 0, 0, 0)),
    **both_arms(R((0, 0, 0, 3), (1.5, 2, 0, 7), (3, 0, 0, 3)))})

SLAM = (1.6, False, {
    'body': R((0, 0, 0, 0), (0.5, -20, 0, 0), (0.75, -24, 0, 0), (0.95, 42, 0, 0), (1.25, 38, 0, 0), (1.6, 0, 0, 0))
    + T((0, 0, 0, 0), (0.5, 0, 2, 0), (0.95, 0, -5, -2), (1.25, 0, -5, -2), (1.6, 0, 0, 0)),
    'head': R((0, 0, 0, 0), (0.75, 10, 0, 0), (0.95, -30, 0, 0), (1.6, 0, 0, 0)),
    **both_arms(R((0, 0, 0, 0), (0.5, -165, 0, 14), (0.75, -185, 0, 8), (0.95, -55, 0, 6), (1.25, -55, 0, 6),
                  (1.6, 0, 0, 0))),
    'right_leg': R((0, 0, 0, 0), (0.95, -30, 0, 8), (1.25, -30, 0, 8), (1.6, 0, 0, 0)),
    'left_leg': R((0, 0, 0, 0), (0.95, -30, 0, -8), (1.25, -30, 0, -8), (1.6, 0, 0, 0))})

LASER = (2.6, False, {
    'head': R((0, 0, 0, 0), (0.4, -14, 0, 0), (0.8, 4, 0, 0), (1.0, 4, -14, 0), (1.9, 4, 14, 0), (2.3, 4, 0, 0),
              (2.6, 0, 0, 0)),
    'body': R((0, 0, 0, 0), (0.8, -8, 0, 0), (2.2, -8, 0, 0), (2.6, 0, 0, 0)),
    **both_arms(R((0, 0, 0, 0), (0.6, 24, 0, 38), (2.2, 24, 0, 38), (2.6, 0, 0, 0)))})

SUMMON = (2.0, False, {
    'body': R((0, 0, 0, 0), (0.5, 14, 0, 0), (1.0, -16, 0, 0), (1.6, -16, 0, 0), (2, 0, 0, 0))
    + T((0, 0, 0, 0), (1.0, 0, 2, 0), (1.6, 0, 2, 0), (2, 0, 0, 0)),
    'head': R((0, 0, 0, 0), (1.0, -24, 0, 0), (1.6, -24, 0, 0), (2, 0, 0, 0)),
    **both_arms(R((0, 0, 0, 0), (0.5, -20, 0, -10), (1.0, -40, 0, 118), (1.3, -52, 0, 126), (1.6, -40, 0, 118),
                  (2, 0, 0, 0)))})

PUNCH = (0.8, False, {
    'body': R((0, 0, 0, 0), (0.25, 0, -32, 0), (0.42, 12, 34, 0), (0.6, 8, 24, 0), (0.8, 0, 0, 0)),
    'right_arm': R((0, 0, 0, 0), (0.25, 35, 0, 22), (0.42, -100, -8, 0), (0.6, -92, -8, 0), (0.8, 0, 0, 0)),
    'right_forearm': R((0, 0, 0, 0), (0.25, -95, 0, 0), (0.42, 0, 0, 0), (0.8, 0, 0, 0)),
    'left_arm': R((0, 0, 0, 0), (0.25, -40, 0, -10), (0.42, 20, 0, -20), (0.8, 0, 0, 0))})

GRAB = (1.8, False, {
    'body': R((0, 0, 0, 0), (0.35, 26, 0, 0), (0.7, -14, 0, 0), (1.05, -8, -55, 0), (1.3, 14, 45, 0), (1.8, 0, 0, 0)),
    'right_arm': R((0, 0, 0, 0), (0.35, -75, -20, 18), (0.7, -172, 0, 0), (1.05, -165, 0, 0), (1.3, -30, 0, 0),
                   (1.8, 0, 0, 0)),
    'left_arm': R((0, 0, 0, 0), (0.35, -75, 20, -18), (0.7, -172, 0, 0), (1.05, -165, 0, 0), (1.3, -30, 0, 0),
                  (1.8, 0, 0, 0))})

HEADBUTT = (1.5, False, {
    'body': R((0, 0, 0, 0), (0.3, 18, 0, 0), (0.65, -30, 0, 0), (0.82, 46, 0, 0), (1.1, 22, 0, 0), (1.5, 0, 0, 0)),
    'head': R((0, 0, 0, 0), (0.65, -35, 0, 0), (0.82, 30, 0, 0), (1.5, 0, 0, 0)),
    **both_arms(R((0, 0, 0, 0), (0.3, -85, -10, 10), (0.65, -100, -28, 0), (1.1, -90, -24, 0), (1.5, 0, 0, 0)))})

SUPLEX = (2.0, False, {
    'body': R((0, 0, 0, 0), (0.35, 38, 0, 0), (0.75, -25, 0, 0), (1.1, -95, 0, 0), (1.4, -95, 0, 0), (2, 0, 0, 0))
    + T((0, 0, 0, 0), (0.75, 0, 3, 0), (1.1, 0, -6, 4), (1.4, 0, -6, 4), (2, 0, 0, 0)),
    **both_arms(R((0, 0, 0, 0), (0.35, -80, -18, 0), (0.75, -130, -12, 0), (1.1, -180, 0, 0), (1.4, -180, 0, 0),
                  (2, 0, 0, 0))),
    'right_leg': R((0, 0, 0, 0), (1.1, -45, 0, 0), (1.4, -45, 0, 0), (2, 0, 0, 0)),
    'left_leg': R((0, 0, 0, 0), (1.1, -45, 0, 0), (1.4, -45, 0, 0), (2, 0, 0, 0))})

FLY = (1.2, True, {
    'body': R((0, 24, 0, 0), (0.6, 28, 0, 0), (1.2, 24, 0, 0)),
    'head': R((0, -20, 0, 0), (1.2, -20, 0, 0)),
    **both_arms(R((0, 28, 0, 16), (0.6, 36, 0, 24), (1.2, 28, 0, 16))),
    'right_leg': R((0, 30, 0, 3), (0.6, 40, 0, 3), (1.2, 30, 0, 3)),
    'left_leg': R((0, 40, 0, -3), (0.6, 30, 0, -3), (1.2, 40, 0, -3)),
    'right_wing': R((0, 40, 0, -55), (0.1, 40, 0, -20), (0.2, 40, 0, -55), (0.3, 40, 0, -20), (0.4, 40, 0, -55),
                    (0.5, 40, 0, -20), (0.6, 40, 0, -55), (1.2, 40, 0, -55)),
    'left_wing': R((0, 40, 0, 55), (0.1, 40, 0, 20), (0.2, 40, 0, 55), (0.3, 40, 0, 20), (0.4, 40, 0, 55),
                   (0.5, 40, 0, 20), (0.6, 40, 0, 55), (1.2, 40, 0, 55)),
    'cape': R((0, 45, 0, 0), (0.3, 58, 0, 0), (0.6, 45, 0, 0), (0.9, 58, 0, 0), (1.2, 45, 0, 0))})

CAST = (1.4, False, {
    'right_arm': R((0, 0, 0, 0), (0.45, -175, 0, 10), (0.75, -180, 0, 4), (0.95, -75, 0, 0), (1.4, 0, 0, 0)),
    'left_arm': R((0, 0, 0, 0), (0.45, -30, 0, -45), (0.95, -30, 0, -45), (1.4, 0, 0, 0)),
    'head': R((0, 0, 0, 0), (0.45, -20, 0, 0), (0.95, 8, 0, 0), (1.4, 0, 0, 0)),
    'body': R((0, 0, 0, 0), (0.45, -10, 0, 0), (0.95, 16, 0, 0), (1.4, 0, 0, 0))})

PRANK = (2.0, False, {  # a deep theatrical bow, then jazz hands
    'body': R((0, 0, 0, 0), (0.45, 55, 0, 0), (0.8, 55, 0, 0), (1.1, -12, 0, 0), (1.3, -12, 0, 14),
              (1.5, -12, 0, -14), (1.7, -12, 0, 14), (2, 0, 0, 0)),
    'head': R((0, 0, 0, 0), (0.45, -25, 0, 0), (1.1, -10, 0, 18), (1.5, -10, 0, -18), (2, 0, 0, 0)),
    **both_arms(R((0, 0, 0, 0), (0.45, 45, 0, 40), (1.1, -60, 0, 95), (1.3, -60, 0, 70), (1.5, -60, 0, 95),
                  (1.7, -60, 0, 70), (2, 0, 0, 0)))})

EMERGE = (2.4, False, {  # claws up out of the floor, broken and twitching
    'body': T((0, 0, -30, 0), (0.5, 0, -24, 0), (0.6, 0, -26, 0), (1.3, 0, -10, 0), (1.45, 0, -13, 0),
              (2.0, 0, 0, 0), (2.4, 0, 0, 0))
    + R((0, 60, 0, 0), (0.6, 40, 0, -28), (1.0, 50, 15, 24), (1.45, 25, -20, -14), (2.0, -8, 0, 0), (2.4, 0, 0, 0)),
    'head': R((0, -40, 0, 0), (0.7, -30, 40, 50), (0.85, -10, -50, -40), (1.3, 0, 30, 30), (1.5, 0, -25, -55),
              (2.1, 0, 0, 18), (2.4, 0, 0, 0)),
    'right_arm': R((0, -175, 0, 0), (0.6, -130, 0, 50), (1.3, -95, 0, -30), (2.0, -20, 0, 10), (2.4, 0, 0, 0)),
    'left_arm': R((0, -150, 0, 0), (0.6, -175, 0, -20), (1.3, -60, 0, -60), (2.0, -20, 0, -10), (2.4, 0, 0, 0)),
    'right_leg': T((0, 0, -30, 0), (2.0, 0, 0, 0)), 'left_leg': T((0, 0, -30, 0), (2.0, 0, 0, 0))})

SIT = (4.0, True, {
    'body': T((0, 0, -2, 0), (2, 0, -1.6, 0), (4, 0, -2, 0)),
    'head': R((0, 0, 0, 0), (1.2, 4, 8, 3), (2.6, 2, -6, 0), (4, 0, 0, 0)),
    'right_arm': R((0, -45, 0, 14), (2, -48, 0, 16), (4, -45, 0, 14)),
    'left_arm': R((0, -25, 0, -12), (1.6, -110, 30, -6), (2.4, -110, 30, -6), (3.2, -25, 0, -12), (4, -25, 0, -12)),
    'right_leg': R((0, -88, 8, 0), (4, -88, 8, 0)) + T((0, 0, -2, 0), (4, 0, -2, 0)),
    'left_leg': R((0, -88, -8, 0), (4, -88, -8, 0)) + T((0, 0, -2, 0), (4, 0, -2, 0)),
    'right_shin': R((0, 85, 0, 0), (4, 85, 0, 0)), 'left_shin': R((0, 85, 0, 0), (4, 85, 0, 0))})

WAVE = (1.2, False, {
    'right_arm': R((0, 0, 0, 0), (0.25, 0, 0, 150), (0.45, 0, 0, 125), (0.65, 0, 0, 155), (0.85, 0, 0, 125),
                   (1.2, 0, 0, 0))})


def idle_only():
    return {'idle': IDLE}


# id -> (builder, atlas scale, animations)
MODELS = {
    'nico_cockroach': (roach, 6, {'idle': IDLE, 'attack': PUNCH, 'slam': SLAM, 'laser': LASER, 'summon': SUMMON, 'fly': FLY}),
    'claude_burger': (burger, 6, {'idle': (1.2, True, {'bun': T((0, 0, 0, 0), (0.6, 0, 0.8, 0), (1.2, 0, 0, 0))}),
                                 'fuse': (1.5, False, {'bun': T((0, 0, 0, 0), (0.3, 0, 2, 0), (0.5, 0, 0, 0), (0.8, 0, 3, 0), (1.0, 0, 0, 0), (1.5, 0, 6, 0)),
                                                       'body': R((0, 0, 0, 0), (0.2, 0, 0, 8), (0.4, 0, 0, -8), (0.6, 0, 0, 10), (0.8, 0, 0, -10), (1.0, 0, 0, 12), (1.2, 0, 0, -12), (1.5, 0, 0, 0))})}),
    'comedy_professor': (professor, 8, {'idle': IDLE, 'attack': PUNCH, 'cast': CAST, 'prank': PRANK, 'slam': SLAM, 'summon': SUMMON}),
    'joker': (jester, 8, {'idle': IDLE, 'attack': PUNCH, 'prank': PRANK}),
    'golden_king': (goldking, 8, {'idle': SIT, 'wave': WAVE}),
    'geek_squad': (geek, 8, {'idle': IDLE, 'attack': PUNCH, 'cast': CAST, 'fly': FLY}),
    'night_stalker': (stalker, 8, {'idle': IDLE, 'attack': PUNCH, 'emerge': EMERGE, 'slam': SLAM, 'cast': CAST, 'prank': PRANK}),
    'chill_pup': (pup, 6, {'idle': (2.4, True, {'head': R((0, 0, 0, 0), (0.6, 6, 0, 7), (1.2, 0, 0, 0), (1.8, 6, 0, -7), (2.4, 0, 0, 0)),
                                             'tail': R((0, 0, -25, 0), (0.3, 0, 25, 0), (0.6, 0, -25, 0), (0.9, 0, 25, 0), (1.2, 0, -25, 0), (2.4, 0, -25, 0))})}),
    'bong_walker': (bong, 8, {'idle': (3.0, True, {'body': T((0, 0, 0, 0), (1.5, 0, -1, 0), (3, 0, 0, 0)),
                                                  'head': R((0, 0, 0, 0), (1, 4, 0, 6), (2, -3, 0, -6), (3, 0, 0, 0))})}),
    'murphyquest': (murphy, 6, {'idle': IDLE, 'attack': PUNCH, 'slam': SLAM, 'grab': GRAB, 'fly': FLY, 'laser': LASER}),
    'jagg': (jagg, 6, {'idle': IDLE, 'attack': PUNCH, 'slam': SLAM, 'grab': GRAB, 'headbutt': HEADBUTT, 'suplex': SUPLEX,
                       'fly': FLY, 'laser': LASER, 'summon': SUMMON}),
    'crashout': (crashout, 8, {'idle': IDLE, 'attack': PUNCH}),
    'high_roller': (highroller, 8, {'idle': SIT, 'wave': WAVE}),
    'roachling': (roachling, 6, {}),
    'slider': (slider, 6, {}),
}
