"""Geometry, materials and keyframe animations for every Nicoverse mob.

Coordinates: pixels (16 = one block), +y up from the ground, front = -z, the mob's
right hand side = -x. Pivots and cube origins are absolute (rest pose)."""


import math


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


# ------------------------------------------------------------------ sprite sheet materials
# Every mob is textured from the artist's sheet in tools/sheets/<name>.png.  Boxes are sheet pixels.
def D(sheet, box, region=None, flip=False, alpha=None, glow=None):
    """A piece of a sheet.  With region=(a0, a1, y0, y1) in model units the piece is projected
    across every cube face that falls inside it, otherwise it is stretched over the one face."""
    return M('sheet', sheet=sheet, box=box, region=region, flip=flip, alpha=alpha, glow=glow)


def W(colour, style):
    """A finish shared with the dropped item (see weapons.paint)."""
    return M('item', hex=colour, style=style)


def Tl(sheet, box, ppu=14, alpha=None, glow=None):
    """A plain swatch of a sheet, tiled at ppu sheet pixels per model unit."""
    return M('sheet', sheet=sheet, box=box, ppu=ppu, region=None, flip=False, alpha=alpha, glow=glow)


def box_(x, y, z, w, h, d, mat, inflate=0.0, **faces):
    return C(x, y, z, w, h, d, mat, inflate=inflate, **faces)


def all_(mat):
    return dict(front=mat, back=mat, left=mat, right=mat)


# ------------------------------------------------------------------ head
def head(face_mat, hair_m, skin_m, y=24, curls=0, glasses=None, short_hair=True, extra=(), children=(),
         z=0, w=8, h=9, d=8, left=None, right=None, back=None, top=None,
         curl_top=None):
    hw = w / 2
    fbox = face_mat['box']
    sheet = face_mat['sheet']
    face_proj = D(sheet, fbox, region=(-hw, hw, y, y + h))
    cubes = [C(-hw, y, z - d / 2, w, h, d, hair_m, front=face_proj, left=left or hair_m, right=right or hair_m,
               back=back or hair_m, top=top or hair_m, bottom=skin_m)]
    if short_hair:
        cubes += [C(-hw, y + h - 1, z - d / 2, w, 2, d, hair_m, inflate=0.25, front=face_proj),
                  C(-hw, y + 3, z + d / 2 - 2, w, h - 3, 2, hair_m, inflate=0.3, back=back or hair_m)]
    if curls:  # a cloud of chunky curls framing the face
        first_curl = len(cubes)
        r = curls
        cubes += [C(-hw - r, y + 3, z - 2, r, h - 2, d - 1, hair_m),
                  C(hw, y + 3, z - 2, r, h - 2, d - 1, hair_m),
                  C(-hw - r + 1, y + h, z - 3, w + 2 * r - 2, r, d - 1, hair_m),
                  C(-hw - r + 1, y + 1, z + d / 2, w + 2 * r - 2, h, r, hair_m)]
        spots = [(-hw - r - 1, y + 5, -1), (-hw - r - 1, y + 9, 1), (hw + r - 1, y + 4, 0),
                 (hw + r - 1, y + 8, -2), (-hw - 1, y + h + r - 1, -1), (hw - 2, y + h + r - 1, 0),
                 (-1, y + h + r - 1, 2), (-hw - r, y + 1, 1), (hw + r - 2, y + 1, 1),
                 (-hw - 1, y + h - 1, -d / 2 - 0.5), (hw - 1, y + h - 1, -d / 2 - 0.5),
                 (-2, y + h, -d / 2 - 0.4)]
        for i, (sx, sy, sz) in enumerate(spots):
            cubes.append(C(sx, sy, z + sz, 2, 2, 2, hair_m, inflate=0.15 * (i % 3)))
        if curl_top is not None:  # hats: nothing may poke out above the brim
            under = []
            for c in cubes[first_curl:]:
                if c.o[1] >= curl_top - 0.5:
                    continue
                c.s = type(c.s)((c.s[0], min(c.s[1], curl_top - c.o[1] - c.inflate), c.s[2]))
                under.append(c)
            cubes[first_curl:] = under
    if glasses:  # 3D frames sat exactly over the glasses painted on the sheet
        (gx0, gy0, gx1, gy1), colour = glasses
        cx0, cy0, cx1, cy1 = fbox
        left_x = -hw + (gx0 - cx0) / (cx1 - cx0) * w
        right_x = -hw + (gx1 - cx0) / (cx1 - cx0) * w
        top_y = y + h - (gy0 - cy0) / (cy1 - cy0) * h
        bot_y = y + h - (gy1 - cy0) / (cy1 - cy0) * h
        g = flat(colour)
        gz = z - d / 2 - 0.75
        lw = (right_x - left_x - 0.7) / 2
        for x0 in (left_x, left_x + lw + 0.7):
            cubes += [C(x0, top_y - 0.3, gz, lw, 0.3, 0.45, g), C(x0, bot_y, gz, lw, 0.3, 0.45, g),
                      C(x0, bot_y, gz, 0.3, top_y - bot_y, 0.45, g),
                      C(x0 + lw - 0.3, bot_y, gz, 0.3, top_y - bot_y, 0.45, g)]
        mid = bot_y + (top_y - bot_y) * 0.65
        cubes += [C(left_x + lw, mid, gz, 0.7, 0.35, 0.45, g),
                  C(-hw - 0.3, mid, gz, 0.4, 0.35, d / 2 + 1, g),
                  C(hw - 0.1, mid, gz, 0.4, 0.35, d / 2 + 1, g)]
    cubes += list(extra)
    return P('head', (0, y, z), cubes, children)


def humanoid(head_part, k, bulk=0, torso_extra=(), arm_r_extra=(), arm_l_extra=(), body_children=(), shoe=None,
             hand_r=None):
    """Proportions: legs 12, torso 12, head 9. bulk widens torso and limbs.  k holds sheet boxes."""
    b = bulk
    s = k['sheet']
    tw, td, aw = 8 + 2 * b, 4 + b, 4 + b
    lw = 4 + b // 2
    torso = k['torso_side']
    tf = D(s, k['torso_front'], region=(-tw / 2, tw / 2, 12, 24))
    tb = D(s, k['torso_back'], region=(-tw / 2, tw / 2, 12, 24))
    tkw = dict(front=tf, back=tb, left=torso, right=torso, top=torso, bottom=torso)
    body = [C(-tw / 2, 18, -td / 2, tw, 6, td, torso, **tkw),
            C(-tw / 2 + b / 2, 12, -td / 2 + 0.25, tw - b, 6, td - 0.5, torso, **tkw)]
    body += list(torso_extra)
    kids = [head_part]
    for side, sx, extra in (('right', -1, arm_r_extra), ('left', 1, arm_l_extra)):
        x0 = -tw / 2 - aw if sx < 0 else tw / 2
        cx = x0 + aw / 2
        region = (x0, x0 + aw, 11, 24)
        front = D(s, k[f'arm_{side}'], region=region)
        back = D(s, k.get(f'arm_{side}_back', k[f'arm_{side}']), region=region)
        side_box = k.get(f'arm_{side}_side', k[f'arm_{side}'])
        sides = D(s, side_box, region=(-aw / 2, aw / 2, 11, 24))
        shoulder = k.get('arm_top', torso)
        akw = dict(front=front, back=back, left=sides, right=sides, top=shoulder, bottom=k['skin'])
        upper = [C(x0, 18, -aw / 2, aw, 6, aw, shoulder, inflate=0.25 if b > 1 else 0, **akw)]
        hkw = dict(akw, top=k['skin'])
        if k.get('bare_sides'):  # the side faces of the hand are skin, not sleeve
            hkw.update(left=k['skin'], right=k['skin'], back=k['skin'])
        fore = [C(x0 + 0.25, 14, -aw / 2 + 0.25, aw - 0.5, 4, aw - 0.5, shoulder, **akw),
                C(x0, 11, -aw / 2, aw, 3, aw, k['skin'], **hkw)] + list(extra)
        digits = []
        if side == 'right' and hand_r:  # a weapon takes the place of the hand
            cubes, digits = hand_r
            fore = fore[:1] + list(cubes)
        kids.append(P(f'{side}_arm', (sx * (tw / 2 + 1), 22, 0), upper,
                      [P(f'{side}_forearm', (cx, 18, 0), fore, digits)]))
    kids += list(body_children)
    parts = [P('body', (0, 12, 0), body, kids)]
    for side, x0 in (('right', -lw - 0.1), ('left', 0.1)):
        cx = x0 + lw / 2
        lo = k.get('leg_floor', 0)
        region = (x0, x0 + lw, lo, 12)
        front = D(s, k[f'leg_{side}'], region=region)
        back = D(s, k.get(f'leg_{side}_back', k[f'leg_{side}']), region=region)
        sides = D(s, k.get(f'leg_{side}_side', k[f'leg_{side}']), region=(-lw / 2 - 1, lw / 2, lo, 12))
        lkw = dict(front=front, back=back, left=sides, right=sides, top=k['pants'], bottom=k['pants'])
        skw = dict(lkw)
        if shoe:
            sm = D(s, shoe[0] if side == 'right' else shoe[1])
            skw = dict(front=sm, back=sm, left=sm, right=sm, top=k['pants'], bottom=k['pants'])
        parts.append(P(f'{side}_leg', (cx, 12, 0), [C(x0, 6, -lw / 2, lw, 6, lw, k['pants'], **lkw)],
                       [P(f'{side}_shin', (cx, 6, 0),
                          [C(x0 + 0.2, 2, -lw / 2 + 0.2, lw - 0.4, 4, lw - 0.4, k['pants'], **lkw),
                           C(x0, 0, -lw / 2 - 1, lw, 2, lw + 1, k['pants'], **skw)])]))
    return parts


