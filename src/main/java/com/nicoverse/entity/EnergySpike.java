package com.nicoverse.entity;

import com.nicoverse.Reg;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/** Glows on the floor for {@link #delay()} ticks, then stabs upward. */
public class EnergySpike extends Entity {
    public static final int LIFE = 22;
    private static final EntityDataAccessor<Integer> DELAY = SynchedEntityData.defineId(EnergySpike.class, EntityDataSerializers.INT);

    private LivingEntity owner;

    public EnergySpike(EntityType<? extends EnergySpike> type, Level level) {
        super(type, level);
        noPhysics = true;
    }

    public static void summon(LivingEntity owner, Vec3 at, int delay) {
        EnergySpike s = Reg.ENERGY_SPIKE.get().create(owner.level());
        if (s == null) return;
        s.owner = owner;
        s.entityData.set(DELAY, delay + 8);
        s.setPos(at);
        owner.level().addFreshEntity(s);
    }

    public int delay() {
        return entityData.get(DELAY);
    }

    @Override
    public void tick() {
        super.tick();
        if (level().isClientSide) return;
        int age = tickCount - delay();
        if (age == 0) {
            ServerLevel s = (ServerLevel) level();
            s.sendParticles(ParticleTypes.END_ROD, getX(), getY() + 0.4, getZ(), 6, 0.2, 0.3, 0.2, 0.12);
            s.playSound(null, blockPosition(), SoundEvents.AMETHYST_CLUSTER_BREAK, SoundSource.HOSTILE, 0.8F, 0.6F);
        }
        if (age >= 0 && age <= 3 && owner != null) {
            for (LivingEntity e : level().getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(0.15, 0, 0.15),
                    e -> e != owner && e.isAlive() && !(e instanceof Monster))) {
                if (e.hurt(damageSources().indirectMagic(this, owner), 9)) {
                    e.push(0, 0.75, 0);
                    e.hurtMarked = true;
                }
            }
        }
        if (age > LIFE) discard();
    }

    @Override
    protected void defineSynchedData() {
        entityData.define(DELAY, 20);
    }

    @Override
    protected void readAdditionalSaveData(CompoundTag tag) {
        tickCount = 1000; // never survives a reload
    }

    @Override
    protected void addAdditionalSaveData(CompoundTag tag) {
    }
}
