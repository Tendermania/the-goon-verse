package com.nicoverse.item;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Enemy;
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
        if (player.isShiftKeyDown()) {
            if (level instanceof ServerLevel server) {
                riftReap(server, player);
                player.getCooldowns().addCooldown(this, 160);
                com.nicoverse.net.Net.weapon(player, WeaponMove.SCYTHE_REAP);
            }
        } else if (!level.isClientSide) {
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

    /** Sneak + right-click: tears the air open around you, drags foes in and cuts them all at once. */
    private static void riftReap(ServerLevel level, Player player) {
        Vec3 c = player.position();
        for (int ring = 1; ring <= 3; ring++) {
            double r = ring * 2.3;
            for (int i = 0; i < ring * 22; i++) {
                double a = Math.PI * 2 * i / (ring * 22);
                level.sendParticles(VIOLET, c.x + Math.cos(a) * r, c.y + 0.4 + ring * 0.25, c.z + Math.sin(a) * r, 1, 0, 0, 0, 0);
            }
        }
        level.sendParticles(ParticleTypes.REVERSE_PORTAL, c.x, c.y + 1, c.z, 140, 1.5, 0.8, 1.5, 0.25);
        level.sendParticles(ParticleTypes.SWEEP_ATTACK, c.x, c.y + 1, c.z, 14, 2.5, 0.3, 2.5, 0);
        for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, player.getBoundingBox().inflate(7),
                e -> e instanceof Enemy && e.isAlive())) {
            e.hurt(level.damageSources().playerAttack(player), 12);
            Vec3 pull = c.subtract(e.position()).multiply(1, 0, 1).normalize().scale(0.9);
            e.push(pull.x, 0.35, pull.z);
            e.hurtMarked = true;
        }
        level.playSound(null, player.blockPosition(), SoundEvents.END_PORTAL_SPAWN, SoundSource.PLAYERS, 0.5F, 1.8F);
        level.playSound(null, player.blockPosition(), SoundEvents.PLAYER_ATTACK_SWEEP, SoundSource.PLAYERS, 1.5F, 0.5F);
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
