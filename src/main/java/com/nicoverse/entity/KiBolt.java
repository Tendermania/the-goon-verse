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
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/** A straight-flying ball or crescent of energy. Both sides move it, so it is smooth on screen. */
public class KiBolt extends Entity {
    public static final int BLUE = 0, GOLD = 1, CRESCENT = 2, SPHERE = 3, SOUL = 4;
    private static final EntityDataAccessor<Integer> KIND = SynchedEntityData.defineId(KiBolt.class, EntityDataSerializers.INT);

    private LivingEntity owner;
    private float damage;

    public KiBolt(EntityType<? extends KiBolt> type, Level level) {
        super(type, level);
        noPhysics = true;
    }

    public static void fire(LivingEntity owner, Vec3 from, Vec3 velocity, int kind, float damage) {
        KiBolt b = Reg.KI_BOLT.get().create(owner.level());
        if (b == null) return;
        b.owner = owner;
        b.damage = damage;
        b.entityData.set(KIND, kind);
        b.setPos(from);
        b.setDeltaMovement(velocity);
        owner.level().addFreshEntity(b);
    }

    public int kind() {
        return entityData.get(KIND);
    }

    private double radius() {
        return switch (kind()) {
            case CRESCENT -> 1.2;
            case SPHERE, SOUL -> 1.6;
            default -> 0.3;
        };
    }

    @Override
    public void tick() {
        super.tick();
        Vec3 next = position().add(getDeltaMovement());
        setPos(next);
        if (level().isClientSide) return;
        boolean wall = !level().getBlockState(blockPosition()).getCollisionShape(level(), blockPosition()).isEmpty();
        if (owner == null || tickCount > 90) {
            discard();
            return;
        }
        double r = radius();
        boolean hit = false;
        for (LivingEntity e : level().getEntitiesOfClass(LivingEntity.class,
                getBoundingBox().inflate(r - 0.3, kind() == CRESCENT ? -0.1 : r - 0.3, r - 0.3), this::enemy)) {
            if (e.hurt(damageSources().indirectMagic(this, owner), damage)) hit = true;
        }
        if ((kind() == SPHERE || kind() == SOUL) && (hit || wall)) {
            explode();
        } else if (wall || hit && kind() != CRESCENT) {
            discard();
        }
    }

    private boolean enemy(LivingEntity e) {
        if (e == owner || !e.isAlive()) return false;
        if (owner instanceof Player) return !(e instanceof Player) && !(e instanceof Friendly);
        return !(e instanceof Monster) && !(e instanceof Player p && (p.isCreative() || p.isSpectator()));
    }

    private void explode() {
        ServerLevel s = (ServerLevel) level();
        s.sendParticles(ParticleTypes.EXPLOSION_EMITTER, getX(), getY(), getZ(), 2, 1, 0.3, 1, 0);
        s.sendParticles(ParticleTypes.END_ROD, getX(), getY() + 0.5, getZ(), 80, 0.5, 0.5, 0.5, 0.4);
        s.playSound(null, blockPosition(), SoundEvents.GENERIC_EXPLODE, SoundSource.HOSTILE, 3, 0.6F);
        for (LivingEntity e : s.getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(5), this::enemy)) {
            if (e.distanceTo(this) > 5) continue;
            e.hurt(damageSources().indirectMagic(this, owner), damage);
            Vec3 out = e.position().subtract(position()).normalize();
            e.push(out.x, 0.6, out.z);
            e.hurtMarked = true;
        }
        discard();
    }

    @Override
    public void lerpTo(double x, double y, double z, float yRot, float xRot, int steps, boolean teleport) {
        // the client flies it itself
    }

    @Override
    public boolean shouldRenderAtSqrDistance(double d) {
        return d < 96 * 96;
    }

    @Override
    protected void defineSynchedData() {
        entityData.define(KIND, BLUE);
    }

    @Override
    protected void readAdditionalSaveData(CompoundTag tag) {
    }

    @Override
    protected void addAdditionalSaveData(CompoundTag tag) {
    }
}
