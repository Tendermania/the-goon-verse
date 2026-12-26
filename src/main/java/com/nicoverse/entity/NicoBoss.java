package com.nicoverse.entity;

import com.nicoverse.net.Net;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerBossEvent;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.BossEvent;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3f;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

/** Boss bar, second phase, shockwaves, eye beams, flight, leash to the arena. */
public abstract class NicoBoss extends NicoMob {
    private static final EntityDataAccessor<Boolean> BEAM = SynchedEntityData.defineId(NicoBoss.class, EntityDataSerializers.BOOLEAN);
    private static final EntityDataAccessor<Vector3f> AIM = SynchedEntityData.defineId(NicoBoss.class, EntityDataSerializers.VECTOR3);
    private static final EntityDataAccessor<Boolean> FLY = SynchedEntityData.defineId(NicoBoss.class, EntityDataSerializers.BOOLEAN);

    private final ServerBossEvent bar;
    private BlockPos home;
    private boolean enraged;
    private int flyTicks;
    private boolean introDone;
    private boolean roarPending;
    private boolean leaping;

    private static final class Wave {
        final Vec3 center;
        final float max, damage;
        float radius = 1;
        final List<Integer> hit = new ArrayList<>();

        Wave(Vec3 center, float max, float damage) {
            this.center = center;
            this.max = max;
            this.damage = damage;
        }
    }

    private final List<Wave> waves = new ArrayList<>();

    private static final class Quake {
        final Vec3 from, dir;
        final int length;
        final float damage;
        int step;
        final List<Integer> hit = new ArrayList<>();

        Quake(Vec3 from, Vec3 dir, int length, float damage) {
            this.from = from;
            this.dir = dir;
            this.length = length;
            this.damage = damage;
        }
    }

    private final List<Quake> quakes = new ArrayList<>();
    private int stunnedUntil = -1, stunImmuneUntil;
    private Runnable followUp;

    // ------------------------------------------------------------ stuns
    public boolean stunned() {
        return tickCount < stunnedUntil;
    }

    /** Does this hit break what he is doing? Asked for every hit that lands mid-move. */
    protected boolean interrupts(DamageSource source, float amount, String anim, int elapsed) {
        return false;
    }

    private int rolledMove = -1000;

    /** One dice roll per move, however many times he is hit during it. */
    protected boolean chanceOnce(float chance, int elapsed) {
        int started = tickCount - elapsed;
        if (Math.abs(started - rolledMove) <= 1) return false;
        rolledMove = started;
        return random.nextFloat() < chance;
    }

    /** Drop whatever an interrupted move was holding. */
    protected void onInterrupted() {
    }

    public void stun(int ticks) {
        cancelMove();
        followUp = null;
        onInterrupted();
        stopBeam();
        stopFlying();
        setDeltaMovement(0, -0.2, 0);
        stunnedUntil = tickCount + ticks;
        stunImmuneUntil = tickCount + ticks + 100; // never stun-locked
        cooldown = ticks + 10;
        perform("stagger", ticks, -1, null);
        particles(ParticleTypes.CRIT, position().add(0, getBbHeight(), 0), 40, 0.8, 0.3);
        sound(SoundEvents.ANVIL_LAND, 1.5F, 1.6F);
    }

    /** Start another move as soon as the current one is over. */
    protected void then(Runnable next) {
        followUp = next;
    }

    /** A line of ground that erupts from him toward a point: blocks leap up one step at a time. */
    protected void quake(Vec3 toward, int length, float damage) {
        Vec3 dir = toward.subtract(position()).multiply(1, 0, 1).normalize();
        quakes.add(new Quake(position(), dir, length, damage));
        sound(SoundEvents.GENERIC_EXPLODE, 1.5F, 0.7F);
    }

