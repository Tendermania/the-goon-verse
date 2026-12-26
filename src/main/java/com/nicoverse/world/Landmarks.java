package com.nicoverse.world;

import com.nicoverse.Reg;
import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LanternBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.structure.BoundingBox;

import java.util.List;

/**
 * The hand-designed buildings. Every entrance faces north (-z), every floor is one flat level
 * at y=0. Deterministic per chunk.
 */
public final class Landmarks {
    public static final List<String> KINDS = List.of("reddit_head", "roach_base", "clown_mansion", "hotel",
            "colosseum", "glass_village", "gym_castle", "gym_lounge", "church");

    private Landmarks() {
    }

    public static int radius(String kind) {
        return switch (kind) {
            case "church", "gym_castle", "colosseum" -> 33;
            case "roach_base", "clown_mansion" -> 27;
            case "glass_village" -> 24;
            case "reddit_head" -> 20;
            default -> 16;
        };
    }

    public static BoundingBox bounds(String kind, BlockPos a) {
        int r = radius(kind);
        return new BoundingBox(a.getX() - r, a.getY() - 12, a.getZ() - r, a.getX() + r, a.getY() + 56, a.getZ() + r);
    }

    public static void build(String kind, Canvas c) {
        switch (kind) {
            case "reddit_head" -> redditHead(c);
            case "roach_base" -> roachBase(c);
            case "clown_mansion" -> clownMansion(c);
            case "hotel" -> hotel(c);
            case "colosseum" -> arena(c);
            case "glass_village" -> glassVillage(c);
            case "gym_lounge" -> gymLounge(c);
            case "church" -> church(c);
            case "gym_castle" -> gymCastle(c);
            default -> { // a building from an older version: leave the ground as it is
            }
        }
    }

    private static BlockState b(Block block) {
        return block.defaultBlockState();
    }

    private static BlockState hanging(Block lantern) {
        return lantern.defaultBlockState().setValue(LanternBlock.HANGING, true);
    }

    private interface Floor {
        BlockState at(int x, int z);
    }

    /** A perfectly level slab of floor on solid footing, with the air above it cleared. */
    private static void pad(Canvas c, int rx, int rz, int height, BlockState footing, Floor floor) {
        for (int x = -rx; x <= rx; x++)
            for (int z = -rz; z <= rz; z++) {
                BlockState f = floor.at(x, z);
                if (f == null) continue;
                c.foundation(x, z, footing);
                c.set(x, 0, z, f);
                c.air(x, 1, z, x, height, z);
            }
    }

    /**
     * A gold throne against the back, facing north. The seat is a column whose top is three blocks
     * up, reached by two dais steps; the trader perches on its front edge.
     */
    private static <T extends net.minecraft.world.entity.Mob> void throne(Canvas c, int z, BlockState trim,
            BlockState velvet, net.minecraft.world.entity.EntityType<T> who) {
        BlockState gold = b(Reg.FOOLS_GOLD.get());
        c.fill(-5, 1, z - 3, 5, 1, z + 2, trim);
        c.fill(-3, 1, z - 2, 3, 1, z + 2, gold);
        c.fill(0, 1, z - 5, 0, 1, z - 4, velvet);
        c.fill(-1, 2, z, 1, 2, z + 1, gold);          // under the seat
        c.fill(-1, 2, z - 1, 1, 2, z - 1, velvet);    // foot rest
        c.fill(0, 3, z, 0, 3, z, gold);
        for (int side : new int[]{-2, 2}) {           // arm rests with lion-paw fronts
            c.fill(side, 2, z - 1, side, 3, z + 1, gold);
            c.set(side, 4, z - 1, b(Blocks.GOLD_BLOCK));
        }
        // towering back, flaring like a crown
        c.fill(-3, 2, z + 2, 3, 8, z + 2, gold);
        c.fill(-1, 4, z + 1, 1, 7, z + 1, velvet);
        for (int x = -3; x <= 3; x++) c.fill(x, 9, z + 2, x, 9 + (x == 0 ? 3 : Math.abs(x) == 3 ? 2 : Math.abs(x) % 2), z + 2, gold);
        c.set(0, 9, z + 1, b(Blocks.EMERALD_BLOCK));
        for (int x : new int[]{-4, 4}) {
            c.fill(x, 2, z + 2, x, 7, z + 2, b(Blocks.PURPUR_PILLAR));
            c.set(x, 8, z + 2, b(Blocks.SEA_LANTERN));
        }
        for (int x : new int[]{-5, 5}) {
            c.set(x, 2, z - 3, b(Blocks.SOUL_CAMPFIRE));
            c.set(x, 2, z + 1, gold);
            c.set(x, 3, z + 1, gold);
        }
        c.seat(who, 0, 4, z);
    }

    /** A hollow ellipsoid; {@code paint} chooses the shell block for each position. */
    private interface Paint {
        BlockState at(int x, int y, int z);
    }

    private static void dome(Canvas c, int rx, int ry, int rz, int cy, Paint paint, Floor floor) {
        for (int x = -rx; x <= rx; x++) {
            for (int z = -rz; z <= rz; z++) {
                if (sq(x, rx) + sq(z, rz) <= 1) {
                    c.foundation(x, z, b(Blocks.STONE_BRICKS));
                    c.set(x, 0, z, floor.at(x, z));
                }
                for (int y = 1; y <= cy + ry; y++) {
                    double v = sq(x, rx) + sq(y - cy, ry) + sq(z, rz);
                    if (v > 1.0) continue;
                    double inner = sq(x, rx - 1.6) + sq(y - cy, ry - 1.6) + sq(z, rz - 1.6);
                    c.set(x, y, z, inner > 1.0 ? paint.at(x, y, z) : b(Blocks.AIR));
                }
            }
        }
    }

