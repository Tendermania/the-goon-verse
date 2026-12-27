package com.nicoverse.item;

import com.nicoverse.entity.KiBolt;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.SwordItem;
import net.minecraft.world.item.Tier;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

import java.util.List;

/** Jack Black's scythe: right-click throws a crescent of pink energy. */
public class ScytheItem extends SwordItem {
    public ScytheItem(Tier t, int damage, float speed, Properties p) {
        super(t, damage, speed, p);
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        if (!level.isClientSide) {
            Vec3 look = player.getLookAngle();
            KiBolt.fire(player, player.getEyePosition().add(look.scale(1.5)).add(0, -0.4, 0), look.scale(0.9),
                    KiBolt.CRESCENT, 12);
            level.playSound(null, player.blockPosition(), SoundEvents.TRIDENT_RIPTIDE_1, SoundSource.PLAYERS, 1, 1.5F);
            player.getCooldowns().addCooldown(this, 30);
            com.nicoverse.net.Net.weapon(player, WeaponMove.SCYTHE_REAP);
        }
        player.swing(hand);
        return InteractionResultHolder.sidedSuccess(player.getItemInHand(hand), level.isClientSide);
    }

    @Override
    public void appendHoverText(ItemStack s, Level l, List<Component> list, TooltipFlag f) {
        list.add(Component.translatable(getDescriptionId() + ".tip").withStyle(ChatFormatting.GRAY));
    }
}
