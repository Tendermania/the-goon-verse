package com.nicoverse.entity;

import com.nicoverse.net.Net;
import com.nicoverse.world.Stalking;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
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
    public enum Mode { PEEK, LUNGE, BOSS }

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
    protected boolean hasIntro() {
        return false;
    }

    public void setMode(Mode m) {
        mode = m;
        if (m == Mode.PEEK) setNoAi(true);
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
        if (level().isClientSide || mode == Mode.BOSS) return;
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
        if (mode == Mode.LUNGE) {
            if (distance < 3) {
                perform("attack", 16, 8, () -> {
                    melee(2.4, 6, 0.8);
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
        int r = random.nextInt(enraged() ? 7 : 6);
        if (distance < 3.6 && r < 4) {
            perform("attack", 14, 8, () -> {
                sound(SoundEvents.PLAYER_ATTACK_SWEEP, 1.5F, 0.5F);
                melee(2.6, 11, 0.9);
            });
            cooldown = recovery(22);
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
            perform("slam", 32, 19, () -> shockwave(10, 9));
            cooldown = recovery(50);
        }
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
