package com.nicoverse.entity;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/** Clown minion: dagger stabs, confetti bombs, balloon pranks and hopping lunges. */
public class Joker extends NicoMob {
    private int danceWait = 30;

    public Joker(EntityType<? extends Joker> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder attributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 26).add(Attributes.ARMOR, 2)
                .add(Attributes.MOVEMENT_SPEED, 0.31).add(Attributes.FOLLOW_RANGE, 32);
    }

    @Override
    protected boolean huntsOnSight() {
        return !daytime();
    }

    /** Anyone watching the routine up close gets queasy. */
    @Override
    protected void duringMove(String anim, int elapsed) {
        if (!anim.equals("dance") || elapsed % 10 != 0) return;
        particles(ParticleTypes.NOTE, position().add(0, 2.4, 0), 3, 0.6, 1);
        for (LivingEntity e : victims(4.5)) {
            e.addEffect(new MobEffectInstance(MobEffects.CONFUSION, 160), this);
        }
        if (elapsed % 20 == 0) sound(SoundEvents.NOTE_BLOCK_BIT.value(), 1.4F, 0.8F + random.nextInt(4) * 0.2F);
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (danceWait > 0) danceWait--;
    }

    @Override
    protected void think(LivingEntity target, double distance) {
        // the routine belongs to the Professor's troupe: only jokers fighting alongside him dance
        if (danceWait == 0 && distance < 5 && onGround()
                && !level().getEntitiesOfClass(ComedyProfessor.class, getBoundingBox().inflate(32)).isEmpty()) {
            perform("dance", 80, -1, null);
            danceWait = 180 + random.nextInt(100);
            cooldown = 10;
        } else if (distance < 2.6) {
            perform("attack", 14, 8, () -> {
                sound(SoundEvents.PLAYER_ATTACK_SWEEP, 1.0F, 1.5F);
                melee(1.8, 5, 0.4);
            });
            cooldown = 18;
        } else if (distance < 9 && random.nextInt(60) == 0) {
            perform("prank", 40, 24, () -> {
                if (random.nextBoolean()) {
                    sound(SoundEvents.FIREWORK_ROCKET_TWINKLE, 1.0F, 1.2F);
                    particles(ParticleTypes.FIREWORK, target.getEyePosition(), 40, 0.6, 0.12);
                    target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 1));
                } else {
                    sound(SoundEvents.BUBBLE_COLUMN_UPWARDS_INSIDE, 2.0F, 1.6F);
                    target.addEffect(new MobEffectInstance(MobEffects.LEVITATION, 24, 1));
                }
            });
            cooldown = 60;
        } else if (distance > 3 && distance < 7 && onGround() && random.nextInt(30) == 0) {
            Vec3 v = target.position().subtract(position()).normalize();
            setDeltaMovement(v.x * 0.7, 0.42, v.z * 0.7);
            sound(SoundEvents.WITCH_CELEBRATE, 1.0F, 1.6F);
            cooldown = 20;
        }
    }
}
