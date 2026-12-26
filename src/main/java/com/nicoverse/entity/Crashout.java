package com.nicoverse.entity;

import com.nicoverse.Reg;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MoverType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;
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

    private static final EntityDataAccessor<Boolean> STATUE =
            SynchedEntityData.defineId(Crashout.class, EntityDataSerializers.BOOLEAN);
    private Mob thrower;
    private int flying = -1;

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        entityData.define(STATUE, false);
    }

    public boolean statue() {
        return entityData.get(STATUE);
    }

    /** Jagg turns him to stone to use as ammunition. */
    public void petrify(Mob by) {
        thrower = by;
        cancelMove();
        entityData.set(STATUE, true);
        setNoAi(true);
        setNoGravity(true);
    }

    public void fling(Vec3 at) {
        flying = 30;
        Vec3 v = at.subtract(position());
        setDeltaMovement(v.scale(1.0 / Math.max(6, v.length() * 0.9)));
    }

    private void shatter() {
        particles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.STONE.defaultBlockState()),
                position().add(0, 1, 0), 120, 0.6, 0.3);
        sound(SoundEvents.STONE_BREAK, 3.0F, 0.6F);
        for (LivingEntity e : level().getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(1.2),
                e -> e != this && e != thrower && !(e instanceof Crashout))) {
            if (e.hurt(damageSources().mobAttack(thrower == null ? this : thrower), 9) && random.nextBoolean()) {
                e.addEffect(new MobEffectInstance(Reg.STUNNED.get(), 35));
            }
        }
        discard();
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (level().isClientSide || !statue()) return;
        if (flying < 0) { // orphaned statue: his thrower is gone
            if (thrower == null || !thrower.isAlive()) shatter();
            return;
        }
        move(MoverType.SELF, getDeltaMovement());
        setDeltaMovement(getDeltaMovement().add(0, -0.025, 0));
        boolean contact = !level().getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(0.4),
                e -> e != this && e != thrower && !(e instanceof Crashout)).isEmpty();
        if (contact || horizontalCollision || verticalCollision || --flying <= 0) shatter();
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
