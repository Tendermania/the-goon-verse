package com.nicoverse.entity;

import com.nicoverse.event.Throws;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.BossEvent;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/** Shared grab-and-throw, punch and slam logic for the two heavyweights. */
public abstract class Bruiser extends NicoBoss implements Grabber {
    protected LivingEntity held;

    protected Bruiser(EntityType<? extends Bruiser> type, Level level, BossEvent.BossBarColor color) {
        super(type, level, color);
        setMaxUpStep(1.6F);
    }

    protected void punch(float damage) {
        perform("attack", 16, 8, () -> {
            sound(SoundEvents.PLAYER_ATTACK_KNOCKBACK, 2.0F, 0.6F);
            melee(3.0, damage, 2.4);
            Vec3 front = position().add(Vec3.directionFromRotation(0, getYRot()).scale(2.0));
            smash(level(), net.minecraft.core.BlockPos.containing(front.x, getY() + 2, front.z), 1, 3.0F);
            particles(ParticleTypes.EXPLOSION, front.add(0, 1.6, 0), 2, 0.3, 0);
        });
        cooldown = recovery(28);
    }

    protected void slam(float radius, float damage) {
        ring(ParticleTypes.FLAME, position(), radius * 0.5);
        sound(SoundEvents.RAVAGER_ROAR, 2.0F, 0.8F);
        perform("slam", 32, 19, () -> {
            shockwave(radius, damage);
            smash(level(), blockPosition().below(), 2, 1.6F);
        });
        cooldown = recovery(55);
    }

    /** Try to seize the target; returns false if it slipped away. */
    protected boolean seize(LivingEntity target) {
        if (distanceTo(target) > 5.5 || !target.isAlive() || target.isPassenger()) return false;
        if (target.startRiding(this, true)) {
            held = target;
            sound(SoundEvents.RAVAGER_ATTACK, 2.0F, 0.7F);
            return true;
        }
        return false;
    }

    protected LivingEntity release() {
        LivingEntity e = held;
        held = null;
        if (e != null) e.stopRiding();
        return e;
    }

    protected void hurl(double speed, double lift, float damage) {
        LivingEntity e = release();
        if (e == null) return;
        Vec3 dir = Vec3.directionFromRotation(0, getYRot() + random.nextFloat() * 40 - 20);
        e.hurt(damageSources().mobAttack(this), damage);
        Throws.launch(e, new Vec3(dir.x * speed, lift, dir.z * speed));
        sound(SoundEvents.TRIDENT_THROW, 2.0F, 0.5F);
    }

    @Override
    public boolean isHolding(Entity passenger) {
        return passenger == held && held != null && held.isAlive() && isAlive() && busy();
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (!level().isClientSide && held != null && (!busy() || !held.isAlive())) release();
    }

    @Override
    protected boolean canAddPassenger(Entity passenger) {
        return getPassengers().isEmpty();
    }

    @Override
    protected void positionRider(Entity passenger, Entity.MoveFunction move) {
        Vec3 f = Vec3.directionFromRotation(0, yBodyRot);
        move.accept(passenger, getX() + f.x * 1.5, getY() + getBbHeight() * 0.55, getZ() + f.z * 1.5);
    }

    @Override
    public boolean shouldRiderSit() {
        return false;
    }
}
