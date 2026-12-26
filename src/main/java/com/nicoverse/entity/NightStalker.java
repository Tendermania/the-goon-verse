package com.nicoverse.entity;

import com.nicoverse.net.Net;
import com.nicoverse.world.Stalking;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import com.nicoverse.Reg;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.EvokerFangs;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.Vec3;

/** Haunts the Murphy biome (PEEK and LUNGE), and is a boss in the dreamscape (BOSS). */
public class NightStalker extends NicoBoss {
    public enum Mode { PEEK, LUNGE, BOSS, CLONE }

    private static final EntityDataAccessor<Boolean> GHOST =
            SynchedEntityData.defineId(NightStalker.class, EntityDataSerializers.BOOLEAN);
    private static final int THROW_AT = 100;
    private NightStalker owner;
    private final List<NightStalker> clones = new ArrayList<>();
    private int soulReady = 300, counterHits;
    private boolean casting;

    private Mode mode = Mode.BOSS;
    private int age;
    private int seen;
    private boolean opened;

    public NightStalker(EntityType<? extends NightStalker> type, Level level) {
        super(type, level, BossEvent.BossBarColor.BLUE);
    }

    public static AttributeSupplier.Builder attributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 350).add(Attributes.ARMOR, 8)
                .add(Attributes.MOVEMENT_SPEED, 0.34).add(Attributes.KNOCKBACK_RESISTANCE, 0.8)
                .add(Attributes.FOLLOW_RANGE, 64);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        entityData.define(GHOST, false);
    }

    /** A see-through copy conjured by the soul attack. */
    public boolean ghost() {
        return entityData.get(GHOST);
    }

    @Override
    protected boolean hasIntro() {
        return false;
    }

    public void setMode(Mode m) {
        mode = m;
        if (m == Mode.PEEK) setNoAi(true);
        if (m == Mode.CLONE) {
            entityData.set(GHOST, true);
            getAttribute(Attributes.MAX_HEALTH).setBaseValue(1);
            setHealth(1);
        }
    }

    public Mode mode() {
        return mode;
    }

    @Override
    public void startSeenByPlayer(ServerPlayer player) {
        if (mode == Mode.BOSS) super.startSeenByPlayer(player); // no boss bar while stalking
    }

    @Override
    public void tick() {
        super.tick();
        if (level().isClientSide) return;
        if (mode == Mode.BOSS) {
            // Only the one on record may exist: a stale copy loading in later removes itself.
            if (isAlive() && tickCount % 10 == 0 && level().dimension() == Stalking.DREAM && !Stalking.isTheBoss(this)) discard();
            return;
        }
        if (mode == Mode.CLONE) {
            if (owner == null || !owner.isAlive() || !owner.casting) vanish();
            return;
        }
        age++;
        Player p = level().getNearestPlayer(this, 80);
        if (p == null || age > 400) {
            vanish();
            return;
        }
        if (mode == Mode.PEEK) {
            face(p.position());
            Vec3 to = getEyePosition().subtract(p.getEyePosition()).normalize();
            if (p.getViewVector(1).dot(to) > 0.95 && p.hasLineOfSight(this)) seen++;
            if (seen > 25 || distanceTo(p) < 9) {
                sound(SoundEvents.ENDERMAN_TELEPORT, 1.0F, 0.4F);
                vanish();
            }
        } else if (age == 1) {
            emerge(p);
        }
    }

    private void vanish() {
        particles(ParticleTypes.LARGE_SMOKE, position().add(0, 1, 0), 30, 0.4, 0.02);
        discard();
    }

    /** Claws up out of the ground, twitching. */
    public void emerge(LivingEntity target) {
        BlockPos under = blockPosition().below();
        var state = level().getBlockState(under).isAir() ? Blocks.SCULK.defaultBlockState() : level().getBlockState(under);
        particles(new BlockParticleOption(ParticleTypes.BLOCK, state), position().add(0, 0.2, 0), 90, 0.6, 0.1);
        particles(ParticleTypes.SCULK_SOUL, position(), 16, 0.6, 0.05);
        sound(SoundEvents.WARDEN_EMERGE, 2.0F, 1.4F);
        setTarget(target);
        perform("emerge", 48, -1, null);
    }

    @Override
    public boolean doHurtTarget(net.minecraft.world.entity.Entity e) {
        return false;
    }

    @Override
    protected void think(LivingEntity target, double distance) {
        if (mode == Mode.PEEK) return;
        if (mode == Mode.CLONE) {
            if (distance < 2.6) {
                perform("attack", 14, 8, () -> melee(2.0, 3, 0.3));
                cooldown = 40;
            }
            return;
        }
        if (mode == Mode.LUNGE) {
            if (distance < 3) {
                perform("attack", 16, 8, () -> {
                    melee(2.4, 5, 0.8);
                    if (target instanceof ServerPlayer p) {
                        Net.fx(p, Net.Fx.JUMPSCARE, 22);
                        Stalking.screech(p);
                    }
                    vanish();
                });
            }
            return;
        }
        if (!opened) {
            opened = true;
            emerge(target);
            cooldown = 60;
            return;
        }
        if (--soulReady <= 0 || tickCount > 500 && soulReady < 290 && random.nextInt(12) == 0) {
            souls(target);
            return;
        }
        int r = random.nextInt(enraged() ? 7 : 6);
        if (distance < 3.6 && r < 2) {
            perform("attack", 14, 8, () -> {
                sound(SoundEvents.PLAYER_ATTACK_SWEEP, 1.5F, 0.5F);
                melee(2.6, 9, 0.9);
            });
            cooldown = recovery(22);
        } else if (distance < 6 && r < 4) { // claws: two raking swipes
            telegraph(position().add(Vec3.directionFromRotation(0, getYRot()).scale(2)), 2.2, 12);
            sound(SoundEvents.WARDEN_ATTACK_IMPACT, 1.5F, 1.6F);
            perform("slash", 34, -1, null);
            cooldown = recovery(40);
        } else if (r == 0 || distance > 14) { // blink behind the target
            Vec3 back = Vec3.directionFromRotation(0, target.getYRot()).scale(-2.5);
            particles(ParticleTypes.LARGE_SMOKE, position().add(0, 1, 0), 30, 0.4, 0.02);
            if (randomTeleport(target.getX() + back.x, target.getY(), target.getZ() + back.z, true)) {
                sound(SoundEvents.ENDERMAN_TELEPORT, 2.0F, 0.5F);
            }
            cooldown = 8;
        } else if (r == 1) { // go under and burst up elsewhere
            double a = random.nextDouble() * Math.PI * 2;
            randomTeleport(target.getX() + Math.cos(a) * 3, target.getY(), target.getZ() + Math.sin(a) * 3, true);
            emerge(target);
            cooldown = 55;
        } else if (r == 2) { // a line of nightmare jaws
            perform("cast", 28, 14, () -> fangs(target));
            cooldown = recovery(45);
        } else if (r == 3) { // lights out
            perform("prank", 40, 24, () -> {
                sound(SoundEvents.WARDEN_SONIC_CHARGE, 2.0F, 0.6F);
                target.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 120));
                if (enraged() && target instanceof ServerPlayer p) {
                    Net.fx(p, Net.Fx.JUMPSCARE, 14);
                    Stalking.screech(p);
                }
            });
            cooldown = recovery(50);
        } else if (distance < 9) {
            telegraph(position(), 4, 19);
            perform("slam", 32, 19, () -> shockwave(10, 7));
            cooldown = recovery(50);
        }
    }

    /** Calls up ghost copies and gathers their souls into one huge orb. Three hits break it. */
    private void souls(LivingEntity target) {
        soulReady = 26; // counted in decisions: roughly once every half minute or more
        counterHits = 0;
        casting = true;
        clones.clear();
        Net.shake(this, 40, 30);
        sound(SoundEvents.WARDEN_SONIC_CHARGE, 3.0F, 0.5F);
        sound(SoundEvents.SOUL_ESCAPE, 4.0F, 0.5F);
        if (level() instanceof ServerLevel server) {
            for (int i = 0; i < 4; i++) {
                double a = Math.PI / 2 * i + 0.4;
                NightStalker copy = Reg.NIGHT_STALKER.get().create(server);
                if (copy == null) continue;
                copy.moveTo(getX() + Math.cos(a) * 6, getY(), getZ() + Math.sin(a) * 6, getYRot(), 0);
                copy.setMode(Mode.CLONE);
                copy.owner = this;
                copy.setTarget(target);
                server.addFreshEntity(copy);
                particles(ParticleTypes.SCULK_SOUL, copy.position().add(0, 1, 0), 20, 0.4, 0.05);
                clones.add(copy);
            }
        }
        perform("souls", THROW_AT + 20, -1, null);
        cooldown = THROW_AT + 40;
    }

    private Vec3 orb() {
        return position().add(0, getBbHeight() + 2.0, 0);
    }

    @Override
    protected void duringMove(String anim, int elapsed) {
        LivingEntity t = getTarget();
        if (anim.equals("slash") && (elapsed == 12 || elapsed == 22)) {
            if (t != null) {
                Vec3 to = t.position().subtract(position()).multiply(1, 0, 1).normalize().scale(0.6);
                setDeltaMovement(to.x, 0.1, to.z);
                hasImpulse = true;
            }
            sound(SoundEvents.PLAYER_ATTACK_SWEEP, 2.0F, elapsed == 12 ? 0.6F : 0.45F);
            particles(ParticleTypes.SWEEP_ATTACK, position().add(Vec3.directionFromRotation(0, getYRot()).scale(2))
                    .add(0, 1.6, 0), 5, 0.7, 0);
            melee(3.2, 7, 0.6);
        }
        if (!anim.equals("souls")) return;
        setDeltaMovement(0, getDeltaMovement().y, 0);
        Vec3 orb = orb();
        if (elapsed < THROW_AT) {
            double size = 0.2 + elapsed / (double) THROW_AT * 1.3;
            for (NightStalker copy : clones) { // streams of souls flowing into the ball
                if (!copy.isAlive()) continue;
                Vec3 from = copy.position().add(0, 1.8, 0);
                particles(ParticleTypes.SOUL_FIRE_FLAME, from.lerp(orb, (elapsed % 10) / 10.0), 2, 0.05, 0);
                particles(ParticleTypes.SOUL, from.lerp(orb, ((elapsed + 5) % 10) / 10.0), 1, 0.05, 0);
            }
            particles(ParticleTypes.SOUL_FIRE_FLAME, orb, (int) (8 + size * 30), size * 0.45, 0.01);
            particles(ParticleTypes.SCULK_CHARGE_POP, orb, 6, size, 0);
            particles(ParticleTypes.REVERSE_PORTAL, position().add(0, 0.3, 0), 12, 1.5, 0.05);
            if (elapsed % 20 == 0) {
                sound(SoundEvents.WARDEN_HEARTBEAT, 4.0F, 0.6F + elapsed / 120F);
                Net.shake(this, 32, 8);
            }
        } else if (elapsed == THROW_AT) {
            casting = false;
            if (t != null) {
                telegraph(t.position(), 4, 14);
                KiBolt.fire(this, orb, t.position().subtract(orb).normalize().scale(0.75), KiBolt.SOUL, 15);
                sound(SoundEvents.WARDEN_SONIC_BOOM, 4.0F, 0.7F);
            }
        }
    }

    @Override
    protected boolean interrupts(DamageSource source, float amount, String anim, int elapsed) {
        return switch (anim) {
            case "slam" -> elapsed < 19 && chanceOnce(0.5F, elapsed);
            case "slash" -> elapsed < 12 && chanceOnce(0.5F, elapsed);
            case "souls" -> elapsed < THROW_AT && ++counterHits >= 3;
            default -> false;
        };
    }

    @Override
    protected void onInterrupted() {
        if (casting) { // the gathered souls turn on him
            casting = false;
            particles(ParticleTypes.SOUL_FIRE_FLAME, position().add(0, 1.5, 0), 160, 0.8, 0.25);
            particles(ParticleTypes.SCULK_SOUL, position().add(0, 2.5, 0), 40, 1.0, 0.1);
            particles(ParticleTypes.EXPLOSION_EMITTER, orb(), 1, 0, 0);
            sound(SoundEvents.SOUL_ESCAPE, 4.0F, 1.4F);
            setHealth(Math.max(1, getHealth() - 30));
        }
        // once he recovers he gets away
        then(() -> {
            for (int i = 0; i < 12; i++) {
                double a = random.nextDouble() * Math.PI * 2, r = 6 + random.nextDouble() * 9;
                particles(ParticleTypes.LARGE_SMOKE, position().add(0, 1, 0), 30, 0.4, 0.02);
                if (randomTeleport(Math.cos(a) * r + (level().dimension() == Stalking.DREAM ? 0 : getX()), getY() + 1,
                        Math.sin(a) * r + (level().dimension() == Stalking.DREAM ? 0 : getZ()), true)) {
                    sound(SoundEvents.ENDERMAN_TELEPORT, 2.0F, 0.5F);
                    break;
                }
            }
        });
    }

    private void fangs(LivingEntity target) {
        Vec3 dir = target.position().subtract(position()).multiply(1, 0, 1).normalize();
        float yaw = (float) Math.atan2(dir.z, dir.x);
        for (int i = 1; i <= 14; i++) {
            Vec3 at = position().add(dir.scale(i * 1.1));
            level().addFreshEntity(new EvokerFangs(level(), at.x, target.getY(), at.z, yaw, i, this));
        }
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (mode != Mode.BOSS && !level().isClientSide && source.getEntity() instanceof Player) {
            vanish();
            return false;
        }
        if (mode == Mode.CLONE) {
            if (!level().isClientSide && source.getEntity() instanceof Player) vanish();
            return false;
        }
        if (casting) amount *= 2;
        return super.hurt(source, amount);
    }

    @Override
    public void die(DamageSource source) {
        super.die(source);
        if (mode == Mode.BOSS && !level().isClientSide) Stalking.victory(this);
    }

    @Override
    protected void tickDeath() {
        if (deathTime == 69 && mode == Mode.BOSS && !level().isClientSide) Stalking.reward(this);
        super.tickDeath();
    }

    @Override
    public boolean shouldBeSaved() {
        return mode == Mode.BOSS;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return mode == Mode.PEEK ? null : SoundEvents.WARDEN_AMBIENT;
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putBoolean("Opened", opened);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        opened = tag.getBoolean("Opened");
    }
}