# ------------------------------------------------------------------ 1. nico cockroach
def roach():
    s = 'nico_cockroach'
    hair_m = Tl(s, (1320, 70, 1470, 250), 12)
    chitin = Tl(s, (262, 420, 402, 560), 9)
    dark = Tl(s, (240, 790, 300, 900), 9)
    black = Tl(s, (92, 850, 130, 920), 12)
    ant = Tl(s, (1402, 440, 1416, 540), 9)
    skin_m = Tl(s, (282, 90, 370, 130), 14)

    stalk = flat('2a1408')

    def antenna(side, sx):
        def run(a, b, w):
            steps = 14
            return [C(a[0] + (b[0] - a[0]) * q / steps - w / 2, a[1] + (b[1] - a[1]) * q / steps - w / 2,
                      a[2] + (b[2] - a[2]) * q / steps - w / 2, w, w, w, stalk) for q in range(steps + 1)]

        root, bend, end = (sx * 2.2, 41.6, -5), (sx * 6, 49, -6), (sx * 12, 51, -8)
        tip = P(f'{side}_antenna2', bend, run(bend, end, 0.8))
        return P(f'{side}_antenna1', root, run(root, bend, 1.1), [tip])

    face_m = D(s, (238, 80, 416, 276))
    back = D(s, (905, 70, 1118, 268))
    hd = head(face_m, hair_m, skin_m, y=32, z=-3, short_hair=False, back=back, extra=[
        C(-4, 39.5, -6.5, 8, 3, 8, hair_m, inflate=0.3),
        C(-5, 34, -4, 1, 7, 6, hair_m), C(4, 34, -4, 1, 7, 6, hair_m),
        C(-4, 33, 1, 8, 8, 2, hair_m, back=back),
        C(-3, 40.6, -7.8, 2.6, 0.9, 1, ant), C(0.4, 40.6, -7.8, 2.6, 0.9, 1, ant),
        C(-4.6, 36, -7.8, 0.9, 4.6, 1, ant), C(3.7, 36, -7.8, 0.9, 4.6, 1, ant),
        C(-3.6, 34.6, -7.8, 1, 1.6, 1, ant), C(2.6, 34.6, -7.8, 1, 1.6, 1, ant),
        C(-2.6, 30.8, -7.6, 1, 2, 1, black), C(1.6, 30.8, -7.6, 1, 2, 1, black),
        C(-1.9, 30.4, -7.6, 1, 0.9, 1, black), C(0.9, 30.4, -7.6, 1, 0.9, 1, black),
    ], children=[antenna('right', -1), antenna('left', 1)])
    tf = D(s, (208, 312, 459, 646), region=(-9, 9, 12, 32))
    tb = D(s, (942, 312, 1186, 646), region=(-9, 9, 12, 32))
    tk = dict(front=tf, back=tb, left=chitin, right=chitin, top=chitin, bottom=dark)
    chest = [C(-9, 24, -6, 9, 8, 9, chitin, **tk), C(0, 24, -6, 9, 8, 9, chitin, **tk),
             C(-7, 20, -4.5, 14, 4, 7, chitin, **tk), C(-5.5, 14, -4, 11, 6, 6, chitin, **tk),
             C(-4, 12, -3.5, 8, 2, 5, dark, **tk),
             C(-7.5, 30, -3, 15, 4, 8, chitin, back=tb), C(-5, 33, -4, 10, 1.5, 3, dark),
             C(-8, 22, 3, 16, 11, 3, dark, back=tb)]
    wings = []
    wm = D(s, (975, 320, 1150, 560), region=(-8, 8, 8, 34))
    for side, sx in (('right', -1), ('left', 1)):
        x0 = -8 if sx < 0 else 0.2
        wk = dict(front=wm, back=wm)
        wings.append(P(f'{side}_wing', (sx * 3, 32, 6), [
            C(x0, 22, 5.6, 7.8, 12, 1, dark, **wk), C(x0 + 1, 13, 6, 6, 9, 0.8, dark, **wk),
            C(x0 + 2.2, 8, 6.2, 3.6, 5, 0.6, dark, **wk)]))
    arms = []
    for side, sx in (('right', -1), ('left', 1)):
        m = (lambda x, w: x) if sx > 0 else (lambda x, w: -x - w)
        fb = (60, 310, 166, 694) if sx < 0 else (501, 310, 603, 694)
        bb = (643, 310, 745, 700) if sx < 0 else (808, 310, 907, 700)
        x0 = -18 if sx < 0 else 8
        fr = D(s, fb, region=(x0, x0 + 10, 2, 33))
        bk = D(s, bb, region=(x0, x0 + 10, 2, 33))
        sd = D(s, fb, region=(-5, 4, 2, 33))
        ak = dict(front=fr, back=bk, left=sd, right=sd, top=chitin, bottom=dark)
        upper = [C(m(8, 8), 25, -5, 8, 8, 8, chitin, inflate=0.3, **ak), C(m(10, 6), 18, -3.5, 6, 8, 6, chitin, **ak)]
        fore = [C(m(10.5, 7), 13, -4.5, 7, 7, 7, chitin, **ak), C(m(11, 6), 9, -4, 6, 4, 6, dark, **ak)]
        claws = [C(m(11, 1.5), 3, -4.5, 1.5, 6, 1.5, black), C(m(13.2, 1.5), 2, -3.5, 1.5, 7, 1.5, black),
                 C(m(15.4, 1.5), 3, -2.5, 1.5, 6, 1.5, black), C(m(10, 1.5), 5, -1, 1.5, 4, 1.5, black)]
        arms.append(P(f'{side}_arm', (sx * 10, 30, -1), upper,
                      [P(f'{side}_forearm', (sx * 13, 19, -1), fore + claws)]))
    membrane = flat('c8a878')
    vein = flat('5a3418')
    for side, sx in (('right', -1), ('left', 1)):
        mm = (lambda x, w: x) if sx > 0 else (lambda x, w: -x - w)
        cubes = []
        for x, y, w, h in ((3, 27, 8, 9), (10, 25, 8, 13), (17, 24, 7, 15), (23, 27, 5, 11)):
            cubes += [C(mm(x, w), y, 7, w, h, 0.3, membrane), C(mm(x, w), y + h - 1, 6.8, w, 1, 0.7, vein),
                      C(mm(x + w - 1, 0.6), y + 1, 6.8, 0.6, h - 2, 0.6, vein)]
        wings.append(P(f'{side}_flap', (sx * 3, 31, 7), cubes))
    body = P('body', (0, 14, 0), chest, [hd] + arms + wings)
    legs = []
    for side, sx in (('right', -1), ('left', 1)):
        m = (lambda x, w: x) if sx > 0 else (lambda x, w: -x - w)
        lb = (193, 690, 313, 980) if sx < 0 else (358, 690, 477, 980)
        x0 = -13.5 if sx < 0 else 2
        fr = D(s, lb, region=(x0, x0 + 11.5, 0, 16))
        sd = D(s, lb, region=(-8, 3, 0, 16))
        lk = dict(front=fr, back=fr, left=sd, right=sd, top=dark, bottom=dark)
        thigh = [C(m(2.5, 6), 8, -5, 6, 8, 7, chitin, **lk), C(m(5, 4), 6, -6.5, 4, 4, 4, black, inflate=0.2)]
        shin = [C(m(5.5, 5), 3, -5, 5, 5, 5, dark, **lk), C(m(7, 4), 1, -3, 4, 3, 4, dark, **lk),
                C(m(6, 7), 0, -6, 7, 2, 7, dark, **lk),
                C(m(5.5, 1.5), 0, -9, 1.5, 1.5, 3, black), C(m(8.7, 1.5), 0, -10, 1.5, 1.5, 4, black),
                C(m(11.8, 1.5), 0, -8.5, 1.5, 1.5, 3, black)]
        legs.append(P(f'{side}_leg', (sx * 4, 14, 0), thigh, [P(f'{side}_shin', (sx * 7, 7, -3), shin)]))
    return [body] + legs


# ------------------------------------------------------------------ 2. burger
def burger():
    s = 'claude_burger'
    seeds = Tl(s, (470, 40, 800, 165), 20)
    lettuce = Tl(s, (345, 472, 900, 515), 27)
    tomato = Tl(s, (25, 470, 305, 520), 22)
    patty = Tl(s, (430, 600, 830, 680), 24)
    cheese = Tl(s, (450, 537, 800, 562), 22)
    bun_in = Tl(s, (425, 705, 830, 790), 24)
    crab = Tl(s, (178, 812, 285, 872), 24)
    joint = Tl(s, (330, 995, 425, 1045), 22)
    black = Tl(s, (360, 1090, 385, 1130), 14)
    seed = Tl(s, (597, 72, 604, 80), 8)
    bf = D(s, (371, 12, 884, 174), region=(-9, 9, 22, 29))
    br = D(s, (13, 12, 340, 170), region=(-7, 7, 22, 29))
    bl = D(s, (914, 12, 1242, 170), region=(-7, 7, 22, 29))
    bb = D(s, (14, 207, 318, 364), region=(-9, 9, 22, 29))
    tk = dict(front=bf, right=br, left=bl, back=bb, top=seeds, bottom=bun_in)
    top = [C(-9, 22, -7, 18, 3, 14, seeds, **tk), C(-8, 25, -6, 16, 2, 12, seeds, **tk),
           C(-6, 27, -5, 12, 2, 10, seeds, **tk)]
    for x, z in [(-5, -3), (-1, -1), (3, -4), (1, 2), (-4, 2), (4, 1), (-2, -4)]:
        top.append(C(x, 29, z, 1.4, 0.5, 0.9, seed))
    pf = D(s, (428, 532, 826, 683), region=(-9.5, 9.5, 8.5, 15))
    psr = D(s, (14, 596, 378, 700), region=(-7.5, 7.5, 9, 13))
    psl = D(s, (876, 596, 1240, 700), region=(-7.5, 7.5, 9, 13))
    pk = dict(front=pf, back=pf, right=psr, left=psl)
    mid = [C(-10, 20, -7.5, 20, 2, 15, lettuce), C(-9.5, 17, -7, 4, 3, 14, tomato),
           C(5.5, 17, -7, 4, 3, 14, tomato), C(-9, 12, -7, 18, 3, 14, patty, **pk),
           C(-9.5, 10.6, -7.5, 19, 1.6, 15, cheese), C(-8, 8, -7.4, 2, 3, 1, cheese),
           C(5, 8.5, -7.4, 2, 2.5, 1, cheese), C(-9, 9, -7, 18, 2, 14, patty, **pk),
           C(-9.6, 7.6, -7.4, 19.2, 1.4, 14.8, lettuce), C(-8.5, 4, -6.5, 17, 4, 13, bun_in),
           C(-5.5, 12, -5, 11, 10, 8, patty)]
    hair_m = Tl(s, (400, 205, 450, 290), 18)
    head_p = P('head', (0, 16, -6), [
        C(-5, 10.5, -9, 10, 11.5, 4, hair_m, front=D(s, (481, 199, 769, 448)),
          right=D(s, (353, 199, 457, 446)), left=D(s, (796, 199, 901, 446))),
        C(-6, 19, -8.5, 2, 3, 3, hair_m), C(4, 19, -8.5, 2, 3, 3, hair_m)])
    body = P('body', (0, 8, 0), mid, [P('bun', (0, 22, 0), top), head_p])
    legs = []
    for side, sx in (('right', -1), ('left', 1)):
        m = (lambda x, w: x) if sx > 0 else (lambda x, w: -x - w)
        for i, z in enumerate((-5, 0, 5)):
            reach = [2, 1, 0][i]
            legs.append(P(f'{side}_leg{i}', (sx * 8, 11, z), [
                C(m(8, 6 + reach), 10, z - 1.5, 6 + reach, 3, 3, crab),
                C(m(13 + reach, 3), 5, z - 1.5, 3, 6, 3, joint, inflate=0.2),
                C(m(14 + reach, 2), 1.5, z - 1, 2, 4, 2, black),
                C(m(14.3 + reach, 1), 0, z - 0.5, 1, 1.6, 1, black)]))
    return [body] + legs


# ------------------------------------------------------------------ 3. professor
def professor():
    s = 'comedy_professor'
    hair_m = Tl(s, (570, 70, 830, 330), 26)
    skin_m = Tl(s, (240, 345, 330, 385), 20)
    gold = Tl(s, (24, 484, 104, 560), 30)
    wood = Tl(s, (1174, 620, 1204, 900), 22)
    pants = Tl(s, (240, 890, 370, 1100), 22)
    face_m = D(s, (121, 118, 353, 390))
    mono = [C(-3.2, 29.2, -4.9, 2.8, 0.35, 0.45, gold), C(-3.2, 31.5, -4.9, 2.8, 0.35, 0.45, gold),
            C(-3.2, 29.2, -4.9, 0.35, 2.65, 0.45, gold), C(-0.75, 29.2, -4.9, 0.35, 2.65, 0.45, gold),
            C(-3.5, 22.6, -4.9, 0.3, 6.8, 0.3, gold)]
    hd = head(face_m, hair_m, skin_m, curls=2, extra=mono, back=D(s, (510, 40, 890, 392)))
    bow = D(s, (1137, 434, 1236, 490))
    ex = [C(-1.5, 21.4, -2.8, 1.3, 1.7, 0.7, bow), C(0.2, 21.4, -2.8, 1.3, 1.7, 0.7, bow),
          C(-0.3, 21.8, -2.95, 0.6, 0.9, 0.6, bow)]
    # the walking cane runs straight through the fist (x -6, z -2) and reaches the floor
    cane = [C(-6.55, 0, -2.75, 1.1, 14.4, 1.1, wood), C(-7.2, 14.2, -3.4, 2.4, 2.4, 2.4, gold),
            C(-7.3, 11.4, -3.15, 2.6, 0.7, 0.7, skin_m), C(-7.3, 12.3, -3.15, 2.6, 0.7, 0.7, skin_m),
            C(-7.3, 13.2, -3.15, 2.6, 0.7, 0.7, skin_m)]
    k = dict(sheet=s, torso_front=(208, 437, 572, 857), torso_back=(752, 437, 990, 857),
             torso_side=Tl(s, (800, 620, 960, 840), 26), skin=skin_m, pants=pants,
             arm_right=(18, 481, 188, 857), arm_left=(591, 481, 667, 857),
             arm_right_side=(591, 481, 667, 857), arm_left_side=(1012, 481, 1076, 857),
             leg_right=(230, 877, 380, 1219), leg_left=(409, 877, 555, 1219), leg_right_side=(81, 878, 203, 1219),
             leg_left_side=(81, 878, 203, 1219))
    return humanoid(hd, k, torso_extra=ex, arm_r_extra=cane)


