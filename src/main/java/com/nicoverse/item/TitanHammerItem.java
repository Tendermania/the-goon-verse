package com.nicoverse.item;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.SwordItem;
import net.minecraft.world.item.Tier;

/** Every hit also jolts monsters standing next to the victim. */
public class TitanHammerItem extends SwordItem {
    public TitanHammerItem(Tier tier, int damage, float speed, Properties p) {
        super(tier, damage, speed, p);
    }

    @Override
    public boolean hurtEnemy(ItemStack stack, LivingEntity target, LivingEntity attacker) {
        if (attacker.level() instanceof ServerLevel level) {
            level.sendParticles(ParticleTypes.EXPLOSION, target.getX(), target.getY(), target.getZ(), 2, 0.5, 0.2, 0.5, 0);
            target.playSound(SoundEvents.ANVIL_LAND, 0.6F, 0.6F);
            for (Monster m : level.getEntitiesOfClass(Monster.class, target.getBoundingBox().inflate(3), m -> m != target)) {
                m.hurt(attacker.damageSources().mobAttack(attacker), 6);
                m.knockback(0.9, attacker.getX() - m.getX(), attacker.getZ() - m.getZ());
            }
        }
        return super.hurtEnemy(stack, target, attacker);
    }
}
