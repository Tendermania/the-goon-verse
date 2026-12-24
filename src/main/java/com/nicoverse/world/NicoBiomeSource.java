package com.nicoverse.world;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.core.Holder;
import net.minecraft.tags.BiomeTags;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.biome.BiomeSource;
import net.minecraft.world.level.biome.Biomes;
import net.minecraft.world.level.biome.Climate;

import java.util.stream.Stream;

/**
 * Wraps the normal overworld biome source and stamps our biomes on top of it in
 * scattered patches. No mixins and no replaced dimension file.
 */
public class NicoBiomeSource extends BiomeSource {
    public static final Codec<NicoBiomeSource> CODEC = RecordCodecBuilder.create(i -> i.group(
            BiomeSource.CODEC.fieldOf("delegate").forGetter(s -> s.delegate),
            Biome.CODEC.fieldOf("nico").forGetter(s -> s.nico),
            Biome.CODEC.fieldOf("murphy").forGetter(s -> s.murphy),
            Biome.CODEC.fieldOf("grove").forGetter(s -> s.grove),
            Biome.CODEC.fieldOf("gym").forGetter(s -> s.gym)
    ).apply(i, NicoBiomeSource::new));

    /** Patch grid in quart positions (4 blocks each): one candidate per 1024x1024 blocks. */
    private static final int CELL = 256;

    final BiomeSource delegate;
    private final Holder<Biome> nico, murphy, grove, gym;
    private volatile long seed;

    public NicoBiomeSource(BiomeSource delegate, Holder<Biome> nico, Holder<Biome> murphy, Holder<Biome> grove,
                           Holder<Biome> gym) {
        this.delegate = delegate;
        this.nico = nico;
        this.murphy = murphy;
        this.grove = grove;
        this.gym = gym;
    }

    public void setSeed(long seed) {
        this.seed = seed;
    }

    @Override
    protected Codec<? extends BiomeSource> codec() {
        return CODEC;
    }

    @Override
    protected Stream<Holder<Biome>> collectPossibleBiomes() {
        return Stream.concat(delegate.possibleBiomes().stream(), Stream.of(nico, murphy, grove, gym));
    }

    private static long mix(long v) {
        v = (v ^ (v >>> 30)) * 0xbf58476d1ce4e5b9L;
        v = (v ^ (v >>> 27)) * 0x94d049bb133111ebL;
        return v ^ (v >>> 31);
    }

    @Override
    public Holder<Biome> getNoiseBiome(int x, int y, int z, Climate.Sampler sampler) {
        Holder<Biome> base = delegate.getNoiseBiome(x, y, z, sampler);
        // Leave oceans, rivers and the cave biomes alone. Everything else is replaced at every
        // depth, otherwise our underground ores would never pass their biome check.
        if (base.is(BiomeTags.IS_OCEAN) || base.is(BiomeTags.IS_RIVER) || base.is(Biomes.LUSH_CAVES)
                || base.is(Biomes.DRIPSTONE_CAVES) || base.is(Biomes.DEEP_DARK)) return base;
        Holder<Biome> patch = patch(x, z);
        return patch == null ? base : patch;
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
            radius = 70;
        } else if (roll < 62) {
            kind = murphy;
            radius = 86;
        } else if (roll < 80) {
            kind = gym;
            radius = 46;
        } else {
            return null;
        }
        int margin = (int) radius + 4;
        double px = cx * (double) CELL + margin + Math.floorMod(h >>> 8, (long) (CELL - 2 * margin));
        double pz = cz * (double) CELL + margin + Math.floorMod(h >>> 24, (long) (CELL - 2 * margin));
        double dx = wx - px, dz = wz - pz;
        if (dx * dx + dz * dz > radius * radius) return null;
        // Small sunny clearings inside the Murphy nightmare.
        if (kind == murphy && Math.sin(wx * 0.11 + (h & 7)) * Math.sin(wz * 0.11 + ((h >>> 3) & 7)) > 0.55) return grove;
        return kind;
    }
}