# ------------------------------------------------------------------ 4. joker minion
def jester():
    s = 'joker'
    hair_m = Tl(s, (805, 50, 970, 200), 20)
    skin_m = Tl(s, (80, 465, 135, 505), 16)
    suit = Tl(s, (1140, 790, 1190, 950), 20)
    pants = Tl(s, (50, 720, 95, 900), 20)
    face_m = D(s, (252, 90, 410, 240))
    hd = head(face_m, hair_m, skin_m, curls=2, back=D(s, (778, 22, 1000, 232)),
              extra=[C(-4, 32.2, -4.6, 8, 1.6, 2, hair_m, inflate=0.3)])
    ex = [C(-5, 23, -3, 10, 1.4, 6, suit), C(-4.2, 11.6, -2.6, 8.4, 1.2, 5.2, pants)]
    blade = D(s, (1384, 618, 1414, 792))
    handle = D(s, (1374, 818, 1420, 928))
    brass = Tl(s, (1362, 803, 1434, 815), 24)
    dagger = [C(-6.6, 10.8, -2.9, 1.2, 3, 1.2, handle), C(-7.4, 11.3, -3.5, 2.8, 2, 0.8, brass),
              C(-6.3, 11.5, -10.5, 0.6, 1.6, 7, blade), C(-6.2, 11.9, -12, 0.4, 0.9, 1.5, blade),
              C(-7, 11.4, 1.6, 2, 1.8, 0.8, brass)]
    k = dict(sheet=s, torso_front=(712, 729, 892, 966), torso_back=(1201, 733, 1321, 966), torso_side=suit,
             skin=skin_m, pants=pants,
             arm_right=(67, 202, 150, 509), arm_left=(511, 202, 593, 509), arm_right_back=(670, 202, 750, 510),
             arm_left_back=(1026, 202, 1107, 510), arm_right_side=(403, 703, 481, 960),
             arm_left_side=(513, 703, 591, 960),
             leg_right=(242, 498, 328, 669), leg_left=(333, 498, 418, 669), leg_right_back=(802, 498, 886, 669),
             leg_left_back=(890, 498, 973, 669), leg_right_side=(37, 702, 105, 977), leg_left_side=(235, 702, 302, 976))
    return humanoid(hd, k, torso_extra=ex, arm_r_extra=dagger)


# ------------------------------------------------------------------ 5. golden king
def goldking():
    s = 'golden_king'
    hair_m = Tl(s, (60, 30, 270, 160), 24)
    skin_m = Tl(s, (60, 750, 200, 810), 22)
    pants = Tl(s, (50, 900, 135, 1180), 24)
    gold = Tl(s, (335, 130, 560, 160), 24)
    face_m = D(s, (338, 198, 542, 438))
    crown_f = D(s, (323, 23, 575, 168), region=(-4.5, 4.5, 34, 40))
    crown_o = D(s, (615, 23, 854, 161), region=(-4.5, 4.5, 34, 40))
    ck = dict(front=crown_f, back=crown_o, left=crown_o, right=crown_o)
    hd = head(face_m, hair_m, skin_m, right=D(s, (56, 197, 251, 433)), left=D(s, (864, 196, 1018, 436)),
              back=D(s, (624, 196, 818, 436)), extra=[
        C(-4.5, 34, -4.5, 9, 2, 9, gold, **ck),
        C(-4.5, 36, -4.5, 2, 3, 2, gold, **ck), C(2.5, 36, -4.5, 2, 3, 2, gold, **ck),
        C(-1, 36, -4.5, 2, 4, 2, gold, **ck), C(-4.5, 36, 2.5, 2, 3, 2, gold, **ck),
        C(2.5, 36, 2.5, 2, 3, 2, gold, **ck),
        C(-0.6, 37.5, -5, 1.2, 1.2, 0.6, D(s, (1134, 250, 1163, 303)))])
    link = D(s, (1044, 906, 1072, 1158))
    pend = D(s, (803, 1068, 892, 1157))
    band = Tl(s, (335, 130, 560, 160), 24)
    belt = [C(-6.15, 12.1, -3.25, 12.3, 1.5, 6.5, band), C(-6.3, 12.5, -3.4, 12.6, 0.6, 6.8, gold),
            C(-2, 11.1, -4.0, 4, 3.6, 0.8, pend)]
    black = Tl(s, (700, 560, 940, 800), 26)
    hood = [C(-6, 22, -0.5, 12, 3.5, 4, black)]
    ring = [C(-9, 12, -2.6, 1.6, 1.2, 0.8, gold)]
    watch = [C(6.05, 13.9, -3.2, 4.1, 1.4, 6.4, gold)]
    k = dict(sheet=s, torso_front=(266, 488, 620, 845), torso_back=(672, 488, 982, 844), torso_side=black,
             skin=skin_m, pants=pants, arm_right=(30, 499, 232, 821), arm_left=(1025, 497, 1226, 824),
             leg_right=(36, 876, 152, 1214), leg_left=(360, 876, 483, 1213), leg_right_side=(185, 876, 302, 1214),
             leg_left_side=(509, 876, 649, 1214),
             bare_sides=True)
    return humanoid(hd, k, bulk=2, torso_extra=belt + hood, arm_r_extra=ring, arm_l_extra=watch)


# ------------------------------------------------------------------ 6. geek squad
def geek():
    s = 'geek_squad'
    hair_m = Tl(s, (1010, 90, 1160, 240), 22)
    skin_m = Tl(s, (150, 98, 195, 122), 14)
    suit = Tl(s, (560, 470, 660, 560), 20, glow='neon')
    pants = Tl(s, (516, 700, 610, 900), 22, glow='neon')
    purple = Tl(s, (505, 765, 615, 785), 16)
    face_m = D(s, (98, 80, 240, 265), glow='neon')
    prof = (372, 80, 515, 268)
    hd = head(face_m, hair_m, skin_m, curls=3, glasses=((101, 135, 238, 173), '10101a'),
              left=D(s, prof, glow='neon'), right=D(s, prof, flip=True, glow='neon'))
    badge = D(s, (1097, 697, 1309, 830), glow='neon')
    chest = [C(-5.2, 17, -3.5, 10.4, 6, 1, purple, front=badge),
             C(-6, 22, -3, 2, 2.4, 6, purple), C(4, 22, -3, 2, 2.4, 6, purple)]
    cm = D(s, (862, 345, 1094, 648))
    cape = P('cape', (0, 23, 3), [C(-7, 3, 2.8, 14, 20, 1, purple, front=cm, back=cm)])
    k = dict(sheet=s, torso_front=(228, 318, 500, 643), torso_back=(1180, 340, 1385, 645), torso_side=suit,
             skin=skin_m, pants=pants,
             arm_right=(33, 311, 167, 644), arm_left=(550, 311, 667, 640), arm_right_side=(712, 318, 813, 645),
             arm_left_side=(1419, 341, 1506, 644),
             leg_right=(33, 687, 185, 900), leg_left=(249, 687, 401, 900), leg_right_back=(702, 688, 842, 930),
             leg_left_back=(929, 688, 1060, 930), leg_floor=2)
    parts = humanoid(hd, k, bulk=2, torso_extra=chest, body_children=[cape],
                     shoe=((20, 925, 188, 993), (246, 925, 426, 993)))
    for p in walk(parts):  # the lightning seams on the suit light up
        for c in p.cubes:
            for m in list(c.faces.values()):
                if m.get('sheet') == s and p.name != 'head':
                    m['glow'] = 'neon'
    return parts


def walk(parts):
    for p in parts:
        yield p
        yield from walk(p.children)


# ------------------------------------------------------------------ 7. night stalker
def stalker():
    s = 'night_stalker'
    hair_m = Tl(s, (620, 140, 800, 260), 18)
    skin_m = Tl(s, (870, 320, 945, 345), 18)
    jersey = Tl(s, (452, 490, 630, 640), 24)
    pants = Tl(s, (460, 700, 600, 960), 24)
    beanie = Tl(s, (1270, 110, 1470, 200), 26)
    face_m = D(s, (244, 76, 408, 275))
    bf = D(s, (1241, 76, 1504, 276), region=(-4.5, 4.5, 30.5, 36.5))
    bk = dict(front=bf, back=bf)
    hd = head(face_m, hair_m, skin_m, curls=1, curl_top=30.5, glasses=((240, 158, 414, 212), '0c0c0e'), short_hair=False,
              extra=[C(-4.5, 30.5, -4.5, 9, 4.5, 9, beanie, **bk), C(-3.5, 35, -3.5, 7, 1.5, 7, beanie, **bk)])
    k = dict(sheet=s, torso_front=(449, 316, 634, 640), torso_back=(978, 316, 1199, 640), torso_side=jersey,
             skin=skin_m, pants=pants,
             arm_right=(89, 314, 226, 562), arm_top=skin_m, arm_left=(1220, 314, 1337, 640), arm_right_back=(1391, 314, 1498, 640),
             arm_left_back=(857, 314, 959, 640), arm_right_side=(857, 314, 959, 640),
             arm_left_side=(1391, 314, 1498, 640),
             leg_right=(281, 675, 416, 995), leg_left=(649, 675, 782, 995), leg_right_back=(869, 675, 1046, 995),
             leg_left_back=(1070, 675, 1194, 995), leg_right_side=(449, 675, 617, 995),
             leg_left_side=(449, 675, 617, 995))
    return humanoid(hd, k, bulk=1, hand_r=slasher_claw(-7.5))


# ------------------------------------------------------------------ 8. headphone pup
def pup():
    s = 'chill_pup'
    curl = Tl(s, (1470, 70, 1660, 270), 20)
    fur = Tl(s, (90, 500, 215, 575), 24)
    shirt = Tl(s, (1150, 450, 1340, 570), 24)
    khaki = Tl(s, (540, 640, 690, 820), 30)
    purple = Tl(s, (224, 185, 244, 265), 12)
    black = Tl(s, (245, 190, 262, 260), 12)
    face_m = D(s, (220, 92, 527, 298))
    hh = [C(-7, 16, -6, 14, 13, 11, curl, front=face_m, bottom=fur),
          C(-8.5, 26, -5, 17, 5, 11, curl), C(-9.5, 17, -3, 3, 11, 8, curl), C(6.5, 17, -3, 3, 11, 8, curl),
          C(-7, 17, 4.5, 14, 13, 3, curl)]
    for i, (x, y, z) in enumerate([(-9, 29, -4), (-5, 30.5, -5), (0, 31, -3), (4, 30, -5), (7, 28, -2),
                                   (-10.5, 23, 0), (8, 22, 1), (-10, 18, -1), (8, 17, -2), (-2, 30, 2),
                                   (-7, 26.5, -7), (4.5, 26.5, -7)]):
        hh.append(C(x, y, z, 3, 3, 3, curl, inflate=0.2 * (i % 3)))
    head_p = P('head', (0, 16, 0), hh)
    tf = D(s, (518, 322, 740, 586), region=(-6, 6, 6, 16))
    tb = D(s, (1130, 322, 1366, 586), region=(-6, 6, 6, 16))
    body_c = [C(-6, 6, -4, 12, 10, 8, shirt, front=tf, back=tb),
              C(-8.5, 14, -5, 4, 5, 4, purple), C(4.5, 14, -5, 4, 5, 4, purple),
              C(-9, 14.8, -4.3, 1, 3.4, 2.6, black), C(8, 14.8, -4.3, 1, 3.4, 2.6, black),
              C(-6, 15.5, 1, 12, 1.5, 4, purple)]
    arms = []
    for side, sx in (('right', -1), ('left', 1)):
        box = (81, 312, 227, 583) if sx < 0 else (1387, 313, 1530, 586)
        am = D(s, box, region=(sx * 7.5 - 1.5, sx * 7.5 + 1.5, 6, 15))
        sm = D(s, box, region=(-1.5, 1.5, 6, 15))
        ak = dict(front=am, back=am, left=sm, right=sm)
        arms.append(P(f'{side}_arm', (sx * 7, 14, 0), [C(sx * 7.5 - 1.5, 9, -1.5, 3, 6, 3, shirt, **ak),
                                                      C(sx * 7.5 - 1.5, 6, -1.5, 3, 3, 3, fur, **ak)]))
    body = P('body', (0, 6, 0), body_c, [head_p] + arms + [
        P('tail', (0, 8, 4), [C(-1.5, 7, 4, 3, 3, 5, curl), C(-1, 8.5, 8, 2, 4, 2, fur)])])
    legs = []
    for side, x in (('right', -3), ('left', 3)):
        box = (330, 609, 492, 896) if x < 0 else (746, 610, 903, 895)
        lm = D(s, box, region=(x - 2, x + 2, 0, 6))
        sm = D(s, box, region=(-3.5, 2, 0, 6))
        lk = dict(front=lm, back=lm, left=sm, right=sm)
        legs.append(P(f'{side}_leg', (x, 6, 0), [C(x - 2, 0, -2, 4, 6, 4, khaki, **lk),
                                                C(x - 2.2, 0, -3.5, 4.4, 2, 2, khaki, **lk)]))
    return [body] + legs


