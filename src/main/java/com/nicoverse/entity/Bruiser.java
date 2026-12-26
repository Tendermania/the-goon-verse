package com.nicoverse.entity;

import com.nicoverse.Reg;
import com.nicoverse.event.Throws;
import com.nicoverse.net.Net;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.item.FallingBlockEntity;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.List;

/**
 * The two heavyweights' shared fighting style: a punch that launches you (and sometimes a leap to spike you back
 * down), a charge that drags you through walls, and a laser dragged across the arena. All of it can be broken.
 */
public abstract class Bruiser extends NicoBoss implements Grabber {
    protected LivingEntity held;
    private Vec3 drive = Vec3.ZERO;
    private LivingEntity launched;

    protected Bruiser(EntityType<? extends Bruiser> type, Level level, BossEvent.BossBarColor color) {
        super(type, level, color);
        setMaxUpStep(1.6F);
    }

    /** Scales his own damage. */
    protected float might() {
        return 1.0F;
    }

    protected void punch(float damage) {
        telegraph(position().add(Vec3.directionFromRotation(0, getYRot()).scale(2.2)), 1.6, 8);
        sound(SoundEvents.PLAYER_ATTACK_WEAK, 2.0F, 0.5F);
        perform("attack", 16, 8, () -> {
            sound(SoundEvents.PLAYER_ATTACK_KNOCKBACK, 2.0F, 0.6F);
            melee(3.0, damage * might(), 1.8);
            Terrain.burst(level(), position().add(Vec3.directionFromRotation(0, getYRot()).scale(2.6)), 2.0, 0.35);
            particles(ParticleTypes.EXPLOSION, position().add(Vec3.directionFromRotation(0, getYRot()).scale(2.2))
                    .add(0, 1.6, 0), 2, 0.3, 0);
        });
        cooldown = recovery(28);
    }

    /** Punches the floor in front of him: whoever is near goes up, and he may follow them. */
    protected void launcher(float damage) {
        telegraph(position().add(Vec3.directionFromRotation(0, getYRot()).scale(1.8)), 2.6, 14);
        sound(SoundEvents.RAVAGER_ROAR, 1.5F, 1.2F);
        perform("uppercut", 26, 14, () -> {
            Net.shake(this, 24, 14);
            sound(SoundEvents.GENERIC_EXPLODE, 2.0F, 0.9F);
            Vec3 front = position().add(Vec3.directionFromRotation(0, getYRot()).scale(1.8));
            Terrain.burst(level(), front, 3.5, 0.55);
            launched = null;
            for (LivingEntity e : victims(5)) {
                if (e.position().distanceTo(front) < 3.4 && strike(e, damage * might(), 0, 1.15, 0)) launched = e;
            }
            if (launched != null && random.nextFloat() < 0.55F) then(this::dive);
        });
        cooldown = recovery(50);
    }

    private void dive() {
        if (launched == null || !launched.isAlive()) return;
        sound(SoundEvents.ENDER_DRAGON_FLAP, 2.0F, 1.2F);
        perform("dive", 34, -1, null);
        cooldown = recovery(45);
    }

    /** Flies at you; if he connects he carries you sideways through whatever is in the way. */
    protected void charge() {
        sound(SoundEvents.RAVAGER_ROAR, 2.5F, 0.7F);
        perform("charge", 46, -1, null);
        cooldown = recovery(80);
    }

    protected void laser(LivingEntity target) {
        sweepStart(target);
        sound(SoundEvents.WARDEN_SONIC_CHARGE, 2.0F, 1.3F);
        perform("laser", 52, -1, null);
        cooldown = recovery(80);
    }

    @Override
    protected void duringMove(String anim, int elapsed) {
        LivingEntity t = getTarget();
        switch (anim) {
            case "laser" -> sweepTick(elapsed, 18, 46, 6 * might());
            case "dive" -> {
                if (launched == null) return;
                fallDistance = 0;
                Vec3 to = launched.position().add(0, 1.6, 0).subtract(position());
                if (elapsed >= 3 && elapsed < 11) setDeltaMovement(to.scale(0.28));
                if (elapsed == 11) {
                    face(launched.position());
                    if (distanceTo(launched) < 6) {
                        strike(launched, 8 * might(), 0, -1.5, 0);
                        particles(ParticleTypes.EXPLOSION, launched.position(), 3, 0.3, 0);
                        sound(SoundEvents.ANVIL_LAND, 2.0F, 0.6F);
                    }
                }
                if (elapsed > 13 && elapsed < 24) setDeltaMovement(0, -1.2, 0);
                if (elapsed == 24) {
                    Terrain.burst(level(), position(), 3.5, 0.5);
                    Net.shake(this, 24, 14);
                }
            }
            case "charge" -> {
                if (t == null) return;
                if (elapsed == 1) setNoGravity(true);
                if (elapsed < 14) { // the wind-up is the best time to shoot him down
                    setDeltaMovement(0, elapsed < 8 ? 0.12 : 0, 0);
                    face(t.position());
                    particles(ParticleTypes.CRIT, position().add(0, 2.2, 0), 4, 0.8, 0.1);
                    return;
                }
                Vec3 to = t.position().subtract(position());
                setDeltaMovement(to.normalize().scale(0.85));
                hasImpulse = true;
                face(t.position());
                particles(ParticleTypes.CLOUD, position().add(0, 1.2, 0), 4, 0.5, 0.02);
                if (to.horizontalDistance() < getBbWidth() / 2 + 1.0 && Math.abs(to.y) < 2.5) {
                    cancelMove();
                    seizeAndDrag(t);
                }
                if (elapsed >= 44) setNoGravity(false);
            }
            case "drag" -> {
                if (held == null) {
                    finishDrag();
                    return;
                }
                if (elapsed < 36) {
                    plough();
                    setDeltaMovement(drive.scale(0.55)); // sideways only, never into the ground
                    hasImpulse = true;
                    if (elapsed % 10 == 4) {
                        held.hurt(damageSources().mobAttack(this), 4 * might());
                        sound(SoundEvents.GENERIC_EXPLODE, 1.0F, 1.4F);
                        Net.shake(this, 16, 8);
                    }
                } else {
                    finishDrag();
                }
            }
            default -> {
            }
        }
    }

