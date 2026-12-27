package com.nicoverse.item;

import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.world.entity.item.ItemEntity;
import org.joml.Vector3f;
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

    /** Lying on the ground it sheds violet light: a slow spiral, with the odd white spark rising. */
    @Override
    public boolean onEntityItemUpdate(ItemStack stack, ItemEntity drop) {
        Level level = drop.level();
        if (level.isClientSide) {
            double turn = drop.tickCount * 0.25;
            for (int arm = 0; arm < 2; arm++) {
                double a = turn + arm * Math.PI, rise = (drop.tickCount + arm * 12) % 24 / 24.0;
                level.addParticle(VIOLET, drop.getX() + Math.cos(a) * 0.75, drop.getY() + 0.1 + rise * 1.3,
                        drop.getZ() + Math.sin(a) * 0.75, 0, 0, 0);
            }
            if (drop.tickCount % 4 == 0) {
                level.addParticle(ParticleTypes.END_ROD, drop.getRandomX(2), drop.getY() + level.random.nextDouble(),
                        drop.getRandomZ(2), 0, 0.03, 0);
            }
        }
        return false;
    }

    private static final DustParticleOptions VIOLET = new DustParticleOptions(new Vector3f(0.75F, 0.3F, 1.0F), 1.2F);

    @Override
    public void appendHoverText(ItemStack s, Level l, List<Component> list, TooltipFlag f) {
        list.add(Component.translatable(getDescriptionId() + ".tip").withStyle(ChatFormatting.GRAY));
    }
}
