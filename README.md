# The Goon Verse (Forge mod for Minecraft Java 1.20.1)

## Install
1. Install Minecraft Forge for 1.20.1 (47.x).
2. Put `the-goon-verse-1.20.1-1.6.170.jar` in your `mods` folder.
3. Make a new world (or explore chunks you have never visited) so the biomes can generate.
   Superflat and custom world types are left untouched.

## New in 1.3.0
- **Claude Burgers** circle, pounce and latch on. Hit twice to shake one off, or it finishes you. One at a time.
- **Giga Nico Roach**: burger tosses and snacks, an earth line into an uppercut, a winged dive and a spin combo.
  No laser. Real little roaches replace the old critter and the slider is gone.
- **MurphyQuest and Jagg**: tamer sweeping laser, punch launchers, a drag through blocks, flying debris.
  Jagg also throws statues and chunks, curls a barbell and hates fire.
- **The Murphy Stalker**: claw slash, soul attack with clones, stalks more often, only ever one.
- **Jack Black**: headshots knock him down; he summons Fuse Fiends.
- **Geek Squad**: sneak + right-click for the build menu (size, side, distance, cost, preview, imports).
  Right-click with blocks to stock him.
- **World**: the Nico biome splits into a sci-fi half and a funhouse half, the Murphy biome into a haunted half
  and a glassware grove. New buildings: roach estate, clown mansion, quest arena with a crumbling ring,
  glass village, members' lounge, cathedral, much bigger gym castle, and a fancy reddit head for the trader.
  Other surface structures stay out of these biomes.

Biome and building changes only appear in chunks that have not been generated yet.

## Testing commands (cheats / op required)
| Command | What it does |
|---|---|
| `/goon help` | List everything |
| `/goon tp <landmark>` | Teleport to `reddit_head`, `roach_base`, `clown_mansion`, `hotel`, `colosseum`, `glass_village`, `gym_castle`, `gym_lounge`, `church` |
| `/goon build <landmark>` | Build a landmark where you stand |
| `/goon biome <nico\|nico_fun\|murphy\|murphy_grove\|gym>` | Teleport to a biome |
| `/goon spawn <mob> [count]` | Spawn any of the mod's mobs |
| `/goon kit <pixel\|tweed\|dreamweave\|titan\|regalia\|relics\|trinkets\|supplies>` | Give gear sets and items |
| `/goon stalker <peek\|lunge\|jumpscare\|fight\|leave\|reset>` | Test the stalker events |
| `/goon copy <name> <from> <to>` | Save a region as a build for Geek Squad |
| `/goon clear` | Remove nearby mod mobs |

Try a flat or creative test world first: `/goon build reddit_head` works anywhere.

## Project layout
- `tools/sheets/` - one sprite sheet per mob. `tools/models.py` maps sheet regions onto each model.
- `tools/anims.py` - the boss and minion animations.
- `tools/pixelart.py`, `weapons.py`, `armor.py`, `blocks.py` - item icons, 3D weapons, worn armor, block textures.
- `python3 tools/gen_data.py` then `python3 tools/gen_models.py` regenerate assets (needs numpy, scipy, Pillow, ffmpeg).
- `releases/` - built jars. `releases/nicoverse-1.20.1-1.0.0.jar` and `docs/models-v1.png` are the original models.

The mod id is still `nicoverse`, so item and command names are unchanged.