    private static double sq(double v, double r) {
        return (v / r) * (v / r);
    }

    private static boolean disc(int x, int y, int cx, int cy, double r) {
        return (x - cx) * (x - cx) + (y - cy) * (y - cy) <= r * r;
    }

    // ------------------------------------------------------------ the Nico trader's mansion-head
    private static void redditHead(Canvas c) {
        BlockState white = b(Blocks.QUARTZ_BLOCK), gold = b(Blocks.GOLD_BLOCK);
        pad(c, 19, 19, 24, b(Blocks.STONE_BRICKS), (x, z) -> x * x + z * z > 370 ? null
                : Math.abs(x) <= 2 && z < 0 ? b(Blocks.RED_CONCRETE) : b(Blocks.SMOOTH_QUARTZ));
        dome(c, 16, 13, 14, 9, (x, y, z) -> {
            if (y == 1 || y == 16) return gold;
            if (z < 0) {
                for (int s : new int[]{-6, 6}) {
                    if (disc(x, y, s, 13, 2.2)) return b(Blocks.SHROOMLIGHT);
                    if (disc(x, y, s, 13, 3.4)) return b(Blocks.ORANGE_CONCRETE);
                }
                if (y >= 9 && y <= 10 && Math.abs(x) <= 7 && y == 9 + (x * x > 30 ? 1 : 0)) return gold;
            }
            return Math.floorMod(x, 8) == 0 && y > 3 ? b(Blocks.CHISELED_QUARTZ_BLOCK) : white;
        }, (x, z) -> Math.abs(x) <= 3 && z < 7 ? b(Blocks.RED_CONCRETE)
                : ((x + z) & 1) == 0 ? b(Blocks.POLISHED_BLACKSTONE) : b(Blocks.SMOOTH_QUARTZ));
        for (int side : new int[]{-1, 1})
            for (int x = -3; x <= 3; x++)
                for (int y = -3; y <= 3; y++)
                    if (x * x + y * y <= 10) c.fill(side * 16 + x / 2, 14 + y, -1, side * 16 + x / 2, 14 + y, 1, x * x + y * y <= 3 ? gold : white);
        for (int y = 22; y <= 29; y++) c.set((y - 22) / 2, y, 0, gold);
        c.fill(3, 29, -1, 5, 31, 1, b(Blocks.ORANGE_CONCRETE));
        // a tall, wide doorway with no step
        c.air(-3, 1, -17, 3, 7, -10);
        for (int x : new int[]{-4, 4}) {
            c.fill(x, 1, -14, x, 7, -14, b(Blocks.QUARTZ_PILLAR));
            c.set(x, 8, -14, b(Blocks.SEA_LANTERN));
        }
        for (int x : new int[]{-8, 8})
            for (int z : new int[]{-6, 2}) {
                c.fill(x, 1, z, x, 9, z, b(Blocks.QUARTZ_PILLAR));
                c.set(x, 10, z, b(Blocks.SHROOMLIGHT));
            }
        for (int z : new int[]{-6, 0, 6}) {
            c.fill(0, 19, z, 0, 20, z, b(Blocks.CHAIN));
            c.set(0, 18, z, hanging(Blocks.LANTERN));
            for (int x : new int[]{-1, 1}) c.set(x, 19, z, gold);
        }
        throne(c, 8, b(Blocks.POLISHED_BLACKSTONE), b(Blocks.RED_WOOL), Reg.GOLDEN_KING.get());
        c.chest(9, 1, 6, "reddit_head");
    }

