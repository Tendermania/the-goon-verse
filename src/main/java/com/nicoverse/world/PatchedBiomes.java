package com.nicoverse.world;

import org.jetbrains.annotations.Nullable;

/** Implemented on every {@code MultiNoiseBiomeSource} by a mixin; only the overworld's gets patches. */
public interface PatchedBiomes {
    void nicoverse$setPatches(BiomePatches patches);

    @Nullable
    BiomePatches nicoverse$patches();
}
