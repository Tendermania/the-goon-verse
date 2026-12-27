package com.nicoverse.entity;

import net.minecraft.util.Mth;
import com.nicoverse.Reg;
import com.nicoverse.net.Net;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3f;

/**
 * Jack Black, ascended: blink strikes, an energy scythe, ki bullet hell, ground spikes, a charged beam and a
 * sky sphere. Every charged attack can be broken by dealing enough damage while he gathers it.
 */
public class JackBlack extends NicoBoss {
    private static final EntityDataAccessor<Boolean> POWERED = SynchedEntityData.defineId(JackBlack.class, EntityDataSerializers.BOOLEAN);
    /** Which charge is building: 0 none, 1 barrage, 2 beam, 3 sphere, 4 spikes. */
    private static final EntityDataAccessor<Integer> CHARGE = SynchedEntityData.defineId(JackBlack.class, EntityDataSerializers.INT);

    private static final EntityDataAccessor<Boolean> CLONE = SynchedEntityData.defineId(JackBlack.class, EntityDataSerializers.BOOLEAN);
    /** The tear in time: where it hangs, and how long it has been open (0 = none). */
    private static final EntityDataAccessor<Vector3f> RIFT = SynchedEntityData.defineId(JackBlack.class, EntityDataSerializers.VECTOR3);
    private static final EntityDataAccessor<Integer> RIFT_AGE = SynchedEntityData.defineId(JackBlack.class, EntityDataSerializers.INT);
    public static final int RIFT_LIFE = 130;
    private static final DustParticleOptions VOID = new DustParticleOptions(new Vector3f(0.45F, 0.08F, 0.75F), 1.6F);
    private JackBlack maker;

    private static final DustParticleOptions BLAZE = new DustParticleOptions(new Vector3f(1.0F, 0.62F, 0.86F), 1.8F);
    private static final DustParticleOptions PINK = new DustParticleOptions(new Vector3f(0.85F, 0.12F, 0.55F), 1.4F);

    private float poise;
    private int last;
    private float spiral;

    public JackBlack(EntityType<? extends JackBlack> type, Level level) {
        super(type, level, BossEvent.BossBarColor.PINK);
        xpReward = 500;
    }

