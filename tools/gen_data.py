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
import armor  # noqa: E402
import blocks  # noqa: E402
import pixelart  # noqa: E402
import weapons  # noqa: E402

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


def block_textures():
    for k, v in blocks.textures().items():
        v.save(path(A, 'textures/block', k + '.png'))


CROSS = {'glitch_bloom', 'moonpetal'}
PROPS = {'energy_can': (6, 9), 'protein_tub': (10, 12), 'hotel_bed': (16, 9)}


def block_models():
    names = ['confetti_turf', 'decay_grass', 'fools_gold', 'circuit_turf', 'nightmare_soil', 'gym_turf', 'pixel_ore', 'rgb_ore', 'dreamstone_ore', 'titan_ore',
             'neon_block', 'rgb_crystal', 'arcade_cabinet', 'energy_can', 'protein_tub', 'glitch_bloom', 'moonpetal',
             'void_white', 'void_black', 'hotel_bed', 'roach_scale_block', 'data_trunk', 'data_leaves']
    for b in names:
        tex = n('block/' + b)
        if b == 'data_trunk':
            model = {'parent': 'minecraft:block/cube_column', 'textures': {'side': tex, 'end': tex + '_end'}}
        elif b == 'data_leaves':
            model = {'parent': 'minecraft:block/cube_all', 'render_type': 'minecraft:cutout_mipped', 'textures': {'all': tex}}
        elif b in CROSS:
            model = {'parent': 'minecraft:block/cross', 'render_type': 'minecraft:cutout', 'textures': {'cross': tex}}
        elif b in PROPS:
            w, h = PROPS[b]
            lo, hi = (16 - w) / 2, 16 - (16 - w) / 2
            faces = {f: {'texture': '#all', 'uv': [0, 0, w, h]} for f in ('north', 'south', 'east', 'west')}
            faces.update({f: {'texture': '#top', 'uv': [lo, lo, hi, hi]} for f in ('up', 'down')})
            model = {'parent': 'minecraft:block/block', 'textures': {'all': tex, 'top': tex + '_top', 'particle': tex},
                     'elements': [{'from': [lo, 0, lo], 'to': [hi, h, hi], 'faces': faces}]}
        elif b in ('circuit_turf', 'nightmare_soil', 'gym_turf', 'confetti_turf', 'decay_grass'):
            model = {'parent': 'minecraft:block/cube_bottom_top', 'textures': {
                'top': tex, 'side': tex + '_side', 'bottom': tex + '_bottom'}}
        else:
            model = {'parent': 'minecraft:block/cube_all', 'textures': {'all': tex}}
        dump(os.path.join(A, 'models/block', b + '.json'), model)
        states = {'axis=y': {'model': tex}, 'axis=x': {'model': tex, 'x': 90, 'y': 90}, 'axis=z': {'model': tex, 'x': 90}} \
            if b == 'data_trunk' else {'': {'model': tex}}
        mixed = {'nightmare_soil': blocks.NIGHTMARE_VARIANTS, 'circuit_turf': blocks.CIRCUIT_VARIANTS}.get(b)
        if mixed:  # the game picks one of several tops for each block, so the ground doesn't repeat
            picks = []
            for v, weight in mixed:
                if v != b:
                    dump(os.path.join(A, 'models/block', v + '.json'), {'parent': 'minecraft:block/cube_bottom_top', 'textures': {
                        'top': n('block/' + v), 'side': tex + '_side', 'bottom': tex + '_bottom'}})
                picks += [{'model': n('block/' + v), 'y': turn, 'weight': weight} for turn in (0, 90, 180, 270)]
            states = {'': picks}
        dump(os.path.join(A, 'blockstates', b + '.json'), {'variants': states})
        item = {'parent': 'minecraft:item/generated', 'textures': {'layer0': tex}} if b in CROSS \
            else {'parent': n('block/' + b)}
        dump(os.path.join(A, 'models/item', b + '.json'), item)


