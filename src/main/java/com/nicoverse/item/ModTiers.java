package com.nicoverse.item;

import com.nicoverse.Reg;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.item.Tier;
import net.minecraft.world.item.crafting.Ingredient;
import net.minecraftforge.common.ForgeTier;

public final class ModTiers {
    public static final Tier PIXEL = new ForgeTier(2, 600, 7.0F, 2.5F, 18, BlockTags.NEEDS_IRON_TOOL,
            () -> Ingredient.of(Reg.PIXEL_SHARD.get()));
    public static final Tier DREAM = new ForgeTier(3, 1600, 8.5F, 3.5F, 18, BlockTags.NEEDS_DIAMOND_TOOL,
            () -> Ingredient.of(Reg.DREAM_SHARD.get()));
    public static final Tier TITAN = new ForgeTier(4, 2600, 10.0F, 5.0F, 16, BlockTags.NEEDS_DIAMOND_TOOL,
            () -> Ingredient.of(Reg.TITAN_CHUNK.get()));
}
