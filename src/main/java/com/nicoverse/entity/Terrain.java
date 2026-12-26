package com.nicoverse.entity;

import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.item.FallingBlockEntity;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

/** Ground that reacts to heavy attacks: some blocks shatter, others are thrown up and fall back into place. */
public final class Terrain {
    private Terrain() {
    }

    public static boolean breakable(Level level, BlockPos p) {
        if (!level.getGameRules().getBoolean(GameRules.RULE_MOBGRIEFING)) return false;
        BlockState s = level.getBlockState(p);
        float hard = s.getDestroySpeed(level, p);
        return !s.isAir() && s.getFluidState().isEmpty() && !s.hasBlockEntity() && hard >= 0 && hard <= 3.0F;
    }

    /** Turn one block into a loose one with the given velocity. It settles wherever it lands. */
    public static FallingBlockEntity fling(Level level, BlockPos p, Vec3 velocity) {
        if (!breakable(level, p)) return null;
        FallingBlockEntity f = FallingBlockEntity.fall(level, p, level.getBlockState(p));
        f.dropItem = false;
        f.setDeltaMovement(velocity);
        f.hurtMarked = true;
        return f;
    }

    /** The highest solid block within a few steps of this height, or null. */
    public static BlockPos surface(Level level, double x, double y, double z) {
        BlockPos.MutableBlockPos p = BlockPos.containing(x, y + 2, z).mutable();
        for (int i = 0; i < 7; i++, p.move(0, -1, 0)) {
            if (!level.getBlockState(p).getCollisionShape(level, p).isEmpty()
                    && level.getBlockState(p.above()).getCollisionShape(level, p.above()).isEmpty()) return p.immutable();
        }
        return null;
    }

    /** A burst: surface blocks around the centre either break or leap into the air. */
    public static void burst(Level level, Vec3 center, double radius, double force) {
        int r = (int) Math.ceil(radius), thrown = 0;
        for (int x = -r; x <= r; x++) {
            for (int z = -r; z <= r; z++) {
                double d = Math.sqrt(x * x + z * z);
                if (d > radius || level.random.nextFloat() > 0.45F) continue;
                BlockPos at = surface(level, center.x + x, center.y - 1, center.z + z);
                if (at == null || !breakable(level, at)) continue;
                if (level.random.nextInt(5) == 0) level.destroyBlock(at, false);
                else if (thrown++ < 24) {
                    fling(level, at, new Vec3(x * 0.03, force * (1.1 - d / (radius * 2)) + level.random.nextDouble() * 0.15, z * 0.03));
                }
            }
        }
    }

    /** Level the ground around a point so both sides have room to move again. */
    public static void flatten(Level level, BlockPos floor, int radius) {
        for (BlockPos p : BlockPos.betweenClosed(floor.offset(-radius, 0, -radius), floor.offset(radius, 4, radius))) {
            int dx = p.getX() - floor.getX(), dz = p.getZ() - floor.getZ();
            if (dx * dx + dz * dz <= radius * radius && breakable(level, p)) level.destroyBlock(p.immutable(), false);
        }
    }
}