    // ------------------------------------------------------------ Giga Nico Roach's estate
    private static void roachBase(Canvas c) {
        BlockState shell = b(Reg.ROACH_SCALE_BLOCK.get()), dark = b(Blocks.BROWN_TERRACOTTA), gold = b(Blocks.GOLD_BLOCK);
        RandomSource r = RandomSource.create(c.anchor().asLong());
        pad(c, 26, 26, 20, b(Blocks.COARSE_DIRT), (x, z) -> x * x + z * z > 690 ? null : b(Blocks.ROOTED_DIRT));
        dome(c, 25, 17, 25, 1, (x, y, z) -> {
            if (Math.abs(x) <= 1 || Math.floorMod(z, 8) == 0) return y > 12 ? gold : dark; // back seam and segments
            if (y >= 9 && y <= 11 && Math.floorMod(x + z, 7) < 2) return b(Blocks.ORANGE_STAINED_GLASS);
            return shell;
        }, (x, z) -> {
            int d = x * x + z * z;
            return d > 440 ? b(Blocks.PACKED_MUD) : d > 400 ? gold : Math.abs(x) <= 2 ? b(Blocks.RED_TERRACOTTA)
                    : ((x / 3 + z / 3) & 1) == 0 ? b(Blocks.PACKED_MUD) : b(Blocks.MUD_BRICKS);
        });
        c.air(-5, 1, -26, 5, 8, -19);
        for (int side : new int[]{-1, 1}) {
            c.fill(side * 6, 1, -24, side * 6, 9, -23, dark);
            c.set(side * 6, 10, -23, b(Blocks.SHROOMLIGHT));
            // giant antennae curling over the door
            for (int i = 0; i < 16; i++) c.set(side * (4 + i / 2), 16 + i - i * i / 14, -18 - i / 3, dark);
            // six bent legs bracing the dome
            for (int z : new int[]{-10, 2, 14})
                for (int i = 0; i < 6; i++) c.fill(side * (23 + i / 2), Math.max(1, 9 - i * 2), z, side * (23 + i / 2), 10 - i, z, dark);
            // pillars of the great hall
            for (int z : new int[]{-12, 0, 12}) {
                c.fill(side * 14, 1, z, side * 14, 10, z, b(Blocks.STRIPPED_MANGROVE_LOG));
                c.set(side * 14, 11, z, gold);
                c.set(side * 13, 8, z, b(Blocks.OCHRE_FROGLIGHT));
            }
            // feast tables and hoarded junk along the walls, well out of the fighting floor
            for (int z = -6; z <= 6; z += 2) c.set(side * 18, 1, z, b(z % 4 == 0 ? Blocks.CAKE : Blocks.BARREL));
            for (int i = 0; i < 40; i++) {
                int x = side * (13 + r.nextInt(6)), z = 10 + r.nextInt(7);
                c.fill(x, 1, z, x, 1 + r.nextInt(3), z, b(r.nextInt(3) == 0 ? Blocks.RAW_GOLD_BLOCK : r.nextBoolean() ? Blocks.HAY_BLOCK : Blocks.COMPOSTER));
            }
            // egg sacs
            for (int i = 0; i < 9; i++) c.fill(side * (15 + i % 3 * 2), 1, -15 + i / 3 * 2, side * (15 + i % 3 * 2), 1 + i % 2, -15 + i / 3 * 2, b(Blocks.OCHRE_FROGLIGHT));
        }
        // the boss's own throne: a split fig on a gold dais
        c.fill(-4, 1, 17, 4, 1, 20, gold);
        c.fill(-2, 2, 19, 2, 6, 20, b(Blocks.PURPLE_TERRACOTTA));
        c.fill(-1, 7, 20, 1, 8, 20, b(Blocks.PURPLE_TERRACOTTA));
        for (int y = 14; y <= 17; y++) c.set(0, y, 0, b(Blocks.CHAIN));
        c.set(0, 13, 0, b(Blocks.OCHRE_FROGLIGHT));
        c.chest(-3, 2, 18, "reddit_head");
        c.chest(3, 2, 18, "reddit_head");
        c.spawn(Reg.NICO_COCKROACH.get(), 0, 1, 8, 180);
    }

    // ------------------------------------------------------------ the professor's clown mansion
    private static void clownMansion(Canvas c) {
        BlockState white = b(Blocks.WHITE_CONCRETE), red = b(Blocks.RED_CONCRETE), yellow = b(Blocks.YELLOW_CONCRETE);
        int w = 22, d = 19, h = 15;
        pad(c, w + 2, d + 4, 32, b(Blocks.STONE_BRICKS), (x, z) -> Math.abs(x) >= w || Math.abs(z) >= d ? b(Blocks.PURPLE_CONCRETE)
                : ((Math.floorDiv(x, 3) + Math.floorDiv(z, 3)) & 1) == 0 ? b(Blocks.LIME_CONCRETE) : white);
        for (int x = -w; x <= w; x++)
            for (int z = -d; z <= d; z++) {
                boolean edge = Math.abs(x) == w || Math.abs(z) == d;
                if (edge) {
                    for (int y = 1; y <= h; y++) {
                        boolean window = y >= 5 && y <= 9 && Math.floorMod(x + z, 8) >= 3 && Math.floorMod(x + z, 8) <= 5;
                        c.set(x, y, z, window ? b(Blocks.LIGHT_BLUE_STAINED_GLASS) : Math.floorMod(x + z, 6) < 3 ? red : white);
                    }
                }
                // big-top roof
                int rise = Math.min(9, Math.min(w - Math.abs(x), d - Math.abs(z)));
                c.set(x, h + 1 + rise, z, Math.floorMod((int) Math.round(Math.atan2(z, x) * 8 / Math.PI), 2) == 0 ? red : yellow);
                if (edge) c.set(x, h + 1, z, yellow);
            }
        for (int x : new int[]{-w, w})
            for (int z : new int[]{-d, d}) {
                c.fill(x - 1, 1, z - 1, x + 1, h + 6, z + 1, b(Blocks.BLUE_CONCRETE));
                for (int i = 0; i < 5; i++) c.fill(x - 2 + i / 2, h + 7 + i, z - 2 + i / 2, x + 2 - i / 2, h + 7 + i, z + 2 - i / 2, b(i % 2 == 0 ? Blocks.MAGENTA_WOOL : Blocks.YELLOW_WOOL));
                c.set(x, h + 12, z, b(Blocks.SHROOMLIGHT));
            }
        // a huge clown face over a wide door
        c.air(-4, 1, -d, 4, 7, -d);
        for (int x = -10; x <= 10; x++)
            for (int y = 9; y <= 24; y++) {
                if (!disc(x, y, 0, 16, 8.3)) continue;
                BlockState s = white;
                if (disc(x, y, -3, 19, 1.6) || disc(x, y, 3, 19, 1.6)) s = b(Blocks.BLACK_CONCRETE);
                else if (disc(x, y, -3, 19, 2.8) || disc(x, y, 3, 19, 2.8)) s = b(Blocks.LIGHT_BLUE_CONCRETE);
                else if (y <= 13 && y >= 11 && Math.abs(x) <= 5 && y >= 11 + x * x / 14) s = red;
                c.set(x, y, -d - 1, s);
            }
        for (int x = -2; x <= 2; x++)
            for (int y = -2; y <= 2; y++)
                if (x * x + y * y <= 5) c.fill(x, 16 + y, -d - 3, x, 16 + y, -d - 2, red);
        for (int side : new int[]{-1, 1}) {
            for (int x = -3; x <= 3; x++)
                for (int y = -3; y <= 3; y++)
                    if (x * x + y * y <= 11) c.set(side * 10 + x, 20 + y, -d - 1, b(Blocks.LIME_WOOL));
            c.fill(side * 6, 1, -d - 2, side * 6, 6, -d - 2, b(Blocks.PEARLESCENT_FROGLIGHT));
            // inside: giant alphabet blocks, a cake tower, balloon bunches
            for (int z : new int[]{-10, 8}) {
                c.fill(side * 17, 1, z, side * 19, 3, z + 2, b(z < 0 ? Blocks.ORANGE_GLAZED_TERRACOTTA : Blocks.CYAN_GLAZED_TERRACOTTA));
                for (int y = 4; y <= 8; y++) c.set(side * 16, y - 3, z - 3, b(Blocks.CHAIN));
                c.fill(side * 16, 6, z - 3, side * 16, 7, z - 3, b(z < 0 ? Blocks.MAGENTA_WOOL : Blocks.YELLOW_WOOL));
            }
            c.set(side * 20, 1, 0, b(Blocks.JUKEBOX));
            c.set(side * 20, 2, 0, b(Blocks.CAKE));
        }
        for (int i = 0; i < 3; i++) c.fill(-3 + i, 1 + i, d - 6 + i, 3 - i, 1 + i, d - 1, b(i == 0 ? Blocks.PINK_WOOL : i == 1 ? Blocks.WHITE_WOOL : Blocks.RED_WOOL));
        c.set(0, 4, d - 3, b(Blocks.CAKE));
        // chalkboard: it is still a lecture hall to him
        c.fill(-8, 6, d - 1, 8, 11, d - 1, b(Blocks.GREEN_CONCRETE));
        for (int x = -6; x <= 6; x += 2) c.set(x, 8 + Math.floorMod(x, 3), d - 1, white);
        for (int x = -12; x <= 12; x += 8)
            for (int z = -10; z <= 10; z += 10) {
                int top = h + Math.min(9, Math.min(w - Math.abs(x), d - Math.abs(z)));
                c.fill(x, h - 1, z, x, top, z, b(Blocks.CHAIN));
                c.set(x, h - 2, z, b(((x + z) & 4) == 0 ? Blocks.OCHRE_FROGLIGHT : Blocks.VERDANT_FROGLIGHT));
            }
        c.chest(-20, 1, d - 2, "clown_head");
        c.chest(20, 1, d - 2, "clown_head");
        c.spawn(Reg.COMEDY_PROFESSOR.get(), 0, 1, 8, 180);
        c.spawn(Reg.JOKER.get(), -10, 1, 0, 180);
        c.spawn(Reg.JOKER.get(), 10, 1, 0, 180);
    }

