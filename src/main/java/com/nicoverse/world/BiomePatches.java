package com.nicoverse.world;

import net.minecraft.core.Holder;
import net.minecraft.tags.BiomeTags;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.biome.Biomes;

import java.util.List;

/**
 * Where our biomes go: scattered patches stamped over whatever the overworld generates.
 * The game's biome source stays in place, so other world generation mods still find and set it up.
 */
public class BiomePatches {
    /** Patch grid in quart positions (4 blocks each): one candidate per 1024x1024 blocks. */
    private static final int CELL = 256;

    private final Holder<Biome> nico, fun, murphy, grove, gym;
    private final long seed;

    public BiomePatches(Holder<Biome> nico, Holder<Biome> fun, Holder<Biome> murphy, Holder<Biome> grove, Holder<Biome> gym, long seed) {
        this.nico = nico;
        this.fun = fun;
        this.murphy = murphy;
        this.grove = grove;
        this.gym = gym;
        this.seed = seed;
    }

    public List<Holder<Biome>> biomes() {
        return List.of(nico, fun, murphy, grove, gym);
    }

    private static long mix(long v) {
        v = (v ^ (v >>> 30)) * 0xbf58476d1ce4e5b9L;
        v = (v ^ (v >>> 27)) * 0x94d049bb133111ebL;
        return v ^ (v >>> 31);
    }

    /** The biome to use at a quart position, given what the world would have had there. */
    public Holder<Biome> pick(int x, int z, Holder<Biome> base) {
        // Leave oceans, rivers and the cave biomes alone. Everything else is replaced at every
        // depth, otherwise our underground ores would never pass their biome check.
        if (base.is(BiomeTags.IS_OCEAN) || base.is(BiomeTags.IS_RIVER) || base.is(Biomes.LUSH_CAVES)
                || base.is(Biomes.DRIPSTONE_CAVES) || base.is(Biomes.DEEP_DARK)) return base;
        Holder<Biome> patch = patch(x, z);
        return patch == null ? base : patch;
    }

    /** Whether a patch lies over this column at all. */
    public boolean covers(int x, int z) {
        return patch(x, z) != null;
    }

    private Holder<Biome> patch(int x, int z) {
        // Wobble the coordinates so patch borders look natural rather than circular.
        double wx = x + Math.sin(z * 0.09) * 9 + Math.sin(z * 0.031 + 2) * 14;
        double wz = z + Math.sin(x * 0.083 + 1) * 9 + Math.sin(x * 0.027) * 14;
        int cx = (int) Math.floor(wx / CELL), cz = (int) Math.floor(wz / CELL);
        long h = mix(seed ^ mix(cx * 341873128712L + cz * 132897987541L));
        int roll = (int) Math.floorMod(h, 100L);
        Holder<Biome> kind;
        double radius;
        if (roll < 28) {
            kind = nico;
            radius = 108;
        } else if (roll < 62) {
            kind = murphy;
            radius = 112;
        } else if (roll < 80) {
            kind = gym;
            radius = 80;
        } else {
            return null;
        }
        int margin = (int) radius + 4;
        double px = cx * (double) CELL + margin + Math.floorMod(h >>> 8, (long) (CELL - 2 * margin));
        double pz = cz * (double) CELL + margin + Math.floorMod(h >>> 24, (long) (CELL - 2 * margin));
        double dx = wx - px, dz = wz - pz;
        if (dx * dx + dz * dz > radius * radius) return null;
        // Two halves, facing a random way, with a ragged seam so they blend.
        double turn = Math.floorMod(h >>> 40, 628L) / 100.0;
        double across = dx * Math.cos(turn) + dz * Math.sin(turn)
                + Math.sin(wx * 0.14) * Math.sin(wz * 0.12) * 12 + Math.sin((wx + wz) * 0.31) * 4;
        if (across <= 0) return kind;
        return kind == nico ? fun : kind == murphy ? grove : kind;
    }
}