def item_textures():
    for k, v in pixelart.icons().items():
        v.save(path(A, 'textures/item', k + '.png'))
        dump(os.path.join(A, 'models/item', k + '.json'), {'parent': 'minecraft:item/generated',
                                                          'textures': {'layer0': n('item/' + k)}})
    for k, v in pixelart.flowers().items():  # over the block painter's finer ones
        v.save(path(A, 'textures/block', k + '.png'))
    for name in weapons.WEAPONS:
        weapons.write(weapons.build(name), name, A)
    for mob in MODELS:
        dump(os.path.join(A, 'models/item', mob + '_spawn_egg.json'), {'parent': 'minecraft:item/template_spawn_egg'})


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
NAMES = {'nico_cockroach': 'Giga Nico Roach', 'claude_burger': 'Claude Burger', 'comedy_professor': 'Comedy Professor',
         'joker': 'Joker', 'golden_king': 'The Golden King', 'geek_squad': 'Geek Squad',
         'night_stalker': 'The Murphy Stalker', 'chill_pup': 'Chill Pup', 'bong_walker': 'ChatGPT Bong',
         'murphyquest': 'MurphyQuest', 'jagg': 'Jagg', 'crashout': 'Crash Out', 'fuse_fiend': 'Fuse Fiend', 'high_roller': 'The High Roller',
         'roachling': 'Nico Roach', 'jack_black': 'Jack Black'}
ITEM_NAMES = {'pixel_shard': 'Pixel Shard', 'rgb_dust': 'RGB Dust', 'dream_shard': 'Dream Shard',
              'titan_chunk': 'Titan Chunk', 'roach_chitin': 'Roach Chitin', 'roach_scale': 'Roach Scale', 'burger_bits': 'Burger Bits',
              'energy_drink': 'Energy Drink', 'protein_shake': 'Protein Shake', 'chill_tonic': 'Chill Tonic',
              'pixel_sword': 'Pixel Sword', 'pixel_pickaxe': 'Pixel Pickaxe', 'dream_blade': 'Dream Blade',
              'dream_pickaxe': 'Dream Pickaxe', 'titan_hammer': 'Titan Hammer', 'titan_pickaxe': 'Titan Pickaxe',
              'antenna_blade': 'Antenna Blade', 'punchline_staff': 'Punchline Staff', 'joker_dagger': "Joker's Dagger",
              'nightmare_claw': 'Nightmare Claw', 'lucid_charm': 'Lucid Charm', 'stalker_effigy': 'Stalker Effigy',
              'murphy_gauntlet': "MurphyQuest's Gauntlet", 'geek_beacon': 'Geek Beacon',
              'energy_scythe': 'Rose Energy Scythe', 'roach_core': 'Roach Core', 'tenure_diploma': 'Tenure Diploma',
              'shadow_thread': 'Shadow Thread', 'quest_core': 'Quest Core'}

TRINKETS = {
    'glitch_die': ('Glitch Die', 'Right-click: roll a random boost (one face is a dud)'),
    'loot_magnet': ('RGB Magnet', 'Carried: pulls nearby items. Sneak to pause'),
    'warp_router': ('Warp Router', 'Sneak + right-click: save a spot. Right-click: warp back'),
    'grave_bell': ('Grave Bell', 'Right-click: every monster within 32 blocks glows'),
    'pocket_watch': ('Stopped Watch', 'Right-click: rewind five seconds of position and health'),
    'dreamcatcher': ('Dreamcatcher', 'Carried: no darkness, blindness, nausea or phantoms'),
    'cloud_jar': ('Cloud in a Jar', 'Carried: no fall damage'),
    'bubble_wand': ('Bubble Wand', 'Right-click: float whatever you are looking at'),
    'lucky_clover': ('Lucky Clover', 'Carried: Luck, and ores sometimes drop twice'),
    'jump_rope': ('Jump Rope', 'Right-click: dash'),
    'sweatband': ('Sweatband', 'Carried: Haste'),
    'coach_whistle': ('Coach Whistle', 'Right-click: rally players, shove monsters back')}