    private static void hotel(Canvas c) {
        RandomSource r = RandomSource.create(c.anchor().asLong());
        int w = 10, d = 7;
        for (int x = -w; x <= w; x++)
            for (int z = -d; z <= d; z++) {
                c.foundation(x, z, b(Blocks.COBBLESTONE));
                boolean edge = Math.abs(x) == w || Math.abs(z) == d;
                boolean corner = Math.abs(x) == w && Math.abs(z) == d;
                for (int y = 0; y <= 15; y++) {
                    BlockState s;
                    if (y % 5 == 0) s = b(Blocks.DARK_OAK_PLANKS);
                    else if (corner) s = b(Blocks.STRIPPED_DARK_OAK_LOG);
                    else if (edge) {
                        boolean window = (y % 5 == 2 || y % 5 == 3) && Math.floorMod(x + z, 4) == 0;
                        s = window ? b(r.nextInt(3) == 0 ? Blocks.AIR : Blocks.GRAY_STAINED_GLASS)
                                : b(r.nextInt(7) == 0 ? Blocks.CRACKED_STONE_BRICKS : r.nextInt(6) == 0 ? Blocks.MOSSY_STONE_BRICKS : Blocks.STONE_BRICKS);
                    } else s = b(Blocks.AIR);
                    // holes where the building has rotted (never in the ground floor or the bed room)
                    if (y == 15 && r.nextInt(8) == 0) s = b(Blocks.AIR);
                    c.set(x, y, z, s);
                }
                if (!edge && r.nextInt(12) == 0) c.set(x, 1 + 5 * r.nextInt(3), z, b(Blocks.COBWEB));
            }
        c.air(-1, 1, -d, 1, 3, -d);
        // sign over the door
        c.fill(-4, 6, -d - 1, 4, 6, -d - 1, b(Blocks.BLACK_CONCRETE));
        for (int x = -3; x <= 3; x += 2) c.set(x, 6, -d - 1, b(x == 1 ? Blocks.BLACK_CONCRETE : Blocks.PURPLE_STAINED_GLASS));
        // stairs up the west side
        for (int floor = 0; floor < 2; floor++)
            for (int i = 0; i < 5; i++) {
                int z = -d + 2 + i + floor * 5;
                c.air(-w + 1, floor * 5 + 5, z, -w + 2, floor * 5 + 5, z);
                c.fill(-w + 1, floor * 5 + 1 + i, z, -w + 2, floor * 5 + 1 + i, z, b(Blocks.DARK_OAK_PLANKS));
            }
        // corridor walls and the special room at the back of the top floor
        c.fill(-3, 11, 1, w - 1, 14, 1, b(Blocks.PURPLE_TERRACOTTA));
        c.air(2, 11, 1, 3, 12, 1);
        c.fill(2, 11, 4, 3, 11, 5, b(Reg.HOTEL_BED.get()));
        c.fill(2, 11, 6, 3, 11, 6, b(Blocks.WHITE_WOOL));
        c.set(1, 11, 6, b(Blocks.BARREL));
        c.set(1, 12, 6, b(Blocks.SOUL_LANTERN));
        c.set(0, 14, 3, b(Blocks.SOUL_LANTERN).setValue(LanternBlock.HANGING, true));
        for (int y : new int[]{4, 9}) c.set(0, y, 0, b(Blocks.SOUL_LANTERN).setValue(LanternBlock.HANGING, true));
        c.chest(w - 1, 1, d - 1, "hotel");
        c.chest(w - 1, 6, -d + 1, "hotel");
        c.chest(-3, 11, 6, "hotel");
    }

