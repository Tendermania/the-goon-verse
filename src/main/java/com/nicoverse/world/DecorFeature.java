package com.nicoverse.world;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.nicoverse.Nicoverse;
import com.nicoverse.Reg;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.RotatedPillarBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.FeatureConfiguration;

/** All hand-built scenery: biome ground, data trees, crystals, dead trees, gym gear and so on. */
public class DecorFeature extends Feature<DecorFeature.Config> {
    public record Config(String kind) implements FeatureConfiguration {
        public static final Codec<Config> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.STRING.fieldOf("kind").forGetter(Config::kind)).apply(i, Config::new));
    }

    public DecorFeature() {
        super(Config.CODEC);
    }

    @Override
    public boolean place(FeaturePlaceContext<Config> ctx) {
        WorldGenLevel level = ctx.level();
        RandomSource r = ctx.random();
        String kind = ctx.config().kind();
        if (kind.startsWith("ground_")) return ground(level, ctx.origin(), kind.substring(7));
        BlockPos p = level.getHeightmapPos(Heightmap.Types.WORLD_SURFACE_WG, ctx.origin());
        BlockState under = level.getBlockState(p.below());
        if (!under.isFaceSturdy(level, p.below(), Direction.UP) || !under.getFluidState().isEmpty()) return false;
        switch (kind) {
            case "data_tree" -> {
                int h = 5 + r.nextInt(5);
                for (int y = 0; y < h; y++) set(level, p.above(y), y % 3 == 2 ? Reg.NEON_BLOCK.get().defaultBlockState()
                        : Blocks.BLACK_CONCRETE.defaultBlockState());
                for (int x = -2; x <= 2; x++)
                    for (int z = -2; z <= 2; z++) {
                        if (Math.abs(x) == 2 && Math.abs(z) == 2) continue;
                        set(level, p.offset(x, h, z), Blocks.LIME_STAINED_GLASS.defaultBlockState());
                        if (Math.abs(x) < 2 && Math.abs(z) < 2) set(level, p.offset(x, h + 1, z),
                                Blocks.CYAN_STAINED_GLASS.defaultBlockState());
                    }
            }
            case "rgb_cluster" -> {
                for (int i = 0; i < 5; i++) {
                    BlockPos q = p.offset(r.nextInt(3) - 1, 0, r.nextInt(3) - 1);
                    for (int y = -1; y < r.nextInt(3) + (i == 0 ? 2 : 0); y++) set(level, q.above(y), Reg.RGB_CRYSTAL.get().defaultBlockState());
                }
            }
            case "arcade" -> {
                set(level, p, Reg.ARCADE_CABINET.get().defaultBlockState());
                set(level, p.above(), Reg.ARCADE_CABINET.get().defaultBlockState());
                set(level, p.above(2), Reg.NEON_BLOCK.get().defaultBlockState());
            }
            case "dead_tree" -> {
                BlockState log = Blocks.DARK_OAK_LOG.defaultBlockState();
                int h = 5 + r.nextInt(5);
                for (int y = 0; y < h; y++) set(level, p.above(y), log);
                for (Direction d : Direction.Plane.HORIZONTAL) {
                    if (r.nextInt(3) == 0) continue;
                    BlockPos q = p.above(h - 1 - r.nextInt(3));
                    int len = 1 + r.nextInt(3);
                    for (int i = 1; i <= len; i++) {
                        q = q.relative(d);
                        if (i == len) q = q.above();
                        set(level, q, log.setValue(RotatedPillarBlock.AXIS, d.getAxis()));
                    }
                    if (r.nextBoolean()) set(level, q.above(), Blocks.COBWEB.defaultBlockState());
                }
            }
            case "headstone" -> {
                set(level, p, Blocks.MOSSY_COBBLESTONE_WALL.defaultBlockState());
                if (r.nextInt(3) == 0) set(level, p.above(), Blocks.SOUL_LANTERN.defaultBlockState());
                if (r.nextBoolean()) set(level, p.north().below(), Blocks.SOUL_SOIL.defaultBlockState());
            }
            case "weights" -> {
                set(level, p, Blocks.POLISHED_DEEPSLATE_SLAB.defaultBlockState());
                if (r.nextBoolean()) {
                    for (int y = 0; y < 2; y++) {
                        set(level, p.east(2).above(y), Blocks.IRON_BARS.defaultBlockState());
                        set(level, p.west(2).above(y), Blocks.IRON_BARS.defaultBlockState());
                    }
                    set(level, p.east(2).above(2), Blocks.ANVIL.defaultBlockState());
                    set(level, p.west(2).above(2), Blocks.ANVIL.defaultBlockState());
                    set(level, p.above(2), Blocks.CHAIN.defaultBlockState().setValue(net.minecraft.world.level.block.ChainBlock.AXIS, Direction.Axis.X));
                    set(level, p.above(2).east(), Blocks.CHAIN.defaultBlockState().setValue(net.minecraft.world.level.block.ChainBlock.AXIS, Direction.Axis.X));
                    set(level, p.above(2).west(), Blocks.CHAIN.defaultBlockState().setValue(net.minecraft.world.level.block.ChainBlock.AXIS, Direction.Axis.X));
                } else {
                    set(level, p, Blocks.ANVIL.defaultBlockState());
                    set(level, p.east(), Reg.PROTEIN_TUB.get().defaultBlockState());
                }
            }
            default -> {
                return false;
            }
        }
        return true;
    }

    private void set(WorldGenLevel level, BlockPos p, BlockState s) {
        level.setBlock(p, s, 2);
    }

    /** Swap the top soil of this chunk, but only in columns that really are our biome. */
    private boolean ground(WorldGenLevel level, BlockPos origin, String biome) {
        BlockState top = switch (biome) {
            case "nico" -> Reg.CIRCUIT_TURF.get().defaultBlockState();
            case "murphy" -> Reg.NIGHTMARE_SOIL.get().defaultBlockState();
            default -> Reg.GYM_TURF.get().defaultBlockState();
        };
        int x0 = origin.getX() & ~15, z0 = origin.getZ() & ~15;
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        for (int x = x0; x < x0 + 16; x++) {
            for (int z = z0; z < z0 + 16; z++) {
                p.set(x, level.getHeight(Heightmap.Types.OCEAN_FLOOR_WG, x, z) - 1, z);
                if (!level.getBiome(p).is(Nicoverse.id(biome))) continue;
                BlockState s = level.getBlockState(p);
                if (s.is(BlockTags.DIRT) || s.is(BlockTags.SAND) || s.is(BlockTags.BASE_STONE_OVERWORLD)
                        || s.is(Blocks.GRAVEL) || s.is(Blocks.SNOW_BLOCK)) {
                    level.setBlock(p, top, 2);
                }
            }
        }
        return true;
    }
}