# ------------------------------------------------------------------ 9. bong walker
def bong():
    s = 'bong_walker'
    hair_m = Tl(s, (360, 130, 540, 300), 20)
    skin_m = Tl(s, (80, 800, 170, 880), 24)
    glass = Tl(s, (692, 372, 782, 470), 16, alpha=175)
    purple = Tl(s, (280, 505, 560, 522), 14)
    water = Tl(s, (280, 620, 560, 690), 24, alpha=215)
    steel = Tl(s, (1112, 590, 1150, 630), 12)
    weed = Tl(s, (1130, 510, 1190, 528), 14)
    flesh = skin_m
    face_m = D(s, (76, 150, 240, 346))
    hd = head(face_m, hair_m, skin_m, y=25, curls=3, glasses=((76, 218, 240, 266), '0c0c10'), short_hair=False,
              left=D(s, (618, 130, 802, 343)), right=D(s, (830, 130, 1015, 343)), back=D(s, (322, 110, 584, 340)))
    chimney = P('chimney', (0, 34, 1), [C(-3, 34, -1, 6, 8, 6, glass), C(-4, 41, -2, 8, 2, 8, purple)])
    hd.children.append(chimney)
    ff = D(s, (251, 497, 590, 748), alpha=225)
    fs = D(s, (29, 509, 226, 718), alpha=225)
    fb = D(s, (776, 506, 1059, 721), alpha=225)
    flask = [C(-7, 14, -7, 14, 7, 14, glass, front=ff, left=fs, right=fs, back=fb),
             C(-6, 12.5, -6, 12, 1.5, 12, purple), C(-4.5, 21, -4.5, 9, 2, 9, glass), C(-3, 23, -3, 6, 2.5, 6, glass),
             C(-6.4, 14.4, -6.4, 12.8, 3.6, 12.8, water)]
    stem = [C(5, 17, -8, 2.2, 2.2, 3, steel), C(6, 18.5, -10, 2.2, 2.2, 3, steel),
            C(7, 20, -12, 2.2, 2.2, 3, steel), C(7, 21.5, -14, 3.6, 1.4, 3.6, purple),
            C(6.5, 22.9, -14.5, 4.6, 2, 4.6, purple), C(7.3, 24.9, -13.7, 3, 1.2, 3, weed)]
    body = P('body', (0, 13, 0), flask + stem, [hd])
    legs = []
    for side, sx in (('right', -1), ('left', 1)):
        m = (lambda x, w: x) if sx > 0 else (lambda x, w: -x - w)
        box = (40, 776, 228, 1229) if sx < 0 else (266, 776, 453, 1229)
        shoe = D(s, (818, 802, 997, 1064) if sx < 0 else (1020, 802, 1212, 1064))
        x0 = -10.4 if sx < 0 else 2.4
        lm = D(s, box, region=(x0, x0 + 8, 0, 14.4))
        sm = D(s, box, region=(-4, 4, 0, 14.4))
        lk = dict(front=lm, back=lm, left=sm, right=sm)
        legs.append(P(f'{side}_leg', (sx * 4, 13, 0), [C(m(3, 5), 8, -3, 5, 6, 6, flesh, inflate=0.4, **lk),
                                                      C(m(5, 4), 6, -3.5, 4, 3, 5, flesh, **lk)], [
            P(f'{side}_shin', (sx * 7, 7, 0), [
                C(m(5.8, 4), 3.5, -2, 4, 4, 4, flesh, inflate=0.2, **lk), C(m(5.8, 4), 2, -2, 4, 2, 4, flesh, **lk),
                C(m(5.3, 5), 0, -5, 5, 2.6, 8, purple, **all_(shoe))])]))
    return [body] + legs


# ------------------------------------------------------------------ 10. murphyquest
def muscle_boss(hd, k, chest_extra, arm_r_extra=(), arm_l_extra=(), body_children=(), hand_r=None):
    """Shared broad-shouldered frame for the two heavyweight bosses."""
    s = k['sheet']
    torso = k['torso_side']
    tf = D(s, k['torso_front'], region=k['torso_region'])
    tb = D(s, k['torso_back'], region=k['torso_region'])
    low = k.get('low', torso)
    y0 = k['torso_region'][2]

    def tk(y):
        under = y < y0
        return dict(front=low if under else tf, back=low if under else tb, left=torso, right=torso, top=torso)
    body_c = [C(-10, 22, -5, 10, 8, 10, torso, inflate=0.2, **tk(22)), C(0, 22, -5, 10, 8, 10, torso, inflate=0.2, **tk(22)),
              C(-7.5, 17, -4, 15, 5, 8, torso, **tk(18)), C(-6, 13, -3.5, 12, 4, 7, torso, **tk(13)),
              C(-6, 29, -3, 12, 3, 7, torso, **tk(29))] + list(chest_extra)
    arms = []
    for side, sx in (('right', -1), ('left', 1)):
        m = (lambda x, w: x) if sx > 0 else (lambda x, w: -x - w)
        ex = arm_r_extra if sx < 0 else arm_l_extra
        up, fore = k[f'upper_{side}'], k[f'fore_{side}']
        x0 = -18 if sx < 0 else 9
        uf = D(s, up, region=(x0, x0 + 9, 18, 31))
        us = D(s, up, region=(-4.5, 4.5, 18, 31))
        ff = D(s, fore, region=(x0, x0 + 9, 7, 19))
        fs = D(s, fore, region=(-3.5, 3.5, 7, 19))
        uk = dict(front=uf, back=uf, left=us, right=us, top=torso)
        fk = dict(front=ff, back=ff, left=fs, right=fs, top=torso, bottom=k['skin'])
        lower = [C(m(10, 7), 12, -3.5, 7, 7, 7, torso, **fk), C(m(10.5, 6), 7, -3, 6, 5, 6, k['skin'], **fk)] + list(ex)
        digits = []
        if sx < 0 and hand_r:  # the gauntlet replaces the forearm and hand outright
            lower, digits = hand_r
        arms.append(P(f'{side}_arm', (sx * 11, 28, 0), [C(m(9.5, 8), 23, -4.5, 8, 8, 9, torso, inflate=0.4, **uk),
                                                       C(m(10.5, 6), 18, -3, 6, 6, 6, torso, **uk)], [
            P(f'{side}_forearm', (sx * 13.5, 19, 0), list(lower), digits)]))
    body = P('body', (0, 13, 0), body_c, [hd] + arms + list(body_children))
    out = [body]
    for side, sx in (('right', -1), ('left', 1)):
        m = (lambda x, w: x) if sx > 0 else (lambda x, w: -x - w)
        x0 = -7.6 if sx < 0 else 0.3
        lm = D(s, k[f'leg_{side}'], region=(x0, x0 + 7.3, 0, 14))
        sm = D(s, k[f'leg_{side}'], region=(-4.5, 3.5, 0, 14))
        lk = dict(front=lm, back=lm, left=sm, right=sm, top=k['pants'], bottom=k['pants'])
        out.append(P(f'{side}_leg', (sx * 3.5, 13, 0), [C(m(0.3, 7), 6, -3.5, 7, 8, 7, k['pants'], **lk)], [
            P(f'{side}_shin', (sx * 4, 7, 0), [C(m(1, 6), 2, -3, 6, 5, 6, k['pants'], **lk),
                                               C(m(0.6, 7), 0, -4.5, 7, 3, 8, k['pants'], **lk)])]))
    return out


def _turn_about(part):
    """Swap a part's front and back, children included."""
    part.pivot = (part.pivot[0], part.pivot[1], -part.pivot[2])
    for c in part.cubes:
        c.o = (c.o[0], c.o[1], -c.o[2] - c.s[2])
    for child in part.children:
        _turn_about(child)


def quest_gauntlet(cx):
    """MurphyQuest's own gauntlet as a forearm: hewn stone, blue energy and four jointed fingers."""
    stone, dark, trim = W('78766c', 'stone'), W('34343f', 'stone'), W('5c5a52', 'metal')
    lamp, core = W('48a0ff', 'glow'), W('d8f0ff', 'glow')

    def gem(x, y, z, w, h, d):
        return [C(x, y, z, w, h, d, lamp),
                C(x + w * 0.28, y + h * 0.28, z - 0.12, w * 0.44, h * 0.44, d + 0.24, core)]
    cubes = [C(cx - 3.8, 16, -3.8, 7.6, 3.6, 7.6, dark), C(cx - 4.4, 15, -4.4, 8.8, 1.3, 8.8, trim),
             C(cx - 4.2, 10, -4, 8.4, 5.2, 8, stone), C(cx - 3, 10.6, -4.6, 6, 4, 0.7, dark),
             C(cx - 4.7, 8.6, -3.7, 9.4, 1.8, 7.4, dark), C(cx - 5, 11.4, -2, 0.9, 3.4, 4, dark)]
    cubes += gem(cx - 1.7, 11, -5, 3.4, 3.2, 0.6) + gem(cx - 1.7, 11, 3.8, 3.4, 3.2, 0.6)
    cubes += gem(cx - 5.4, 12, -1, 0.6, 2.2, 2)
    for x, y in ((-4.35, 16.6), (4.05, 16.6), (-4.6, 11), (4.3, 11)):  # seams of light down the plates
        cubes.append(C(cx + x, y - 0.6, -3.2, 0.3, 2.6, 0.5, lamp))
    digits = []                                        # the held weapon's fist, turned knuckles-down
    for i, off in enumerate((-3.45, -1.15, 1.15, 3.45)):
        x = cx + off
        fold = P(f'finger{i}b', (x, 5.2, 1.2), [C(x - 1.01, 3.2, -4.3, 2.02, 2.3, 6.6, stone),
                                             C(x - 0.95, 5.3, -5.5, 1.9, 2.3, 3.0, stone),
                                             C(x - 0.7, 7.6, -5.3, 1.4, 1.0, 1.6, trim)])
        digits.append(P(f'finger{i}', (x, 8.6, 0.4), [C(x - 1.05, 5.2, -2.5, 2.1, 4.4, 5.9, stone),     # roots up inside the hand
                                                  C(x - 0.55, 6.4, 3.4, 1.1, 1.1, 0.3, lamp)], [fold]))
    thumb_tip = P('thumbb', (cx + 4.6, 9.5, -4.6),
                  [C(cx - 0.5, 8.5, -6.0, 5.8, 2.1, 2.2, stone), C(cx - 1.7, 8.75, -5.85, 1.2, 1.6, 1.8, trim)])
    digits.append(P('thumb', (cx + 4.9, 13, -2), [C(cx + 3.95, 8.8, -3.6, 1.9, 5.8, 3.3, stone)], [thumb_tip]))
    for digit in digits:
        _turn_about(digit)                             # knuckles to the front, fingers and thumb curled behind
    return cubes, digits


def slasher_claw(cx):
    """The stalker's glove: brass knuckles and four long jointed blades in place of the hand."""
    leather, brass = W('6a4a2c', 'leather'), W('b08840', 'metal')
    steel, wrap = W('e8ecf4', 'metal'), W('3a2818', 'wrap')
    cubes = [C(cx - 2.8, 10.8, -2.8, 5.6, 3.4, 5.6, leather), C(cx - 2.7, 14.1, -2.7, 5.4, 0.6, 5.4, wrap), C(cx - 3.1, 13.4, -3.1, 6.2, 1, 6.2, brass),
             C(cx - 3, 10.6, -3, 6, 0.9, 6, brass)]
    digits = []
    for i, off in enumerate((-2.15, -0.72, 0.72, 2.15)):
        x = cx + off
        long = (0, 1.0, 1.2, 0.3)[i]
        blade = [C(x - 0.3, 3.4 - long, -1.5, 0.6, 5.4 + long, 1.1, steel),
                 C(x - 0.2, 1.8 - long, -0.9, 0.4, 1.8, 0.9, steel),
                 C(x - 0.12, 0.6 - long, -0.3, 0.24, 1.4, 0.7, W('f4f8ff', 'metal'))]
        digits.append(P(f'finger{i}', (x, 10.8, -0.8), [C(x - 0.55, 8.5, -1.6, 1.1, 2.4, 1.5, brass)],
                        [P(f'finger{i}b', (x, 8.7, -0.9), blade, rot=(8, 0, 0))]))
    tx = cx + 3.1
    digits.append(P('thumb', (tx, 12.2, -1.8), [C(tx - 0.5, 9.8, -2.6, 1.1, 2.6, 1.4, brass)],
                    [P('thumbb', (tx + 0.05, 9.9, -1.9), [C(tx - 0.2, 5.4, -2.4, 0.5, 4.6, 1, steel)], rot=(8, 0, 0))]))
    return cubes, digits


