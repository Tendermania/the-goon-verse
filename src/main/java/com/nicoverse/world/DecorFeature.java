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
import net.minecraft.world.level.block.Block;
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
            case "data_tree" -> dataTree(level, r, p);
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
                    set(level, p.east(2).above(2), Blocks.BLACK_WOOL.defaultBlockState());
                    set(level, p.west(2).above(2), Blocks.BLACK_WOOL.defaultBlockState());
                    set(level, p.above(2), Blocks.CHAIN.defaultBlockState().setValue(net.minecraft.world.level.block.ChainBlock.AXIS, Direction.Axis.X));
                    set(level, p.above(2).east(), Blocks.CHAIN.defaultBlockState().setValue(net.minecraft.world.level.block.ChainBlock.AXIS, Direction.Axis.X));
                    set(level, p.above(2).west(), Blocks.CHAIN.defaultBlockState().setValue(net.minecraft.world.level.block.ChainBlock.AXIS, Direction.Axis.X));
                } else {
                    set(level, p, Blocks.POLISHED_BLACKSTONE_WALL.defaultBlockState());
                    set(level, p.east(), Reg.PROTEIN_TUB.get().defaultBlockState());
                }
            }
            case "punch_bag" -> {
                for (int y = 0; y < 5; y++) set(level, p.above(y), Blocks.IRON_BARS.defaultBlockState());
                set(level, p.above(4).east(), Blocks.POLISHED_DEEPSLATE_SLAB.defaultBlockState());
                set(level, p.above(4).east(2), Blocks.POLISHED_DEEPSLATE_SLAB.defaultBlockState());
                set(level, p.above(3).east(2), Blocks.CHAIN.defaultBlockState());
                set(level, p.above(2).east(2), Blocks.RED_WOOL.defaultBlockState());
                set(level, p.above().east(2), Blocks.RED_TERRACOTTA.defaultBlockState());
            }
            case "treadmill" -> {
                for (int z = 0; z < 3; z++) set(level, p.south(z), Blocks.BLACK_CARPET.defaultBlockState());
                for (int y = 0; y < 2; y++) set(level, p.north().above(y), Blocks.IRON_BARS.defaultBlockState());
                set(level, p.north().above(2), Blocks.OBSERVER.defaultBlockState());
            }
            case "trophy_stand" -> {
                for (int x = -1; x <= 1; x++) set(level, p.east(x), Blocks.QUARTZ_BRICKS.defaultBlockState());
                set(level, p.above(), Blocks.QUARTZ_PILLAR.defaultBlockState());
                set(level, p.above(2), Reg.FOOLS_GOLD.get().defaultBlockState());
                set(level, p.above().east(), Blocks.YELLOW_CANDLE.defaultBlockState());
                set(level, p.above().west(), Blocks.YELLOW_CANDLE.defaultBlockState());
            }
            case "water_cooler" -> {
                set(level, p, Blocks.SMOOTH_QUARTZ.defaultBlockState());
                set(level, p.above(), Blocks.LIGHT_BLUE_STAINED_GLASS.defaultBlockState());
                set(level, p.above(2), Blocks.QUARTZ_SLAB.defaultBlockState());
                set(level, p.east(), Blocks.FLOWER_POT.defaultBlockState());
            }
            case "mini_ring" -> {
                for (int x = -3; x <= 3; x++)
                    for (int z = -3; z <= 3; z++) {
                        boolean corner = Math.abs(x) == 3 && Math.abs(z) == 3;
                        set(level, p.offset(x, 0, z), corner ? Blocks.POLISHED_BLACKSTONE_WALL.defaultBlockState()
                                : (Math.abs(x) == 3 || Math.abs(z) == 3 ? Blocks.RED_CARPET : Blocks.WHITE_CARPET).defaultBlockState());
                        if (corner) set(level, p.offset(x, 1, z), Blocks.LANTERN.defaultBlockState());
                    }
            }
            case "mirror_wall" -> {
                for (int x = -3; x <= 3; x++)
                    for (int y = 0; y < 4; y++)
                        set(level, p.offset(x, y, 0), (Math.abs(x) == 3 || y == 3 ? Blocks.POLISHED_DEEPSLATE : Blocks.LIGHT_BLUE_STAINED_GLASS).defaultBlockState());
                set(level, p.offset(-2, 0, 1), Reg.PROTEIN_TUB.get().defaultBlockState());
            }
            case "ki_crater" -> { // where somebody landed far too hard
                for (int x = -4; x <= 4; x++)
                    for (int z = -4; z <= 4; z++) {
                        double d = Math.sqrt(x * x + z * z) + r.nextDouble() * 0.6;
                        BlockPos q = p.offset(x, -1, z);
                        if (d < 2.2) set(level, q, (r.nextInt(3) == 0 ? Blocks.CRYING_OBSIDIAN : Blocks.BLACKSTONE).defaultBlockState());
                        else if (d < 3.4) set(level, q, Blocks.COARSE_DIRT.defaultBlockState());
                        else if (d < 4.4 && r.nextInt(3) == 0) set(level, q.above(), Blocks.COBBLED_DEEPSLATE_SLAB.defaultBlockState());
                    }
                set(level, p, Blocks.PINK_CANDLE.defaultBlockState().setValue(net.minecraft.world.level.block.CandleBlock.LIT, true));
            }
            case "dumbbell_row" -> {
                for (int i = 0; i < 4; i++) {
                    BlockPos q = p.east(i * 2 - 3);
                    set(level, q, Blocks.POLISHED_BASALT.defaultBlockState().setValue(RotatedPillarBlock.AXIS, Direction.Axis.Z));
                    set(level, q.south(), Blocks.POLISHED_BLACKSTONE_BUTTON.defaultBlockState());
                }
            }
            case "server_rack" -> {
                int h = 3 + r.nextInt(2);
                for (int y = 0; y < h; y++) {
                    set(level, p.above(y), Blocks.BLACK_CONCRETE.defaultBlockState());
                    set(level, p.east().above(y), y % 2 == 0 ? Reg.NEON_BLOCK.get().defaultBlockState() : Blocks.IRON_BLOCK.defaultBlockState());
                }
                set(level, p.above(h), Blocks.LIGHTNING_ROD.defaultBlockState());
            }
            case "sat_dish" -> {
                for (int y = 0; y < 3; y++) set(level, p.above(y), Blocks.IRON_BARS.defaultBlockState());
                for (int x = -2; x <= 2; x++)
                    for (int z = -2; z <= 2; z++) {
                        int d = Math.abs(x) + Math.abs(z);
                        if (d < 4) set(level, p.offset(x, 3 + (d > 1 ? 1 : 0), z), Blocks.SMOOTH_QUARTZ.defaultBlockState());
                    }
                set(level, p.above(4), Blocks.END_ROD.defaultBlockState());
            }
            case "egg_clutch" -> {
                for (int i = 0; i < 6; i++) {
                    BlockPos q = p.offset(r.nextInt(3) - 1, 0, r.nextInt(3) - 1);
                    set(level, q, Blocks.BROWN_MUSHROOM_BLOCK.defaultBlockState());
                    if (r.nextBoolean()) set(level, q.above(), Blocks.OCHRE_FROGLIGHT.defaultBlockState());
                }
            }
            case "balloons" -> {
                Block[] colors = {Blocks.RED_WOOL, Blocks.YELLOW_WOOL, Blocks.LIGHT_BLUE_WOOL, Blocks.LIME_WOOL, Blocks.MAGENTA_WOOL};
                for (int i = 0; i < 3; i++) {
                    BlockPos q = p.offset(i * 2 - 2, 0, r.nextInt(3) - 1);
                    int h = 3 + r.nextInt(3);
                    for (int y = 0; y < h; y++) set(level, q.above(y), Blocks.CHAIN.defaultBlockState());
                    BlockState c = colors[r.nextInt(colors.length)].defaultBlockState();
                    set(level, q.above(h), c);
                    set(level, q.above(h + 1), c);
                }
            }
            case "jack_box" -> {
                for (int x = 0; x < 2; x++)
                    for (int y = 0; y < 2; y++)
                        for (int z = 0; z < 2; z++) set(level, p.offset(x, y, z), ((x + y + z) % 2 == 0 ? Blocks.RED_CONCRETE : Blocks.YELLOW_CONCRETE).defaultBlockState());
                for (int y = 2; y < 4; y++) set(level, p.above(y), Blocks.IRON_BARS.defaultBlockState());
                set(level, p.above(4), Blocks.CARVED_PUMPKIN.defaultBlockState());
                set(level, p.above(5), Blocks.PURPLE_WOOL.defaultBlockState());
            }
            case "meme_board" -> Memes.billboard(level, p, r.nextInt(Memes.ART.length));
            case "candy_tree" -> {
                int h = 3 + r.nextInt(3);
                for (int y = 0; y < h; y++) set(level, p.above(y), (y % 2 == 0 ? Blocks.WHITE_CONCRETE : Blocks.RED_CONCRETE).defaultBlockState());
                Block top = new Block[]{Blocks.PINK_WOOL, Blocks.LIGHT_BLUE_WOOL, Blocks.YELLOW_WOOL}[r.nextInt(3)];
                for (int x = -2; x <= 2; x++)
                    for (int y = -1; y <= 2; y++)
                        for (int z = -2; z <= 2; z++)
                            if (x * x + y * y + z * z <= 5) set(level, p.offset(x, h + y, z), top.defaultBlockState());
            }
            case "gibbet" -> {
                for (int y = 0; y < 5; y++) set(level, p.above(y), Blocks.DARK_OAK_FENCE.defaultBlockState());
                for (int x = 1; x <= 2; x++) set(level, p.above(4).east(x), Blocks.DARK_OAK_PLANKS.defaultBlockState());
                set(level, p.above(3).east(2), Blocks.CHAIN.defaultBlockState());
                set(level, p.above(2).east(2), Blocks.SOUL_LANTERN.defaultBlockState().setValue(net.minecraft.world.level.block.LanternBlock.HANGING, true));
            }
            case "crypt" -> {
                for (int x = -2; x <= 2; x++)
                    for (int z = -2; z <= 2; z++) {
                        boolean wall = Math.abs(x) == 2 || Math.abs(z) == 2;
                        for (int y = 0; y < 3; y++) set(level, p.offset(x, y, z), wall && !(z == -2 && x == 0 && y < 2)
                                ? (r.nextBoolean() ? Blocks.MOSSY_STONE_BRICKS : Blocks.CRACKED_STONE_BRICKS).defaultBlockState()
                                : Blocks.AIR.defaultBlockState());
                        set(level, p.offset(x, 3, z), Blocks.DEEPSLATE_TILE_SLAB.defaultBlockState());
                    }
                set(level, p.south(), Blocks.SOUL_LANTERN.defaultBlockState());
                set(level, p.south().west(), Blocks.COBWEB.defaultBlockState());
            }
            case "giant_flask" -> Memes.flask(level, p, r);
            case "tube_arch" -> {
                BlockState glass = (r.nextBoolean() ? Blocks.LIGHT_BLUE_STAINED_GLASS : Blocks.LIME_STAINED_GLASS).defaultBlockState();
                int half = 3 + r.nextInt(3);
                for (int x = -half; x <= half; x++) {
                    int y = (int) Math.round(Math.sqrt(Math.max(0, 1 - (x * x) / (double) (half * half))) * half);
                    int next = (int) Math.round(Math.sqrt(Math.max(0, 1 - Math.pow(Math.min(half, Math.abs(x) + 1) / (double) half, 2))) * half);
                    for (int i = Math.min(y, next); i <= y; i++) set(level, p.offset(x, i, 0), glass);
                }
            }
            default -> {
                return false;
            }
        }
        return true;
    }

    /** A cable-bark trunk on spreading roots, two or three boughs, and ragged glowing crowns with trailing strands. */
    private void dataTree(WorldGenLevel level, RandomSource r, BlockPos p) {
        BlockState trunk = Reg.DATA_TRUNK.get().defaultBlockState();
        int h = 6 + r.nextInt(4);
        for (int y = 0; y < h; y++) set(level, p.above(y), trunk);
        for (Direction d : Direction.Plane.HORIZONTAL) {
            if (r.nextInt(3) != 0) set(level, p.relative(d), trunk.setValue(RotatedPillarBlock.AXIS, d.getAxis()));
        }
        crown(level, r, p.above(h), 2);
        int boughs = 2 + r.nextInt(2), turn = r.nextInt(4);
        for (int i = 0; i < boughs; i++) {
            Direction d = Direction.from2DDataValue(turn + i);
            BlockPos q = p.above(h - 3 - i % 2);
            for (int step = 0; step < 2; step++) {
                q = q.relative(d);
                set(level, q, trunk.setValue(RotatedPillarBlock.AXIS, d.getAxis()));
            }
            set(level, q.above(), trunk);
            crown(level, r, q.above(2), 1);
        }
    }

    private void crown(WorldGenLevel level, RandomSource r, BlockPos c, int radius) {
        BlockState leaves = Reg.DATA_LEAVES.get().defaultBlockState();
        for (int x = -radius; x <= radius; x++)
            for (int y = -1; y <= radius; y++)
                for (int z = -radius; z <= radius; z++) {
                    double d = x * x + z * z + y * y * 1.8;
                    if (d > radius * radius + 0.8 || (d > radius * radius - 0.5 && r.nextInt(3) == 0)) continue;
                    BlockPos q = c.offset(x, y, z);
                    if (level.getBlockState(q).isAir()) set(level, q, leaves);
                }
        set(level, c, Reg.NEON_BLOCK.get().defaultBlockState()); // a lit core showing through the gaps
        for (Direction d : Direction.Plane.HORIZONTAL) { // trailing strands
            if (r.nextInt(3) == 0) continue;
            BlockPos q = c.relative(d, radius).below();
            for (int i = 0, n = 1 + r.nextInt(radius + 1); i < n && level.getBlockState(q.below(i)).isAir(); i++) {
                set(level, q.below(i), leaves);
            }
        }
    }

    private void set(WorldGenLevel level, BlockPos p, BlockState s) {
        level.setBlock(p, s, 2);
    }

    /** Swap the top soil of this chunk, but only in columns that really are our biome. */
    private boolean ground(WorldGenLevel level, BlockPos origin, String biome) {
        BlockState top = switch (biome) {
            case "nico" -> Reg.CIRCUIT_TURF.get().defaultBlockState();
            case "fun" -> Reg.CONFETTI_TURF.get().defaultBlockState();
            case "murphy" -> Reg.NIGHTMARE_SOIL.get().defaultBlockState();
            default -> Reg.GYM_TURF.get().defaultBlockState();
        };
        int x0 = origin.getX() & ~15, z0 = origin.getZ() & ~15;
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        for (int x = x0; x < x0 + 16; x++) {
            for (int z = z0; z < z0 + 16; z++) {
                p.set(x, level.getHeight(Heightmap.Types.OCEAN_FLOOR_WG, x, z) - 1, z);
                if (!level.getBiome(p).is(Nicoverse.id(biome.equals("fun") ? "nico_fun" : biome))) continue;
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
