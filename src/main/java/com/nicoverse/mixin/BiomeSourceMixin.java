package com.nicoverse.mixin;

import com.nicoverse.world.BiomePatches;
import com.nicoverse.world.PatchedBiomes;
import net.minecraft.core.Holder;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.biome.BiomeSource;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import java.util.LinkedHashSet;
import java.util.Set;

@Mixin(value = BiomeSource.class, remap = false)
public abstract class BiomeSourceMixin {
    @Inject(method = {"possibleBiomes()Ljava/util/Set;", "m_207840_()Ljava/util/Set;"}, at = @At("RETURN"),
            cancellable = true, require = 1)
    private void nicoverse$addBiomes(CallbackInfoReturnable<Set<Holder<Biome>>> cir) {
        if (!(this instanceof PatchedBiomes patched)) return;
        BiomePatches patches = patched.nicoverse$patches();
        if (patches == null) return;
        Set<Holder<Biome>> all = new LinkedHashSet<>(cir.getReturnValue());
        all.addAll(patches.biomes());
        cir.setReturnValue(all);
    }
}