def murphy():
    s = 'murphyquest'
    hair_m = Tl(s, (360, 60, 540, 200), 20)
    skin_m = Tl(s, (1310, 950, 1405, 992), 20)
    grey = Tl(s, (1330, 450, 1395, 590), 22)
    pants = Tl(s, (1045, 690, 1155, 740), 24)
    black = Tl(s, (262, 552, 385, 575), 16)
    metal_m = Tl(s, (35, 440, 140, 500), 20)
    face_m = D(s, (82, 75, 224, 263))
    hd = head(face_m, hair_m, skin_m, y=31, curls=3, glasses=((86, 160, 222, 198), '0a0a0e'), short_hair=False,
              left=D(s, (946, 75, 1088, 262)), right=D(s, (946, 75, 1088, 262), flip=True), extra=[
        C(-2.9, 34.6, -4.6, 1.9, 0.8, 0.4, flat('ffffff'), glow=rgb('ffffff')),
        C(1.2, 34.6, -4.6, 1.9, 0.8, 0.4, flat('ffffff'), glow=rgb('ffffff'))])
    chest = [C(-6.4, 12.6, -3.9, 12.8, 2, 7.8, black, front=D(s, (205, 540, 440, 590)))]
    gem = D(s, (30, 496, 100, 570))
    gk = dict(front=D(s, (27, 425, 146, 610)), back=metal_m, left=metal_m, right=metal_m)
    gaunt = [C(-18, 11, -4.5, 9, 8, 9, metal_m, **gk), C(-18.6, 13.5, -2, 1, 4, 4, gem, glow=rgb('4890ff')),
             C(-17.5, 6.5, -4, 8, 5, 8, metal_m, **gk)]
    band = [C(9.6, 23.5, -5, 8.4, 1.4, 10, black)]
    k = dict(sheet=s, torso_side=grey, torso_front=(163, 292, 480, 638), torso_back=(728, 292, 946, 645),
             torso_region=(-10, 10, 13, 32), skin=skin_m, pants=pants,
             upper_right=(1325, 310, 1401, 560), upper_left=(1427, 310, 1503, 560),
             fore_right=(27, 425, 146, 645), fore_left=(495, 425, 614, 645),
             leg_right=(54, 674, 232, 985), leg_left=(261, 674, 458, 985))
    return muscle_boss(hd, k, chest, arm_l_extra=band, hand_r=quest_gauntlet(-13.5))


# ------------------------------------------------------------------ 11. jagg
def jagg():
    s = 'jagg'
    hair_m = Tl(s, (640, 25, 750, 150), 16)
    skin_m = Tl(s, (805, 100, 915, 155), 18)
    red = Tl(s, (705, 260, 860, 380), 16)
    silver = Tl(s, (25, 515, 115, 545), 14)
    face_m = D(s, (156, 15, 290, 177))
    hd = head(face_m, hair_m, skin_m, y=31, right=D(s, (27, 13, 133, 156)), left=D(s, (312, 13, 416, 156)),
              back=D(s, (446, 14, 592, 162)), extra=[C(-4, 40, -4.3, 8, 1.5, 6, hair_m, inflate=0.2)])
    badge = D(s, (1173, 211, 1315, 326))
    pad_r = D(s, (1030, 187, 1148, 300))
    pad_l = D(s, (1339, 187, 1461, 300))
    belt = D(s, (683, 577, 1087, 648))
    chest = [C(-6, 24, -5.7, 12, 6, 0.8, silver, front=badge),
             C(-13, 27.5, -6, 9, 5, 12, silver, **all_(pad_r)), C(4, 27.5, -6, 9, 5, 12, silver, **all_(pad_l)),
             C(-4, 29, 2, 8, 4, 5, red),
             C(-6.6, 13, -4.2, 13.2, 3, 8.4, silver, front=belt, back=belt)]
    red_cape = D(s, (1102, 648, 1446, 996))
    grey_cape = D(s, (120, 632, 322, 998))
    cape = P('cape', (0, 29, 5), [C(-11, 2, 5.4, 22, 28, 1, red, front=red_cape, back=red_cape)])
    skirt = P('skirt', (0, 13, 0), [C(-7, 2, -4.6, 7, 11, 1, silver, front=grey_cape, back=grey_cape),
                                    C(-7, 4, 3.6, 14, 9, 1, red, front=red_cape, back=red_cape)])
    cuff_r = [C(-17.4, 11.6, -3.8, 7.6, 3.4, 7.6, silver)]
    cuff_l = [C(9.8, 11.6, -3.8, 7.6, 3.4, 7.6, silver)]
    k = dict(sheet=s, torso_side=red, torso_front=(20, 193, 535, 388), torso_back=(560, 193, 1008, 388),
             torso_region=(-18, 18, 18, 32), low=Tl(s, (240, 330, 330, 385), 14), skin=skin_m, pants=red,
             upper_right=(1036, 240, 1140, 366), upper_left=(1346, 240, 1452, 366),
             fore_right=(1249, 404, 1351, 604), fore_left=(1392, 404, 1504, 604),
             leg_right=(749, 664, 853, 998), leg_left=(880, 664, 981, 998))
    parts = muscle_boss(hd, k, chest, cuff_r, cuff_l, body_children=[cape, skirt])
    iron, bar = flat('2c2c34'), flat('b8bcc8')
    weight = [C(-24, 8.4, -0.8, 48, 1.6, 1.6, bar)]
    for x in (-25.5, -23, 21, 23.5):
        h = 9 if x in (-23, 21) else 6.5
        weight.append(C(x, 9.2 - h / 2, -h / 2, 2, h, h, iron))

    def arm(p):
        if p.name == 'right_forearm':
            p.children.append(P('barbell', (-13.5, 19, 0), weight))
        for c in p.children:
            arm(c)

    for p in parts:
        arm(p)
    return parts


# ------------------------------------------------------------------ 12. crashout
def crashout():
    s = 'crashout'
    hair_m = Tl(s, (1230, 40, 1400, 200), 18)
    skin_m = Tl(s, (620, 590, 720, 660), 24)
    black = Tl(s, (300, 700, 370, 900), 24)
    face_m = D(s, (206, 22, 460, 273))
    side = (584, 22, 747, 273)
    hd = head(face_m, hair_m, skin_m, y=24, left=D(s, side), right=D(s, side, flip=True),
              back=D(s, (1220, 22, 1419, 273)), extra=[C(-3.5, 33.5, -4.6, 7, 2, 5, hair_m)])
    k = dict(sheet=s, torso_front=(214, 300, 590, 645), torso_back=(990, 300, 1330, 646), torso_side=skin_m,
             skin=skin_m, pants=black,
             arm_right=(49, 300, 210, 669), arm_left=(596, 300, 759, 669), arm_right_back=(810, 300, 977, 669),
             arm_left_back=(1345, 300, 1483, 669),
             leg_right=(238, 646, 393, 990), leg_left=(411, 646, 572, 990), leg_right_back=(1014, 646, 1154, 990),
             leg_left_back=(1171, 646, 1326, 990), leg_left_side=(470, 646, 572, 990))
    return humanoid(hd, k, bulk=2,
                    torso_extra=[C(-4.6, 11.4, -2.9, 9.2, 2.4, 5.8, black, front=D(s, (253, 588, 548, 645)))])


# ------------------------------------------------------------------ 13. high roller
def highroller():
    s = 'high_roller'
    hair_m = Tl(s, (40, 40, 245, 250), 26)
    skin_m = Tl(s, (60, 700, 160, 770), 26)
    black = Tl(s, (820, 620, 950, 760), 26)
    pants = Tl(s, (50, 860, 180, 1100), 30)
    gold = Tl(s, (48, 640, 175, 680), 30)
    face_m = D(s, (284, 30, 507, 297))
    hd = head(face_m, hair_m, skin_m, left=D(s, (784, 30, 907, 296)), right=D(s, (939, 30, 1055, 296)),
              back=D(s, (540, 30, 751, 296)), extra=[C(-4, 33, -5, 7, 1.6, 3, hair_m, inflate=0.15)])
    pend = D(s, (391, 508, 447, 571))
    link = Tl(s, (351, 375, 366, 440), 10)
    belt = [C(-4.15, 12.1, -2.25, 8.3, 1.5, 4.5, link), C(-4.3, 12.5, -2.4, 8.6, 0.6, 4.8, gold),
            C(-1.5, 11.3, -3.0, 3, 3.1, 0.8, gold, front=pend)]
    gem = D(s, (66, 645, 100, 678))
    # rings sit across the knuckles; the watch band stops short of the ribs
    rings = [C(-7.6, 11.5, -2.25, 1.0, 0.7, 0.3, gold), C(-6.4, 11.5, -2.25, 1.0, 0.7, 0.3, gem),
             C(-5.2, 11.5, -2.25, 1.0, 0.7, 0.3, gold)]
    watch = [C(4.1, 13.9, -2.2, 4.1, 1.3, 4.4, gold), C(5.5, 14.0, -2.5, 1.3, 1.1, 0.4, gem)]
    k = dict(sheet=s, torso_front=(238, 366, 598, 786), torso_back=(770, 366, 1022, 786), torso_side=black,
             skin=skin_m, pants=pants, arm_right=(52, 366, 172, 790), arm_left=(1084, 366, 1204, 790),
             arm_right_side=(640, 366, 736, 786), arm_left_side=(640, 366, 736, 786),
             leg_right=(35, 836, 192, 1213), leg_left=(239, 836, 398, 1213), leg_right_side=(466, 836, 634, 1213),
             leg_left_side=(466, 836, 634, 1213), bare_sides=True)
    return humanoid(hd, k, torso_extra=belt, arm_r_extra=rings, arm_l_extra=watch)


# ------------------------------------------------------------------ passive critters
def roachling():
    s = 'nico_cockroach'
    chitin = Tl(s, (262, 420, 402, 560), 9)
    dark = Tl(s, (240, 790, 300, 900), 9)
    hair_m = Tl(s, (1320, 70, 1470, 250), 12)
    stalk = flat('2a1408')
    face_m = D(s, (238, 80, 416, 276))
    feelers = []
    for side, sx in (('right', -1), ('left', 1)):
        feelers.append(P(f'{side}_antenna1', (sx * 1.6, 9.6, -6),
                         [C(sx * (1.4 + q * 0.45) - 0.25, 9.6 + q * 0.6, -6 - q * 0.35, 0.5, 0.7, 0.5, stalk)
                          for q in range(9)]))
    hd = P('head', (0, 5, -5), [C(-3, 3, -9, 6, 7, 4, hair_m, front=face_m)], feelers)
    body = P('body', (0, 4, 0), [C(-4.5, 2.5, -5, 9, 4, 11, chitin), C(-4, 6.5, -4, 8, 1.5, 10, dark),
                                 C(-0.3, 8, -4, 0.6, 0.4, 10, stalk), C(-3, 3, 6, 6, 3, 2, dark),
                                 C(-2.6, 3.4, 8, 0.8, 0.8, 3, stalk), C(1.8, 3.4, 8, 0.8, 0.8, 3, stalk)], [hd])
    legs = []
    for side, sx in (('right', -1), ('left', 1)):
        m = (lambda x, w: x) if sx > 0 else (lambda x, w: -x - w)
        for i, z in enumerate((-3.5, 0.5, 4.5)):
            legs.append(P(f'{side}_leg{i}', (sx * 4, 3.5, z), [
                C(m(4, 3.4), 3, z - 0.5, 3.4, 1.1, 1.1, dark), C(m(6.6, 1.1), 0.8, z - 0.5, 1.1, 2.6, 1.1, chitin),
                C(m(7, 1.6), 0, z - 0.8, 1.6, 0.9, 1.6, stalk)]))
    return [body] + legs


