package com.nicoverse.world;

import com.mojang.serialization.Codec;
import net.minecraft.world.level.biome.BiomeSource;

/**
 * Versions up to 1.1.0 saved their own biome source type into level.dat. This reads such a
 * world back as the plain source that was inside it.
 */
public final class NicoBiomeSource {
    public static final Codec<BiomeSource> CODEC = BiomeSource.CODEC.fieldOf("delegate").codec();

    private NicoBiomeSource() {
    }
}
