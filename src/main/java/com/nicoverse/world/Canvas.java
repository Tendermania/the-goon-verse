package com.nicoverse.world;

import com.nicoverse.Nicoverse;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.RandomizableContainerBlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.structure.BoundingBox;

import javax.annotation.Nullable;

/**
 * Drawing surface for landmarks, in coordinates relative to the anchor. During
 * world generation {@code clip} is the chunk being built; for commands it is null.
 */
public record Canvas(ServerLevelAccessor level, BlockPos anchor, @Nullable BoundingBox clip) {
    private boolean inside(BlockPos p) {
        return clip == null || clip.isInside(p);
    }

    public void set(int x, int y, int z, BlockState s) {
        BlockPos p = anchor.offset(x, y, z);
        if (inside(p)) level.setBlock(p, s, 2);
    }

    public void fill(int x0, int y0, int z0, int x1, int y1, int z1, BlockState s) {
        for (int x = x0; x <= x1; x++)
            for (int y = y0; y <= y1; y++)
                for (int z = z0; z <= z1; z++) set(x, y, z, s);
    }

    public void air(int x0, int y0, int z0, int x1, int y1, int z1) {
        fill(x0, y0, z0, x1, y1, z1, Blocks.AIR.defaultBlockState());
    }

    /** Solid support down to the terrain so nothing floats. */
    public void foundation(int x, int z, BlockState s) {
        for (int y = -1; y > -12; y--) {
            BlockPos p = anchor.offset(x, y, z);
            if (!inside(p)) return;
            BlockState there = level.getBlockState(p);
            if (there.isSolidRender(level, p)) return;
            level.setBlock(p, s, 2);
        }
    }

    public void chest(int x, int y, int z, String loot) {
        set(x, y, z, Blocks.CHEST.defaultBlockState());
        BlockPos p = anchor.offset(x, y, z);
        if (inside(p) && level.getBlockEntity(p) instanceof RandomizableContainerBlockEntity chest) {
            chest.setLootTable(Nicoverse.id("chests/" + loot), p.asLong());
        }
    }

    /** A trader perched on the front edge of a throne seat whose top is {@code top} blocks above the anchor. */
    public <T extends Mob> void seat(EntityType<T> type, int x, int top, int z) {
        BlockPos p = anchor.offset(x, top, z);
        if (!inside(p)) return;
        T mob = type.create(level.getLevel());
        if (mob == null) return;
        mob.moveTo(p.getX() + 0.5, p.getY() - 0.56, p.getZ() + 0.12, 180, 0);
        mob.yHeadRot = 180;
        mob.yBodyRot = 180;
        mob.setNoGravity(true);
        mob.setPersistenceRequired();
        level.addFreshEntity(mob);
    }

    public <T extends Mob> void spawn(EntityType<T> type, int x, int y, int z, float yaw) {
        BlockPos p = anchor.offset(x, y, z);
        if (!inside(p)) return;
        T mob = type.create(level.getLevel());
        if (mob == null) return;
        mob.moveTo(p.getX() + 0.5, p.getY(), p.getZ() + 0.5, yaw, 0);
        mob.yHeadRot = yaw;
        mob.yBodyRot = yaw;
        mob.finalizeSpawn(level, level.getCurrentDifficultyAt(p), MobSpawnType.STRUCTURE, null, null);
        mob.setPersistenceRequired();
        level.addFreshEntityWithPassengers(mob);
    }
}
