package com.nicoverse.world;

import com.nicoverse.Reg;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LanternBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.levelgen.structure.BoundingBox;

import java.util.List;

/** The six hand-designed buildings. Every entrance faces north (-z). Deterministic per chunk. */
public final class Landmarks {
    public static final List<String> KINDS = List.of("reddit_head", "clown_head", "bling_palace", "hotel",
            "colosseum", "gym_castle", "sky_shrine");

    private Landmarks() {
    }

    public static int radius(String kind) {
        return switch (kind) {
            case "colosseum" -> 24;
            case "sky_shrine" -> 20;
            case "gym_castle" -> 22;
            case "reddit_head", "clown_head" -> 18;
            default -> 13;
        };
    }

    public static BoundingBox bounds(String kind, BlockPos a) {
        int r = radius(kind);
        return new BoundingBox(a.getX() - r, a.getY() - 12, a.getZ() - r, a.getX() + r, a.getY() + 36, a.getZ() + r);
    }

    public static void build(String kind, Canvas c) {
        switch (kind) {
            case "reddit_head" -> redditHead(c);
            case "clown_head" -> clownHead(c);
            case "bling_palace" -> blingPalace(c);
            case "hotel" -> hotel(c);
            case "colosseum" -> colosseum(c);
            case "sky_shrine" -> skyShrine(c);
            default -> gymCastle(c);
        }
    }

    /** An open-air dais ringed by broken pillars: where the god trains. */
    private static void skyShrine(Canvas c) {
        BlockState white = b(Blocks.SMOOTH_QUARTZ), dark = b(Blocks.POLISHED_BLACKSTONE), gold = b(Blocks.GOLD_BLOCK);
        for (int x = -18; x <= 18; x++) {
            for (int z = -18; z <= 18; z++) {
                double d = Math.sqrt(x * x + z * z);
                if (d > 18.3) continue;
                c.foundation(x, z, b(Blocks.STONE_BRICKS));
                boolean spoke = x == 0 || z == 0 || Math.abs(x) == Math.abs(z);
                BlockState floor = d > 16.5 ? dark : Math.abs(d - 11) < 0.6 ? b(Blocks.PINK_CONCRETE) : d < 2.5 ? gold
                        : spoke ? dark : white;
                c.set(x, 0, z, floor);
                c.air(x, 1, z, x, 14, z);
            }
        }
        for (int i = 0; i < 8; i++) {
            double a = Math.PI * 2 * (i + 0.5) / 8;
            int x = (int) Math.round(Math.cos(a) * 15), z = (int) Math.round(Math.sin(a) * 15);
            int top = 5 + (i * 3) % 5;
            c.fill(x - 1, 1, z - 1, x + 1, 1, z + 1, dark);
            c.fill(x, 2, z, x, top, z, b(Blocks.QUARTZ_PILLAR));
            c.set(x, top + 1, z, gold);
            c.set(x, top + 2, z, b(Blocks.END_ROD));
            c.set(x, top + 5, z, b(Reg.RGB_CRYSTAL.get()));
        }
        c.chest(-13, 1, 3, "sky_shrine");
        c.chest(13, 1, 3, "sky_shrine");
        c.spawn(Reg.JACK_BLACK.get(), 0, 1, 4, 180);
    }

    private static BlockState b(Block block) {
        return block.defaultBlockState();
    }

    /** A hollow ellipsoid; {@code paint} chooses the shell block for each position. */
    private interface Paint {
        BlockState at(int x, int y, int z);
    }