    // ------------------------------------------------------------ MurphyQuest's cracked arena
    private static void arena(Canvas c) {
        RandomSource r = RandomSource.create(c.anchor().asLong());
        Block[] stone = {Blocks.STONE_BRICKS, Blocks.STONE_BRICKS, Blocks.CRACKED_STONE_BRICKS, Blocks.ANDESITE, Blocks.POLISHED_ANDESITE};
        BlockState[] wear = new BlockState[65 * 65];
        for (int i = 0; i < wear.length; i++) wear[i] = b(stone[r.nextInt(stone.length)]);
        // cracks wander out from the centre
        for (int i = 0; i < 9; i++) {
            double a = Math.PI * 2 * i / 9 + r.nextDouble() * 0.4, x = 0, z = 0;
            int length = 9 + r.nextInt(12);
            for (int s = 0; s < length; s++) {
                a += (r.nextDouble() - 0.5) * 0.9;
                x += Math.cos(a);
                z += Math.sin(a);
                if (Math.abs(x) < 30 && Math.abs(z) < 30) wear[((int) Math.round(x) + 32) * 65 + (int) Math.round(z) + 32] =
                        b(s < length / 2 ? Blocks.POLISHED_BLACKSTONE : Blocks.CRACKED_DEEPSLATE_TILES);
            }
        }
        for (int x = -32; x <= 32; x++)
            for (int z = -32; z <= 32; z++) {
                double dist = Math.sqrt(x * x + z * z);
                if (dist > 31.6) continue;
                c.foundation(x, z, b(Blocks.STONE));
                if (dist > 24.5) { // the dead ring
                    c.set(x, 0, z, b(Reg.DECAY_GRASS.get()));
                    c.set(x, -1, z, b(Blocks.DIRT));
                    c.air(x, 1, z, x, 12, z);
                    if (r.nextInt(14) == 0) c.set(x, 1, z, b(Blocks.DEAD_BUSH));
                    continue;
                }
                BlockState f = wear[(x + 32) * 65 + z + 32];
                if (dist < 2.2) f = b(Blocks.GILDED_BLACKSTONE);
                else if (Math.abs(dist - 12) < 0.6) f = b(Blocks.CHISELED_STONE_BRICKS);
                c.set(x, 0, z, f);
                c.air(x, 1, z, x, 18, z);
                if (dist >= 19) { // tiered, crumbling stands
                    int tier = Math.min(4, (int) (dist - 19));
                    c.fill(x, 1, z, x, tier + 1, z, b(tier % 2 == 0 ? Blocks.STONE_BRICKS : Blocks.DEEPSLATE_BRICKS));
                }
                if (dist >= 23) { // broken outer wall
                    double a = Math.atan2(z, x);
                    int sector = Math.floorMod((int) Math.round(a * 23 / 1.6), 5);
                    int top = 8 + (int) Math.round(Math.sin(a * 5) * 3 + Math.sin(a * 13) * 2);
                    c.fill(x, 1, z, x, top, z, b(sector == 0 ? Blocks.DEEPSLATE_TILES : Blocks.STONE_BRICKS));
                    if (sector == 2 || sector == 3) c.air(x, 6, z, x, 8, z);
                    if (sector == 0) c.set(x, top + 1, z, b(Blocks.SOUL_LANTERN));
                }
            }
        c.air(-4, 1, -26, 4, 8, -17);
        c.air(-4, 1, 17, 4, 8, 26);
        for (int i = 0; i < 6; i++) { // toppled and standing pillars
            double a = Math.PI * 2 * (i + 0.5) / 6;
            int x = (int) Math.round(Math.cos(a) * 16), z = (int) Math.round(Math.sin(a) * 16);
            int top = i % 3 == 0 ? 2 : 6 + r.nextInt(3);
            c.fill(x - 1, 1, z - 1, x + 1, 1, z + 1, b(Blocks.POLISHED_DEEPSLATE));
            c.fill(x, 2, z, x, top, z, b(Blocks.DEEPSLATE_TILES));
            if (i % 3 != 0) c.set(x, top + 1, z, b(Blocks.SHROOMLIGHT));
            else for (int k = 2; k < 6; k++) c.set(x + (x > 0 ? -k : k), 1, z, b(Blocks.DEEPSLATE_TILES));
        }
        c.chest(-2, 1, 21, "colosseum");
        c.chest(2, 1, 21, "colosseum");
        c.spawn(Reg.MURPHYQUEST.get(), 0, 1, 9, 180);
    }