    private void tickQuakes() {
        for (Iterator<Quake> it = quakes.iterator(); it.hasNext(); ) {
            Quake q = it.next();
            q.step++;
            Vec3 at = q.from.add(q.dir.scale(q.step * 1.1 + 0.8));
            Vec3 side = new Vec3(-q.dir.z, 0, q.dir.x);
            for (int w = -1; w <= 1; w++) {
                Vec3 c = at.add(side.scale(w));
                BlockPos top = Terrain.surface(level(), c.x, q.from.y - 1, c.z);
                if (top != null) Terrain.fling(level(), top, new Vec3(0, w == 0 ? 0.42 : 0.27, 0));
            }
            particles(ParticleTypes.CLOUD, at.add(0, 0.3, 0), 8, 0.5, 0.05);
            if (q.step % 2 == 0) sound(SoundEvents.GRAVEL_BREAK, 2.0F, 0.6F);
            for (LivingEntity e : victims(q.length * 1.2 + 3)) {
                if (e.position().subtract(at).horizontalDistance() < 1.7 && Math.abs(e.getY() - q.from.y) < 2.5
                        && !q.hit.contains(e.getId())) {
                    q.hit.add(e.getId());
                    strike(e, q.damage, q.dir.x * 0.3, 0.9, q.dir.z * 0.3);
                }
            }
            if (q.step >= q.length) it.remove();
        }
    }

    /**
     * A laser that does not track you: it starts off to one side and his head drags it across where you stood,
     * cutting whatever it passes through. Call from duringMove.
     */
    protected void sweepStart(LivingEntity target) {
        Vec3 to = target.position().add(0, target.getBbHeight() * 0.4, 0).subtract(position().add(0, eyeBeamHeight(), 0));
        float side = random.nextBoolean() ? 1 : -1;
        sweepFrom = to.yRot(side * 0.95F);
        sweepTo = to.yRot(-side * 0.55F);
        entityData.set(AIM, position().add(0, eyeBeamHeight(), 0).add(sweepFrom).toVector3f());
    }

    private Vec3 sweepFrom = Vec3.ZERO, sweepTo = Vec3.ZERO;

    protected void sweepTick(int elapsed, int from, int to, float damage) {
        if (elapsed < from) { // the wind-up: head turned away, eyes heating
            face(position().add(sweepFrom));
            particles(ParticleTypes.SMALL_FLAME, position().add(0, eyeBeamHeight(), 0)
                    .add(Vec3.directionFromRotation(0, getYRot()).scale(getBbWidth() * 0.6)), 2, 0.15, 0.01);
            return;
        }
        if (elapsed >= to) {
            stopBeam();
            return;
        }
        float k = (elapsed - from) / (float) (to - from);
        k = k * k * (3 - 2 * k);
        Vec3 eyes = position().add(0, eyeBeamHeight(), 0);
        Vec3 ray = sweepFrom.lerp(sweepTo, k).normalize();
        Vec3 end = eyes.add(ray.scale(36));
        var hit = level().clip(new ClipContext(eyes, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this));
        Vec3 aim = hit.getLocation();
        entityData.set(AIM, aim.toVector3f());
        entityData.set(BEAM, true);
        face(position().add(ray));
        if (hit.getType() == HitResult.Type.BLOCK && elapsed % 2 == 0 && Terrain.breakable(level(), hit.getBlockPos())) {
            if (random.nextBoolean()) level().destroyBlock(hit.getBlockPos(), false);
            else Terrain.fling(level(), hit.getBlockPos(), new Vec3(ray.x * 0.2, 0.45, ray.z * 0.2));
        }
        if (elapsed % 4 == 0) sound(SoundEvents.BEACON_AMBIENT, 2.0F, 2.0F);
        particles(ParticleTypes.FLAME, aim, 5, 0.2, 0.03);
        for (LivingEntity e : victims(40)) { // anything the beam passes through; armour counts
            if (e.getBoundingBox().inflate(0.3).clip(eyes, aim).isPresent()) e.hurt(damageSources().mobAttack(this), damage);
        }
    }

    protected NicoBoss(EntityType<? extends NicoBoss> type, Level level, BossEvent.BossBarColor color) {
        super(type, level);
        bar = new ServerBossEvent(getDisplayName(), color, BossEvent.BossBarOverlay.NOTCHED_10);
        xpReward = 300;
        setPersistenceRequired();
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        entityData.define(BEAM, false);
        entityData.define(AIM, new Vector3f());
        entityData.define(FLY, false);
    }

    public boolean isBeaming() {
        return entityData.get(BEAM);
    }

    public Vector3f aim() {
        return entityData.get(AIM);
    }

    @Override
    public boolean isFlyingPose() {
        return entityData.get(FLY);
    }

