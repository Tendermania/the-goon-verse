package com.nicoverse.mixin;

import com.nicoverse.world.BiomePatches;
import com.nicoverse.world.PatchedBiomes;
import net.minecraft.core.Holder;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.biome.Climate;
import net.minecraft.world.level.biome.MultiNoiseBiomeSource;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/**
 * Hooks the start of the lookup, with a priority ahead of other mods: some (TerraBlender) return
 * from there, so anything attached to the end of the method would never run.
 */
@Mixin(value = MultiNoiseBiomeSource.class, priority = 500, remap = false)
public abstract class MultiNoiseBiomeSourceMixin implements PatchedBiomes {
    @Unique
    private static final ThreadLocal<Boolean> NICOVERSE_LOOKING = ThreadLocal.withInitial(() -> false);

    @Unique
    private volatile BiomePatches nicoverse$patches;

    @Override
    public void nicoverse$setPatches(BiomePatches patches) {
        this.nicoverse$patches = patches;
    }

    @Override
    public BiomePatches nicoverse$patches() {
        return nicoverse$patches;
    }

    @Inject(method = {"getNoiseBiome(IIILnet/minecraft/world/level/biome/Climate$Sampler;)Lnet/minecraft/core/Holder;",
            "m_203407_(IIILnet/minecraft/world/level/biome/Climate$Sampler;)Lnet/minecraft/core/Holder;"}, at = @At("HEAD"), cancellable = true, require = 1)
    private void nicoverse$patch(int x, int y, int z, Climate.Sampler sampler, CallbackInfoReturnable<Holder<Biome>> cir) {
        BiomePatches patches = nicoverse$patches;
        if (patches == null || NICOVERSE_LOOKING.get() || !patches.covers(x, z)) return;
        // Ask what would be here without us, so oceans, rivers and cave biomes are left alone.
        Holder<Biome> base;
        NICOVERSE_LOOKING.set(true);
        try {
            base = ((MultiNoiseBiomeSource) (Object) this).getNoiseBiome(x, y, z, sampler);
        } finally {
            NICOVERSE_LOOKING.set(false);
        }
        cir.setReturnValue(patches.pick(x, z, base));
    }
}
