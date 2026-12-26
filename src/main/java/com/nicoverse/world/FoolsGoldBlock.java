package com.nicoverse.world;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.FluidState;

/** It looks expensive. It bites. */
public class FoolsGoldBlock extends Block {
    public FoolsGoldBlock(Properties p) {
        super(p);
    }

    private static void zap(Level level, BlockPos pos, Player player, float damage) {
        if (level.isClientSide || player.isCreative()) return;
        player.hurt(level.damageSources().magic(), damage);
        ((ServerLevel) level).sendParticles(ParticleTypes.ELECTRIC_SPARK, pos.getX() + 0.5, pos.getY() + 0.5,
                pos.getZ() + 0.5, 20, 0.6, 0.6, 0.6, 0.1);
    }

    @Override
    public void attack(BlockState state, Level level, BlockPos pos, Player player) {
        zap(level, pos, player, 2);
    }

    @Override
    public boolean onDestroyedByPlayer(BlockState state, Level level, BlockPos pos, Player player, boolean harvest, FluidState fluid) {
        zap(level, pos, player, 4);
        return super.onDestroyedByPlayer(state, level, pos, player, harvest, fluid);
    }
}