# ------------------------------------------------------------------ 14. jack black, ascended
def fuse_fiend():
    """An original bomb creature: riveted iron shell for a head, a brass fuse cap, ember eyes and a saw-tooth grin,
    on a small body with a scorched teal scarf and oversized clogs."""
    iron, iron_hi, rivet = flat('17131f'), flat('2e2940'), flat('8a86a0')
    brass, rope = metal('c89838'), flat('d8c090')
    ember, hot = flat('ffa020'), flat('ffe060')
    scarf, coat, clog = cloth('1f8a8a', folds=True), cloth('3a2a44'), cloth('6a4a30')
    head = [C(-7, 12, -7, 14, 12, 14, iron), C(-6, 11, -6, 12, 14, 12, iron), C(-8, 13, -6, 16, 10, 12, iron),
            C(-6, 13, -8, 12, 10, 16, iron), C(-5.5, 21.5, -8.2, 3, 2, 0.4, iron_hi), C(-6, 20, -8.2, 1.2, 1.2, 0.4, iron_hi)]
    for side in (-1, 1):  # slanted burning eyes
        for n, (dx, y) in enumerate(((1.4, 17.6), (2.6, 18.2), (3.8, 18.8), (5.0, 19.4))):
            head.append(C(side * dx - 0.7, y - 0.8, -8.5, 1.5, 2.0 - n * 0.2, 0.5, ember, glow=rgb('ff9010')))
        head.append(C(side * 2.6 - 0.5, 17.8, -8.8, 1.0, 1.0, 0.4, hot, glow=rgb('ffe060')))
    for n, x in enumerate(range(-4, 4)):
        head.append(C(x, 13.6 + (n % 2) * 0.9, -8.4, 1.0, 1.2, 0.4, ember, glow=rgb('ff7000')))
    head += [C(x, y, z, 0.9, 0.9, 0.9, rivet) for x in (-8.3, 7.4) for y in (14.5, 21) for z in (-3, 2)]
    head += [C(-2.5, 24, -2.5, 5, 2.4, 5, brass), C(-1.5, 26.4, -1.5, 3, 1, 3, brass)]
    head += [C(-0.4 + i * 0.7, 27.2 + i * 0.9 - (i * i) * 0.09, -0.4, 0.9, 1.3, 0.9, rope) for i in range(6)]
    head += [C(3.4, 29.0, -0.9, 1.8, 1.8, 1.8, ember, glow=rgb('ffb020')), C(4.0, 30.6, -0.3, 0.7, 1.4, 0.7, hot, glow=rgb('ffe880')),
             C(5.2, 29.6, -0.3, 1.4, 0.6, 0.6, hot, glow=rgb('ffe880'))]
    body = P('body', (0, 6, 0), [C(-4, 5.5, -2.5, 8, 6, 5, coat), C(-4.8, 10, -3.3, 9.6, 2.2, 6.6, scarf),
                                 C(1.2, 5.5, -3.4, 2.2, 5, 0.6, scarf), C(-4.2, 5.5, -2.7, 8.4, 1.2, 5.4, brass)],
             [P('head', (0, 11, 0), head)]
             + [P(f'{side}_arm', (sx * 4.6, 10, 0), [C(sx * 4.2 + (0 if sx > 0 else -2.4), 5, -1.2, 2.4, 5.5, 2.4, coat),
                                                     C(sx * 4.0 + (0 if sx > 0 else -3), 2.6, -1.5, 3, 3, 3, iron_hi)])
                for side, sx in (('right', -1), ('left', 1))])
    legs = [P(f'{side}_leg', (sx * 2.2, 6, 0), [C(sx * 2.2 - 1.2, 2, -1.2, 2.4, 4.2, 2.4, coat),
                                                C(sx * 2.4 - 1.8, 0, -3.2, 3.6, 2.4, 4.8, clog)])
            for side, sx in (('right', -1), ('left', 1))]
    return [body] + legs