def lang():
    L = {'itemGroup.nicoverse': 'The Goon Verse', 'effect.nicoverse.stunned': 'Stunned',
         'effect.nicoverse.grappled': 'Grappled', 'nicoverse.burger.latched': 'A burger has you! Hit it off before it bites!',
         'subtitles.nicoverse.jumpscare': 'Something screeches'}
    for k, v in NAMES.items():
        L['entity.nicoverse.' + k] = v
        L[f'item.nicoverse.{k}_spawn_egg'] = v + ' Spawn Egg'
    for k, v in ITEM_NAMES.items():
        L['item.nicoverse.' + k] = v
    for k, v in (('pixel', ("Roach Antennae Helm", 'Roach Carapace', 'Roach Greaves', 'Roach Stompers')),
                 ('tweed', ("Professor's Mortarboard", "Professor's Tweed Jacket", "Professor's Slacks",
                            "Professor's Loafers")),
                 ('dreamweave', ("Stalker's Beanie", "Stalker's Sweater", "Stalker's Trousers", "Stalker's Boots")),
                 ('titan', ('Quest Visor', 'Quest Chestplate', 'Quest Greaves', 'Quest Boots'))):
        for p, label in zip(('helmet', 'chestplate', 'leggings', 'boots'), v):
            L[f'item.nicoverse.{k}_{p}'] = label
    for k, (name, tip) in TRINKETS.items():
        L['item.nicoverse.' + k] = name
        L[f'item.nicoverse.{k}.tip'] = tip
    for i, text in enumerate(('Speed!', 'Strength!', 'Resistance!', 'Haste!', 'Extra hearts!', 'Glitched: up you go!')):
        L[f'nicoverse.glitch.{i}'] = 'Glitch Die: ' + text
    for p, v in (('helmet', "Jagg's Crown"), ('chestplate', "Jagg's Mantle"), ('leggings', "Jagg's Robe"),
                 ('boots', "Jagg's Boots")):
        L['item.nicoverse.regalia_' + p] = v
    for b in ('confetti_turf', 'decay_grass', 'fools_gold', 'circuit_turf', 'nightmare_soil', 'gym_turf', 'pixel_ore', 'rgb_ore', 'dreamstone_ore', 'titan_ore',
              'neon_block', 'rgb_crystal', 'arcade_cabinet', 'energy_can', 'protein_tub', 'glitch_bloom', 'moonpetal',
              'void_white', 'void_black', 'hotel_bed', 'roach_scale_block', 'data_trunk', 'data_leaves'):
        L['block.nicoverse.' + b] = b.replace('_', ' ').title().replace('Rgb', 'RGB')
    L['block.nicoverse.hotel_bed'] = 'Stained Mattress'
    L.update({
        'entity.nicoverse.ki_bolt': 'Ki Blast', 'entity.nicoverse.energy_spike': 'Energy Spike',
        'nicoverse.geek.menu': 'Geek Squad: Build Menu',
        'nicoverse.geek.stored': 'Geek Squad took %s x %s',
        'nicoverse.geek.nothing': 'Nothing to build: give him blocks first, or pick an import file',
        'nicoverse.geek.missing': 'Not enough: %s more %s needed',
        'nicoverse.geek.ran_out': 'Geek Squad ran out of blocks',
        'nicoverse.geek.type.wall': 'Build: Wall',
        'nicoverse.geek.type.floor': 'Build: Floor',
        'nicoverse.geek.type.bridge': 'Build: Bridge',
        'nicoverse.geek.type.shelter': 'Build: Shelter',
        'nicoverse.geek.type.tower': 'Build: Tower',
        'nicoverse.geek.type.stairs': 'Build: Stairs',
        'nicoverse.geek.type.import': 'Build: Imported file',
        'nicoverse.geek.side.front': 'Where: In front of me',
        'nicoverse.geek.side.behind': 'Where: Behind me',
        'nicoverse.geek.side.left': 'Where: To my left',
        'nicoverse.geek.side.right': 'Where: To my right',
        'nicoverse.geek.distance': 'Distance',
        'nicoverse.geek.width': 'Width',
        'nicoverse.geek.height': 'Height',
        'nicoverse.geek.length': 'Length',
        'nicoverse.geek.pick_file': 'Choose a file',
        'nicoverse.geek.no_blocks': 'Give him blocks first',
        'nicoverse.geek.preview': 'Preview',
        'nicoverse.geek.build': 'Build now',
        'nicoverse.geek.stop_build': 'Stop',
        'nicoverse.geek.take': 'Take blocks',
        'nicoverse.geek.staying': 'Staying',
        'nicoverse.geek.following': 'Following',
        'nicoverse.geek.needs': 'Blocks needed (has/needs)',
        'nicoverse.geek.needs_free': 'Blocks needed (free in creative)',
        'nicoverse.geek.left': '%s blocks to go',
        'nicoverse.geek.help': 'Right-click him with blocks to stock him. Shift-click +/- for steps of 5.',
        'nicoverse.geek.help_import': 'Put structure .nbt files in config/nicoverse/builds, or use /goon copy <name> <from> <to>.',
        'nicoverse.jack.charging': '%s is charging: hit him hard to interrupt!',
        'nicoverse.router.saved': 'Warp point saved', 'nicoverse.router.none': 'No warp point in this dimension',
        'item.nicoverse.energy_scythe.tip': 'Right-click: crescent slash. Sneak + right-click: Rift Reap',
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
        'nicoverse.stalker.victory': 'The Murphy Stalker is gone. You can sleep now.',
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
                           pool([entry(n('pixel_shard'), 6, 9)]), pool([entry(n('roach_core'), 4, 5)])],
        'comedy_professor': [pool([entry(n('punchline_staff'))]), pool([entry(n('rgb_dust'), 6, 9)]),
                             pool([entry(n('tenure_diploma'), 4, 5)]),
                             pool([entry('minecraft:totem_of_undying')])],
        'murphyquest': [pool([entry(n('murphy_gauntlet'))]), pool([entry(n('geek_beacon'))]),
                        pool([entry(n('dream_shard'), 5, 8)]), pool([entry(n('quest_core'), 4, 5)]), pool([entry('minecraft:netherite_ingot', 2, 4)])],
        'jagg': [pool([entry(n('regalia_' + p))]) for p in ('helmet', 'chestplate', 'leggings', 'boots')]
        + [pool([entry(n('titan_chunk'), 6, 9)]), pool([entry('minecraft:nether_star')])],
        'jack_black': [pool([entry(n('energy_scythe'))]), pool([entry('minecraft:nether_star')]),
                       pool([entry('minecraft:diamond', 6, 10)]), pool([entry(n('dream_shard'), 5, 8)])],
        'claude_burger': [pool([entry(n('burger_bits'), 1, 3)]), pool([entry(n('pixel_shard'))], chance=0.04)],
        'joker': [pool([entry(n('pixel_shard'))], chance=0.1), pool([entry(n('joker_dagger'))], chance=0.05),
                  pool([entry(n('glitch_die'))], chance=0.03)],
        'fuse_fiend': [pool([entry('minecraft:gunpowder', 1, 3)])],
        'crashout': [pool([entry(n('titan_chunk'))], chance=0.06), pool([entry('minecraft:rotten_flesh', 1, 3)]),
                     pool([entry(n('sweatband'))], chance=0.04)],
        'chill_pup': [pool([entry(n('dream_shard'))], chance=0.08), pool([entry('minecraft:glow_berries', 1, 3)]),
                      pool([entry(n('lucky_clover'))], chance=0.08)],
        'bong_walker': [pool([entry(n('chill_tonic'), 1, 2)]), pool([entry('minecraft:glass_bottle', 1, 2)])],
        'roachling': [pool([entry(n('roach_scale'), 1, 3)]), pool([entry(n('roach_chitin'))], chance=0.25)],
    }
    for name, pools in ent.items():
        dump(os.path.join(D, 'loot_tables/entities', name + '.json'), {'type': 'minecraft:entity', 'pools': pools})

    def chest(name, pools):
        dump(os.path.join(D, 'loot_tables/chests', name + '.json'), {'type': 'minecraft:chest', 'pools': pools})

    def chestpool(items, lo=3, hi=6):
        return pool([entry(*i) for i in items], rolls={'type': 'minecraft:uniform', 'min': lo, 'max': hi})

    chest('reddit_head', [chestpool([(n('pixel_shard'), 1, 2, 2), (n('rgb_dust'), 1, 2, 1), (n('energy_drink'), 1, 3, 3),
                                     ('minecraft:diamond', 1, 2, 1), ('minecraft:golden_apple', 1, 1, 1)])])
    chest('clown_head', [chestpool([(n('rgb_dust'), 1, 2, 2), (n('pixel_shard'), 1, 2, 1), ('minecraft:cake', 1, 1, 2),
                                    ('minecraft:firework_rocket', 3, 8, 2), ('minecraft:enchanted_book', 1, 1, 1)])])
    chest('bling_palace', [chestpool([('minecraft:gold_ingot', 3, 10, 6), ('minecraft:emerald', 2, 8, 4),
                                      ('minecraft:diamond', 1, 3, 2), ('minecraft:golden_apple', 1, 2, 2),
                                      (n('pixel_shard'), 1, 2, 1)], 5, 8)])
    chest('hotel', [chestpool([(n('dream_shard'), 1, 1, 1), ('minecraft:bread', 1, 4, 4), ('minecraft:lantern', 1, 2, 2),
                               ('minecraft:iron_ingot', 2, 6, 3), (n('chill_tonic'), 1, 2, 2), ('minecraft:clock', 1, 1, 1)])])
    chest('colosseum', [pool([entry('minecraft:tnt', 8, 16)]), pool([entry('minecraft:flint_and_steel')]),
                        chestpool([(n('dream_shard'), 1, 2, 1), ('minecraft:golden_apple', 1, 3, 3),
                                   ('minecraft:arrow', 8, 24, 2), ('minecraft:iron_ingot', 4, 10, 3)])])
    chest('gym_castle', [chestpool([(n('titan_chunk'), 1, 1, 1), (n('protein_shake'), 1, 3, 4), ('minecraft:iron_block', 1, 2, 2),
                                    ('minecraft:diamond', 1, 3, 2), ('minecraft:enchanted_golden_apple', 1, 1, 1)])])

    def trinkets(name, items):
        with open(os.path.join(D, 'loot_tables/chests', name + '.json')) as f:
            table = json.load(f)
        table['pools'].append(pool([entry(n(i)) for i in items], chance=0.6))
        dump(os.path.join(D, 'loot_tables/chests', name + '.json'), table)

    chest('sky_shrine', [chestpool([('minecraft:golden_apple', 1, 3, 3), ('minecraft:diamond', 1, 3, 2),
                                    (n('chill_tonic'), 1, 3, 3), (n('dream_shard'), 1, 2, 2)])])
    for chests_, items in ((('reddit_head', 'clown_head', 'bling_palace'), ('glitch_die', 'loot_magnet', 'warp_router')),
                           (('hotel', 'colosseum'), ('grave_bell', 'pocket_watch', 'dreamcatcher')),
                           (('sky_shrine',), ('cloud_jar', 'bubble_wand', 'lucky_clover')),
                           (('gym_castle',), ('jump_rope', 'sweatband', 'coach_whistle'))):
        for c in chests_:
            trinkets(c, items)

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
    self_drop = ['confetti_turf', 'circuit_turf', 'nightmare_soil', 'gym_turf', 'neon_block', 'rgb_crystal', 'arcade_cabinet',
                 'glitch_bloom', 'moonpetal', 'roach_scale_block', 'data_trunk', 'data_leaves']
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
    boss = {'helmet': ['XCX', 'X X'], 'chestplate': ['X X', 'XCX', 'XXX'], 'leggings': ['XCX', 'X X', 'X X'],
            'boots': ['X X', 'XCX']}
    for mat, ingot, core in (('pixel', 'pixel_shard', 'roach_core'), ('tweed', 'rgb_dust', 'tenure_diploma'),
                             ('dreamweave', 'dream_shard', 'shadow_thread'), ('titan', 'titan_chunk', 'quest_core')):
        for piece, pattern in boss.items():
            shaped(f'{mat}_{piece}', pattern, {'X': n(ingot), 'C': n(core)})
    mc = 'minecraft:'
    for name, pattern, key in (
            ('glitch_die', ['RCR', 'CPC', 'RCR'], {'R': n('rgb_dust'), 'C': n('roach_chitin'), 'P': n('pixel_shard')}),
            ('loot_magnet', ['I I', 'I I', 'RPR'], {'I': mc + 'iron_ingot', 'R': mc + 'redstone', 'P': n('pixel_shard')}),
            ('warp_router', [' E ', 'RPR', 'III'], {'E': mc + 'ender_pearl', 'R': n('rgb_dust'), 'P': n('pixel_shard'),
                                                    'I': mc + 'iron_ingot'}),
            ('grave_bell', [' S ', 'GDG', 'GGG'], {'S': mc + 'string', 'G': mc + 'gold_ingot', 'D': n('dream_shard')}),
            ('pocket_watch', ['GDG', 'DCD', 'GDG'], {'G': mc + 'gold_ingot', 'D': n('dream_shard'), 'C': mc + 'clock'}),
            ('dreamcatcher', ['STS', 'TDT', 'F F'], {'S': mc + 'stick', 'T': mc + 'string', 'D': n('dream_shard'),
                                                     'F': mc + 'feather'}),
            ('cloud_jar', [' P ', 'GFG', 'GGG'], {'P': mc + 'oak_planks', 'G': mc + 'glass', 'F': mc + 'phantom_membrane'}),
            ('bubble_wand', [' GG', ' MG', 'S  '], {'G': mc + 'glass', 'M': n('moonpetal'), 'S': mc + 'stick'}),
            ('lucky_clover', ['MBM', 'BEB', 'MBM'], {'M': n('moonpetal'), 'B': mc + 'glow_berries', 'E': mc + 'emerald'}),
            ('jump_rope', ['T T', 'S S', 'SSS'], {'T': n('titan_chunk'), 'S': mc + 'string'}),
            ('sweatband', ['WWW', 'W W', 'WTW'], {'W': mc + 'white_wool', 'T': n('titan_chunk')}),
            ('coach_whistle', ['III', 'ITI', ' S '], {'I': mc + 'iron_ingot', 'T': n('titan_chunk'), 'S': mc + 'string'})):
        shaped(name, pattern, key)
    stick = 'minecraft:stick'
    for tool, ingot in (('pixel', 'pixel_shard'), ('dream', 'dream_shard'), ('titan', 'titan_chunk')):
        shaped(tool + '_pickaxe', ['XXX', ' S ', ' S '], {'X': n(ingot), 'S': stick})
    shaped('pixel_sword', ['X', 'X', 'S'], {'X': n('pixel_shard'), 'S': stick})
    shaped('dream_blade', ['X', 'X', 'S'], {'X': n('dream_shard'), 'S': stick})
    shaped('titan_hammer', ['XXX', 'XSX', ' S '], {'X': n('titan_chunk'), 'S': stick})
    shaped('stalker_effigy', [' D ', 'WDW', ' D '], {'D': n('dream_shard'), 'W': 'minecraft:black_wool'})
    shaped('neon_block', ['RR', 'RR'], {'R': n('rgb_dust')})
    shaped('roach_scale_block', ['SS', 'SS'], {'S': n('roach_scale')})


