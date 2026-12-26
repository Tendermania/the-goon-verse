# The Goon Verse (Forge mod for Minecraft Java 1.20.1)

## Install
1. Install Minecraft Forge for 1.20.1 (47.x).
2. Put `the-goon-verse-1.20.1-1.2.0.jar` in your `mods` folder.
3. Make a new world (or explore chunks you have never visited) so the biomes can generate.
   Superflat and custom world types are left untouched.

## New in 1.2.0
- **Jack Black**, a god-tier boss at the `sky_shrine` in the murphy grove: energy scythe, ki beam, bullet
  patterns and floor spikes. Hit him hard while he charges to interrupt him. At half health he turns pink:
  faster and meaner, but he takes more damage. Drops the Rose Energy Scythe.
- Four boss armor sets need that boss's core plus shards. Ores and shard drops are much rarer
  (new chunks only for ores).
- Twelve biome trinkets (crafting, landmark chests, some mob drops).
- 3D weapon models, detailed armor, new item art and block textures.

## Testing commands (cheats / op required)
| Command | What it does |
|---|---|
| `/nico help` | List everything |
| `/nico tp <landmark>` | Teleport to `reddit_head`, `clown_head`, `bling_palace`, `hotel`, `colosseum`, `gym_castle`, `sky_shrine` |
| `/nico build <landmark>` | Build a landmark where you stand |
| `/nico biome <nico\|murphy\|murphy_grove\|gym>` | Teleport to a biome |
| `/nico spawn <mob> [count]` | Spawn any of the mod's mobs |
| `/nico kit <pixel\|tweed\|dreamweave\|titan\|regalia\|relics\|trinkets\|supplies>` | Give gear sets and items |
| `/nico stalker <peek\|lunge\|jumpscare\|fight\|leave\|reset>` | Test the stalker events |
| `/nico clear` | Remove nearby mod mobs |

Try a flat or creative test world first: `/nico build reddit_head` works anywhere.

## Project layout
- `tools/sheets/` - one sprite sheet per mob. `tools/models.py` maps sheet regions onto each model.
- `tools/anims.py` - the boss and minion animations.
- `tools/pixelart.py`, `weapons.py`, `armor.py`, `blocks.py` - item icons, 3D weapons, worn armor, block textures.
- `python3 tools/gen_data.py` then `python3 tools/gen_models.py` regenerate assets (needs numpy, scipy, Pillow, ffmpeg).
- `releases/` - built jars. `releases/nicoverse-1.20.1-1.0.0.jar` and `docs/models-v1.png` are the original models.

The mod id is still `nicoverse`, so item and command names are unchanged.