def jack_black():
    """Goku-black styled: hand-pixelled anime face, huge upswept locks, dark turtleneck, grey wrap vest,
    red sash, baggy plum trousers and cream boots.  "hair" is his resting black; "godhair" (longer,
    straighter up, pink) replaces it when he powers up."""
    skin_m = skin('9a6240')
    weave = lambda h: M('weave', rgb(h))
    gi, under, white = weave('2c1228'), weave('77727e'), flat('f4f0e8')
    band, sash, boot = weave('121016'), weave('c01830'), weave('e8e0cc')
    muscle = weave('381a34')

    portrait = D('jack_black', (0, 0, 32, 32), region=(-4, 4, 24, 32))
    portrait['nearest'] = True
    face = [C(-4, 24, -4, 8, 8, 8, skin_m, top=flat('1a141c'), back=flat('1a141c'), front=portrait)]

    def lock(name, mats, base, tip, segments):
        """A chain of blocks from base toward tip.  Each segment is (share of length, width, bend, lean, twist):
        it turns away from the one before it, so a lock curves and catches the light block by block."""
        main, side = mats
        d = [t - b for b, t in zip(base, tip)]
        length = sum(v * v for v in d) ** 0.5
        ux, uy, uz = (v / length for v in d)
        aim = (math.degrees(math.asin(max(-1, min(1, -uz)))), 0, math.degrees(math.atan2(ux, uy)))
        x, y, z = base
        outward = 1 if ux < 0 else -1
        starts, at = [], y
        for share, width, bend, lean, twist in segments:
            starts.append(at)
            at += length * share
        child = []
        for n in range(len(segments) - 1, -1, -1):
            share, width, bend, lean, twist = segments[n]
            h, py = length * share, starts[n]
            cube = C(x - width / 2, py - 0.35, z - width * 0.4, width, h + 0.5, width * 0.8, main,
                     left=side, right=side, bottom=side)
            skin_part = P(f'{name}_t{n}', (x, py, z), [cube], rot=(0, twist, 0))
            rot = aim if n == 0 else (bend, 0, lean * outward)
            child = [P(f'{name}_{n}', (x, py, z), [], [skin_part] + child, rot=rot)]
        return child[0]

    skull = [(-4.4, 31.2, -3.9, 8.8, 1.7, 8.3), (-4.4, 26.0, 2.8, 8.8, 5.4, 1.8),
             (-4.6, 27.2, -0.4, 1.0, 4.4, 4.6), (3.6, 27.2, -0.4, 1.0, 4.4, 4.6)]

    def cap(mats):
        return [C(x, y, z, w, h, d, mats[0], left=mats[1], right=mats[1]) for x, y, z, w, h, d in skull]

    matte = lambda h: M('matte', rgb(h))
    black = [(matte('2a2527'), matte('17141a')), (matte('1f1b1d'), matte('100e11')), (matte('252023'), matte('141115'))]

    # base form: traced box by box off the reference.  Each entry is one lock, as the points its boxes run
    # through and their widths, in that picture's own pixels.
    def px(x, y):  # the full-head frame: 61 px per unit, face centre 680, chin 1060
        return ((x - 680) / 61, 24 + (1060 - y) / 61)

    def close(x, y):  # the close-up of the brow: 92 px per unit, face centre 810, eyes 570
        return ((x - 810) / 92, 27.75 + (570 - y) / 92)

    def box(name, mats, start, end, width, z, z_end, twist, thick):
        """One block from start to end, leaning wherever that takes it and turned a little on its own axis."""
        main, side = mats
        (x0, y0), (x1, y1) = start, end
        dx, dy, dz = x1 - x0, y1 - y0, z_end - z
        length = math.sqrt(dx * dx + dy * dy + dz * dz)
        rot = (math.degrees(math.asin(-dz / length)), 0, math.degrees(math.atan2(dx, dy)))
        depth = width * thick
        cube = C(x0 - width / 2, y0 - 0.25, z - depth / 2, width, length + 0.5, depth, main,
                 left=side, right=side, bottom=side)
        turned = P(f'{name}_t', (x0, y0, z), [cube], rot=(0, twist, 0))
        return P(name, (x0, y0, z), [], [turned], rot=rot)

    def taper(count, i):
        """Fat at the root, clearly thinner block by block, a narrow end."""
        return {3: (1.42, 0.98, 0.5), 4: (1.45, 1.08, 0.78, 0.45), 5: (1.5, 1.2, 0.95, 0.68, 0.42)}[count][i]

    def traced(n, to_model, path, widths, depths, shade=0, thick=0.72):
        points = [to_model(*p) for p in path]
        if to_model is px:
            points = [(x * 0.9, y) for x, y in points]
        else:  # the bangs stop at the eyes
            points = [(x, y + 0.35 * i) for i, (x, y) in enumerate(points)]
        scale = 61 if to_model is px else 92
        if to_model is px:  # a short narrow step past the end of every strand
            (ax, ay), (bx, by) = points[-2], points[-1]
            points = points[:-1] + [(ax + (bx - ax) * 0.78, ay + (by - ay) * 0.78),
                                    (ax + (bx - ax) * 1.16, ay + (by - ay) * 1.16)]
            widths, depths = widths + [widths[-1]], depths + [depths[-1]]
        boxes = [box(f'lk{n}_{i}', black[(shade + i) % 3], points[i], points[i + 1], widths[i] / scale
                     * (taper(len(widths), i) if to_model is px else (1.2, 0.85, 0.55)[i] * 1.15),
                     depths[i], depths[i + 1], (9, -7, 11)[(n + i) % 3], thick) for i in range(len(widths))]
        # later boxes hang off the first, so the sway carries down the lock
        return P(f'lk{n}_0r', boxes[0].pivot, [], boxes)

    outline = [  # (points, widths, depth at each point)
        ([(660, 540), (590, 310), (540, 170), (505, 90)], [165, 125, 80], [-1.0, -1.4, -1.6, -1.6]),
        ([(610, 590), (500, 400), (450, 290)], [150, 100], [-2.4, -2.6, -2.4]),
        ([(755, 590), (745, 430), (770, 340)], [125, 70], [-0.4, -0.4, -0.2]),
        ([(560, 570), (340, 450), (215, 385), (95, 345)], [165, 115, 70], [-1.0, -1.2, -1.2, -1.0]),
        ([(520, 655), (285, 640), (75, 632)], [145, 112], [-2.2, -2.4, -2.2]),
        ([(540, 735), (320, 775), (160, 720)], [140, 75], [-1.2, -1.2, -1.0]),
        ([(540, 790), (400, 860), (300, 885)], [120, 75], [0.2, 0.4, 0.6]),
        ([(800, 620), (960, 525), (1120, 488)], [160, 112], [-1.6, -2.0, -1.8]),
        ([(820, 690), (1020, 690), (1215, 705)], [170, 130], [-0.8, -1.0, -0.8]),
        ([(830, 760), (990, 815), (1125, 880)], [180, 100], [-2.0, -2.2, -2.0]),
        ([(850, 800), (940, 900), (1060, 950)], [150, 90], [0.0, 0.2, 0.4])]
    dark = [traced(n, px, path, widths, depths, n) for n, (path, widths, depths) in enumerate(outline)]
    brow = [  # the four bangs, each arching out from the crown and stepping down to the eyes
        ([(640, 190), (545, 330), (512, 445)], [190, 140], [-3.6, -5.0, -5.2]),
        ([(880, 185), (765, 335), (708, 448), (690, 548)], [200, 140, 122], [-3.8, -5.3, -5.6, -5.5]),
        ([(1015, 180), (1012, 345), (992, 478), (975, 545)], [200, 150, 105], [-3.8, -5.4, -5.6, -5.5]),
        ([(1120, 220), (1200, 385), (1190, 490)], [160, 130], [-3.2, -4.7, -4.9])]
    dark += [traced(16 + n, close, path, widths, depths, n, 0.55) for n, (path, widths, depths) in enumerate(brow)]
    behind = [  # the same kind of boxes round the sides and back: (from, to, width, z from, z to)
        ((-1.6, 32.6), (-4.6, 37.6), 3.4, 1.4, 4.4), ((1.8, 32.6), (5.0, 36.8), 3.4, 1.6, 4.8),
        ((0.0, 32.0), (0.2, 36.0), 3.8, 2.6, 8.0), ((-3.0, 30.4), (-8.0, 31.6), 3.0, 2.4, 6.0),
        ((3.0, 30.4), (8.0, 31.2), 3.0, 2.4, 6.0), ((0.0, 29.8), (0.0, 29.0), 3.8, 3.4, 8.8),
        ((-2.2, 27.8), (-4.6, 24.6), 2.8, 3.4, 6.4), ((2.2, 27.8), (4.6, 24.6), 2.8, 3.4, 6.4)]
    for n, (start, end, width, z0, z1) in enumerate(behind):
        end = (end[0] * 0.66, 31 + (end[1] - 31) * 0.66)
        width *= 0.85
        end = (end[0], min(end[1], 33.6))
        mid = ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
        first = box(f'lk{24 + n}_0', black[n % 3], start, mid, width * 1.15, z0, (z0 + z1) / 2, 18 - n * 5, 0.75)
        last = box(f'lk{24 + n}_1', black[(n + 1) % 3], mid, end, width * 0.56, (z0 + z1) / 2, z1, n * 5 - 18, 0.75)
        dark.append(P(f'lk{24 + n}_0r', first.pivot, [], [first, last]))

    def hairline(tag, mats, teeth):
        """A backing band over the top of the brow, with uneven tapering tufts hanging off it."""
        band = C(-4.3, 30.7, -4.45, 8.6, 1.9, 0.7, mats[0][0], left=mats[0][1], right=mats[0][1])
        tufts = []
        for i, (x, low, w, lean) in enumerate(teeth):
            main, side = mats[i % 2]
            z = -4.75 - 0.12 * (i % 3)
            top = C(x - w / 2, 30.9, z - 0.35, w, 1.8, 0.7, main, left=side, right=side, bottom=side)
            tip = C(x - w * 0.28, low, z - 0.3, w * 0.56, 1.5, 0.6, main, left=side, right=side, bottom=side)
            tufts.append(P(f'{tag}_hl{i}', (x, 32.4, z), [top, tip], rot=(0, 0, lean)))
        return [band], tufts

    # the sides, seen in profile: sideburn to nape, sweeping back and down, each thinning to its tip
    temples = [  # (from, to, width, z from, z to), mirrored to both sides
        ((4.1, 31.4), (5.2, 27.8), 2.4, -1.6, -0.6), ((4.0, 32.4), (6.4, 30.6), 3.0, -0.6, 4.2),
        ((4.1, 30.8), (5.6, 27.4), 3.0, 0.6, 3.6), ((3.8, 29.4), (5.2, 25.4), 2.8, 1.8, 4.6),
        ((3.0, 28.0), (4.2, 24.4), 2.6, 3.0, 5.8),
        ((4.1, 32.2), (5.0, 28.8), 2.6, -2.8, -2.2), ((4.1, 31.6), (4.9, 26.6), 2.6, -1.4, 0.0),
        ((3.9, 29.0), (4.8, 24.8), 3.0, 0.0, 2.0)]
    n = 32
    for side in (-1, 1):
        for (x0, y0), (x1, y1), width, z0, z1 in temples:
            start, end = (side * x0, y0), (side * x1, y1)
            mid = (side * (x0 + (x1 - x0) * 0.6), y0 + (y1 - y0) * 0.6)
            zm = z0 + (z1 - z0) * 0.6
            first = box(f'lk{n}_0', black[n % 3], start, mid, width * 0.65, z0, zm, side * 8, 2.0)
            last = box(f'lk{n}_1', black[(n + 1) % 3], mid, end, width * 0.36, zm, z1, -side * 8, 2.0)
            dark.append(P(f'lk{n}_0r', first.pivot, [], [first, last]))
            n += 1

    # one strand rising up and back from the upper back of the head, tucked behind the tall point so the front view barely changes
    first = box('lk48_0', black[0], (-1.6, 33.0), (-1.4, 35.4), 2.6, 0.4, 3.9, 8, 0.85)
    last = box('lk48_1', black[1], (-1.4, 35.4), (-1.2, 36.8), 1.3, 3.9, 6.4, -8, 0.85)
    dark.append(P('lk48_0r', first.pivot, [], [first, last]))

    # powered: Super Saiyan Rose.  Big wedges swept up and back, no two the same height or width.
    rose = [(matte('f794bb'), matte('c65c89')), (matte('e8729f'), matte('ae4673')), (matte('fba9c6'), matte('d27093'))]

    def wedge(n, base, tip, width, curl=0.0, depth=0.62, shade=0, hook=0.0):
        """Four chunky blocks, each turning from the one before and much slimmer, like the black locks."""
        main, side = rose[shade]
        d = [t - b for b, t in zip(base, tip)]
        length = math.sqrt(sum(v * v for v in d))
        ux, uy, uz = (v / length for v in d)
        aim = (math.degrees(math.asin(max(-1, min(1, -uz)))), 0, math.degrees(math.atan2(ux, uy)))
        x, y, z = base
        shares, widths = (0.36, 0.3, 0.21, 0.13), (1.12, 0.78, 0.48, 0.22)
        starts = [y + length * sum(shares[:i]) for i in range(4)]
        child = []
        for i in range(3, -1, -1):
            w = width * widths[i]
            t = max(0.5, w * (depth + 0.25))
            cube = C(x - w / 2, starts[i] - 0.3, z - t / 2, w, length * shares[i] + 0.45, t, main,
                     left=side, right=side, bottom=side)
            rot = aim if i == 0 else (hook * 1.6, 0, curl * 1.3 * (1 if ux >= 0 else -1))
            child = [P(f'gd{n}_{i}', (x, starts[i], z), [cube], child, rot=rot)]
        return child[0]

    blades = [  # base, tip, width, curl, depth, shade, hook (turns the tip back upward)
        # the one tall point, with two lower ones behind it on the same centre line
        ((0.0, 32.2, -1.6), (0.0, 44.8, 3.0), 5.6, 0, 0.5, 2, 4), ((0.0, 32.0, 0.8), (0.0, 39.0, 7.6), 5.4, 0, 0.5, 0, 5),
        ((0.0, 29.6, 2.4), (0.0, 35.0, 10.4), 4.8, 0, 0.5, 1, 7),
        # pairs stepping down from it
        ((-2.4, 31.8, -1.2), (-4.6, 41.6, 0.8), 4.3, -4, 0.45, 1, 3), ((2.4, 31.8, -1.2), (4.6, 41.6, 0.8), 4.3, -4, 0.45, 0, 3),
        ((-3.0, 31.0, -0.2), (-7.2, 38.0, 3.0), 3.9, -5, 0.45, 2, 4), ((3.0, 31.0, -0.2), (7.2, 38.0, 3.0), 3.9, -5, 0.45, 1, 4),
        ((-3.2, 30.0, 1.0), (-8.2, 33.8, 5.6), 3.5, -6, 0.45, 0, 5), ((3.2, 30.0, 1.0), (8.2, 33.8, 5.6), 3.5, -6, 0.45, 2, 5),
        ((-3.4, 29.0, 0.6), (-8.0, 29.6, 3.2), 2.7, -5, 0.45, 1, 5), ((3.4, 29.0, 0.6), (8.0, 29.6, 3.2), 2.7, -5, 0.45, 0, 5),
        # front: one long loose bang and two shorter ones over the hairline
        ((0.8, 33.8, -3.4), (2.8, 28.9, -5.8), 2.8, -8, 0.4, 2, 0), ((-1.2, 33.8, -3.4), (-2.6, 30.3, -5.4), 2.2, 7, 0.4, 0, 0)]
    bright = [wedge(n, *v) for n, v in enumerate(blades)]
    core = [C(x, y, z, w, h, d, rose[0][0], left=rose[0][1], right=rose[0][1]) for x, y, z, w, h, d in (
        (-4.6, 30.8, -3.6, 9.2, 3.4, 7.8), (-4.4, 25.8, 2.0, 8.8, 5.8, 3.0),
        (-4.7, 28.8, -2.0, 1.2, 3.0, 4.4), (3.5, 28.8, -2.0, 1.2, 3.0, 4.4))]
    brow_band, tufts = hairline('gd', rose, ((-3.4, 29.3, 2.5, -16), (-1.5, 30.2, 2.3, 8), (0.5, 29.4, 2.4, -8), (2.4, 30.3, 2.2, 6), (3.8, 29.2, 2.2, 16)))
    bright_cap = cap(rose[1]) + core + brow_band
    bright += tufts
    brow_band, tufts = hairline('lk', black, ((-3.7, 29.5, 1.9, -12), (-2.4, 30.1, 1.7, 8), (-1.1, 29.6, 1.9, -6), (0.2, 30.3, 1.6, 10),
                                          (1.4, 29.7, 1.9, 5), (2.6, 30.2, 1.7, -10), (3.7, 29.4, 1.8, 12)))
    dark_cap = cap(black[1]) + brow_band
    dark += tufts

    head_p = P('head', (0, 24, 0), face, [P('hair', (0, 24, 0), dark_cap + [C(x, y, z, w, h, d, black[0][0], left=black[0][1], right=black[0][1]) for x, y, z, w, h, d in (
                (-4.2, 30.2, -3.0, 8.4, 3.0, 6.0), (-2.2, 33.0, -2.4, 4.2, 1.6, 4.4))], dark),
                                          P('godhair', (0, 24, 0), bright_cap, bright)])

    vest, dark_under = under, gi
    torso = [C(-6.3, 18, -2.9, 12.6, 6, 5.8, vest), C(-5, 14.5, -2.6, 10, 3.6, 5.2, vest),
             C(-4.2, 11.5, -2.3, 8.4, 3.2, 4.6, vest),
             # the V of the wrap vest, showing the turtleneck under it
             C(-2.8, 21.6, -3.2, 5.6, 2.5, 0.5, dark_under), C(-1.9, 19.4, -3.2, 3.8, 2.3, 0.5, dark_under),
             C(-1.0, 17.4, -3.2, 2.0, 2.1, 0.5, dark_under), C(-2.6, 23.4, -2.6, 5.2, 1.5, 5.2, dark_under),
             C(-4.9, 10.4, -3.0, 9.8, 3.0, 6.0, sash), C(-5.0, 11.6, -3.1, 10.0, 0.6, 6.2, band),
             C(0.9, 10.2, -3.9, 2.6, 2.6, 1.0, sash), C(-6.4, 23.2, -3.0, 2.6, 0.9, 6.0, band),
             C(3.8, 23.2, -3.0, 2.6, 0.9, 6.0, band),
             *[C(side * (0.9 + q * 0.55) - 0.45, 16.0 + q * 1.3, -3.45, 0.9, 1.5, 0.4, flat('96909a'))
               for side in (-1, 1) for q in range(6)], C(1.0, 5.4, -3.3, 1.8, 5.2, 0.5, sash),
             C(2.9, 6.8, -3.2, 1.6, 3.8, 0.5, sash),
             C(-5.3, 6.2, -3.1, 4.6, 4.4, 0.7, vest), C(0.7, 6.2, -3.1, 4.6, 4.4, 0.7, vest),
             C(-5.3, 6.2, 2.4, 10.6, 4.4, 0.7, vest), C(-5.5, 6.8, -2.6, 0.7, 3.8, 5.2, vest),
             C(4.8, 6.8, -2.6, 0.7, 3.8, 5.2, vest)]

    arms = []
    for side, sx in (('right', -1), ('left', 1)):
        m = (lambda x, w: x) if sx > 0 else (lambda x, w: -x - w)
        upper = [C(m(6.2, 5.4), 20, -2.9, 5.4, 4.6, 5.8, muscle, inflate=0.1),   # shoulder
                 C(m(6.8, 4.8), 16.6, -2.6, 4.8, 4.0, 5.2, muscle, inflate=0.15), # bicep
                 C(m(7.2, 4), 15.4, -2.1, 4, 1.6, 4.2, muscle),
                 C(m(6.0, 5.8), 22.6, -3.1, 5.0, 2.4, 6.2, under)]
        fore = [C(m(6.9, 4.6), 11.8, -2.3, 4.6, 4.2, 4.6, muscle), C(m(7.0, 4.4), 9.6, -2.2, 4.4, 2.8, 4.4, gi),
                C(m(7.2, 4.0), 7.2, -2.0, 4.0, 2.6, 4.0, skin_m), C(m(6.9, 4.6), 9.4, -2.3, 4.6, 1.1, 4.6, band),
                C(m(6.7, 5.0), 20.2, -2.9, 5.0, 0.7, 5.8, band)]
        arms.append(P(f'{side}_arm', (sx * 7.5, 22, 0), upper, [P(f'{side}_forearm', (sx * 9.2, 16.5, 0), fore)]))
    body = P('body', (0, 10, 0), torso, [head_p] + arms)

    out = [body]
    for side, sx in (('right', -1), ('left', 1)):
        m = (lambda x, w: x) if sx > 0 else (lambda x, w: -x - w)
        thigh = [C(m(0.1, 5.4), 4.8, -2.8, 5.4, 5.8, 5.6, gi)]
        shin = [C(m(0.0, 5.6), 4.6, -2.9, 5.6, 1.6, 5.8, gi), C(m(0.4, 4.8), 0.4, -2.4, 4.8, 4.4, 4.8, boot),
                C(m(0.3, 5.0), 4.3, -2.5, 5.0, 0.6, 5.0, boot), C(m(0.4, 4.8), 0, -3.8, 4.8, 2.0, 6.4, boot),
                C(m(0.4, 4.8), 0, -3.9, 4.8, 0.5, 6.6, band)]
        out.append(P(f'{side}_leg', (sx * 2.6, 10, 0), thigh, [P(f'{side}_shin', (sx * 2.6, 5, 0), shin)]))
    return out


