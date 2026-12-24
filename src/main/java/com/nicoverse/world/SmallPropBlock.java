package com.nicoverse.world;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

public class SmallPropBlock extends Block {
    private final VoxelShape shape;

    public SmallPropBlock(Properties p, int width, int height) {
        super(p);
        double a = (16 - width) / 2.0;
        shape = Block.box(a, 0, a, 16 - a, height, 16 - a);
    }

    @Override
    public VoxelShape getShape(BlockState s, BlockGetter l, BlockPos p, CollisionContext c) {
        return shape;
    }
}