    // ------------------------------------------------------------ the glassblowers' village
    private static void glassHut(Canvas c, int ox, int oz, Block glass, boolean doorSouth) {
        for (int x = -4; x <= 4; x++)
            for (int z = -4; z <= 4; z++) {
                if (x * x + z * z > 19) continue;
                c.foundation(ox + x, oz + z, b(Blocks.STONE));
                c.set(ox + x, 0, oz + z, b(Blocks.STRIPPED_BIRCH_WOOD));
                for (int y = 1; y <= 8; y++) {
                    double v = x * x + z * z + (y - 2) * (y - 2) * 0.8;
                    c.set(ox + x, y, oz + z, v <= 19 && v > 10 ? b(y == 2 ? Blocks.WAXED_COPPER_BLOCK : glass) : b(Blocks.AIR));
                }
            }
        int door = doorSouth ? 1 : -1;
        c.air(ox, 1, oz + door * 3, ox, 2, oz + door * 4);
        // bottleneck chimney
        for (int y = 7; y <= 10; y++)
            for (int x = -1; x <= 1; x++)
                for (int z = -1; z <= 1; z++) c.set(ox + x, y, oz + z, x == 0 && z == 0 ? b(Blocks.AIR) : b(glass));
        c.set(ox, 7, oz, b(Blocks.VERDANT_FROGLIGHT));
        c.set(ox + 2, 1, oz, b(Blocks.BREWING_STAND));
        c.set(ox - 2, 1, oz, b(Blocks.WATER_CAULDRON));
    }

    private static void glassVillage(Canvas c) {
        pad(c, 23, 23, 16, b(Blocks.STONE), (x, z) -> x * x + z * z > 530 ? null
                : Math.abs(x) <= 1 || Math.abs(z) <= 1 ? b(Blocks.DIRT_PATH) : b(Blocks.GRASS_BLOCK));
        glassHut(c, -13, -12, Blocks.LIME_STAINED_GLASS, true);
        glassHut(c, 13, -12, Blocks.LIGHT_BLUE_STAINED_GLASS, true);
        glassHut(c, -13, 12, Blocks.MAGENTA_STAINED_GLASS, false);
        glassHut(c, 13, 12, Blocks.ORANGE_STAINED_GLASS, false);
        // the great bubbler in the square
        for (int x = -5; x <= 5; x++)
            for (int y = 0; y <= 10; y++)
                for (int z = -5; z <= 5; z++) {
                    double d = Math.sqrt(x * x + (y - 5) * (y - 5) + z * z);
                    if (d <= 5.2 && d > 4.2) c.set(x, y + 1, z, b(Blocks.GLASS));
                    else if (d <= 4.2 && y < 4) c.set(x, y + 1, z, b(Blocks.WATER));
                }
        c.set(0, 2, 0, b(Blocks.SEA_LANTERN));
        for (int y = 11; y <= 19; y++)
            for (int x = -1; x <= 1; x++)
                for (int z = -1; z <= 1; z++) c.set(x, y, z, x == 0 && z == 0 ? b(Blocks.AIR) : b(Blocks.GLASS));
        for (int i = 0; i < 9; i++) c.fill(3 + i, 3 + i, 0, 4 + i, 3 + i, 0, b(Blocks.CYAN_STAINED_GLASS)); // the stem
        c.chest(-15, 1, -12, "hotel");
        for (int[] at : new int[][]{{-12, -12}, {12, -12}, {-12, 12}, {12, 12}, {-7, 0}, {7, 3}}) {
            c.spawn(Reg.BONG_WALKER.get(), at[0], 1, at[1], 180);
        }
        c.spawn(Reg.CHILL_PUP.get(), 0, 1, -9, 180);
    }

    // ------------------------------------------------------------ the High Roller's members' lounge
    private static void gymLounge(Canvas c) {
        BlockState black = b(Blocks.BLACK_CONCRETE), gold = b(Blocks.GOLD_BLOCK);
        int w = 13, d = 13;
        pad(c, w + 1, d + 3, 16, b(Blocks.STONE_BRICKS), (x, z) -> Math.abs(x) <= 2 && z < 4 ? b(Blocks.RED_CONCRETE)
                : ((x + z) & 1) == 0 ? b(Blocks.POLISHED_BLACKSTONE) : b(Blocks.QUARTZ_BLOCK));
        for (int x = -w; x <= w; x++)
            for (int z = -d; z <= d; z++) {
                boolean edge = Math.abs(x) == w || Math.abs(z) == d;
                if (edge) for (int y = 1; y <= 12; y++) c.set(x, y, z, y == 12 || y == 1 || Math.floorMod(x + z, 6) == 0 ? gold
                        : y >= 4 && y <= 8 ? b(Blocks.TINTED_GLASS) : black);
                c.set(x, 13, z, edge ? gold : black);
            }
        c.air(-3, 1, -d, 3, 6, -d);
        for (int x = -4; x <= 4; x++) c.set(x, 8, -d - 1, b(Math.floorMod(x, 2) == 0 ? Blocks.SHROOMLIGHT : Blocks.GOLD_BLOCK));
        for (int side : new int[]{-1, 1}) {
            for (int z : new int[]{-8, -3, 2}) { // racks of golden plates
                c.set(side * 10, 1, z, b(Blocks.POLISHED_BLACKSTONE_WALL));
                c.set(side * 10, 2, z, b(Blocks.LIGHTNING_ROD));
                c.set(side * 11, 1, z + 1, b(Reg.PROTEIN_TUB.get()));
            }
            c.fill(side * 9, 1, 6, side * 11, 1, 8, b(Blocks.RED_WOOL)); // velvet loungers
            for (int z : new int[]{-6, 4}) c.set(side * 6, 12, z, b(Blocks.PEARLESCENT_FROGLIGHT));
        }
        c.chest(-11, 1, 11, "gym_castle");
        throne(c, 9, b(Blocks.POLISHED_BLACKSTONE), b(Blocks.PURPLE_WOOL), Reg.HIGH_ROLLER.get());
    }

