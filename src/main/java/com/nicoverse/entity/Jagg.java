package com.nicoverse.entity;

import com.nicoverse.Reg;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.BossEvent;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/** The final boss: everything MurphyQuest does, plus headbutt stun, suplex and minions. */
public class Jagg extends Bruiser {
    private int summonClock = 6;

    public Jagg(EntityType<? extends Jagg> type, Level level) {
        super(type, level, BossEvent.BossBarColor.RED);
        xpReward = 800;
    }

    public static AttributeSupplier.Builder attributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 800).add(Attributes.ARMOR, 18)
                .add(Attributes.ARMOR_TOUGHNESS, 12).add(Attributes.MOVEMENT_SPEED, 0.34)
                .add(Attributes.KNOCKBACK_RESISTANCE, 1).add(Attributes.FOLLOW_RANGE, 56);
    }

    @Override
    protected void think(LivingEntity target, double distance) {
        if (--summonClock <= 0) {
            sound(SoundEvents.RAVAGER_ROAR, 3.0F, 0.6F);
            perform("summon", 40, 22, () -> summon(Reg.CRASHOUT.get(), enraged() ? 3 : 2, 4));
            summonClock = 9;
            cooldown = recovery(50);
        } else if (distance < 5) {
            int r = random.nextInt(12);
            if (r < 5) {
                punch(22);
            } else if (r < 7) {
                leapSlam(enraged() ? 14 : 10, 16);
            } else if (r < 9) {
                perform("grab", 36, 9, () -> seize(target));
                cooldown = recovery(60);
            } else if (r < 10) {
                perform("headbutt", 30, 6, () -> seize(target));
                cooldown = recovery(55);
            } else {
                perform("suplex", 40, 10, () -> seize(target));
                cooldown = recovery(70);
            }
        } else if (distance < 36 && random.nextInt(3) == 0) {
            beamStart(target);
            perform("laser", 52, -1, null);
            cooldown = recovery(70);
        } else if (distance > 7) {
            if (distance < 16 && random.nextBoolean()) {
                leapSlam(enraged() ? 14 : 10, 16);
            } else {
                startFlying(90);
                cooldown = 12;
            }
        }
    }

    @Override
    protected void duringMove(String anim, int elapsed) {
        super.duringMove(anim, elapsed);
        switch (anim) {
            case "grab" -> {
                if (elapsed == 25) hurl(2.6, 0.9, 14);
            }
            case "headbutt" -> {
                if (elapsed == 16 && held != null) {
                    LivingEntity e = release();
                    Vec3 f = Vec3.directionFromRotation(0, getYRot());
                    sound(SoundEvents.ANVIL_LAND, 2.0F, 0.6F);
                    particles(ParticleTypes.CRIT, e.getEyePosition(), 40, 0.4, 0.4);
                    strike(e, 16, f.x * 0.9, 0.35, f.z * 0.9);
                    e.addEffect(new MobEffectInstance(Reg.STUNNED.get(), 45));
                }
            }
            case "suplex" -> {
                if (elapsed == 16 && held != null) {
                    setDeltaMovement(0, 0.9, 0);
                    hasImpulse = true;
                }
                if (elapsed == 27 && held != null) {
                    LivingEntity e = release();
                    Vec3 b = Vec3.directionFromRotation(0, getYRot()).scale(-2.5);
                    e.teleportTo(getX() + b.x, getY() + 0.2, getZ() + b.z);
                    e.hurt(damageSources().mobAttack(this), 24);
                    shockwave(6, 10);
                    smash(level(), e.blockPosition().below(), 2, 3.0F);
                }
            }
            case "laser" -> {
                if (getTarget() != null) beamTick(getTarget(), elapsed, 14, 46, 8);
            }
            default -> {
            }
        }
    }
}
