package com.nicoverse.entity;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.goal.*;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

import org.joml.Vector3f;

import java.util.ArrayList;
import java.util.EnumSet;
import java.util.Iterator;
import java.util.List;

/** Base for every hostile mob: synced animations plus a tiny "move" scheduler. */
public abstract class NicoMob extends Monster implements Animated {
    private static final EntityDataAccessor<String> ACTION = SynchedEntityData.defineId(NicoMob.class, EntityDataSerializers.STRING);

    private final AnimationState idle = new AnimationState();
    private final AnimationState action = new AnimationState();
    private String actionName = "";
    private int actionSerial;

    private int moveTicks;
    private int moveElapsed;
    private int moveHit;
    private Runnable moveAction;
    protected int cooldown = 30;
    private int actionStart;

    private static final DustParticleOptions WARNING = new DustParticleOptions(new Vector3f(1.0F, 0.12F, 0.08F), 1.4F);

    private static final class Telegraph {
        final Vec3 center;
        final double radius;
        final int total;
        int age;

        Telegraph(Vec3 center, double radius, int total) {
            this.center = center;
            this.radius = radius;
            this.total = total;
        }
    }

    private final List<Telegraph> telegraphs = new ArrayList<>();

    protected NicoMob(EntityType<? extends NicoMob> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        entityData.define(ACTION, "");
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(0, new FloatGoal(this));
        goalSelector.addGoal(2, new ChaseGoal(this));
        goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, 0.8D));
        goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 16.0F));
        goalSelector.addGoal(7, new RandomLookAroundGoal(this));
        targetSelector.addGoal(1, new HurtByTargetGoal(this));
        targetSelector.addGoal(2, new NearestAttackableTargetGoal<>(this, Player.class, true) {
            @Override
            public boolean canUse() {
                return huntsOnSight() && super.canUse();
            }
        });
    }

    /** Wild things that only pick fights after dark override this. */
    protected boolean huntsOnSight() {
        return true;
    }

    /** True while the sun is up: the wild minions of the Nico lands leave you be. */
    protected boolean daytime() {
        return level().isDay();
    }

    /** One step of closing in on a target, while not busy. */
    protected void chase(LivingEntity t) {
        if (distanceTo(t) <= preferredRange()) getNavigation().stop();
        else if (tickCount % 5 == 0) getNavigation().moveTo(t, 1.0D);
    }

    /** How close the chase goal tries to get. */
    public double preferredRange() {
        return getBbWidth() / 2 + 1.2;
    }

    private static final class ChaseGoal extends Goal {
        private final NicoMob mob;

        ChaseGoal(NicoMob mob) {
            this.mob = mob;
            setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            return mob.getTarget() != null && mob.getTarget().isAlive();
        }

        @Override
        public boolean requiresUpdateEveryTick() {
            return true;
        }

        @Override
        public void tick() {
            LivingEntity t = mob.getTarget();
            if (t == null) return;
            mob.getLookControl().setLookAt(t, 30, 30);
            if (mob.busy()) mob.getNavigation().stop();
            else mob.chase(t);
        }

        @Override
        public void stop() {
            mob.getNavigation().stop();
        }
    }

    // ------------------------------------------------------------ moves
    public boolean busy() {
        return moveTicks > 0;
    }

    /** Play an animation and run {@code hit} on tick {@code hitTick} of it. */
    protected void perform(String anim, int duration, int hitTick, Runnable hit) {
        animate(anim);
        moveTicks = duration;
        moveElapsed = 0;
        moveHit = hitTick;
        moveAction = hit;
        getNavigation().stop();
    }

    public void animate(String anim) {
        entityData.set(ACTION, anim + "#" + (++actionSerial));
    }

    /** Called each tick while free and holding a target; choose an attack here. */
    protected abstract void think(LivingEntity target, double distance);

    /** Ticks of an ongoing move, for channelled attacks such as beams. */
    protected void duringMove(String anim, int elapsed) {
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (level().isClientSide || isDeadOrDying()) return;
        if (cooldown > 0) cooldown--;
        tickTelegraphs();
        if (moveTicks > 0) {
            moveTicks--;
            LivingEntity t = getTarget();
            // Track the target only during the wind-up: once a strike commits it can be sidestepped.
            if (t != null && (moveElapsed < moveHit - 4 || moveHit < 0 && !actionName.equals("stagger"))) face(t.position());
            duringMove(actionName, moveElapsed);
            if (moveElapsed++ == moveHit && moveAction != null) moveAction.run();
        } else if (getTarget() != null && getTarget().isAlive() && !beforeThink() && cooldown == 0) {
            think(getTarget(), distanceTo(getTarget()));
        }
    }

    /** Staged moments (entrances, phase changes) that pre-empt attacks. */
    protected boolean beforeThink() {
        return false;
    }

    protected void cancelMove() {
        moveTicks = 0;
        moveAction = null;
        telegraphs.clear();
    }

    /** Ticks since the current animation began, on either side. */
    public int actionTicks() {
        return tickCount - actionStart;
    }

    /** A red ring that fills from the middle; the hit lands when it is full. */
    protected void telegraph(Vec3 center, double radius, int ticks) {
        telegraphs.add(new Telegraph(center, radius, Math.max(1, ticks)));
    }

    private void tickTelegraphs() {
        for (Iterator<Telegraph> it = telegraphs.iterator(); it.hasNext(); ) {
            Telegraph g = it.next();
            if (++g.age > g.total) {
                it.remove();
                continue;
            }
            if (g.age % 3 == 1) {
                ring(WARNING, g.center, g.radius);
                ring(WARNING, g.center, g.radius * g.age / g.total);
            }
        }
    }

    protected void face(Vec3 pos) {
        float yaw = (float) (Math.toDegrees(Math.atan2(pos.z - getZ(), pos.x - getX())) - 90);
        setYRot(yaw);
        yBodyRot = yaw;
        yHeadRot = yaw;
    }

    // ------------------------------------------------------------ shared attack helpers
    protected void melee(double reach, float damage, double knockback) {
        for (LivingEntity e : victims(reach + getBbWidth() / 2)) {
            Vec3 to = e.position().subtract(position()).multiply(1, 0, 1).normalize();
            if (to.dot(Vec3.directionFromRotation(0, getYRot())) < 0.2) continue;
            strike(e, damage, to.x * knockback, 0.25 + knockback * 0.15, to.z * knockback);
        }
    }

    protected boolean strike(LivingEntity e, float damage, double vx, double vy, double vz) {
        if (!e.hurt(damageSources().mobAttack(this), damage)) return false;
        e.push(vx, vy, vz);
        e.hurtMarked = true;
        return true;
    }

    /** Living things near us that our attacks may hit (never our own side). */
    protected List<LivingEntity> victims(double radius) {
        AABB box = getBoundingBox().inflate(radius);
        return level().getEntitiesOfClass(LivingEntity.class, box, e -> e != this && e.isAlive()
                && !(e instanceof Monster) && distanceTo(e) <= radius + e.getBbWidth() / 2
                && !(e instanceof Player p && (p.isCreative() || p.isSpectator())));
    }

    protected void particles(ParticleOptions p, Vec3 at, int count, double spread, double speed) {
        if (level() instanceof ServerLevel s) s.sendParticles(p, at.x, at.y, at.z, count, spread, spread, spread, speed);
    }

    /** Ground-warning ring so heavy attacks can be read and dodged. */
    protected void ring(ParticleOptions p, Vec3 center, double radius) {
        int n = (int) (radius * 10) + 8;
        for (int i = 0; i < n; i++) {
            double a = Math.PI * 2 * i / n;
            particles(p, center.add(Math.cos(a) * radius, 0.15, Math.sin(a) * radius), 1, 0, 0);
        }
    }

    protected void dust(Vec3 center, double radius) {
        BlockState under = level().getBlockState(BlockPos.containing(center.x, center.y - 0.2, center.z));
        if (!under.isAir()) ring(new BlockParticleOption(ParticleTypes.BLOCK, under), center, radius);
        ring(ParticleTypes.CLOUD, center, radius);
    }

    protected void sound(SoundEvent s, float volume, float pitch) {
        playSound(s, volume, pitch);
    }

    // ------------------------------------------------------------ client animation
    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        if (ACTION.equals(key)) {
            String v = entityData.get(ACTION);
            actionName = v.isEmpty() ? "" : v.substring(0, v.indexOf('#'));
            actionStart = tickCount;
            if (level().isClientSide && !actionName.isEmpty()) action.start(tickCount);
        }
        super.onSyncedDataUpdated(key);
    }

    @Override
    public void tick() {
        if (level().isClientSide) idle.startIfStopped(tickCount);
        super.tick();
    }

    @Override
    public AnimationState idleState() {
        return idle;
    }

    @Override
    public AnimationState actionState() {
        return action;
    }

    @Override
    public String actionName() {
        return actionName;
    }

    @Override
    public boolean causeFallDamage(float distance, float multiplier, net.minecraft.world.damagesource.DamageSource source) {
        return false;
    }
}
