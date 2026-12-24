package com.nicoverse.entity;

import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;

/** Buff zombie: hits hard but winds up slowly, so it can be kited. */
public class Crashout extends NicoMob {
    public Crashout(EntityType<? extends Crashout> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder attributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 40).add(Attributes.ARMOR, 4)
                .add(Attributes.MOVEMENT_SPEED, 0.24).add(Attributes.KNOCKBACK_RESISTANCE, 0.5)
                .add(Attributes.FOLLOW_RANGE, 32);
    }

    @Override
    protected void think(LivingEntity target, double distance) {
        if (distance > 2.6) return;
        perform("attack", 16, 9, () -> melee(2.0, 8, 0.9));
        cooldown = 34;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        boolean hit = super.hurt(source, amount);
        if (hit && getHealth() < getMaxHealth() * 0.35F) addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 100, 1));
        return hit;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return SoundEvents.ZOMBIE_AMBIENT;
    }

    @Override
    public float getVoicePitch() {
        return 0.6F;
    }
}