    public static AttributeSupplier.Builder attributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 600).add(Attributes.ARMOR, 8)
                .add(Attributes.MOVEMENT_SPEED, 0.32).add(Attributes.KNOCKBACK_RESISTANCE, 1)
                .add(Attributes.FOLLOW_RANGE, 48);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        entityData.define(POWERED, false);
        entityData.define(CHARGE, 0);
        entityData.define(CLONE, false);
        entityData.define(RIFT, new Vector3f());
        entityData.define(RIFT_AGE, 0);
    }

    /** A weaker echo of him, pulled out of the tear: one solid hit sends it back. */
    public boolean echo() {
        return entityData.get(CLONE);
    }

    public int riftAge() {
        return entityData.get(RIFT_AGE);
    }

    public Vector3f rift() {
        return entityData.get(RIFT);
    }

    @Override
    protected boolean hasIntro() {
        return !echo();
    }

    @Override
    public void startSeenByPlayer(net.minecraft.server.level.ServerPlayer player) {
        if (!echo()) super.startSeenByPlayer(player);
    }

    @Override
    public boolean shouldBeSaved() {
        return !echo();
    }

    @Override
    protected boolean shouldDropLoot() {
        return !echo() && super.shouldDropLoot();
    }

    private void vanish() {
        particles(VOID, position().add(0, 1.4, 0), 40, 0.5, 0);
        particles(ParticleTypes.REVERSE_PORTAL, position().add(0, 1.4, 0), 40, 0.3, 0.1);
        sound(SoundEvents.ENDERMAN_TELEPORT, 1.2F, 0.6F);
        discard();
    }

    public boolean powered() {
        return entityData.get(POWERED);
    }

    public int charge() {
        return entityData.get(CHARGE);
    }

    /** Client only: how far the body is banked into its flight, eased so turns roll smoothly. */
    private float lean, leanO, roll, rollO;

    private void tickLean() {
        leanO = lean;
        rollO = roll;
        double dx = getX() - xo, dz = getZ() - zo;
        float yaw = yBodyRot * ((float) Math.PI / 180);
        double forward = -Math.sin(yaw) * dx + Math.cos(yaw) * dz;
        double right = -Math.cos(yaw) * dx - Math.sin(yaw) * dz;
        lean += (Mth.clamp((float) forward * 190, -35, 68) - lean) * 0.16F;
        roll += (Mth.clamp((float) right * 170, -38, 38) - roll) * 0.16F;
    }

    public float lean(float partialTick) {
        return Mth.lerp(partialTick, leanO, lean);
    }

    public float roll(float partialTick) {
        return Mth.lerp(partialTick, rollO, roll);
    }

    private float breakPoint() {
        return powered() ? 34 : 26;
    }

    // ------------------------------------------------------------ interrupting him
    private void startCharge(int kind) {
        entityData.set(CHARGE, kind);
        poise = 0;
        barName(Component.translatable("nicoverse.jack.charging", getDisplayName()));
    }

    private void endCharge() {
        if (charge() == 0) return;
        entityData.set(CHARGE, 0);
        barName(getDisplayName());
    }

    public boolean staggered() {
        return busy() && (actionName().equals("stagger") || actionName().equals("downed"));
    }

    private int headImmuneUntil;

    private void knockDown() {
        headImmuneUntil = tickCount + 240;
        endCharge();
        stopBeam();
        cancelMove();
        stopFlying();
        setDeltaMovement(0, -0.7, 0);
        perform("downed", 80, -1, null);
        cooldown = 90;
        sound(SoundEvents.ANVIL_LAND, 2.5F, 1.2F);
        sound(SoundEvents.PLAYER_ATTACK_CRIT, 3.0F, 0.6F);
        particles(ParticleTypes.CRIT, position().add(0, getBbHeight(), 0), 50, 0.4, 0.5);
    }

    private void interrupt() {
        endCharge();
        stopBeam();
        cancelMove();
        stopFlying();
        perform("stagger", 44, -1, null);
        sound(SoundEvents.SHIELD_BREAK, 2.5F, 0.7F);
        sound(SoundEvents.BEACON_DEACTIVATE, 2.5F, 1.4F);
        particles(ParticleTypes.CRIT, position().add(0, 1.6, 0), 60, 0.6, 0.5);
        particles(ParticleTypes.FLASH, position().add(0, 1.6, 0), 1, 0, 0);
        Net.shake(this, 24, 10);
        cooldown = recovery(60);
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (echo()) {
            if (level().isClientSide || source.getEntity() == null || source.getEntity() instanceof JackBlack) return false;
            vanish();
            return true;
        }
        // transformed, he trades his guard for fury
        if (powered()) amount *= 1.35F;
        boolean down = busy() && actionName().equals("downed");
        if (staggered()) amount *= down ? 2.0F : 1.5F;
        Entity shot = source.getDirectEntity();
        boolean headshot = shot instanceof Projectile && shot.getY() >= getY() + getBbHeight() * 0.68;
        float before = getHealth();
        boolean hit = super.hurt(source, headshot ? amount * 1.5F : amount);
        if (hit && !level().isClientSide && down) particles(ParticleTypes.CRIT, position().add(0, 1.2, 0), 14, 0.4, 0.4);
        if (hit && !level().isClientSide && headshot && isAlive() && tickCount > headImmuneUntil) {
            knockDown();
            return true;
        }
        if (hit && !level().isClientSide && charge() != 0 && isAlive()) {
            poise += before - getHealth();
            particles(ParticleTypes.ENCHANTED_HIT, position().add(0, 1.6, 0), 8, 0.5, 0.3);
            if (poise >= breakPoint()) interrupt();
        }
        return hit;
    }

    @Override
    public void die(DamageSource source) {
        endCharge();
        super.die(source);
    }

    // ------------------------------------------------------------ powering up
    /** The pink form moves faster. */
    private void fury(boolean on) {
        getAttribute(Attributes.MOVEMENT_SPEED).setBaseValue(on ? 0.42 : 0.32);
    }

    @Override
    protected int recovery(int ticks) {
        return powered() ? ticks / 2 : ticks;
    }

    @Override
    protected void roar() {
        if (echo()) return;
        endCharge();
        perform("powerup", 36, 20, () -> {
            Net.fxNear(this, 32, Net.Fx.IMPACT, 8);
            entityData.set(POWERED, true);
            fury(true);
            sound(SoundEvents.ENDER_DRAGON_GROWL, 3.0F, 1.4F);
            sound(SoundEvents.TOTEM_USE, 2.0F, 0.7F);
            particles(ParticleTypes.EXPLOSION_EMITTER, position().add(0, 1, 0), 1, 0, 0);
            particles(ParticleTypes.END_ROD, position().add(0, 1.5, 0), 120, 0.4, 0.5);
            shockwave(12, 6);
            smash(level(), blockPosition(), 2, 0.8F);
        });
        sound(SoundEvents.BEACON_POWER_SELECT, 3.0F, 0.6F);
    }

    // ------------------------------------------------------------ choosing
    @Override
    protected void think(LivingEntity target, double distance) {
        if (echo()) { // echoes only dash in and cut
            if (distance > 5) blinkStrike(target);
            else {
                face(target.position());
                perform("attack", 18, 8, () -> melee(2.8, 4, 0.8));
                cooldown = 36;
            }
            return;
        }
        if (onGround() && !isFlyingPose() && random.nextFloat() < (powered() ? 0.4F : 0.28F)) {
            takeOff(powered() ? 180 : 130);
            return;
        }
        int pick;
        do {
            float r = random.nextFloat();
            if (distance < 5) pick = r < 0.3F ? 0 : r < 0.65F ? 1 : r < 0.75F ? 3 : r < 0.85F ? 6 : 2;
            else pick = r < 0.12F ? 0 : r < 0.23F ? 2 : r < 0.38F ? 3 : r < 0.53F ? 4 : r < 0.7F ? 5 : r < 0.84F ? 6 : 7;
            if (powered() && random.nextFloat() < 0.2F) pick = 0;
        } while (pick == last && pick != 0);
        last = pick;
        switch (pick) {
            case 0 -> blinkStrike(target);
            case 1 -> scytheCombo();
            case 2 -> reap(target);
            case 3 -> barrage();
            case 4 -> kiBeam(target);
            case 5 -> sphere(target);
            case 7 -> tearTime(target);
            default -> spikes();
        }
    }

    private void afterimage() {
        particles(ParticleTypes.FLASH, position().add(0, 1.4, 0), 1, 0, 0);
        particles(powered() ? BLAZE : PINK, position().add(0, 1.4, 0), 36, 0.45, 0);
        sound(SoundEvents.ENDERMAN_TELEPORT, 1.6F, 1.8F);
    }

    /** He coils, then launches off the floor, cracking it behind him. */
    private void takeOff(int ticks) {
        perform("takeoff", 20, 9, () -> {
            startFlying(ticks);
            setDeltaMovement(getDeltaMovement().x, 1.0, getDeltaMovement().z);
            hasImpulse = true;
            sound(SoundEvents.GENERIC_EXPLODE, 1.6F, 1.5F);
            sound(SoundEvents.FIREWORK_ROCKET_LAUNCH, 2.5F, 0.6F);
            Net.shake(this, 20, 8);
            dust(position(), 3);
            particles(ParticleTypes.CLOUD, position().add(0, 0.2, 0), 40, 1.4, 0.12);
            shockwave(5, 0);
        });
        sound(SoundEvents.BEACON_POWER_SELECT, 1.5F, 1.6F);
        cooldown = 24;
    }

    private int echoes() {
        return level().getEntitiesOfClass(JackBlack.class, getBoundingBox().inflate(48), e -> e.maker == this && e.isAlive()).size();
    }

    /** Rips a purple tear in time beside him; echoes of himself step out of it before it seals. */
    private void tearTime(LivingEntity target) {
        if (riftAge() > 0 || echoes() > 0) {
            takeOff(100);
            cooldown = 20;
            return;
        }
        Vec3 ahead = target.position().subtract(position()).multiply(1, 0, 1).normalize();
        Vec3 at = position().add(-ahead.z * 3.5, 0.2, ahead.x * 3.5);
        sound(SoundEvents.EVOKER_PREPARE_SUMMON, 3.0F, 0.6F);
        perform("summon", 30, 18, () -> {
            entityData.set(RIFT, at.toVector3f());
            entityData.set(RIFT_AGE, 1);
            sound(SoundEvents.END_PORTAL_SPAWN, 1.0F, 1.6F);
            sound(SoundEvents.GLASS_BREAK, 2.5F, 0.5F);
            Net.shake(this, 24, 12);
        });
        cooldown = recovery(70);
    }

    private void tickRift() {
        int age = riftAge();
        if (age == 0) return;
        Vec3 at = new Vec3(rift());
        if (age % 2 == 0) {
            particles(ParticleTypes.REVERSE_PORTAL, at.add(0, 2, 0), 6, 0.3, 0.06);
            particles(VOID, at.add(0, 0.5 + random.nextDouble() * 3, 0), 3, 0.5, 0);
        }
        int most = powered() ? 3 : 2;
        if (age >= 24 && age < RIFT_LIFE - 30 && (age - 24) % 24 == 0 && (age - 24) / 24 < most) stepOut(at);
        if (age % 20 == 0 && age < RIFT_LIFE - 20) sound(SoundEvents.PORTAL_AMBIENT, 0.8F, 1.7F);
        if (age == RIFT_LIFE - 16) sound(SoundEvents.BEACON_DEACTIVATE, 2.0F, 1.8F);
        entityData.set(RIFT_AGE, age >= RIFT_LIFE ? 0 : age + 1);
    }

    private void stepOut(Vec3 at) {
        JackBlack echo = Reg.JACK_BLACK.get().create(level());
        if (echo == null) return;
        echo.entityData.set(CLONE, true);
        echo.entityData.set(POWERED, powered());
        echo.maker = this;
        echo.moveTo(at.x, at.y, at.z, getYRot(), 0);
        echo.setTarget(getTarget());
        level().addFreshEntity(echo);
        particles(VOID, at.add(0, 1.4, 0), 30, 0.4, 0);
        sound(SoundEvents.ENDERMAN_TELEPORT, 1.6F, 0.7F);
    }

    /** Vanish, reappear behind the target already swinging. */
    private void blinkStrike(LivingEntity target) {
        afterimage();
        Vec3 behind = target.position().subtract(Vec3.directionFromRotation(0, target.getYRot()).scale(2.2));
        if (!randomTeleport(behind.x, behind.y + 0.5, behind.z, false)) {
            randomTeleport(target.getX(), target.getY() + 0.5, target.getZ(), false);
        }
        face(target.position());
        afterimage();
        perform("attack", 18, 8, () -> {
            sound(SoundEvents.PLAYER_ATTACK_KNOCKBACK, 2.0F, 0.6F);
            melee(2.8, echo() ? 4 : 10, echo() ? 0.8 : 2.0);
        });
        cooldown = echo() ? 50 : recovery(28);
    }

    /** Three sweeps of the scythe; the last throws a crescent. */
    private void scytheCombo() {
        perform("slash", 44, -1, null);
        cooldown = recovery(56);
    }

    private void sweep(float damage, double knockback) {
        sound(SoundEvents.PLAYER_ATTACK_SWEEP, 2.5F, 0.7F);
        sound(SoundEvents.AMETHYST_BLOCK_CHIME, 2.0F, 0.6F);
        Vec3 f = Vec3.directionFromRotation(0, getYRot());
        particles(ParticleTypes.SWEEP_ATTACK, position().add(f.scale(2.2)).add(0, 1.2, 0), 4, 0.8, 0);
        particles(PINK, position().add(f.scale(2.6)).add(0, 1.2, 0), 30, 0.9, 0);
        melee(4.0, damage, knockback);
    }

    private void crescent(double yawOffset, double speed) {
        Vec3 dir = Vec3.directionFromRotation(0, (float) (getYRot() + yawOffset));
        KiBolt.fire(this, position().add(dir.scale(1.6)).add(0, 0.55, 0), dir.scale(speed), KiBolt.CRESCENT, 9);
    }

    /** Scythe slashes that fly: low pink crescents, jump them. */
    private void reap(LivingEntity target) {
        sound(SoundEvents.BEACON_AMBIENT, 2.0F, 1.8F);
        perform("reap", 34, 17, () -> {
            sound(SoundEvents.TRIDENT_RIPTIDE_1, 2.0F, 1.3F);
            crescent(0, 0.6);
            if (powered()) {
                crescent(-30, 0.55);
                crescent(30, 0.55);
            }
        });
        cooldown = recovery(44);
    }

    private void barrage() {
        startCharge(1);
        spiral = random.nextFloat() * 360;
        perform("barrage", 72, -1, null);
        sound(SoundEvents.BEACON_ACTIVATE, 2.5F, 1.6F);
        cooldown = recovery(96);
    }

    private void kiBeam(LivingEntity target) {
        startCharge(2);
        beamStart(target);
        perform("beam", 76, -1, null);
        sound(SoundEvents.WARDEN_SONIC_CHARGE, 3.0F, 0.9F);
        cooldown = recovery(100);
    }

    private void sphere(LivingEntity target) {
        startCharge(3);
        perform("sphere", 54, 37, () -> {
            endCharge();
            LivingEntity t = getTarget();
            if (t == null) return;
            Vec3 from = position().add(0, getBbHeight() + 1.6, 0);
            Vec3 aim = t.position();
            telegraph(aim, 5, 18);
            KiBolt.fire(this, from, aim.subtract(from).normalize().scale(0.6), KiBolt.SPHERE, 16);
            sound(SoundEvents.ENDER_DRAGON_SHOOT, 3.0F, 0.5F);
        });
        sound(SoundEvents.BEACON_POWER_SELECT, 2.5F, 0.5F);
        cooldown = recovery(80);
    }

    private void spikes() {
        startCharge(4);
        perform("spikes", 40, 18, () -> {
            endCharge();
            erupt();
        });
        sound(SoundEvents.WARDEN_ATTACK_IMPACT, 2.0F, 0.6F);
        cooldown = recovery(60);
    }

    /** Lines of spikes racing out from his fist, then (powered) a ring closing on you. */
    private void erupt() {
        LivingEntity t = getTarget();
        Net.shake(this, 20, 12);
        sound(SoundEvents.GENERIC_EXPLODE, 2.0F, 0.8F);
        float aim = getYRot();
        int lines = powered() ? 5 : 3;
        for (int l = 0; l < lines; l++) {
            Vec3 dir = Vec3.directionFromRotation(0, aim + (l - lines / 2) * 26);
            for (int i = 1; i <= 11; i++) EnergySpike.summon(this, position().add(dir.scale(i * 1.4)), i * 2);
        }
        if (t == null) return;
        EnergySpike.summon(this, t.position(), 14);
        if (powered()) {
            for (int i = 0; i < 10; i++) {
                double a = Math.PI * 2 * i / 10;
                EnergySpike.summon(this, t.position().add(Math.cos(a) * 3.2, 0, Math.sin(a) * 3.2), 28);
            }
        }
    }

    // ------------------------------------------------------------ channels
    private void ringShot(float yaw, double speed, int kind) {
        Vec3 dir = Vec3.directionFromRotation(0, yaw);
        KiBolt.fire(this, position().add(dir.scale(1.2)).add(0, 1.0, 0), dir.scale(speed), kind, 5);
    }

    @Override
    protected void duringMove(String anim, int elapsed) {
        LivingEntity t = getTarget();
        switch (anim) {
            case "slash" -> {
                if (elapsed == 2 || elapsed == 14) lunge(t);
                if (elapsed == 10) sweep(8, 0.6);
                if (elapsed == 21) sweep(8, 0.6);
                if (elapsed == 33) {
                    sweep(11, 1.6);
                    crescent(0, 0.6);
                }
            }
            case "barrage" -> {
                if (elapsed >= 10 && elapsed <= 66 && elapsed % 3 == 0) {
                    int arms = powered() ? 5 : 3;
                    spiral += 13;
                    for (int i = 0; i < arms; i++) ringShot(spiral + i * 360F / arms, 0.32, KiBolt.BLUE);
                    sound(SoundEvents.AMETHYST_BLOCK_HIT, 1.5F, 1.8F);
                }
                // aimed fans punish standing in one gap
                if (t != null && elapsed >= 24 && elapsed <= 66 && elapsed % 20 == 4) {
                    Vec3 from = position().add(0, 2.0, 0);
                    Vec3 to = t.position().add(0, 1, 0).subtract(from);
                    for (int i = -2; i <= 2; i++) {
                        KiBolt.fire(this, from, to.yRot(i * 0.2F).normalize().scale(0.55), KiBolt.GOLD, 6);
                    }
                    sound(SoundEvents.BLAZE_SHOOT, 2.0F, 1.4F);
                }
                if (elapsed == 71) endCharge();
            }
            case "beam" -> {
                if (t != null) {
                    if (elapsed < 34) {
                        beamStart(t);
                        if (elapsed % 6 == 0) telegraph(t.position(), 1.2, 6);
                    } else {
                        beamTick(t, elapsed, 34, 68, 7);
                    }
                }
                if (elapsed == 34) {
                    sound(SoundEvents.WARDEN_SONIC_BOOM, 3.0F, 1.2F);
                    Net.shake(this, 32, 34);
                }
                if (elapsed == 68) {
                    stopBeam();
                    endCharge();
                }
            }
            default -> {
            }
        }
        if (charge() != 0 && elapsed % 3 == 0) {
            particles(powered() ? BLAZE : PINK, position().add(0, 0.4 + random.nextDouble() * 2.4, 0), 6, 0.9, 0);
        }
    }

    private void lunge(LivingEntity t) {
        if (t == null || distanceTo(t) < 2.5) return;
        Vec3 d = t.position().subtract(position()).multiply(1, 0, 1).normalize();
        setDeltaMovement(d.x * 0.8, 0.15, d.z * 0.8);
        hasImpulse = true;
    }

    @Override
    protected void beamImpact(Vec3 aim, float damage) {
        particles(ParticleTypes.EXPLOSION, aim, 1, 0.4, 0);
        particles(ParticleTypes.END_ROD, aim, 6, 0.3, 0.15);
        particles(ParticleTypes.SOUL_FIRE_FLAME, aim, 4, 0.3, 0.05);
        for (LivingEntity e : victims(48)) {
            if (e.getBoundingBox().inflate(0.7).contains(aim)) e.hurt(damageSources().indirectMagic(this, this), damage);
        }
    }

    @Override
    public float eyeBeamHeight() {
        return 1.5F;
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (level().isClientSide) {
            tickLean();
            if (isAlive() && tickCount % (powered() ? 2 : 6) == 0) {
                level().addParticle(powered() ? BLAZE : PINK, getRandomX(0.9), getY() + random.nextDouble() * 0.6,
                        getRandomZ(0.9), 0, 0.3, 0);
            }
            return;
        }
        if (echo() && (maker == null || !maker.isAlive() || tickCount > 500)) {
            vanish();
            return;
        }
        tickRift();
        if (charge() != 0 && !busy()) endCharge();
        if (powered() && !enraged() && getHealth() >= getMaxHealth()) entityData.set(POWERED, false);
        if (!powered() && getAttribute(Attributes.MOVEMENT_SPEED).getBaseValue() > 0.33) fury(false);
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putBoolean("Powered", powered());
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        entityData.set(POWERED, tag.getBoolean("Powered"));
        fury(powered());
    }
}