def tags():
    def tag(p, values):
        dump(p, {'replace': False, 'values': values})

    ores = [n(o) for o in ('pixel_ore', 'rgb_ore', 'dreamstone_ore', 'titan_ore')]
    turf = [n(t) for t in ('circuit_turf', 'nightmare_soil', 'gym_turf', 'confetti_turf', 'decay_grass')]
    tag(os.path.join(MC, 'tags/blocks/dirt.json'), turf)
    tag(os.path.join(MC, 'tags/blocks/mineable/shovel.json'), turf)
    tag(os.path.join(MC, 'tags/blocks/mineable/pickaxe.json'),
        ores + [n('fools_gold'), n('neon_block'), n('rgb_crystal'), n('arcade_cabinet'), n('roach_scale_block'), n('data_trunk')])
    tag(os.path.join(MC, 'tags/blocks/needs_iron_tool.json'), [n('pixel_ore'), n('rgb_ore')])
    tag(os.path.join(MC, 'tags/blocks/needs_diamond_tool.json'), [n('dreamstone_ore'), n('titan_ore')])
    tag(os.path.join(RES, 'data/forge/tags/blocks/ores.json'), ores)
    where = {'reddit_head': ['nico', 'nico_fun'], 'roach_base': ['nico'], 'clown_mansion': ['nico_fun'], 'hotel': ['murphy'],
             'colosseum': ['murphy', 'murphy_grove'], 'glass_village': ['murphy_grove'], 'gym_castle': ['gym'],
             'gym_lounge': ['gym'], 'church': ['gym']}
    for k, v in where.items():
        tag(os.path.join(D, 'tags/worldgen/biome/has_structure', k + '.json'), [n(b) for b in v])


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

    for g in ('nico', 'fun', 'murphy', 'gym'):
        configured('ground_' + g, n('decor'), {'kind': 'ground_' + g})
        placed('ground_' + g, [])
    for kind, place in (('data_tree', [rarity(2), square]), ('rgb_cluster', [rarity(3), square]),
                        ('arcade', [rarity(14), square]), ('dead_tree', [times(3), square]),
                        ('headstone', [rarity(3), square]),
                        ('server_rack', [rarity(9), square]), ('sat_dish', [rarity(16), square]),
                        ('egg_clutch', [rarity(11), square]), ('balloons', [rarity(3), square]),
                        ('jack_box', [rarity(10), square]), ('meme_board', [rarity(12), square]),
                        ('candy_tree', [rarity(2), square]), ('gibbet', [rarity(12), square]), ('crypt', [rarity(20), square]),
                        ('giant_flask', [rarity(7), square]), ('tube_arch', [rarity(9), square]), ('weights', [rarity(4), square]),
                        ('punch_bag', [rarity(6), square]), ('treadmill', [rarity(8), square]),
                        ('trophy_stand', [rarity(14), square]), ('water_cooler', [rarity(10), square]),
                        ('mini_ring', [rarity(16), square]), ('mirror_wall', [rarity(15), square]),
                        ('ki_crater', [rarity(11), square]), ('dumbbell_row', [rarity(6), square])):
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

    for ore_name, size, veins, lo, hi in (('pixel_ore', 4, 3, -32, 56), ('rgb_ore', 4, 2, -48, 40),
                                          ('dreamstone_ore', 5, 3, -56, 24), ('titan_ore', 5, 1, -56, 16)):
        configured(ore_name, 'minecraft:ore', {'size': size, 'discard_chance_on_air_exposure': 0.3, 'targets': [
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
         [spawner('claude_burger', 45, 1, 3), spawner('roachling', 40, 2, 4)], [], 'nico', ['pixel_ore', 'rgb_ore'],
         [n('data_tree'), n('rgb_cluster'), n('arcade'), n('server_rack'), n('sat_dish'), n('egg_clutch'),
          n('glitch_bloom'), n('energy_can')], ('minecraft:end_rod', 0.0006))
    make('nico_fun', (0x5ab4ff, 0xffc8f0, 0x40d0e0, 0x102040, 0x70e060, 0x50d050),
         [spawner('joker', 60, 1, 3)], [], 'fun', ['pixel_ore', 'rgb_ore'],
         [n('balloons'), n('jack_box'), n('meme_board'), n('candy_tree'), n('glitch_bloom')], ('minecraft:note', 0.0004))
    make('murphy', (0x1a1030, 0x241a38, 0x2a2050, 0x0a0618, 0x4a3a62, 0x3a2a52),
         base_monsters + [spawner('minecraft:enderman', 6, 1, 1)], [], 'murphy', ['dreamstone_ore'],
         [n('dead_tree'), n('headstone'), n('gibbet'), n('crypt'), n('moonpetal')], ('minecraft:ash', 0.02), rain=False)
    make('murphy_grove', (0x8ab8ff, 0xd8e0ff, 0x40e0b0, 0x103a40, 0x7ac85a, 0x5ab84a), [],
         [spawner('chill_pup', 10, 1, 3), spawner('bong_walker', 8, 1, 2), spawner('minecraft:rabbit', 4, 2, 3)],
         None, ['dreamstone_ore'], [n('giant_flask'), n('tube_arch'), 'minecraft:trees_plains', 'minecraft:flower_plains',
                                    'minecraft:patch_grass_plain', n('moonpetal')])
    make('gym', (0xd86050, 0xe8b0a0, 0x3060a0, 0x101830, 0x7a7a60, 0x8a6a50),
         [spawner('crashout', 50, 1, 3), spawner('fuse_fiend', 25, 1, 2), spawner('minecraft:zombie', 15, 1, 2)], [], 'gym',
         ['titan_ore'], [n('weights'), n('protein_tub'), n('punch_bag'), n('treadmill'), n('trophy_stand'),
         n('water_cooler'), n('mini_ring'), n('mirror_wall'), n('ki_crater'), n('dumbbell_row')], None, temp=1.2, rain=False)
    make('negative_space', (0, 0, 0, 0, 0, 0), [], [], None, [], [], ('minecraft:white_ash', 0.03), rain=False)

    for kind in ('reddit_head', 'roach_base', 'clown_mansion', 'hotel', 'colosseum', 'glass_village', 'gym_castle',
                 'gym_lounge', 'church'):
        dump(os.path.join(W, 'structure', kind + '.json'), {
            'type': n('landmark'), 'kind': kind, 'biomes': f'#nicoverse:has_structure/{kind}',
            'step': 'surface_structures', 'spawn_overrides': {}, 'terrain_adaptation': 'beard_thin'})
    for name, members, spacing, separation, salt in (
            ('nico_landmarks', [('roach_base', 3), ('clown_mansion', 3), ('reddit_head', 2)], 15, 9, 81726354),
            ('murphy_landmarks', [('hotel', 3), ('colosseum', 2), ('glass_village', 3)], 15, 9, 19283746),
            ('gym_landmarks', [('gym_castle', 2), ('church', 2), ('gym_lounge', 2)], 12, 8, 56473829)):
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
    adv('cockroach', n('antenna_blade'), 'Pest Control', 'Defeat Giga Nico Roach', 'root', frame='challenge')
    adv('professor', n('punchline_staff'), 'Class Dismissed', 'Defeat the Comedy Professor', 'root', frame='challenge')
    adv('stalker', n('lucid_charm'), 'Sweet Dreams', 'Defeat the Murphy Stalker', 'root', frame='challenge')
    adv('murphy', n('murphy_gauntlet'), 'Quest Complete', 'Defeat MurphyQuest', 'stalker', frame='challenge')
    adv('jagg', n('regalia_chestplate'), 'New King', 'Take the clothes of Jagg', 'murphy', frame='challenge')
    adv('god', n('energy_scythe'), 'God Slayer', 'Take the scythe from Jack Black', 'root', frame='challenge')


def main():
    for sub in ('blockstates', 'models', 'textures/block', 'textures/item', 'textures/models', 'textures/gui'):
        shutil.rmtree(os.path.join(A, sub), ignore_errors=True)
    shutil.rmtree(os.path.join(RES, 'data'), ignore_errors=True)
    block_textures()
    block_models()
    item_textures()
    os.makedirs(os.path.join(A, 'textures/models/armor'), exist_ok=True)
    armor.write(A)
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