    // ------------------------------------------------------------ Jagg's fortress
    private static void gymCastle(Canvas c) {
        BlockState wall = b(Blocks.DEEPSLATE_BRICKS), trim = b(Blocks.POLISHED_DEEPSLATE), red = b(Blocks.RED_WOOL), gold = b(Blocks.GOLD_BLOCK);
        int r = 27, h = 22;
        pad(c, 32, 32, 40, wall, (x, z) -> Math.abs(x) >= r || Math.abs(z) >= r ? b(Blocks.COBBLED_DEEPSLATE)
                : Math.abs(x) <= 3 && z < 14 ? b(Blocks.RED_CONCRETE)
                : ((Math.floorDiv(x, 4) + Math.floorDiv(z, 4)) & 1) == 0 ? b(Blocks.POLISHED_ANDESITE) : b(Blocks.SMOOTH_STONE));
        for (int i = -r; i <= r; i++) {
            for (int[] p : new int[][]{{i, -r}, {i, r}, {-r, i}, {r, i}}) {
                c.fill(p[0], 1, p[1], p[0], h, p[1], wall);
                if (Math.floorMod(i, 9) == 0) c.fill(p[0], 1, p[1], p[0], h + 2, p[1], trim);
                if (Math.floorMod(i, 9) >= 4 && Math.floorMod(i, 9) <= 5) c.fill(p[0], 8, p[1], p[0], 16, p[1], b(Blocks.RED_STAINED_GLASS));
                if ((i & 1) == 0) c.set(p[0], h + 1, p[1], wall);
            }
        }
        for (int sx : new int[]{-1, 1})
            for (int sz : new int[]{-1, 1})
                for (int x = -5; x <= 5; x++)
                    for (int z = -5; z <= 5; z++) {
                        double d = Math.sqrt(x * x + z * z);
                        if (d > 5.3) continue;
                        int tx = sx * r + x, tz = sz * r + z;
                        c.foundation(tx, tz, wall);
                        c.fill(tx, 1, tz, tx, h + 9, tz, d > 4 ? wall : b(Blocks.AIR));
                        if (d > 4 && ((x + z) & 1) == 0) c.set(tx, h + 10, tz, trim);
                        for (int y = 0; y < 8; y++) if (d <= 5.3 - y * 0.7 && d > 4.3 - y * 0.7) c.set(tx, h + 11 + y, tz, b(Blocks.RED_NETHER_BRICKS));
                        if (x == 0 && z == 0) c.set(tx, h + 19, tz, gold);
                    }
        // gatehouse
        c.air(-6, 1, -r, 6, 13, -r);
        for (int x : new int[]{-8, 8}) {
            c.fill(x - 1, 1, -r - 2, x + 1, h + 6, -r, trim);
            c.set(x, h + 7, -r - 1, b(Blocks.SHROOMLIGHT));
        }
        for (int x = -6; x <= 6; x++) c.set(x, 14, -r - 1, x % 2 == 0 ? gold : trim);
        // a giant barbell over the gate
        c.fill(-7, 18, -r - 1, 7, 18, -r - 1, b(Blocks.IRON_BLOCK));
        for (int x : new int[]{-6, -5, 5, 6}) c.fill(x, 16, -r - 2, x, 20, -r - 1, b(Blocks.BLACK_CONCRETE));
        // great hall: two rows of banner pillars and hanging chandeliers
        for (int x : new int[]{-17, 17}) {
            for (int z = -17; z <= 17; z += 17) {
                c.fill(x - 1, 1, z - 1, x + 1, 1, z + 1, trim);
                c.fill(x, 2, z, x, 17, z, trim);
                c.set(x, 18, z, b(Blocks.SHROOMLIGHT));
                c.fill(x, 8, z - 1, x, 13, z - 1, red);
            }
            for (int z = -20; z <= 20; z += 8) {
                c.set(x + (x > 0 ? 7 : -7), 1, z, b(Blocks.POLISHED_BLACKSTONE_WALL));
                c.set(x + (x > 0 ? 7 : -7), 1, z + 2, b(Reg.PROTEIN_TUB.get()));
            }
            c.chest(x + (x > 0 ? 8 : -8), 1, 24, "gym_castle");
        }
        for (int x : new int[]{-9, 9})
            for (int z : new int[]{-12, 6}) {
                c.fill(x, h - 3, z, x, h, z, b(Blocks.CHAIN));
                c.set(x, h - 4, z, b(Blocks.PEARLESCENT_FROGLIGHT));
            }
        // the champion's podium at the back
        for (int i = 0; i < 3; i++) c.fill(-10 + i * 2, 1 + i, 19 + i * 2, 10 - i * 2, 1 + i, 26, i == 2 ? gold : trim);
        c.fill(-3, 4, 25, 3, 10, 26, gold);
        c.fill(-2, 4, 25, 2, 8, 25, red);
        c.spawn(Reg.JAGG.get(), 0, 1, 10, 180);
        c.spawn(Reg.CRASHOUT.get(), -12, 1, -6, 180);
        c.spawn(Reg.CRASHOUT.get(), 12, 1, -6, 180);
    }