    public boolean enraged() {
        return enraged;
    }

    /** Height of the eyes the beam fires from. */
    public float eyeBeamHeight() {
        return getBbHeight() * 0.82F;
    }

    protected int recovery(int ticks) {
        return enraged ? ticks * 2 / 3 : ticks;
    }

    protected void startFlying(int ticks) {
        flyTicks = ticks;
        entityData.set(FLY, true);
        setNoGravity(true);
        sound(SoundEvents.ENDER_DRAGON_FLAP, 2.0F, 0.8F);
    }

    protected void stopFlying() {
        flyTicks = 0;
        entityData.set(FLY, false);
        setNoGravity(false);
    }

    // ------------------------------------------------------------ staging
    /** The stalker makes its own entrance. */
    protected boolean hasIntro() {
        return true;
    }

    private boolean staged() {
        String a = actionName();
        return busy() && (a.equals("intro") || a.equals("roar") || a.equals("powerup"));
    }

    /** The half-health moment. */
    protected void roar() {
        perform("roar", 40, 22, () -> {
            sound(SoundEvents.ENDER_DRAGON_GROWL, 3.0F, 1.2F);
            Net.shake(this, 32, 30);
            particles(ParticleTypes.EXPLOSION, position().add(0, 2, 0), 12, 1.5, 0);
            dust(position(), 4);
            for (LivingEntity e : victims(7)) { // shove everyone off him, no damage
                Vec3 out = e.position().subtract(position()).multiply(1, 0, 1).normalize();
                e.push(out.x * 1.3, 0.5, out.z * 1.3);
                e.hurtMarked = true;
            }
        });
    }

    protected void barName(Component name) {
        bar.setName(name);
    }

    @Override
    protected boolean beforeThink() {
        if (!introDone && hasIntro()) {
            introDone = true;
            perform("intro", 50, 36, () -> {
                sound(SoundEvents.ENDER_DRAGON_GROWL, 3.0F, 0.9F);
                Net.shake(this, 32, 20);
                dust(position(), 3);
            });
            sound(SoundEvents.WARDEN_EMERGE, 2.0F, 1.2F);
            cooldown = 60;
            return true;
        }
        if (roarPending && onGround()) {
            roarPending = false;
            stopFlying();
            roar();
            cooldown = 50;
            return true;
        }
        return false;
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (staged() && !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) return false;
        if (stunned()) amount *= 1.5F;
        String anim = busy() ? actionName() : "";
        int elapsed = actionTicks();
        boolean landed = super.hurt(source, amount);
        if (landed && !level().isClientSide && isAlive() && busy() && tickCount > stunImmuneUntil
                && source.getEntity() instanceof Player && interrupts(source, amount, anim, elapsed)) {
            stun(50);
        }
        return landed;
    }

    @Override
    public void die(DamageSource source) {
        super.die(source);
        if (level().isClientSide) return;
        cancelMove();
        waves.clear();
        quakes.clear();
        followUp = null;
        onInterrupted();
        stopFlying();
        entityData.set(BEAM, false);
        bar.setProgress(0);
        animate("death");
        sound(SoundEvents.WARDEN_DEATH, 2.0F, 1.1F);
    }

    /** A three second fall instead of the usual tip-over. */
    @Override
    protected void tickDeath() {
        deathTime++;
        if (level().isClientSide) return;
        if (deathTime % 6 == 0 && deathTime < 48) {
            particles(ParticleTypes.EXPLOSION, position().add(0, getBbHeight() * 0.6, 0), 2, getBbWidth() * 0.5, 0);
            sound(SoundEvents.GENERIC_EXPLODE, 0.6F, 1.6F);
        }
        if (deathTime == 49) {
            dust(position(), 3);
            Net.shake(this, 24, 16);
            sound(SoundEvents.ANVIL_LAND, 1.5F, 0.5F);
        }
        if (deathTime >= 80 && !isRemoved()) {
            particles(ParticleTypes.EXPLOSION_EMITTER, position().add(0, 1, 0), 1, 0, 0);
            particles(ParticleTypes.END_ROD, position().add(0, 1, 0), 80, 0.8, 0.15);
            remove(net.minecraft.world.entity.Entity.RemovalReason.KILLED);
        }
    }

