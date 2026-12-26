package com.nicoverse.world;

import com.google.common.base.Suppliers;
import com.mojang.logging.LogUtils;
import com.nicoverse.Nicoverse;
import net.minecraft.core.Holder;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.biome.BiomeSource;
import net.minecraft.world.level.biome.FeatureSorter;
import net.minecraft.world.level.biome.MultiNoiseBiomeSource;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.dimension.LevelStem;

import java.lang.reflect.Field;
import java.util.List;
import java.util.function.Supplier;

/** Switches on {@link BiomePatches} for the overworld before the world loads. */
public final class BiomeInjector {
    private BiomeInjector() {
    }

    public static void inject(MinecraftServer server) {
        inject(server, LevelStem.OVERWORLD);
    }

    public static void inject(MinecraftServer server, ResourceKey<LevelStem> key) {
        LevelStem stem = server.registryAccess().registryOrThrow(Registries.LEVEL_STEM).get(key);
        if (stem == null) return;
        ChunkGenerator gen = stem.generator();
        BiomeSource current = gen.getBiomeSource();
        long seed = server.getWorldData().worldGenOptions().seed();
        // Superflat and custom worlds are left alone.
        if (!(current instanceof MultiNoiseBiomeSource) || !(current instanceof PatchedBiomes patched)) return;
        Registry<Biome> biomes = server.registryAccess().registryOrThrow(Registries.BIOME);
        patched.nicoverse$setPatches(new BiomePatches(biome(biomes, "nico"), biome(biomes, "nico_fun"), biome(biomes, "murphy"),
                biome(biomes, "murphy_grove"), biome(biomes, "gym"), seed));
        try {
            // The feature order was worked out without our biomes, so work it out again.
            Supplier<List<FeatureSorter.StepFeatureData>> features = Suppliers.memoize(() -> FeatureSorter.buildFeaturesPerStep(
                    List.copyOf(current.possibleBiomes()), b -> b.value().getGenerationSettings().features(), true))::get;
            set(gen, Supplier.class, features);
        } catch (ReflectiveOperationException e) {
            LogUtils.getLogger().error("The Goon Verse could not add its biomes to this world", e);
        }
    }

    private static Holder<Biome> biome(Registry<Biome> registry, String name) {
        return registry.getHolderOrThrow(ResourceKey.create(Registries.BIOME, Nicoverse.id(name)));
    }

    private static void set(ChunkGenerator gen, Class<?> type, Object value) throws ReflectiveOperationException {
        for (Field f : ChunkGenerator.class.getDeclaredFields()) {
            if (f.getType() == type && !java.lang.reflect.Modifier.isStatic(f.getModifiers())) {
                f.setAccessible(true);
                f.set(gen, value);
                return;
            }
        }
        throw new NoSuchFieldException(type.getName());
    }
}
