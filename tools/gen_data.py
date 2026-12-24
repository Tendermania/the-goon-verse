"""Writes every non-Java resource: textures, models, lang, loot, recipes, tags, worldgen, sounds."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gen_models import build, render, iter_parts  # noqa: E402
from models import MODELS  # noqa: E402

ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, 'src/main/resources')
A = os.path.join(RES, 'assets/nicoverse')
D = os.path.join(RES, 'data/nicoverse')
MC = os.path.join(RES, 'data/minecraft')
rng = np.random.default_rng(7)


def path(*p):
    full = os.path.join(*p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    return full


def dump(p, obj):
    with open(path(p), 'w') as f:
        json.dump(obj, f, indent=1)


def n(x):
    return 'nicoverse:' + x


# ================================================================ pixel art
def hexc(h, a=255):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (a,)


def speckle(base, var, size=16):
    a = np.zeros((size, size, 4), np.float32)
    a[..., :3] = hexc(base)[:3]
    a[..., :3] += (rng.random((size, size, 1)) - 0.5) * var
    a[..., 3] = 255
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')


def ore(gem, stone='7d7d7d'):
    im = speckle(stone, 34)
    d = ImageDraw.Draw(im)
    for x, y in ((3, 3), (10, 2), (7, 8), (2, 11), (11, 11)):
        d.polygon([(x, y + 1), (x + 1, y), (x + 3, y + 1), (x + 2, y + 3), (x, y + 2)], fill=hexc(gem))
        d.point((x + 1, y + 1), fill=(255, 255, 255, 255))
        d.point((x + 2, y + 3), fill=(40, 40, 40, 255))
    return im


def circuit():
    im = speckle('13402c', 22)
    d = ImageDraw.Draw(im)
    for line in ([(0, 3), (5, 3), (8, 6), (15, 6)], [(3, 15), (3, 10), (6, 7)], [(10, 0), (10, 3), (13, 6)],
                 [(8, 15), (8, 11), (15, 11)]):
        d.line(line, fill=hexc('39d98a'))
    for p in ((5, 3), (6, 7), (10, 3), (8, 11), (13, 13)):
        d.rectangle([p[0] - 1, p[1] - 1, p[0], p[1]], fill=hexc('ffd34d'))
    return im


def flower(petal, core, stem='2f7a35'):
    im = Image.new('RGBA', (16, 16))
    d = ImageDraw.Draw(im)
    d.line([(7, 15), (7, 8), (8, 6)], fill=hexc(stem))
    d.line([(7, 12), (4, 10)], fill=hexc(stem))
    d.line([(8, 13), (11, 11)], fill=hexc(stem))
    for dx, dy in ((0, -3), (3, 0), (0, 3), (-3, 0), (2, -2), (-2, -2)):
        d.ellipse([6 + dx, 3 + dy, 9 + dx, 6 + dy], fill=hexc(petal))
    d.rectangle([7, 4, 8, 5], fill=hexc(core))
    return im


def block_textures():
    T = {}
    T['circuit_turf'] = circuit()
    soil = speckle('2c1e3a', 30)
    d = ImageDraw.Draw(soil)
    for _ in range(9):
        x, y = rng.integers(1, 14, 2)
        d.line([(x, y), (x + 2, y + 1)], fill=hexc('5c3a7a'))
    T['nightmare_soil'] = soil
    gym = speckle('33343a', 16)
    d = ImageDraw.Draw(gym)
    for _ in range(14):
        d.point(tuple(int(v) for v in rng.integers(0, 16, 2)), fill=hexc('c0392b'))
    d.line([(0, 0), (15, 0)], fill=hexc('44454c'))
    T['gym_turf'] = gym
    T['pixel_ore'] = ore('3ae07a')
    T['rgb_ore'] = ore('ff48c8')
    T['dreamstone_ore'] = ore('9a7bff', '4a4458')
    T['titan_ore'] = ore('ff4a30', '3c3c42')
    neon = speckle('d63cf0', 20)
    d = ImageDraw.Draw(neon)
    d.rectangle([0, 0, 15, 15], outline=hexc('3a1050'))
    d.rectangle([3, 3, 12, 12], outline=hexc('ffd8ff'))
    T['neon_block'] = neon
    cr = speckle('28c8d8', 60)
    d = ImageDraw.Draw(cr)
    for x in (1, 6, 11):
        d.polygon([(x, 15), (x + 2, 2), (x + 4, 15)], outline=hexc('e8ffff'))
    T['rgb_crystal'] = cr
    arc = speckle('17171f', 10)
    d = ImageDraw.Draw(arc)
    d.rectangle([2, 2, 13, 9], fill=hexc('0a2a50'), outline=hexc('7a7a8a'))
    for x, y, c in ((4, 4, 'ffe040'), (9, 6, 'ff5050'), (6, 7, '50ff70'), (11, 4, '50c0ff')):
        d.rectangle([x, y, x + 1, y + 1], fill=hexc(c))
    d.ellipse([3, 11, 6, 14], fill=hexc('e02828'))
    d.point([(9, 12), (11, 13), (13, 12)], fill=hexc('ffe040'))
    T['arcade_cabinet'] = arc
    can = speckle('101018', 12)
    d = ImageDraw.Draw(can)
    d.polygon([(10, 1), (4, 9), (8, 9), (6, 15), (13, 6), (9, 6)], fill=hexc('7cff30'))
    d.line([(0, 0), (15, 0)], fill=hexc('c0c4cc'))
    T['energy_can'] = can
    tub = speckle('e8e4dc', 10)
    d = ImageDraw.Draw(tub)
    d.rectangle([0, 0, 15, 3], fill=hexc('222228'))
    d.rectangle([0, 6, 15, 12], fill=hexc('c0392b'))
    d.line([(4, 9), (11, 9)], fill=hexc('ffffff'), width=2)
    d.rectangle([3, 7, 4, 11], fill=hexc('ffffff'))
    d.rectangle([11, 7, 12, 11], fill=hexc('ffffff'))
    T['protein_tub'] = tub
    T['glitch_bloom'] = flower('3af0ff', 'ff30c0', '39d98a')
    T['moonpetal'] = flower('cdb8ff', 'fff0a0', '4a3a6a')
    T['void_white'] = speckle('f2f2f6', 6)
    T['void_black'] = speckle('08080c', 6)
    bed = speckle('8a8478', 22)
    d = ImageDraw.Draw(bed)
    for x, y, r in ((4, 5, 3), (11, 10, 2), (12, 3, 1)):
        d.ellipse([x - r, y - r, x + r, y + r], fill=hexc('6a5a3a'))
    d.line([(0, 8), (15, 8)], fill=hexc('5a5448'))
    T['hotel_bed'] = bed
    for k, v in T.items():
        v.save(path(A, 'textures/block', k + '.png'))


CROSS = {'glitch_bloom', 'moonpetal'}
PROPS = {'energy_can': (6, 9), 'protein_tub': (10, 12), 'hotel_bed': (16, 9)}


def block_models():
    names = ['circuit_turf', 'nightmare_soil', 'gym_turf', 'pixel_ore', 'rgb_ore', 'dreamstone_ore', 'titan_ore',
             'neon_block', 'rgb_crystal', 'arcade_cabinet', 'energy_can', 'protein_tub', 'glitch_bloom', 'moonpetal',
             'void_white', 'void_black', 'hotel_bed']
    for b in names:
        tex = n('block/' + b)
        if b in CROSS:
            model = {'parent': 'minecraft:block/cross', 'render_type': 'minecraft:cutout', 'textures': {'cross': tex}}
        elif b in PROPS:
            w, h = PROPS[b]
            lo, hi = (16 - w) / 2, 16 - (16 - w) / 2
            faces = {f: {'texture': '#all'} for f in ('north', 'south', 'east', 'west', 'up', 'down')}
            model = {'parent': 'minecraft:block/block', 'textures': {'all': tex, 'particle': tex},
                     'elements': [{'from': [lo, 0, lo], 'to': [hi, h, hi], 'faces': faces}]}
        else:
            model = {'parent': 'minecraft:block/cube_all', 'textures': {'all': tex}}
        dump(os.path.join(A, 'models/block', b + '.json'), model)
        dump(os.path.join(A, 'blockstates', b + '.json'), {'variants': {'': {'model': tex}}})
        item = {'parent': 'minecraft:item/generated', 'textures': {'layer0': tex}} if b in CROSS else {'parent': tex}
        dump(os.path.join(A, 'models/item', b + '.json'), item)


# 16x16 item art: (polygons / lines in a tiny drawing language)
def canvas():
    return Image.new('RGBA', (16, 16))


def outline(im):
    a = np.array(im)
    solid = a[..., 3] > 0
    edge = np.zeros_like(solid)
    edge[1:] |= solid[:-1]
    edge[:-1] |= solid[1:]
    edge[:, 1:] |= solid[:, :-1]
    edge[:, :-1] |= solid[:, 1:]
    a[edge & ~solid] = (24, 18, 28, 255)
    return Image.fromarray(a, 'RGBA')


def sword(blade, hi, grip='5a3418', guard='caa23a', length=13):
    im = canvas()
    d = ImageDraw.Draw(im)
    d.line([(5, 10), (length, 15 - length)], fill=hexc(blade), width=3)
    d.line([(6, 9), (length, 15 - length)], fill=hexc(hi))
    d.line([(3, 8), (7, 12)], fill=hexc(guard), width=2)
    d.line([(1, 14), (4, 11)], fill=hexc(grip), width=2)
    return outline(im)


def pickaxe(head, hi):
    im = canvas()
    d = ImageDraw.Draw(im)
    d.line([(2, 14), (11, 5)], fill=hexc('6a4422'), width=2)
    d.line([(4, 2), (8, 2), (12, 4), (13, 7), (14, 11)], fill=hexc(head), width=2)
    d.line([(5, 2), (8, 2), (12, 4)], fill=hexc(hi))
    return outline(im)


def gem(c, hi):
    im = canvas()
    d = ImageDraw.Draw(im)
    d.polygon([(8, 2), (13, 7), (9, 14), (3, 9), (4, 5)], fill=hexc(c))
    d.polygon([(8, 3), (10, 7), (5, 8), (5, 5)], fill=hexc(hi))
    return outline(im)


def bottle(liquid, cap):
    im = canvas()
    d = ImageDraw.Draw(im)
    d.rectangle([5, 4, 10, 14], fill=hexc(liquid))
    d.rectangle([6, 2, 9, 3], fill=hexc(cap))
    d.rectangle([5, 8, 10, 10], fill=hexc('f0f0f0'))
    d.line([(6, 5), (6, 13)], fill=(255, 255, 255, 150))
    return outline(im)


def armor_icon(piece, c, hi, trim):
    im = canvas()
    d = ImageDraw.Draw(im)
    if piece == 'helmet':
        d.pieslice([2, 3, 13, 15], 180, 360, fill=hexc(c))
        d.rectangle([2, 8, 4, 12], fill=hexc(c))
        d.rectangle([11, 8, 13, 12], fill=hexc(c))
        d.line([(3, 8), (12, 8)], fill=hexc(trim))
    elif piece == 'chestplate':
        d.polygon([(2, 3), (6, 2), (7, 5), (9, 5), (10, 2), (13, 3), (14, 7), (12, 7), (12, 14), (4, 14), (4, 7), (2, 7)],
                  fill=hexc(c))
        d.line([(8, 6), (8, 13)], fill=hexc(trim))
    elif piece == 'leggings':
        d.polygon([(4, 2), (12, 2), (13, 14), (9, 14), (8, 7), (7, 14), (3, 14)], fill=hexc(c))
        d.line([(4, 3), (12, 3)], fill=hexc(trim))
    else:
        d.polygon([(2, 6), (6, 6), (6, 13), (1, 13), (1, 11), (2, 10)], fill=hexc(c))
        d.polygon([(9, 6), (13, 6), (13, 10), (14, 11), (14, 13), (9, 13)], fill=hexc(c))
        d.line([(2, 7), (6, 7)], fill=hexc(trim))
        d.line([(9, 7), (13, 7)], fill=hexc(trim))
    d.point([(5, 6), (6, 5)], fill=hexc(hi))
    return outline(im)


ARMOR = {'pixel': ('1f9a62', '8affc0', 'ff48c8'), 'dreamweave': ('4a3a8a', 'b8a8ff', 'e8d890'),
         'titan': ('4a4c54', 'a8acb8', 'e0402c'), 'regalia': ('a41c14', 'ff7060', 'd8d4cc')}


def item_textures():
    T = {
        'pixel_shard': gem('2ec46a', 'a8ffc8'), 'rgb_dust': gem('e040b0', '60e8ff'),
        'dream_shard': gem('7a5ae0', 'd8c8ff'), 'titan_chunk': gem('5a5c66', 'ff6a50'),
        'energy_drink': bottle('7cff30', '202028'), 'protein_shake': bottle('c8905a', 'c0392b'),
        'chill_tonic': bottle('50c8d8', '8a50e0'),
        'pixel_sword': sword('2ec46a', 'b0ffd0', guard='ff48c8'), 'dream_blade': sword('7a5ae0', 'e0d0ff', guard='e8d890'),
        'joker_dagger': sword('b8c0cc', 'ffffff', grip='147d78', guard='d86018', length=11),
        'antenna_blade': sword('7a3c1a', 'e8a060', grip='35170d', guard='c99060', length=14),
        'pixel_pickaxe': pickaxe('2ec46a', 'b0ffd0'), 'dream_pickaxe': pickaxe('7a5ae0', 'e0d0ff'),
        'titan_pickaxe': pickaxe('5a5c66', 'ff6a50'),
    }
    for k, fill, draw in [
        ('roach_chitin', '7a3c1a', lambda d, c: (d.pieslice([2, 2, 14, 18], 190, 350, fill=c), d.line([(8, 3), (8, 10)], fill=hexc('35170d')))),
        ('burger_bits', 'b8651f', lambda d, c: (d.rectangle([2, 4, 6, 7], fill=c), d.rectangle([8, 8, 13, 11], fill=hexc('4a2414')),
                                                d.rectangle([4, 11, 7, 13], fill=hexc('5a9a2a')), d.rectangle([10, 3, 12, 5], fill=hexc('f2a81d')))),
        ('titan_hammer', '5a5c66', lambda d, c: (d.line([(2, 14), (10, 6)], fill=hexc('2a1a10'), width=2),
                                                 d.polygon([(7, 2), (10, 0), (15, 6), (12, 9)], fill=c),
                                                 d.line([(9, 2), (13, 7)], fill=hexc('e0402c')))),
        ('punchline_staff', 'd8a832', lambda d, c: (d.line([(2, 14), (11, 5)], fill=hexc('3a2012'), width=2),
                                                    d.ellipse([8, 1, 14, 7], outline=c, width=2), d.point((11, 4), fill=hexc('ffffff')))),
        ('nightmare_claw', 'c8d0d8', lambda d, c: (d.rectangle([2, 10, 7, 14], fill=hexc('5a4628')),
                                                   [d.line([(3 + i, 10 - i), (9 + i * 2, 1 + i)], fill=c) for i in range(4)])),
        ('lucid_charm', 'e8d890', lambda d, c: (d.ellipse([3, 4, 12, 13], outline=c, width=2), d.line([(8, 0), (8, 4)], fill=c),
                                                d.ellipse([6, 7, 9, 10], fill=hexc('7a5ae0')))),
        ('stalker_effigy', '2a1840', lambda d, c: (d.ellipse([5, 1, 10, 6], fill=c), d.polygon([(4, 7), (11, 7), (12, 14), (3, 14)], fill=c),
                                                   d.line([(4, 10), (11, 10)], fill=hexc('b8ac8c')), d.point([(6, 3), (9, 3)], fill=hexc('ff3040')))),
        ('murphy_gauntlet', '6a5a44', lambda d, c: (d.rectangle([3, 7, 11, 14], fill=c), d.rectangle([3, 3, 12, 8], fill=c),
                                                    [d.line([(x, 3), (x, 6)], fill=hexc('3a2e20')) for x in (5, 7, 9)],
                                                    d.ellipse([5, 9, 8, 12], fill=hexc('48a0ff')))),
        ('geek_beacon', '171425', lambda d, c: (d.rectangle([3, 6, 12, 13], fill=c), d.rectangle([5, 8, 10, 11], fill=hexc('8a3cf0')),
                                                d.line([(8, 6), (8, 2)], fill=hexc('c8ccd8')), d.ellipse([6, 0, 9, 3], fill=hexc('48a0ff')))),
    ]:
        im = canvas()
        draw(ImageDraw.Draw(im), hexc(fill))
        T[k] = outline(im)
    for mat, (c, hi, trim) in ARMOR.items():
        for piece in ('helmet', 'chestplate', 'leggings', 'boots'):
            T[f'{mat}_{piece}'] = armor_icon(piece, c, hi, trim)
    handheld = ('sword', 'pickaxe', 'blade', 'dagger', 'hammer', 'staff', 'claw')
    for k, v in T.items():
        v.save(path(A, 'textures/item', k + '.png'))
        parent = 'minecraft:item/handheld' if k.endswith(handheld) else 'minecraft:item/generated'
        dump(os.path.join(A, 'models/item', k + '.json'), {'parent': parent, 'textures': {'layer0': n('item/' + k)}})
    for mob in MODELS:
        dump(os.path.join(A, 'models/item', mob + '_spawn_egg.json'), {'parent': 'minecraft:item/template_spawn_egg'})


def armor_layers():
    """Worn armor: the standard 64x32 humanoid armor layout."""
    def box(d, u, v, w, h, dp, c, hi, trim, band=True):
        for x, y, fw, fh in ((u + dp, v, w, dp), (u + dp + w, v, w, dp), (u, v + dp, dp, h), (u + dp, v + dp, w, h),
                             (u + dp + w, v + dp, dp, h), (u + 2 * dp + w, v + dp, w, h)):
            d.rectangle([x, y, x + fw - 1, y + fh - 1], fill=hexc(c))
            d.line([(x, y), (x + fw - 1, y)], fill=hexc(hi))
            if band and fh > 4:
                d.line([(x, y + fh - 2), (x + fw - 1, y + fh - 2)], fill=hexc(trim))

    for mat, (c, hi, trim) in ARMOR.items():
        one = Image.new('RGBA', (64, 32))
        d = ImageDraw.Draw(one)
        box(d, 0, 0, 8, 8, 8, c, hi, trim, band=False)
        d.rectangle([9, 11, 14, 15], fill=(0, 0, 0, 0))  # open face
        d.line([(8, 9), (15, 9)], fill=hexc(trim))
        box(d, 16, 16, 8, 12, 4, c, hi, trim)
        box(d, 40, 16, 4, 12, 4, c, hi, trim)
        box(d, 0, 16, 4, 12, 4, c, hi, trim)
        d.rectangle([0, 20, 15, 25], fill=(0, 0, 0, 0))  # boots only cover the shins
        if mat == 'regalia':
            d.rectangle([20, 20, 27, 24], fill=hexc('d8d4cc'))
            d.line([(25, 21), (25, 23), (23, 23)], fill=hexc('b01c14'))
            d.rectangle([16, 20, 39, 21], fill=hexc('c8bca8'))
        else:
            d.rectangle([22, 22, 25, 25], fill=hexc(trim))
        one.save(path(A, f'textures/models/armor/{mat}_layer_1.png'))
        two = Image.new('RGBA', (64, 32))
        d = ImageDraw.Draw(two)
        box(d, 16, 16, 8, 12, 4, c, hi, trim)
        d.rectangle([16, 20, 39, 26], fill=(0, 0, 0, 0))
        box(d, 0, 16, 4, 12, 4, c, hi, trim)
        two.save(path(A, f'textures/models/armor/{mat}_layer_2.png'))


def overlays():
    def splat(colors, count, name):
        im = Image.new('RGBA', (256, 256))
        d = ImageDraw.Draw(im)
        for _ in range(count):
            # keep a small hole in the middle so the fight stays just readable
            while True:
                x, y = rng.integers(-10, 266, 2)
                if (x - 128) ** 2 + (y - 128) ** 2 > 42 ** 2:
                    break
            r = int(rng.integers(5, 30))
            c = hexc(colors[rng.integers(len(colors))], 245)
            pts = [(x + np.cos(a) * r * rng.uniform(0.6, 1.3), y + np.sin(a) * r * rng.uniform(0.6, 1.3))
                   for a in np.linspace(0, 6.28, 11)]
            d.polygon(pts, fill=c)
            for _ in range(3):
                dx, dy = rng.integers(-40, 40, 2)
                d.ellipse([x + dx, y + dy, x + dx + 5, y + dy + 5], fill=c)
            d.line([(x, y), (x, y + r + int(rng.integers(4, 30)))], fill=c, width=4)
        im.save(path(A, 'textures/gui', name + '.png'))

    splat(['b8651f', '4a2414', '6a3418', '5a9a2a', 'f2a81d', 'c2271c'], 75, 'splat_burger')
    splat(['fff4e0', 'ffe8c8', 'f8dca8', 'ffffff'], 60, 'splat_pie')

    # The jumpscare is the in-game model's head, lit from below with burning eyes.
    parts, _, tw, th, tex, _ = build('night_stalker')
    head = next(p for p in iter_parts(parts) if p.name == 'head')
    head.children = []
    im = np.asarray(render([head], tex, None, tw, th, 0, size=(256, 256)), np.float32)
    mask = (np.abs(im - np.array([58, 62, 74])).sum(axis=2) > 3)[..., None]
    grad = np.linspace(0.35, 1.25, 256)[:, None, None]
    im = np.where(mask, im * grad * np.array([1.05, 0.8, 0.85]), 0)
    out = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8))
    ys, xs = np.nonzero(mask[..., 0])
    w, h, x0, y0 = xs.max() - xs.min(), ys.max() - ys.min(), xs.min(), ys.min()
    glow = Image.new('RGB', (256, 256))
    d = ImageDraw.Draw(glow)
    for fx in (0.36, 0.64):
        d.ellipse([x0 + w * fx - 7, y0 + h * 0.50 - 5, x0 + w * fx + 7, y0 + h * 0.50 + 5], fill=(255, 40, 30))
    soft = glow.filter(ImageFilter.GaussianBlur(9))
    total = np.asarray(out, np.float32) + np.asarray(soft, np.float32) * 1.6 + np.asarray(glow, np.float32)
    Image.fromarray(np.clip(total, 0, 255).astype(np.uint8)).save(path(A, 'textures/gui/jumpscare.png'))


def sounds():
    rate = 44100
    t = np.linspace(0, 1.1, int(rate * 1.1), endpoint=False)
    noise = rng.uniform(-1, 1, len(t))
    f = 900 + 700 * np.exp(-t * 3) + 90 * np.sin(2 * np.pi * 31 * t)
    phase = 2 * np.pi * np.cumsum(f) / rate
    screech = np.sign(np.sin(phase)) * 0.35 + np.sin(phase * 1.49) * 0.3 + noise * 0.35
    boom = np.sin(2 * np.pi * 52 * t) * np.exp(-t * 4) * 0.9
    env = np.minimum(1, t * 80) * np.exp(-np.maximum(0, t - 0.55) * 6)
    wav = np.tanh((screech * env + boom) * 1.6) * 0.85
    with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp:
        name = tmp.name
    with wave.open(name, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes((wav * 32767).astype(np.int16).tobytes())
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', name, '-c:a', 'libvorbis', '-q:a', '4',
                    path(A, 'sounds/jumpscare.ogg')], check=True)
    os.unlink(name)
    dump(os.path.join(A, 'sounds.json'), {'jumpscare': {'subtitle': 'subtitles.nicoverse.jumpscare',
                                                        'sounds': ['nicoverse:jumpscare']}})


# ================================================================ language
NAMES = {'nico_cockroach': 'Nico Cockroach', 'claude_burger': 'Claude Burger', 'comedy_professor': 'Comedy Professor',
         'joker': 'Joker', 'golden_king': 'The Golden King', 'geek_squad': 'Geek Squad',
         'night_stalker': 'The Night Stalker', 'chill_pup': 'Chill Pup', 'bong_walker': 'ChatGPT Bong',
         'murphyquest': 'MurphyQuest', 'jagg': 'Jagg', 'crashout': 'Crash Out', 'high_roller': 'The High Roller',
         'roachling': 'Roachling', 'slider': 'Slider'}
ITEM_NAMES = {'pixel_shard': 'Pixel Shard', 'rgb_dust': 'RGB Dust', 'dream_shard': 'Dream Shard',
              'titan_chunk': 'Titan Chunk', 'roach_chitin': 'Roach Chitin', 'burger_bits': 'Burger Bits',
              'energy_drink': 'Energy Drink', 'protein_shake': 'Protein Shake', 'chill_tonic': 'Chill Tonic',
              'pixel_sword': 'Pixel Sword', 'pixel_pickaxe': 'Pixel Pickaxe', 'dream_blade': 'Dream Blade',
              'dream_pickaxe': 'Dream Pickaxe', 'titan_hammer': 'Titan Hammer', 'titan_pickaxe': 'Titan Pickaxe',
              'antenna_blade': 'Antenna Blade', 'punchline_staff': 'Punchline Staff', 'joker_dagger': "Joker's Dagger",
              'nightmare_claw': 'Nightmare Claw', 'lucid_charm': 'Lucid Charm', 'stalker_effigy': 'Stalker Effigy',
              'murphy_gauntlet': "MurphyQuest's Gauntlet", 'geek_beacon': 'Geek Beacon'}


def lang():
    L = {'itemGroup.nicoverse': 'The Goon Verse', 'effect.nicoverse.stunned': 'Stunned',
         'subtitles.nicoverse.jumpscare': 'Something screeches'}
    for k, v in NAMES.items():
        L['entity.nicoverse.' + k] = v
        L[f'item.nicoverse.{k}_spawn_egg'] = v + ' Spawn Egg'
    for k, v in ITEM_NAMES.items():
        L['item.nicoverse.' + k] = v
    pieces = {'pixel': 'Pixel', 'dreamweave': 'Dreamweave', 'titan': 'Titan'}
    for k, v in pieces.items():
        for p in ('helmet', 'chestplate', 'leggings', 'boots'):
            L[f'item.nicoverse.{k}_{p}'] = f'{v} {p.title()}'
    for p, v in (('helmet', "Jagg's Crown"), ('chestplate', "Jagg's Mantle"), ('leggings', "Jagg's Robe"),
                 ('boots', "Jagg's Boots")):
        L['item.nicoverse.regalia_' + p] = v
    for b in ('circuit_turf', 'nightmare_soil', 'gym_turf', 'pixel_ore', 'rgb_ore', 'dreamstone_ore', 'titan_ore',
              'neon_block', 'rgb_crystal', 'arcade_cabinet', 'energy_can', 'protein_tub', 'glitch_bloom', 'moonpetal',
              'void_white', 'void_black', 'hotel_bed'):
        L['block.nicoverse.' + b] = b.replace('_', ' ').title().replace('Rgb', 'RGB')
    L['block.nicoverse.hotel_bed'] = 'Stained Mattress'
    L.update({
        'item.nicoverse.antenna_blade.tip': 'Right-click: fire an eye beam',
        'item.nicoverse.punchline_staff.tip': 'Right-click: drop lightning on your target',
        'item.nicoverse.nightmare_claw.tip': 'Right-click: blink forward',
        'item.nicoverse.murphy_gauntlet.tip': 'Right-click: hurl a target. Sneak + right-click: ground slam',
        'item.nicoverse.geek_beacon.tip': 'Right-click: recall or restore your Geek Squad',
        'nicoverse.professor.lecture': 'Comedy Professor: "Class, say hello to my teaching assistants."',
        'nicoverse.professor.joke0': 'Comedy Professor: "Pie chart!"',
        'nicoverse.professor.joke1': 'Comedy Professor: "Watch your step. Actually, don\'t."',
        'nicoverse.professor.joke2': 'Comedy Professor: "Detention. The high kind."',
        'nicoverse.professor.joke3': 'Comedy Professor: "POP QUIZ!"',
        'nicoverse.stalker.no_sleep': 'He will not let you sleep.',
        'nicoverse.stalker.day': 'The mattress is cold. Come back at night.',
        'nicoverse.stalker.peaceful': 'The dream is empty. A Stalker Effigy would call him back.',
        'nicoverse.stalker.resummoned': 'The effigy twitches. He is awake again...',
        'nicoverse.stalker.victory': 'The Night Stalker is gone. You can sleep now.',
        'nicoverse.stalker.stashed': 'Your belongings are waiting in a chest beside the bed.',
        'nicoverse.geek.tamed': 'Geek Squad joined you! Right-click: stay/follow. Sneak+click: change build plan. Click with blocks: build.',
        'nicoverse.geek.stay': 'Geek Squad: staying put', 'nicoverse.geek.follow': 'Geek Squad: following',
        'nicoverse.geek.plan.wall': 'Build plan: Wall (7x4)', 'nicoverse.geek.plan.bridge': 'Build plan: Bridge (3x20)',
        'nicoverse.geek.plan.shelter': 'Build plan: Shelter (7x7)', 'nicoverse.geek.plan.tower': 'Build plan: Pillar (16)',
    })
    for k, v in (('nico', 'Nico Biome'), ('murphy', 'Murphy Biome'), ('murphy_grove', 'Murphy Plains'),
                 ('gym', 'Gym Biome'), ('negative_space', 'Negative Space')):
        L['biome.nicoverse.' + k] = v
    dump(os.path.join(A, 'lang/en_us.json'), L)


# ================================================================ loot, recipes, tags
def count(lo, hi):
    return {'function': 'minecraft:set_count', 'count': {'type': 'minecraft:uniform', 'min': lo, 'max': hi}}


def entry(item, lo=1, hi=1, weight=1):
    e = {'type': 'minecraft:item', 'name': item, 'weight': weight}
    if hi > 1:
        e['functions'] = [count(lo, hi)]
    return e


def pool(entries, rolls=1, chance=None):
    p = {'rolls': rolls, 'entries': entries}
    if chance:
        p['conditions'] = [{'condition': 'minecraft:random_chance', 'chance': chance}]
    return p


def loot():
    ent = {
        'nico_cockroach': [pool([entry(n('antenna_blade'))]), pool([entry(n('roach_chitin'), 16, 28)]),
                           pool([entry(n('pixel_shard'), 24, 40)])],
        'comedy_professor': [pool([entry(n('punchline_staff'))]), pool([entry(n('rgb_dust'), 20, 32)]),
                             pool([entry('minecraft:totem_of_undying')])],
        'murphyquest': [pool([entry(n('murphy_gauntlet'))]), pool([entry(n('geek_beacon'))]),
                        pool([entry(n('dream_shard'), 16, 32)]), pool([entry('minecraft:netherite_ingot', 2, 4)])],
        'jagg': [pool([entry(n('regalia_' + p))]) for p in ('helmet', 'chestplate', 'leggings', 'boots')]
        + [pool([entry(n('titan_chunk'), 24, 40)]), pool([entry('minecraft:nether_star')])],
        'claude_burger': [pool([entry(n('burger_bits'), 1, 3)]), pool([entry(n('pixel_shard'))], chance=0.3)],
        'joker': [pool([entry(n('pixel_shard'), 1, 3)]), pool([entry(n('joker_dagger'))], chance=0.05)],
        'crashout': [pool([entry(n('titan_chunk'), 1, 2)], chance=0.4), pool([entry('minecraft:rotten_flesh', 1, 3)])],
        'chill_pup': [pool([entry(n('dream_shard'), 1, 2)], chance=0.6), pool([entry('minecraft:glow_berries', 1, 3)])],
        'bong_walker': [pool([entry(n('chill_tonic'), 1, 2)]), pool([entry('minecraft:glass_bottle', 1, 2)])],
        'roachling': [pool([entry(n('roach_chitin'), 1, 2)])],
        'slider': [pool([entry(n('burger_bits'), 1, 2)])],
    }
    for name, pools in ent.items():
        dump(os.path.join(D, 'loot_tables/entities', name + '.json'), {'type': 'minecraft:entity', 'pools': pools})

    def chest(name, pools):
        dump(os.path.join(D, 'loot_tables/chests', name + '.json'), {'type': 'minecraft:chest', 'pools': pools})

    def chestpool(items, lo=3, hi=6):
        return pool([entry(*i) for i in items], rolls={'type': 'minecraft:uniform', 'min': lo, 'max': hi})

    chest('reddit_head', [chestpool([(n('pixel_shard'), 2, 8, 6), (n('rgb_dust'), 2, 6, 4), (n('energy_drink'), 1, 3, 3),
                                     ('minecraft:diamond', 1, 2, 1), ('minecraft:golden_apple', 1, 1, 1)])])
    chest('clown_head', [chestpool([(n('rgb_dust'), 2, 8, 5), (n('pixel_shard'), 2, 6, 4), ('minecraft:cake', 1, 1, 2),
                                    ('minecraft:firework_rocket', 3, 8, 2), ('minecraft:enchanted_book', 1, 1, 1)])])
    chest('bling_palace', [chestpool([('minecraft:gold_ingot', 3, 10, 6), ('minecraft:emerald', 2, 8, 4),
                                      ('minecraft:diamond', 1, 3, 2), ('minecraft:golden_apple', 1, 2, 2),
                                      (n('pixel_shard'), 4, 10, 3)], 5, 8)])
    chest('hotel', [chestpool([(n('dream_shard'), 1, 5, 4), ('minecraft:bread', 1, 4, 4), ('minecraft:lantern', 1, 2, 2),
                               ('minecraft:iron_ingot', 2, 6, 3), (n('chill_tonic'), 1, 2, 2), ('minecraft:clock', 1, 1, 1)])])
    chest('colosseum', [pool([entry('minecraft:tnt', 8, 16)]), pool([entry('minecraft:flint_and_steel')]),
                        chestpool([(n('dream_shard'), 2, 8, 3), ('minecraft:golden_apple', 1, 3, 3),
                                   ('minecraft:arrow', 8, 24, 2), ('minecraft:iron_ingot', 4, 10, 3)])])
    chest('gym_castle', [chestpool([(n('titan_chunk'), 1, 4, 5), (n('protein_shake'), 1, 3, 4), ('minecraft:iron_block', 1, 2, 2),
                                    ('minecraft:diamond', 1, 3, 2), ('minecraft:enchanted_golden_apple', 1, 1, 1)])])

    drops = {'pixel_ore': 'pixel_shard', 'rgb_ore': 'rgb_dust', 'dreamstone_ore': 'dream_shard', 'titan_ore': 'titan_chunk'}
    silk = {'condition': 'minecraft:match_tool', 'predicate': {'enchantments': [
        {'enchantment': 'minecraft:silk_touch', 'levels': {'min': 1}}]}}
    for block, item in drops.items():
        dump(os.path.join(D, 'loot_tables/blocks', block + '.json'), {'type': 'minecraft:block', 'pools': [pool([{
            'type': 'minecraft:alternatives', 'children': [
                {'type': 'minecraft:item', 'name': n(block), 'conditions': [silk]},
                {'type': 'minecraft:item', 'name': n(item), 'functions': [
                    {'function': 'minecraft:apply_bonus', 'enchantment': 'minecraft:fortune', 'formula': 'minecraft:ore_drops'},
                    {'function': 'minecraft:explosion_decay'}]}]}])]})
    self_drop = ['circuit_turf', 'nightmare_soil', 'gym_turf', 'neon_block', 'rgb_crystal', 'arcade_cabinet',
                 'glitch_bloom', 'moonpetal']
    for b in self_drop + ['energy_can', 'protein_tub']:
        item = {'energy_can': 'energy_drink', 'protein_tub': 'protein_shake'}.get(b, b)
        dump(os.path.join(D, 'loot_tables/blocks', b + '.json'),
             {'type': 'minecraft:block', 'pools': [pool([entry(n(item))])]})


def recipes():
    def shaped(name, pattern, key, result=None, amount=1):
        dump(os.path.join(D, 'recipes', name + '.json'), {
            'type': 'minecraft:crafting_shaped', 'pattern': pattern,
            'key': {k: {'item': v} for k, v in key.items()},
            'result': {'item': result or n(name), 'count': amount}})

    shapes = {'helmet': ['XXX', 'X X'], 'chestplate': ['X X', 'XXX', 'XXX'], 'leggings': ['XXX', 'X X', 'X X'],
              'boots': ['X X', 'X X']}
    for mat, ingot in (('pixel', 'pixel_shard'), ('dreamweave', 'dream_shard'), ('titan', 'titan_chunk')):
        for piece, pattern in shapes.items():
            shaped(f'{mat}_{piece}', pattern, {'X': n(ingot)})
    stick = 'minecraft:stick'
    for tool, ingot in (('pixel', 'pixel_shard'), ('dream', 'dream_shard'), ('titan', 'titan_chunk')):
        shaped(tool + '_pickaxe', ['XXX', ' S ', ' S '], {'X': n(ingot), 'S': stick})
    shaped('pixel_sword', ['X', 'X', 'S'], {'X': n('pixel_shard'), 'S': stick})
    shaped('dream_blade', ['X', 'X', 'S'], {'X': n('dream_shard'), 'S': stick})
    shaped('titan_hammer', ['XXX', 'XSX', ' S '], {'X': n('titan_chunk'), 'S': stick})
    shaped('stalker_effigy', [' D ', 'WDW', ' D '], {'D': n('dream_shard'), 'W': 'minecraft:black_wool'})
    shaped('neon_block', ['RR', 'RR'], {'R': n('rgb_dust')})


def tags():
    def tag(p, values):
        dump(p, {'replace': False, 'values': values})

    ores = [n(o) for o in ('pixel_ore', 'rgb_ore', 'dreamstone_ore', 'titan_ore')]
    turf = [n(t) for t in ('circuit_turf', 'nightmare_soil', 'gym_turf')]
    tag(os.path.join(MC, 'tags/blocks/dirt.json'), turf)
    tag(os.path.join(MC, 'tags/blocks/mineable/shovel.json'), turf)
    tag(os.path.join(MC, 'tags/blocks/mineable/pickaxe.json'),
        ores + [n('neon_block'), n('rgb_crystal'), n('arcade_cabinet')])
    tag(os.path.join(MC, 'tags/blocks/needs_stone_tool.json'), [n('pixel_ore'), n('rgb_ore')])
    tag(os.path.join(MC, 'tags/blocks/needs_iron_tool.json'), [n('dreamstone_ore')])
    tag(os.path.join(MC, 'tags/blocks/needs_diamond_tool.json'), [n('titan_ore')])
    where = {'reddit_head': ['nico'], 'clown_head': ['nico'], 'bling_palace': ['nico'], 'hotel': ['murphy'],
             'colosseum': ['murphy', 'murphy_grove'], 'gym_castle': ['gym']}
    for k, v in where.items():
        tag(os.path.join(D, 'tags/worldgen/biome/has_structure', k + '.json'), [n(b) for b in v])
    tag(os.path.join(MC, 'tags/worldgen/biome/is_overworld.json'), [n(b) for b in ('nico', 'murphy', 'murphy_grove', 'gym')])


# ================================================================ worldgen
def worldgen():
    W = os.path.join(D, 'worldgen')

    def configured(name, type_, config):
        dump(os.path.join(W, 'configured_feature', name + '.json'), {'type': type_, 'config': config})

    def placed(name, placement, feature=None):
        dump(os.path.join(W, 'placed_feature', name + '.json'), {'feature': n(feature or name), 'placement': placement})

    square = {'type': 'minecraft:in_square'}
    biome_filter = {'type': 'minecraft:biome'}

    def times(c):
        return {'type': 'minecraft:count', 'count': c}

    def rarity(c):
        return {'type': 'minecraft:rarity_filter', 'chance': c}

    for g in ('nico', 'murphy', 'gym'):
        configured('ground_' + g, n('decor'), {'kind': 'ground_' + g})
        placed('ground_' + g, [])
    for kind, place in (('data_tree', [rarity(2), square]), ('rgb_cluster', [rarity(3), square]),
                        ('arcade', [rarity(14), square]), ('dead_tree', [times(3), square]),
                        ('headstone', [rarity(3), square]), ('weights', [rarity(4), square])):
        configured(kind, n('decor'), {'kind': kind})
        placed(kind, place + [biome_filter])

    for name, block, tries, every in (('glitch_bloom', 'glitch_bloom', 32, 2), ('moonpetal', 'moonpetal', 24, 2),
                                      ('energy_can', 'energy_can', 4, 8), ('protein_tub', 'protein_tub', 3, 6)):
        configured(name, 'minecraft:random_patch', {'tries': tries, 'xz_spread': 6, 'y_spread': 2, 'feature': {
            'feature': {'type': 'minecraft:simple_block', 'config': {'to_place': {
                'type': 'minecraft:simple_state_provider', 'state': {'Name': n(block)}}}},
            'placement': [{'type': 'minecraft:block_predicate_filter', 'predicate': {
                'type': 'minecraft:all_of', 'predicates': [
                    {'type': 'minecraft:matching_blocks', 'blocks': 'minecraft:air'},
                    {'type': 'minecraft:solid', 'offset': [0, -1, 0]}]}}]}})
        placed(name, [rarity(every), square, {'type': 'minecraft:heightmap', 'heightmap': 'WORLD_SURFACE_WG'}, biome_filter])

    for ore_name, size, veins, lo, hi in (('pixel_ore', 8, 16, -32, 72), ('rgb_ore', 6, 10, -48, 56),
                                          ('dreamstone_ore', 6, 9, -48, 48), ('titan_ore', 4, 7, -60, 32)):
        configured(ore_name, 'minecraft:ore', {'size': size, 'discard_chance_on_air_exposure': 0.0, 'targets': [
            {'target': {'predicate_type': 'minecraft:tag_match', 'tag': 'minecraft:' + t},
             'state': {'Name': n(ore_name)}} for t in ('stone_ore_replaceables', 'deepslate_ore_replaceables')]})
        placed(ore_name, [times(veins), square, {'type': 'minecraft:height_range', 'height': {
            'type': 'minecraft:trapezoid', 'min_inclusive': {'absolute': lo}, 'max_inclusive': {'absolute': hi}}}, biome_filter])

    vanilla_ores = ['minecraft:ore_' + o for o in (
        'dirt', 'gravel', 'granite_upper', 'granite_lower', 'diorite_upper', 'diorite_lower', 'andesite_upper',
        'andesite_lower', 'tuff', 'coal_upper', 'coal_lower', 'iron_upper', 'iron_middle', 'iron_small', 'gold',
        'gold_lower', 'redstone', 'redstone_lower', 'diamond', 'diamond_large', 'diamond_buried', 'lapis',
        'lapis_buried', 'copper')]

    def spawner(mob, weight, lo, hi):
        return {'type': mob if ':' in mob else n(mob), 'weight': weight, 'minCount': lo, 'maxCount': hi}

    base_monsters = [spawner('minecraft:spider', 30, 1, 2), spawner('minecraft:zombie', 40, 1, 3),
                     spawner('minecraft:skeleton', 30, 1, 2)]

    def make(name, colors, monsters, creatures, ground, ores, veg, particle=None, temp=0.7, rain=True):
        effects = {'sky_color': colors[0], 'fog_color': colors[1], 'water_color': colors[2],
                   'water_fog_color': colors[3], 'grass_color': colors[4], 'foliage_color': colors[5],
                   'mood_sound': {'sound': 'minecraft:ambient.cave', 'tick_delay': 6000, 'block_search_extent': 8, 'offset': 2.0}}
        if particle:
            effects['particle'] = {'options': {'type': particle[0]}, 'probability': particle[1]}
        features = [[] for _ in range(11)]
        if ground:
            features[1] = [n('ground_' + ground)]
        features[6] = vanilla_ores + [n(o) for o in ores]
        features[9] = veg
        dump(os.path.join(W, 'biome', name + '.json'), {
            'has_precipitation': rain, 'temperature': temp, 'downfall': 0.5, 'creature_spawn_probability': 0.25,
            'effects': effects, 'spawners': {'monster': monsters, 'creature': creatures}, 'spawn_costs': {},
            'carvers': {'air': ['minecraft:cave', 'minecraft:cave_extra_underground', 'minecraft:canyon']},
            'features': features})

    make('nico', (0x2a1660, 0x8a5ae0, 0x20e0d0, 0x102040, 0x30d080, 0x30d0c0),
         [spawner('claude_burger', 45, 1, 3), spawner('joker', 35, 1, 2), spawner('minecraft:zombie', 15, 1, 2)],
         [spawner('roachling', 10, 2, 4), spawner('slider', 10, 2, 4)], 'nico', ['pixel_ore', 'rgb_ore'],
         [n('data_tree'), n('rgb_cluster'), n('arcade'), n('glitch_bloom'), n('energy_can')], ('minecraft:end_rod', 0.0006))
    make('murphy', (0x1a1030, 0x241a38, 0x2a2050, 0x0a0618, 0x4a3a62, 0x3a2a52),
         base_monsters + [spawner('minecraft:enderman', 6, 1, 1)], [], 'murphy', ['dreamstone_ore'],
         [n('dead_tree'), n('headstone'), n('moonpetal')], ('minecraft:ash', 0.02), rain=False)
    make('murphy_grove', (0x8ab8ff, 0xd8e0ff, 0x4a90e0, 0x102a50, 0x86c25a, 0x6ab04a), [],
         [spawner('chill_pup', 10, 1, 3), spawner('bong_walker', 8, 1, 2), spawner('minecraft:rabbit', 4, 2, 3)],
         None, ['dreamstone_ore'], ['minecraft:trees_plains', 'minecraft:flower_plains', 'minecraft:patch_grass_plain',
                                    n('moonpetal')])
    make('gym', (0xd86050, 0xe8b0a0, 0x3060a0, 0x101830, 0x7a7a60, 0x8a6a50),
         [spawner('crashout', 50, 1, 3), spawner('minecraft:zombie', 20, 1, 2)], [], 'gym', ['titan_ore'],
         [n('weights'), n('protein_tub')], None, temp=1.2, rain=False)
    make('negative_space', (0, 0, 0, 0, 0, 0), [], [], None, [], [], ('minecraft:white_ash', 0.03), rain=False)

    for kind in ('reddit_head', 'clown_head', 'bling_palace', 'hotel', 'colosseum', 'gym_castle'):
        dump(os.path.join(W, 'structure', kind + '.json'), {
            'type': n('landmark'), 'kind': kind, 'biomes': f'#nicoverse:has_structure/{kind}',
            'step': 'surface_structures', 'spawn_overrides': {}, 'terrain_adaptation': 'beard_thin'})
    for name, members, spacing, separation, salt in (
            ('nico_landmarks', [('reddit_head', 3), ('clown_head', 3), ('bling_palace', 2)], 11, 7, 81726354),
            ('murphy_landmarks', [('hotel', 1), ('colosseum', 1)], 12, 7, 19283746),
            ('gym_landmarks', [('gym_castle', 1)], 9, 5, 56473829)):
        dump(os.path.join(W, 'structure_set', name + '.json'), {
            'structures': [{'structure': n(m), 'weight': w} for m, w in members],
            'placement': {'type': 'minecraft:random_spread', 'spacing': spacing, 'separation': separation, 'salt': salt}})

    dump(os.path.join(D, 'dimension_type/dreamscape.json'), {
        'ultrawarm': False, 'natural': False, 'coordinate_scale': 1.0, 'has_skylight': False, 'has_ceiling': False,
        'ambient_light': 0.6, 'fixed_time': 18000, 'piglin_safe': True, 'bed_works': False, 'respawn_anchor_works': False,
        'has_raids': False, 'min_y': 0, 'height': 256, 'logical_height': 256, 'infiniburn': '#minecraft:infiniburn_overworld',
        'effects': 'minecraft:the_end', 'monster_spawn_light_level': 0, 'monster_spawn_block_light_limit': 0})
    dump(os.path.join(D, 'dimension/dreamscape.json'), {
        'type': n('dreamscape'), 'generator': {'type': 'minecraft:flat', 'settings': {
            'layers': [], 'biome': n('negative_space'), 'lakes': False, 'features': False, 'structure_overrides': []}}})


def advancements():
    def adv(name, icon, title, desc, parent=None, criteria=None, frame='task'):
        obj = {'display': {'icon': {'item': icon}, 'title': title, 'description': desc, 'frame': frame},
               'criteria': criteria or {'got': {'trigger': 'minecraft:inventory_changed',
                                                'conditions': {'items': [{'items': [icon]}]}}}}
        if parent:
            obj['parent'] = n(parent)
        else:
            obj['display']['background'] = 'nicoverse:textures/block/circuit_turf.png'
        dump(os.path.join(D, 'advancements', name + '.json'), obj)

    adv('root', n('pixel_shard'), 'The Goon Verse', 'Find your first Pixel Shard')
    adv('cockroach', n('antenna_blade'), 'Pest Control', 'Defeat Nico Cockroach', 'root', frame='challenge')
    adv('professor', n('punchline_staff'), 'Class Dismissed', 'Defeat the Comedy Professor', 'root', frame='challenge')
    adv('stalker', n('lucid_charm'), 'Sweet Dreams', 'Defeat the Night Stalker', 'root', frame='challenge')
    adv('murphy', n('murphy_gauntlet'), 'Quest Complete', 'Defeat MurphyQuest', 'stalker', frame='challenge')
    adv('jagg', n('regalia_chestplate'), 'New King', 'Take the clothes of Jagg', 'murphy', frame='challenge')


def main():
    for sub in ('blockstates', 'models', 'textures/block', 'textures/item', 'textures/models', 'textures/gui'):
        shutil.rmtree(os.path.join(A, sub), ignore_errors=True)
    shutil.rmtree(os.path.join(RES, 'data'), ignore_errors=True)
    block_textures()
    block_models()
    item_textures()
    armor_layers()
    overlays()
    sounds()
    lang()
    loot()
    recipes()
    tags()
    worldgen()
    advancements()
    print('data ok')


if __name__ == '__main__':
    main()
