package com.nicoverse.world;

import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;

/** Block pixel art and giant glassware. */
public final class Memes {
    /** K black, W white, R red, B blue; anything else is the yellow background. */
    public static final String[][] ART = {
            {".........", "..K...K..", "..K...K..", ".........", ".K.....K.", "..KKKKK..", "........."},
            {".........", "KKKK.KKKK", "KWKK.KWKK", ".........", "..KKKKK..", ".KWWWWWK.", "..KKKKK.."},
            {".........", ".KK...KK.", ".........", "...KKK...", ".KKKKKKK.", ".KRRRRRK.", "..KKKKK.."},
            {".........", ".KK...KK.", ".BK...KB.", ".B.....B.", ".B.KKK.B.", "..K...K..", "........."},
            {".........", "K...KKK.K", "K...K.K.K", "K...K.K.K", "K...K.K..", "KKK.KKK.K", "........."},
    };

    private Memes() {
    }

    public static void billboard(WorldGenLevel level, BlockPos p, int which) {
        String[] art = ART[which];
        for (int x : new int[]{-3, 3}) for (int y = 0; y < 2; y++) level.setBlock(p.offset(x, y, 0), Blocks.OAK_FENCE.defaultBlockState(), 2);
        for (int row = 0; row < art.length; row++)
            for (int col = 0; col < art[row].length(); col++) {
                Block b = switch (art[row].charAt(col)) {
                    case 'K' -> Blocks.BLACK_CONCRETE;
                    case 'W' -> Blocks.WHITE_CONCRETE;
                    case 'R' -> Blocks.RED_CONCRETE;
                    case 'B' -> Blocks.BLUE_CONCRETE;
                    default -> Blocks.YELLOW_CONCRETE;
                };
                level.setBlock(p.offset(4 - col, 2 + art.length - 1 - row, 0), b.defaultBlockState(), 2);
            }
    }

    /** A round-bottomed flask of something bubbling. */
    public static void flask(WorldGenLevel level, BlockPos p, RandomSource r) {
        Block liquid = new Block[]{Blocks.LIME_STAINED_GLASS, Blocks.MAGENTA_STAINED_GLASS, Blocks.CYAN_STAINED_GLASS}[r.nextInt(3)];
        int R = 3;
        for (int x = -R; x <= R; x++)
            for (int y = 0; y <= R * 2; y++)
                for (int z = -R; z <= R; z++) {
                    double d = Math.sqrt(x * x + (y - R) * (y - R) + z * z);
                    if (d > R + 0.4) continue;
                    BlockPos q = p.offset(x, y, z);
                    if (d > R - 0.7) level.setBlock(q, Blocks.GLASS.defaultBlockState(), 2);
                    else if (y < R) level.setBlock(q, liquid.defaultBlockState(), 2);
                }
        level.setBlock(p.above(1), Blocks.SHROOMLIGHT.defaultBlockState(), 2);
        for (int y = R * 2; y < R * 2 + 4; y++)
            for (int x = -1; x <= 1; x++)
                for (int z = -1; z <= 1; z++)
                    level.setBlock(p.offset(x, y, z), x == 0 && z == 0 ? Blocks.AIR.defaultBlockState() : Blocks.GLASS.defaultBlockState(), 2);
    }
}