    private static void dome(Canvas c, int rx, int ry, int rz, int cy, Paint paint, BlockState floor) {
        for (int x = -rx; x <= rx; x++) {
            for (int z = -rz; z <= rz; z++) {
                if (sq(x, rx) + sq(z, rz) <= 1) {
                    c.foundation(x, z, b(Blocks.STONE_BRICKS));
                    c.set(x, 0, z, floor);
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

    // ------------------------------------------------------------ a forum-mascot style head
    private static void redditHead(Canvas c) {
        BlockState white = b(Blocks.WHITE_CONCRETE), orange = b(Blocks.ORANGE_CONCRETE);
        dome(c, 15, 11, 13, 10, (x, y, z) -> {
            if (z < 0) {
                if (disc(x, y, -6, 12, 3.2) || disc(x, y, 6, 12, 3.2)) return orange;
                if (y >= 4 && y <= 7 && Math.abs(x) <= 7 && Math.abs(y - (4 + x * x / 16)) <= 0) return b(Blocks.BLACK_CONCRETE);
            }
            return white;
        }, b(Blocks.LIGHT_GRAY_CONCRETE));
        // ears
        for (int side : new int[]{-1, 1}) {
            for (int x = -3; x <= 3; x++)
                for (int y = -3; y <= 3; y++)
                    if (x * x + y * y <= 10) c.fill(side * 15 + x / 2, 14 + y, -1, side * 15 + x / 2, 14 + y, 1, white);
        }
        // bent antenna with its orange bulb
        for (int y = 20; y <= 27; y++) c.set((y - 20) / 2, y, 0, b(Blocks.BLACK_CONCRETE));
        c.fill(3, 27, -1, 5, 29, 1, orange);
        // doorway through the mouth side
        c.air(-2, 1, -14, 2, 4, -9);
        for (int x : new int[]{-8, 8})
            for (int z : new int[]{-6, 6}) c.set(x, 1, z, b(Reg.NEON_BLOCK.get()));
        c.chest(-9, 1, 3, "reddit_head");
        c.chest(9, 1, 3, "reddit_head");
        c.spawn(Reg.NICO_COCKROACH.get(), 0, 1, 2, 180);
    }

    private static void clownHead(Canvas c) {
        BlockState white = b(Blocks.WHITE_CONCRETE), red = b(Blocks.RED_CONCRETE), blue = b(Blocks.LIGHT_BLUE_CONCRETE);
        dome(c, 14, 12, 13, 11, (x, y, z) -> {
            if (y >= 17 && (Math.abs(x) > 6 || z > 2)) return b(((x + y + z) & 3) == 0 ? Blocks.LIME_WOOL : Blocks.GREEN_WOOL);
            if (z < 0) {
                if (disc(x, y, -5, 14, 1.5) || disc(x, y, 5, 14, 1.5)) return b(Blocks.BLACK_CONCRETE);
                if (Math.abs(Math.abs(x) - 5) * 2 + Math.abs(y - 14) <= 7) return blue;
                if (y >= 3 && y <= 7 && Math.abs(x) <= 8 && y <= 4 + x * x / 14 + 1 && y >= 3 + x * x / 14 - 1) return red;
            }
            return white;
        }, b(Blocks.PURPLE_CONCRETE));
        // big red nose
        for (int x = -3; x <= 3; x++)
            for (int y = -3; y <= 3; y++)
                for (int z = -3; z <= 0; z++)
                    if (x * x + y * y + z * z <= 10) c.set(x, 10 + y, -13 + z, red);
        // curly side tufts
        for (int side : new int[]{-1, 1})
            for (int x = -4; x <= 4; x++)
                for (int y = -4; y <= 4; y++)
                    for (int z = -4; z <= 4; z++)
                        if (x * x + y * y + z * z <= 17 && ((x + y + z) & 1) == 0)
                            c.set(side * 14 + x, 17 + y, z, b(Blocks.GREEN_WOOL));
        c.air(-2, 1, -15, 2, 5, -9);
        for (int x = -9; x <= 9; x += 3) c.set(x, 0, 0, b(Blocks.SHROOMLIGHT));
        for (int x = -6; x <= 6; x += 12)
            for (int z = -6; z <= 6; z += 12) {
                c.fill(x, 1, z, x, 2, z, b(Blocks.BOOKSHELF));
                c.set(x, 3, z, b(Blocks.LANTERN));
            }
        c.chest(-8, 1, 4, "clown_head");
        c.chest(8, 1, 4, "clown_head");
        c.spawn(Reg.COMEDY_PROFESSOR.get(), 0, 1, 3, 180);
        c.spawn(Reg.JOKER.get(), -5, 1, -2, 180);
        c.spawn(Reg.JOKER.get(), 5, 1, -2, 180);
    }

    /** Shared throne: seat at y+2, facing north. */
    private static void throne(Canvas c, int z, BlockState trim) {
        c.fill(-3, 1, z - 1, 3, 1, z + 2, trim);
        c.fill(-2, 2, z + 1, 2, 7, z + 1, b(Blocks.GOLD_BLOCK));
        c.fill(-1, 3, z + 1, 1, 6, z + 1, b(Blocks.RED_WOOL));
        c.fill(-2, 2, z, -2, 3, z, b(Blocks.GOLD_BLOCK));
        c.fill(2, 2, z, 2, 3, z, b(Blocks.GOLD_BLOCK));
        c.set(-2, 8, z + 1, b(Blocks.GLOWSTONE));
        c.set(2, 8, z + 1, b(Blocks.GLOWSTONE));
        c.set(0, 8, z + 1, b(Blocks.EMERALD_BLOCK));
        c.set(0, 1, z, b(Blocks.RED_WOOL));
    }

    private static void hall(Canvas c, int r, int h, BlockState wall, BlockState pillar, BlockState floor, BlockState roof) {
        for (int x = -r; x <= r; x++)
            for (int z = -r; z <= r; z++) {
                c.foundation(x, z, b(Blocks.POLISHED_BLACKSTONE_BRICKS));
                c.set(x, 0, z, ((x + z) & 1) == 0 ? floor : b(Blocks.POLISHED_BLACKSTONE));
                boolean edge = Math.abs(x) == r || Math.abs(z) == r;
                for (int y = 1; y <= h; y++) c.set(x, y, z, edge ? wall : b(Blocks.AIR));
                c.set(x, h + 1, z, roof);
                if (edge && ((x + z) & 1) == 0) c.set(x, h + 2, z, pillar);
            }
        for (int x = -r; x <= r; x += r / 2)
            for (int z : new int[]{-r, r}) {
                c.fill(x, 1, z, x, h + 2, z, pillar);
                c.fill(z, 1, x, z, h + 2, x, pillar);
            }
        c.air(-2, 1, -r, 2, 5, -r);
        for (int x = -r + 3; x <= r - 3; x += 6)
            for (int z = -r + 3; z <= r - 3; z += 6)
                c.set(x, h, z, b(Blocks.LANTERN).setValue(LanternBlock.HANGING, true));
    }

    private static void blingPalace(Canvas c) {
        hall(c, 10, 9, b(Blocks.BLACK_CONCRETE), b(Blocks.GOLD_BLOCK), b(Blocks.GILDED_BLACKSTONE), b(Blocks.POLISHED_BLACKSTONE));
        c.fill(-1, 0, -10, 1, 0, 3, b(Blocks.RED_CONCRETE));
        throne(c, 5, b(Blocks.GOLD_BLOCK));
        for (int x : new int[]{-8, 8}) {
            c.fill(x, 1, 6, x, 2, 8, b(Blocks.GOLD_BLOCK));
            c.set(x, 3, 7, b(Blocks.DIAMOND_BLOCK));
            c.set(x, 1, 0, b(Blocks.EMERALD_BLOCK));
            c.set(x, 2, 0, b(Blocks.SEA_LANTERN));
            c.chest(x, 1, 4, "bling_palace");
        }
        c.spawn(Reg.GOLDEN_KING.get(), 0, 2, 5, 180);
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

    private static void colosseum(Canvas c) {
        for (int x = -22; x <= 22; x++)
            for (int z = -22; z <= 22; z++) {
                double dist = Math.sqrt(x * x + z * z);
                if (dist > 22.4) continue;
                c.foundation(x, z, b(Blocks.SANDSTONE));
                c.set(x, 0, z, b(dist < 15 ? Blocks.SAND : Blocks.SMOOTH_SANDSTONE));
                if (dist < 15) c.set(x, -1, z, b(Blocks.SANDSTONE));
                for (int y = 1; y <= 12; y++) c.set(x, y, z, b(Blocks.AIR));
                if (dist >= 15) { // stepped seating
                    int tier = Math.min(6, (int) (dist - 15));
                    c.fill(x, 1, z, x, tier + 1, z, b(tier % 2 == 0 ? Blocks.SMOOTH_SANDSTONE : Blocks.CUT_SANDSTONE));
                }
                if (dist >= 21) { // arcaded outer wall
                    double a = Math.atan2(z, x);
                    boolean pillar = Math.floorMod((int) Math.round(a * 22 / 1.6), 3) == 0;
                    c.fill(x, 1, z, x, 13, z, b(Blocks.SMOOTH_SANDSTONE));
                    if (!pillar) {
                        c.air(x, 3, z, x, 5, z);
                        c.air(x, 9, z, x, 11, z);
                    } else c.set(x, 14, z, b(Blocks.CHISELED_SANDSTONE));
                }
            }
        // north and south gates
        c.air(-2, 1, -23, 2, 5, -14);
        c.air(-2, 1, 14, 2, 5, 23);
        for (int x : new int[]{-10, 10})
            for (int z : new int[]{-10, 10}) {
                c.fill(x, 1, z, x, 4, z, b(Blocks.QUARTZ_PILLAR));
                c.set(x, 5, z, b(Blocks.SHROOMLIGHT));
            }
        c.chest(-1, 1, 20, "colosseum");
        c.set(4, 1, 0, b(Blocks.TNT));
        c.set(-4, 1, 0, b(Blocks.TNT));
        c.spawn(Reg.MURPHYQUEST.get(), 0, 1, 7, 180);
    }

    private static void gymCastle(Canvas c) {
        BlockState wall = b(Blocks.DEEPSLATE_BRICKS), trim = b(Blocks.POLISHED_DEEPSLATE), red = b(Blocks.RED_WOOL);
        int r = 17;
        hall(c, r, 15, wall, trim, b(Blocks.POLISHED_ANDESITE), trim);
        c.air(-3, 1, -r, 3, 7, -r);
        for (int sx : new int[]{-1, 1})
            for (int sz : new int[]{-1, 1})
                for (int x = -3; x <= 3; x++)
                    for (int z = -3; z <= 3; z++) {
                        int tx = sx * r + x, tz = sz * r + z;
                        boolean edge = Math.abs(x) == 3 || Math.abs(z) == 3;
                        c.foundation(tx, tz, wall);
                        c.fill(tx, 1, tz, tx, 22, tz, edge ? wall : b(Blocks.AIR));
                        if (edge && ((x + z) & 1) == 0) c.set(tx, 23, tz, trim);
                        if (x == 0 && z == 0) c.set(tx, 1, tz, b(Blocks.GLOWSTONE));
                    }
        c.fill(-2, 0, -r, 2, 0, 9, red);
        for (int x : new int[]{-8, 8}) {
            for (int z = -8; z <= 8; z += 8) {
                c.fill(x, 1, z, x, 9, z, trim);
                c.set(x, 10, z, b(Blocks.SHROOMLIGHT));
                c.set(x, 5, z - 1, red);
                c.set(x, 4, z - 1, red);
            }
            c.set(x + (x > 0 ? 4 : -4), 1, -4, b(Blocks.ANVIL));
            c.set(x + (x > 0 ? 4 : -4), 1, 4, b(Reg.PROTEIN_TUB.get()));
            c.chest(x + (x > 0 ? 6 : -6), 1, 12, "gym_castle");
        }
        throne(c, 12, trim);
        c.spawn(Reg.JAGG.get(), 0, 1, 6, 180);
        c.spawn(Reg.CRASHOUT.get(), -6, 1, -6, 180);
        c.spawn(Reg.CRASHOUT.get(), 6, 1, -6, 180);
        // the High Roller's own little alcove by the gate, safely outside the fight
        c.fill(5, 0, -r - 5, 11, 0, -r - 1, b(Blocks.GILDED_BLACKSTONE));
        for (int x = 5; x <= 11; x++) c.foundation(x, -r - 3, wall);
        c.air(5, 1, -r - 5, 11, 5, -r - 1);
        c.set(8, 1, -r - 2, b(Blocks.GOLD_BLOCK));
        c.fill(7, 1, -r - 1, 9, 3, -r - 1, b(Blocks.GOLD_BLOCK));
        c.set(6, 1, -r - 2, b(Blocks.GLOWSTONE));
        c.set(10, 1, -r - 2, b(Blocks.GLOWSTONE));
        c.spawn(Reg.HIGH_ROLLER.get(), 8, 2, -r - 2, 180);
    }
}