    // ------------------------------------------------------------ Jack Black's cathedral
    private static void church(Canvas c) {
        BlockState wall = b(Blocks.SMOOTH_QUARTZ), dark = b(Blocks.POLISHED_BLACKSTONE_BRICKS), pink = b(Blocks.PINK_STAINED_GLASS),
                gold = b(Blocks.GOLD_BLOCK), purple = b(Blocks.PURPLE_STAINED_GLASS);
        int w = 18, d = 28, h = 24;
        pad(c, w + 3, d + 4, 54, dark, (x, z) -> Math.abs(x) <= 3 ? b(Blocks.PINK_CONCRETE) : Math.abs(x) == 4 ? gold
                : ((x + z) & 1) == 0 ? b(Blocks.POLISHED_BLACKSTONE) : b(Blocks.QUARTZ_BRICKS));
        for (int x = -w; x <= w; x++)
            for (int z = -d; z <= d; z++) {
                if (Math.abs(x) == w || Math.abs(z) == d) {
                    for (int y = 1; y <= h; y++) {
                        int bay = Math.floorMod(Math.abs(x) == w ? z : x, 7);
                        boolean window = bay >= 2 && bay <= 4 && y >= 5 && y <= (bay == 3 ? 19 : 17);
                        c.set(x, y, z, window ? (y % 5 == 0 ? purple : pink) : wall);
                    }
                }
                // steep vaulted roof
                int top = h + (w - Math.abs(x)) * 2 / 3;
                c.set(x, top + 1, z, x == 0 ? gold : dark);
                if (Math.abs(x) < w) c.set(x, top, z, dark);
                if (Math.abs(z) == d && Math.abs(x) < w) c.fill(x, h + 1, z, x, top, z, wall);
            }
        for (int side : new int[]{-1, 1}) {
            for (int z = -21; z <= 21; z += 7) { // flying buttresses outside, columns within
                for (int i = 0; i < 3; i++) c.fill(side * (w + 1 + i), 1, z, side * (w + 1 + i), h - 6 - i * 5, z, dark);
                c.fill(side * 12, 1, z, side * 12, h + 2, z, b(Blocks.QUARTZ_PILLAR));
                c.set(side * 12, h + 3, z, b(Blocks.SHROOMLIGHT));
                c.set(side * 11, 9, z, b(Blocks.SOUL_LANTERN));
                c.set(side * 11, 8, z, b(Blocks.END_ROD));
                // pews, kept to the aisles so the nave stays open
                for (int x = 13; x <= 16; x++) c.set(side * x, 1, z + 3, b(Blocks.DARK_OAK_STAIRS));
            }
            // twin towers with spires
            int tx = side * 14;
            for (int x = -4; x <= 4; x++)
                for (int z = -4; z <= 4; z++) {
                    boolean shell = Math.abs(x) == 4 || Math.abs(z) == 4;
                    if (shell) c.fill(tx + x, 1, -d + z, tx + x, h + 12, -d + z, Math.abs(x) == 4 && Math.abs(z) == 4 ? dark : wall);
                    if (shell && Math.abs(x) <= 1 ^ Math.abs(z) <= 1) c.fill(tx + x, h + 4, -d + z, tx + x, h + 9, -d + z, pink);
                    for (int y = 0; y < 14; y++) {
                        double reach = 4.6 - y * 0.34;
                        double m = Math.max(Math.abs(x), Math.abs(z));
                        if (m <= reach && m > reach - 1.2) c.set(tx + x, h + 13 + y, -d + z, dark);
                    }
                }
            c.fill(tx, h + 27, -d, tx, h + 29, -d, b(Blocks.END_ROD));
            c.set(tx, h + 26, -d, gold);
        }
        // great doors and rose window
        c.air(-4, 1, -d, 4, 9, -d);
        for (int x = -5; x <= 5; x++) c.set(x, 10, -d - 1, gold);
        for (int x = -8; x <= 8; x++)
            for (int y = -8; y <= 8; y++) {
                double r = Math.sqrt(x * x + y * y);
                if (r > 7.6) continue;
                boolean spoke = x == 0 || y == 0 || Math.abs(x) == Math.abs(y);
                c.set(x, 20 + y, -d, r > 6.4 || r < 1.5 ? gold : spoke ? wall : r > 4 ? purple : pink);
            }
        // altar beneath a burning sigil
        for (int i = 0; i < 3; i++) c.fill(-9 + i * 2, 1 + i, d - 9 + i * 2, 9 - i * 2, 1 + i, d - 1, i == 2 ? gold : wall);
        for (int y = 6; y <= 22; y++) c.set(0, y, d - 1, b(Blocks.PEARLESCENT_FROGLIGHT));
        for (int x = -6; x <= 6; x++) c.set(x, 16, d - 1, b(Blocks.PEARLESCENT_FROGLIGHT));
        for (int x : new int[]{-7, 7}) c.set(x, 2, d - 7, b(Blocks.SOUL_CAMPFIRE));
        for (int z = -16; z <= 16; z += 16) {
            c.fill(0, h + 4, z, 0, h + w * 2 / 3 - 1, z, b(Blocks.CHAIN));
            c.set(0, h + 3, z, b(Blocks.PEARLESCENT_FROGLIGHT));
        }
        c.chest(-6, 1, d - 10, "sky_shrine");
        c.chest(6, 1, d - 10, "sky_shrine");
        c.spawn(Reg.JACK_BLACK.get(), 0, 1, 12, 180);
    }
}