# ------------------------------------------------------------------ animations
from anims import flex, hands  # noqa: E402
from anims import BIRTH, CLAWS, SOULS, CHARGE, CURL, DIVE, DRAG, EAT, LAND, MISSILE, QUAKE, SPIN, THROW, UPPERCUT  # noqa: E402
from anims import (BARRAGE, BEAM_CHARGE, GOD_IDLE, POWER, TAKEOFF, REAP, SLASH, SPHERE, SPIKE, STRIKE)  # noqa: E402
from anims import (CAST, DEATH, FLY, GRAB, HAMMER, HEADBUTT, IDLE, INTRO, LASER, LEAP, POUND, PRANK, PUNCH,  # noqa: E402
                   ROAR, STAB, DANCE, STAGGER, SUMMON, SUPLEX, SWIPE)  # choreography lives in anims.py


def R(*kf):
    return [(t, 'rot', x, y, z) for t, x, y, z in kf]


def T(*kf):
    return [(t, 'pos', x, y, z) for t, x, y, z in kf]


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
    # slouched forward like he owns the room: one forearm along the rest, the other fist under his chin,
    # head tipped down so he looks at you from under his brow
    'body': R((0, 9, 0, 0), (2, 11, 0, 0), (4, 9, 0, 0)) + T((0, 0, -2, 0), (2, 0, -1.7, 0), (4, 0, -2, 0)),
    'head': R((0, 6, 0, 0), (1.4, 8, 9, -3), (2.8, 5, -7, 2), (4, 6, 0, 0)),
    'right_arm': R((0, -48, 0, 22), (2, -50, 0, 23), (4, -48, 0, 22)),
    'right_forearm': R((0, -42, 0, 0), (2, -38, 0, 0), (4, -42, 0, 0)),
    'left_arm': R((0, -58, 14, -14), (2, -61, 15, -14), (4, -58, 14, -14)),
    'left_forearm': R((0, -96, 0, 0), (1.6, -101, 0, 0), (4, -96, 0, 0)),
    'right_leg': R((0, -88, 20, 0), (4, -88, 20, 0)) + T((0, 0, -2, 0), (4, 0, -2, 0)),
    'left_leg': R((0, -88, -20, 0), (4, -88, -20, 0)) + T((0, 0, -2, 0), (4, 0, -2, 0)),
    'right_shin': R((0, 85, 0, 0), (4, 85, 0, 0)), 'left_shin': R((0, 85, 0, 0), (4, 85, 0, 0))})

WAVE = (1.2, False, {
    'right_arm': R((0, 0, 0, 0), (0.25, 0, 0, 150), (0.45, 0, 0, 125), (0.65, 0, 0, 155), (0.85, 0, 0, 125),
                   (1.2, 0, 0, 0))})




STAGED = {'intro': INTRO, 'roar': ROAR, 'death': DEATH}


def fist(animation):
    """Finger tracks for a hand whose resting shape is a closed fist: a negative curl opens it from there."""
    length, loop, tracks = animation
    tracks = dict(tracks)

    def opened(v, full):
        return min(1.0, max(0.0, -v / full)), min(1.0, max(0.0, v / 90.0))   # (how open, how tightly clenched)
    for name, keys in list(tracks.items()):
        if not name.startswith(('finger', 'thumb')):
            continue
        out = []
        for t, kind, x, y, z in keys:
            if name == 'thumb':
                o, _ = opened(x, 25)
                out.append((t, kind, 0, 0, -4 * o))
            elif name == 'thumbb':
                o, _ = opened(x, 31)
                out.append((t, kind, 0, 0, -9 * o))
            elif name.endswith('b'):
                o, _ = opened(x, 48)
                out.append((t, kind, -6 * o, 0, 0))
            else:
                o, _ = opened(x, 42)
                out.append((t, kind, -11 * o, 0, 0))                # the whole curled finger lifts, in one piece
        tracks[name] = out
    return (length, loop, tracks)


# id -> (builder, atlas scale, animations)
MODELS = {
    'nico_cockroach': (roach, 12, {'idle': IDLE, 'summon': SUMMON, 'eat': EAT, 'throw': THROW, 'quake': QUAKE, 'uppercut': UPPERCUT,
                                  'missile': MISSILE, 'land': LAND, 'spin': SPIN, 'stagger': STAGGER, **STAGED}),
    'claude_burger': (burger, 12, {
        'idle': (1.6, True, {'head': R((0, 0, 0, 0), (0.4, 3, 6, 0), (0.8, 0, 0, 0), (1.2, 3, -6, 0), (1.6, 0, 0, 0))}),
        'pounce': (1.1, False, {'body': R((0, 0, 0, 0), (0.25, 14, 0, 0), (0.45, -34, 0, 0), (0.7, -16, 0, 0), (1.1, 0, 0, 0))
                                + T((0, 0, 0, 0), (0.25, 0, -2.5, 0), (0.45, 0, 2, 0), (0.8, 0, 0, 0))}),
        'latch': (1.0, False, {'body': R((0, -8, 0, 0), (0.15, 10, 0, 6), (0.3, -10, 0, 0), (0.45, 10, 0, -6),
                                       (0.6, -10, 0, 0), (0.75, 10, 0, 5), (1.0, -8, 0, 0))})}),
    'comedy_professor': (professor, 12, {'idle': IDLE, 'attack': PUNCH, 'cast': CAST, 'prank': PRANK, 'summon': SUMMON, **STAGED}),
    'joker': (jester, 12, {'idle': IDLE, 'attack': STAB, 'prank': PRANK, 'dance': DANCE}),
    'golden_king': (goldking, 12, {'idle': SIT, 'wave': WAVE}),
    'geek_squad': (geek, 12, {'idle': IDLE, 'attack': PUNCH, 'cast': CAST, 'fly': FLY, 'birth': BIRTH}),
    'night_stalker': (stalker, 12, {
        'idle': flex(IDLE, 4, 2), 'attack': hands(SWIPE, (0, 0), (0.2, -38), (0.34, -46), (0.44, 62), (0.7, 48), (0.9, 0)),
        'slash': hands(CLAWS, (0, 0), (0.4, -48), (0.6, 66), (0.85, -48), (1.1, 66), (1.35, 44), (1.7, 0)),
        'souls': hands(SOULS, (0, 0), (0.6, -30), (1.0, 34), (1.4, -34), (1.9, 36), (2.4, -36), (2.9, 40), (3.4, -40),
                       (4.0, 46), (4.6, -50), (5.0, 74), (5.4, 60), (6.0, 0)),
        'stagger': hands(STAGGER, (0, 0), (0.1, -55), (0.45, 30), (1.0, 18), (1.5, 0)),
        'emerge': EMERGE, 'slam': hands(HAMMER, (0, 0), (0.45, -40), (0.8, -50), (0.95, 70), (1.35, 50), (1.6, 0)),
        'cast': hands(CAST, (0, 0), (0.3, 55), (0.55, -45), (0.78, -55), (1.05, -30), (1.4, 0)),
        'prank': PRANK, **STAGED}),
    'chill_pup': (pup, 12, {'idle': (2.4, True, {'head': R((0, 0, 0, 0), (0.6, 6, 0, 7), (1.2, 0, 0, 0), (1.8, 6, 0, -7), (2.4, 0, 0, 0)),
                                             'tail': R((0, 0, -25, 0), (0.3, 0, 25, 0), (0.6, 0, -25, 0), (0.9, 0, 25, 0), (1.2, 0, -25, 0), (2.4, 0, -25, 0))})}),
    'bong_walker': (bong, 12, {'idle': (3.0, True, {'body': T((0, 0, 0, 0), (1.5, 0, -1, 0), (3, 0, 0, 0)),
                                                  'head': R((0, 0, 0, 0), (1, 4, 0, 6), (2, -3, 0, -6), (3, 0, 0, 0))})}),
    'murphyquest': (murphy, 12, {
        'idle': fist(flex(IDLE, 4, 0)), 'attack': fist(hands(PUNCH, (0, 0), (0.12, -28), (0.25, 82), (0.55, 88), (0.8, 0))),
        'uppercut': fist(hands(UPPERCUT, (0, 20), (0.55, 86), (0.7, 88), (0.95, -36), (1.3, 0))),
        'dive': fist(hands(DIVE, (0, 10), (0.3, -40), (0.55, 84), (0.65, 90), (1.15, 40), (1.7, 0))),
        'charge': fist(hands(CHARGE, (0, 0), (0.45, 70), (0.7, -34), (1.4, -44), (2.1, -48), (2.3, 78))),
        'drag': fist(hands(DRAG, (0, 62), (0.25, 70), (0.6, 58), (1.0, 72), (1.4, 60), (1.8, -40), (2.2, 0))),
        'fly': fist(hands(FLY, (0, 24), (0.2, 34), (0.4, 24), lag=0.0)),
        'laser': fist(hands(LASER, (0, 0), (0.35, 75), (0.6, 80), (0.7, -38), (2.3, -30), (2.6, 0))),
        'stagger': fist(hands(STAGGER, (0, 0), (0.1, -45), (0.45, 34), (1.0, 16), (1.5, 0))), **STAGED}),
    'jagg': (jagg, 12, {'idle': IDLE, 'attack': PUNCH, 'uppercut': UPPERCUT, 'dive': DIVE, 'charge': CHARGE, 'drag': DRAG,
                       'throw': THROW, 'cast': CAST, 'curl': CURL, 'stagger': STAGGER,
                       'fly': FLY, 'laser': LASER, 'summon': SUMMON, **STAGED}),
    'crashout': (crashout, 12, {'idle': IDLE, 'attack': POUND}),
    'high_roller': (highroller, 12, {'idle': SIT, 'wave': WAVE}),
    'fuse_fiend': (fuse_fiend, 12, {
        'idle': (1.2, True, {'head': R((0, 0, 0, 0), (0.3, 0, 0, 5), (0.6, 0, 0, 0), (0.9, 0, 0, -5), (1.2, 0, 0, 0))}),
        'fuse': (1.6, False, {'head': R((0, 0, 0, 0), (0.3, -8, 0, 6), (0.5, -10, 0, -8), (0.7, -12, 0, 9), (0.85, -12, 0, -10),
                                       (1.0, -14, 0, 11), (1.1, -14, 0, -12), (1.2, -16, 0, 12), (1.3, -16, 0, -12),
                                       (1.45, -24, 0, 0)) + T((0, 0, 0, 0), (1.0, 0, 1, 0), (1.45, 0, 3.5, 0)),
                              'right_arm': R((0, 0, 0, 0), (0.4, -20, 0, 70), (1.45, -160, 0, 30)),
                              'left_arm': R((0, 0, 0, 0), (0.4, -20, 0, -70), (1.45, -160, 0, -30))})}),
    'jack_black': (jack_black, 12, {'idle': GOD_IDLE, 'summon': SUMMON,
        'downed': (4.0, False, {'body': R((0, 0, 0, 0), (0.2, -40, 0, 8), (0.45, 56, 0, 0), (3.2, 52, 0, 0), (3.6, 20, 0, 0), (4.0, 0, 0, 0))
                                + T((0, 0, 0, 0), (0.45, 0, -5, 0), (3.2, 0, -5, 0), (4.0, 0, 0, 0)),
                                'head': R((0, 0, 0, 0), (0.45, 24, 0, 0), (1.2, 18, 14, 0), (1.9, 22, -14, 0), (2.6, 18, 10, 0), (3.4, -10, 0, 0), (4.0, 0, 0, 0)),
                                'right_arm': R((0, 0, 0, 0), (0.45, -50, 0, 14), (3.2, -46, 0, 14), (4.0, 0, 0, 0)),
                                'left_arm': R((0, 0, 0, 0), (0.45, -30, 0, -34), (3.2, -34, 0, -30), (4.0, 0, 0, 0)),
                                'right_leg': R((0, 0, 0, 0), (0.45, -70, 0, 6), (3.2, -70, 0, 6), (4.0, 0, 0, 0)),
                                'right_shin': R((0, 0, 0, 0), (0.45, 100, 0, 0), (3.2, 100, 0, 0), (4.0, 0, 0, 0)),
                                'left_leg': R((0, 0, 0, 0), (0.45, 20, 0, -6), (3.2, 20, 0, -6), (4.0, 0, 0, 0)),
                                'left_shin': R((0, 0, 0, 0), (0.45, 90, 0, 0), (3.2, 90, 0, 0), (4.0, 0, 0, 0))}), 'attack': STRIKE, 'powerup': POWER, 'takeoff': TAKEOFF, 'beam': BEAM_CHARGE,
                                    'barrage': BARRAGE, 'sphere': SPHERE, 'slash': SLASH, 'reap': REAP, 'spikes': SPIKE, 'stagger': STAGGER,
                                    **STAGED}),
    'roachling': (roachling, 6, {}),
}