    // ------------------------------------------------------------ leap slam
    /** Crouch, spring at the target, crash down on a marked spot. */
    protected void leapSlam(float radius, float damage) {
        sound(SoundEvents.RAVAGER_ROAR, 2.0F, 0.8F);
        perform("slam", 44, 28, () -> {
            leaping = false;
            shockwave(radius, damage);
            smash(level(), blockPosition().below(), 2, 1.6F);
        });
        leaping = true;
        cooldown = recovery(60);
    }

    @Override
    protected void duringMove(String anim, int elapsed) {
        if (!anim.equals("slam") || !leaping) return;
        LivingEntity t = getTarget();
        if (elapsed == 14 && t != null) {
            Vec3 d = t.position().subtract(position()).multiply(1, 0, 1);
            double dist = Math.min(d.length(), 9);
            Vec3 v = d.normalize().scale(dist / 8.0);
            setDeltaMovement(v.x, 0.85, v.z);
            hasImpulse = true;
            telegraph(position().add(d.normalize().scale(dist)), 4, 14);
            sound(SoundEvents.ENDER_DRAGON_FLAP, 2.0F, 1.0F);
        }
        if (elapsed == 23) {
            setDeltaMovement(getDeltaMovement().x * 0.3, -1.5, getDeltaMovement().z * 0.3);
            hasImpulse = true;
        }
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (level().isClientSide || isDeadOrDying()) return;
        if (home == null) home = blockPosition();

        if (!enraged && getHealth() < getMaxHealth() * 0.5F) {
            enraged = true;
            roarPending = true;
        }
        if (enraged && tickCount % 4 == 0) particles(ParticleTypes.ANGRY_VILLAGER, position().add(0, getBbHeight(), 0), 1, 0.6, 0);

        LivingEntity t = getTarget();
        if (flyTicks > 0) {
            flyTicks--;
            if (t == null || flyTicks == 0) {
                stopFlying();
            } else if (!busy()) {
                Vec3 goal = t.position().add(0, distanceTo(t) > 6 ? 3 : 0, 0);
                Vec3 delta = goal.subtract(position());
                if (delta.length() > 2) setDeltaMovement(getDeltaMovement().scale(0.8).add(delta.normalize().scale(0.11)));
                else setDeltaMovement(getDeltaMovement().scale(0.7));
                face(t.position());
            } else {
                setDeltaMovement(getDeltaMovement().scale(0.6));
            }
        }
        // Never wander (or get lured) far from the arena.
        if (position().distanceToSqr(Vec3.atBottomCenterOf(home)) > 48 * 48) {
            teleportTo(home.getX() + 0.5, home.getY() + 0.5, home.getZ() + 0.5);
            stopFlying();
        }
        if (t == null && tickCount % 20 == 0 && getHealth() < getMaxHealth()) {
            heal(4);
            if (getHealth() >= getMaxHealth()) enraged = false;
        }
        tickWaves();
        tickQuakes();
        if (isBeaming() && !busy()) entityData.set(BEAM, false);
        if (followUp != null && !busy()) {
            Runnable next = followUp;
            followUp = null;
            next.run();
        }
    }

    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        bar.setProgress(getHealth() / getMaxHealth());
    }

    protected void shockwave(float radius, float damage) {
        waves.add(new Wave(position(), radius, damage));
        sound(SoundEvents.GENERIC_EXPLODE, 2.0F, 0.6F);
        particles(ParticleTypes.EXPLOSION_EMITTER, position(), 1, 0, 0);
        Net.shake(this, radius + 12, 14);
    }

    private void tickWaves() {
        for (Iterator<Wave> it = waves.iterator(); it.hasNext(); ) {
            Wave w = it.next();
            w.radius += 0.8F;
            dust(w.center, w.radius);
            for (LivingEntity e : victims(w.radius + 2)) {
                double d = e.position().subtract(w.center).horizontalDistance();
                // Jumping over the ring dodges it.
                if (Math.abs(d - w.radius) < 1.1 && e.getY() - w.center.y < 0.6 && !w.hit.contains(e.getId())) {
                    w.hit.add(e.getId());
                    Vec3 out = e.position().subtract(w.center).normalize();
                    strike(e, w.damage, out.x * 0.8, 0.7, out.z * 0.8);
                }
            }
            if (w.radius >= w.max) it.remove();
        }
    }

    /** Begin a sweeping beam; call from a move's duringMove via {@link #beamTick}. */
    protected void beamStart(LivingEntity target) {
        entityData.set(AIM, target.position().add(0, -1.5, 0).toVector3f());
    }

    protected void beamTick(LivingEntity target, int elapsed, int from, int to, float damage) {
        if (elapsed < from) return;
        if (elapsed >= to) {
            entityData.set(BEAM, false);
            return;
        }
        // The aim point trails the target, so sprinting sideways escapes it.
        Vec3 aim = new Vec3(entityData.get(AIM));
        Vec3 want = target.position().add(0, target.getBbHeight() * 0.5, 0);
        Vec3 step = want.subtract(aim);
        double max = enraged ? 0.42 : 0.3;
        if (step.length() > max) step = step.normalize().scale(max);
        aim = aim.add(step);
        entityData.set(AIM, aim.toVector3f());
        entityData.set(BEAM, true);
        face(aim); // he turns with the beam, not ahead of it
        if (elapsed % 4 == 0) sound(SoundEvents.BEACON_AMBIENT, 2.0F, 2.0F);
        beamImpact(aim, damage);
    }

    /** What the beam does where it lands. */
    protected void beamImpact(Vec3 aim, float damage) {
        particles(ParticleTypes.FLAME, aim, 4, 0.2, 0.02);
        particles(ParticleTypes.SMOKE, aim, 2, 0.3, 0.01);
        for (LivingEntity e : victims(40)) {
            if (e.getBoundingBox().inflate(0.45).contains(aim) && e.hurt(damageSources().indirectMagic(this, this), damage)) {
                e.setSecondsOnFire(2);
            }
        }
    }

    protected void stopBeam() {
        entityData.set(BEAM, false);
    }

    /** Break ordinary blocks around a point (respects mobGriefing, spares containers and hard blocks). */
    public static void smash(Level level, BlockPos center, int r, float maxHardness) {
        if (!level.getGameRules().getBoolean(GameRules.RULE_MOBGRIEFING)) return;
        for (BlockPos p : BlockPos.betweenClosed(center.offset(-r, -r, -r), center.offset(r, r, r))) {
            BlockState s = level.getBlockState(p);
            float hard = s.getDestroySpeed(level, p);
            if (!s.isAir() && !s.hasBlockEntity() && hard >= 0 && hard <= maxHardness && p.distSqr(center) <= r * r + 1) {
                level.destroyBlock(p.immutable(), level.random.nextInt(4) == 0);
            }
        }
    }

    protected <T extends NicoMob> void summon(EntityType<T> type, int count, int cap) {
        int have = level().getEntitiesOfClass(NicoMob.class, getBoundingBox().inflate(32), e -> e.getType() == type).size();
        for (int i = 0; i < count && have + i < cap; i++) {
            T m = type.create(level());
            if (m == null) return;
            double a = random.nextDouble() * Math.PI * 2;
            m.moveTo(getX() + Math.cos(a) * 3, getY() + 0.5, getZ() + Math.sin(a) * 3, random.nextFloat() * 360, 0);
            m.setTarget(getTarget());
            level().addFreshEntity(m);
            particles(ParticleTypes.POOF, m.position().add(0, 1, 0), 20, 0.5, 0.05);
        }
    }

    @Override
    public boolean removeWhenFarAway(double d) {
        return false;
    }

    @Override
    public boolean canChangeDimensions() {
        return false;
    }

    @Override
    public void startSeenByPlayer(ServerPlayer player) {
        super.startSeenByPlayer(player);
        bar.addPlayer(player);
    }

    @Override
    public void stopSeenByPlayer(ServerPlayer player) {
        super.stopSeenByPlayer(player);
        bar.removePlayer(player);
    }

    @Override
    public void setCustomName(Component name) {
        super.setCustomName(name);
        bar.setName(getDisplayName());
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        if (home != null) tag.putLong("Home", home.asLong());
        tag.putBoolean("Introduced", introDone);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if (tag.contains("Home")) home = BlockPos.of(tag.getLong("Home"));
        introDone = tag.getBoolean("Introduced");
        bar.setName(getDisplayName());
    }
}
