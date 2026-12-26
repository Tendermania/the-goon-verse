package com.nicoverse.entity;

import com.nicoverse.Reg;
import com.nicoverse.net.Net;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/** Giga Nico Roach: throws and eats burgers, splits the floor, dive-bombs and spins. */
public class NicoCockroach extends NicoBoss {
    private int summonClock = 1; // counted in attacks, not ticks
    private ClaudeBurger held;
    private Vec3 heading = Vec3.ZERO;

    public NicoCockroach(EntityType<? extends NicoCockroach> type, Level level) {
        super(type, level, BossEvent.BossBarColor.YELLOW);
        setMaxUpStep(1.5F);
    }

    public static AttributeSupplier.Builder attributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 340).add(Attributes.ARMOR, 8)
                .add(Attributes.MOVEMENT_SPEED, 0.3).add(Attributes.KNOCKBACK_RESISTANCE, 0.9)
                .add(Attributes.FOLLOW_RANGE, 40);
    }

    private ClaudeBurger nearbyBurger() {
        return level().getEntitiesOfClass(ClaudeBurger.class, getBoundingBox().inflate(9),
                        b -> b.isAlive() && !b.latchedOn())
                .stream().min(java.util.Comparator.comparingDouble(this::distanceToSqr)).orElse(null);
    }

    @Override
    protected void think(LivingEntity target, double distance) {
        ClaudeBurger burger = nearbyBurger();
        if (burger != null) {
            if (getHealth() <= getMaxHealth() * 0.5F && random.nextFloat() < 0.3F) {
                eat(burger);
                return;
            }
            if (distance > 4 && random.nextBoolean()) {
                toss(burger, target);
                return;
            }
        }
        if (--summonClock <= 0) {
            sound(SoundEvents.RAVAGER_ROAR, 2.0F, 1.5F);
            perform("summon", 40, 22, () -> summon(Reg.CLAUDE_BURGER.get(), enraged() ? 3 : 2, 4));
            summonClock = enraged() ? 3 : 4;
            cooldown = 40;
        } else if (distance < 4.5) {
            if (random.nextInt(5) < 3) spin();
            else earthLine(target);
        } else if (distance < 16 && random.nextBoolean()) {
            earthLine(target);
        } else {
            missile(target);
        }
    }

    private void grabBurger(ClaudeBurger b) {
        held = b;
        b.pickUp();
        sound(SoundEvents.SLIME_SQUISH, 2.0F, 0.8F);
    }

    private void eat(ClaudeBurger burger) {
        grabBurger(burger);
        perform("eat", 40, 30, () -> {
            if (held == null) return;
            particles(ParticleTypes.HEART, position().add(0, 3, 0), 8, 0.8, 0);
            sound(SoundEvents.PLAYER_BURP, 3.0F, 0.6F);
            heal(getMaxHealth() * 0.08F);
            held.discard();
            held = null;
        });
        cooldown = recovery(55);
    }

    private void toss(ClaudeBurger burger, LivingEntity target) {
        grabBurger(burger);
        perform("throw", 30, 18, () -> {
            if (held == null) return;
            sound(SoundEvents.TRIDENT_THROW, 2.0F, 0.6F);
            held.throwAt(target);
            held = null;
        });
        cooldown = recovery(45);
    }

    /** Slam: the floor erupts in a line, then he charges down it and uppercuts. */
    private void earthLine(LivingEntity target) {
        telegraph(position(), 2.5, 14);
        perform("quake", 28, 14, () -> {
            Net.shake(this, 24, 12);
            quake(target.position(), 16, 9);
        });
        then(() -> {
            Vec3 to = target.position().subtract(position()).multiply(1, 0, 1);
            perform("uppercut", 26, 14, () -> {
                sound(SoundEvents.PLAYER_ATTACK_KNOCKBACK, 2.0F, 0.6F);
                for (LivingEntity e : victims(3.6)) strike(e, 9, 0, 1.15, 0);
            });
            heading = to.normalize().scale(Math.min(1.1, to.length() / 11));
        });
        cooldown = recovery(70);
    }

    /** Takes off, hangs for a beat, then throws himself at you, steering only a little. */
    private void missile(LivingEntity target) {
        sound(SoundEvents.PHANTOM_AMBIENT, 2.0F, 0.6F);
        perform("missile", 60, -1, null);
        setNoGravity(true);
        cooldown = recovery(95);
    }

    private void spin() {
        telegraph(position(), 3.5, 10);
        sound(SoundEvents.PHANTOM_FLAP, 2.0F, 0.5F);
        perform("spin", 46, -1, null);
        cooldown = recovery(70);
    }

    @Override
    protected void duringMove(String anim, int elapsed) {
        LivingEntity t = getTarget();
        switch (anim) {
            case "uppercut" -> {
                if (elapsed < 12) setDeltaMovement(heading.x, getDeltaMovement().y, heading.z);
                else setDeltaMovement(getDeltaMovement().multiply(0.3, 1, 0.3));
            }
            case "missile" -> {
                if (t == null) return;
                if (elapsed < 20) {
                    setDeltaMovement(0, elapsed < 12 ? 0.32 : 0.02, 0);
                    face(t.position());
                    if (elapsed % 4 == 0) sound(SoundEvents.ENDER_DRAGON_FLAP, 1.5F, 1.5F);
                    if (elapsed == 19) heading = t.position().add(0, 0.5, 0).subtract(position()).normalize();
                } else {
                    Vec3 want = t.position().add(0, 0.5, 0).subtract(position()).normalize();
                    heading = heading.scale(0.93).add(want.scale(0.07)).normalize();
                    setDeltaMovement(heading.scale(1.05));
                    hasImpulse = true;
                    face(position().add(heading));
                    particles(ParticleTypes.CLOUD, position().add(0, 1.5, 0), 4, 0.6, 0.02);
                    boolean struck = false;
                    for (LivingEntity e : victims(1.2)) struck |= strike(e, 12, heading.x * 1.2, 0.5, heading.z * 1.2);
                    if (struck || horizontalCollision || verticalCollision || elapsed > 48) crashLand();
                }
            }
            case "spin" -> {
                if (elapsed > 8 && elapsed < 36) {
                    if (t != null) {
                        Vec3 to = t.position().subtract(position()).multiply(1, 0, 1).normalize().scale(0.14);
                        setDeltaMovement(to.x, getDeltaMovement().y, to.z);
                    }
                    if (elapsed % 3 == 0) particles(ParticleTypes.SWEEP_ATTACK, position().add(0, 1.6, 0), 3, 1.6, 0);
                    if (elapsed % 7 == 0) {
                        sound(SoundEvents.PLAYER_ATTACK_SWEEP, 2.0F, 0.6F);
                        for (LivingEntity e : victims(3.2)) strike(e, 4, 0, 0.12, 0);
                    }
                }
                if (elapsed == 38) {
                    for (LivingEntity e : victims(3.6)) {
                        Vec3 out = e.position().subtract(position()).multiply(1, 0, 1).normalize();
                        strike(e, 8, out.x * 1.6, 0.55, out.z * 1.6);
                    }
                }
            }
            default -> {
            }
        }
    }

    private void crashLand() {
        cancelMove();
        setNoGravity(false);
        setDeltaMovement(0, -0.6, 0);
        Terrain.burst(level(), position(), 3.5, 0.4);
        sound(SoundEvents.GENERIC_EXPLODE, 1.5F, 0.8F);
        Net.shake(this, 20, 10);
        perform("land", 16, -1, null);
    }

    @Override
    protected boolean interrupts(DamageSource source, float amount, String anim, int elapsed) {
        return switch (anim) {
            case "spin" -> chanceOnce(0.4F, elapsed);
            case "eat" -> amount >= 6;
            default -> false;
        };
    }

    @Override
    protected void onInterrupted() {
        setNoGravity(false);
        if (held != null) held.drop();
        held = null;
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (level().isClientSide) return;
        if (held != null) {
            if (!busy() || !held.isAlive()) {
                held.drop();
                held = null;
            } else { // lifted from the floor to his mouth
                float k = Math.min(1, actionTicks() / 14F);
                Vec3 f = Vec3.directionFromRotation(0, yBodyRot).scale(2.0);
                double height = actionName().equals("eat") ? 2.6 : 2.6 + k * 1.4;
                held.setPos(getX() + f.x, getY() + height * k, getZ() + f.z);
            }
        }
        if (!busy() && isNoGravity() && !isFlyingPose()) setNoGravity(false);
    }
}
