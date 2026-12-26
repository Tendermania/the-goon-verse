package com.nicoverse.mixin;

import com.nicoverse.Nicoverse;
import com.nicoverse.world.BiomePatches;
import com.nicoverse.world.PatchedBiomes;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.SectionPos;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.GenerationStep;
import net.minecraft.world.level.levelgen.RandomState;
import net.minecraft.world.level.levelgen.structure.StructureSet;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplateManager;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Nobody else's surface buildings start on, or right beside, our biomes. */
@Mixin(value = ChunkGenerator.class, remap = false)
public abstract class ChunkGeneratorMixin {
    @Inject(method = {
            "tryGenerateStructure(Lnet/minecraft/world/level/levelgen/structure/StructureSet$StructureSelectionEntry;Lnet/minecraft/world/level/StructureManager;Lnet/minecraft/core/RegistryAccess;Lnet/minecraft/world/level/levelgen/RandomState;Lnet/minecraft/world/level/levelgen/structure/templatesystem/StructureTemplateManager;JLnet/minecraft/world/level/chunk/ChunkAccess;Lnet/minecraft/world/level/ChunkPos;Lnet/minecraft/core/SectionPos;)Z",
            "m_223104_(Lnet/minecraft/world/level/levelgen/structure/StructureSet$StructureSelectionEntry;Lnet/minecraft/world/level/StructureManager;Lnet/minecraft/core/RegistryAccess;Lnet/minecraft/world/level/levelgen/RandomState;Lnet/minecraft/world/level/levelgen/structure/templatesystem/StructureTemplateManager;JLnet/minecraft/world/level/chunk/ChunkAccess;Lnet/minecraft/world/level/ChunkPos;Lnet/minecraft/core/SectionPos;)Z"}, at = @At("HEAD"), cancellable = true, require = 1)
    private void nicoverse$keepOut(StructureSet.StructureSelectionEntry entry, StructureManager structures,
            RegistryAccess access, RandomState random, StructureTemplateManager templates, long seed, ChunkAccess chunk,
            ChunkPos pos, SectionPos section, CallbackInfoReturnable<Boolean> cir) {
        if (!(((ChunkGenerator) (Object) this).getBiomeSource() instanceof PatchedBiomes patched)) return;
        BiomePatches patches = patched.nicoverse$patches();
        if (patches == null || entry.structure().value().step() != GenerationStep.Decoration.SURFACE_STRUCTURES
                || entry.structure().unwrapKey().map(k -> k.location().getNamespace().equals(Nicoverse.ID)).orElse(false)) {
            return;
        }
        int x = pos.getMiddleBlockX() >> 2, z = pos.getMiddleBlockZ() >> 2;
        for (int dx = -16; dx <= 16; dx += 16) {
            for (int dz = -16; dz <= 16; dz += 16) {
                if (patches.covers(x + dx, z + dz)) {
                    cir.setReturnValue(false);
                    return;
                }
            }
        }
    }
}