    private void seizeAndDrag(LivingEntity target) {
        if (!target.isAlive() || target.isPassenger() || !target.startRiding(this, true)) {
            setNoGravity(false);
            return;
        }
        held = target;
        Vec3 to = target.position().subtract(position()).multiply(1, 0, 1);
        drive = to.lengthSqr() < 0.01 ? Vec3.directionFromRotation(0, getYRot()) : to.normalize();
        setNoGravity(true);
        sound(SoundEvents.RAVAGER_ATTACK, 2.0F, 0.7F);
        perform("drag", 44, -1, null);
    }

    /** Break or throw whatever is just ahead. */
    private void plough() {
        var box = getBoundingBox().move(drive.scale(1.2)).inflate(0.4, 0, 0.4);
        for (BlockPos p : BlockPos.betweenClosed(BlockPos.containing(box.minX, box.minY + 0.2, box.minZ),
                BlockPos.containing(box.maxX, box.maxY, box.maxZ))) {
            if (!Terrain.breakable(level(), p)) continue;
            BlockState state = level().getBlockState(p);
            particles(new BlockParticleOption(ParticleTypes.BLOCK, state), Vec3.atCenterOf(p), 8, 0.3, 0.1);
            if (random.nextInt(3) == 0) {
                Terrain.fling(level(), p.immutable(), new Vec3((random.nextDouble() - 0.5) * 0.6, 0.35 + random.nextDouble() * 0.3,
                        (random.nextDouble() - 0.5) * 0.6));
            } else {
                level().destroyBlock(p.immutable(), false);
            }
        }
    }

    private void finishDrag() {
        LivingEntity e = release();
        cancelMove();
        setNoGravity(false);
        setDeltaMovement(Vec3.ZERO);
        if (e == null) return;
        Terrain.flatten(level(), blockPosition(), 4);
        Terrain.burst(level(), position(), 5.5, 0.45);
        Throws.launch(e, new Vec3(drive.x * 0.8, 0.45, drive.z * 0.8));
        particles(ParticleTypes.EXPLOSION_EMITTER, position(), 1, 0, 0);
        sound(SoundEvents.GENERIC_EXPLODE, 2.0F, 0.7F);
    }

    protected LivingEntity release() {
        LivingEntity e = held;
        held = null;
        if (e != null) e.stopRiding();
        return e;
    }

    @Override
    protected boolean interrupts(DamageSource source, float amount, String anim, int elapsed) {
        return switch (anim) {
            case "charge" -> true; // shoot him before he reaches you
            case "uppercut" -> elapsed < 14 && amount >= 4;
            case "laser" -> amount >= 9;
            case "dive" -> elapsed < 11 && amount >= 6;
            default -> false;
        };
    }

    @Override
    protected void onInterrupted() {
        release();
        launched = null;
        setNoGravity(false);
    }

    /** Wide open while he has hold of someone. */
    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (held != null) amount *= 1.5F;
        return super.hurt(source, amount);
    }

    @Override
    public boolean isHolding(Entity passenger) {
        return passenger == held && held != null && held.isAlive() && isAlive() && busy();
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (level().isClientSide) return;
        if (held != null && (!busy() || !held.isAlive())) release();
        if (!busy() && isNoGravity() && !isFlyingPose()) setNoGravity(false);
    }

    @Override
    protected boolean canAddPassenger(Entity passenger) {
        return getPassengers().isEmpty();
    }

    /** So the one he is carrying can still hit him. */
    @Override
    public boolean canRiderInteract() {
        return true;
    }

    @Override
    protected void positionRider(Entity passenger, Entity.MoveFunction move) {
        Vec3 f = Vec3.directionFromRotation(0, yBodyRot).scale(getBbWidth() / 2 + 0.7);
        move.accept(passenger, getX() + f.x, getY() + getBbHeight() * 0.35, getZ() + f.z);
    }

    @Override
    public boolean shouldRiderSit() {
        return false;
    }
}
