package com.nicoverse.entity;

import com.nicoverse.Reg;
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
 * The final boss. Fights like MurphyQuest and also turns his own minions into statues to throw, rips chunks out of
 * the building, and curls a barbell to pump his crew up. Fire is what hurts him.
 */
public class Jagg extends Bruiser {
    private int summonClock = 6, curlCooldown;
    private Crashout statue;
    private final List<FallingBlockEntity> chunk = new ArrayList<>();

    public Jagg(EntityType<? extends Jagg> type, Level level) {
        super(type, level, BossEvent.BossBarColor.RED);
        xpReward = 800;
    }

    public static AttributeSupplier.Builder attributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 800).add(Attributes.ARMOR, 16)
                .add(Attributes.ARMOR_TOUGHNESS, 10).add(Attributes.MOVEMENT_SPEED, 0.34)
                .add(Attributes.KNOCKBACK_RESISTANCE, 1).add(Attributes.FOLLOW_RANGE, 56);
    }

    /** At a quarter health he swings faster and more often, but not as hard. */
    public boolean desperate() {
        return getHealth() <= getMaxHealth() * 0.25F;
    }

    @Override
    protected int recovery(int ticks) {
        return desperate() ? ticks / 2 : super.recovery(ticks);
    }

    @Override
    protected float might() {
        return desperate() ? 0.8F : 1.0F;
    }

    /** Burning makes him soft: fire does far more, and anything else hurts more while he is alight. */
    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (source.is(DamageTypeTags.IS_FIRE)) amount *= 3.0F;
        else if (isOnFire()) amount *= 1.35F;
        return super.hurt(source, amount);
    }

    private Crashout nearbyMinion() {
        return level().getEntitiesOfClass(Crashout.class, getBoundingBox().inflate(14), c -> c.isAlive() && !c.statue())
                .stream().findAny().orElse(null);
    }

    @Override
    protected void think(LivingEntity target, double distance) {
        curlCooldown -= 1;
        Crashout minion = nearbyMinion();
        if (--summonClock <= 0) {
            sound(SoundEvents.RAVAGER_ROAR, 3.0F, 0.6F);
            perform("summon", 40, 22, () -> summon(Reg.CRASHOUT.get(), enraged() ? 3 : 2, 4));
            summonClock = 9;
            cooldown = recovery(50);
        } else if (minion != null && curlCooldown <= 0 && random.nextInt(3) == 0) {
            curl();
        } else if (distance < 5) {
            if (random.nextInt(10) < 6) punch(14);
            else launcher(11);
        } else {
            int r = random.nextInt(10);
            if (minion != null && r < 3) statueThrow(minion);
            else if (r < 5) wrecking(target);
            else if (r < 7 && distance < 24) charge();
            else if (r < 8) laser(target);
            else {
                startFlying(70);
                cooldown = 12;
            }
        }
    }

    // ------------------------------------------------------------ statue throw
    private void statueThrow(Crashout minion) {
        statue = minion;
        statue.petrify(this);
        sound(SoundEvents.STONE_PLACE, 3.0F, 0.5F);
        perform("throw", 34, 22, () -> {
            LivingEntity t = getTarget();
            if (statue != null && t != null) statue.fling(t.position().add(0, 0.8, 0));
            statue = null;
            sound(SoundEvents.TRIDENT_THROW, 3.0F, 0.5F);
        });
        cooldown = recovery(55);
    }

    // ------------------------------------------------------------ a piece of the building
    private Vec3 overhead() {
        return position().add(0, getBbHeight() + 2.2, 0);
    }

    /** Tears blocks out of whatever is around him and brings them down on you. */
    private void wrecking(LivingEntity target) {
        chunk.clear();
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        for (int tries = 0; tries < 160 && chunk.isEmpty(); tries++) {
            p.set(getX() + random.nextInt(17) - 8, getY() + random.nextInt(7) - 1, getZ() + random.nextInt(17) - 8);
            if (!Terrain.breakable(level(), p)) continue;
            for (BlockPos q : BlockPos.betweenClosed(p.offset(-1, 0, -1), p.offset(1, 1, 1))) {
                if (chunk.size() >= 9) break;
                FallingBlockEntity f = Terrain.fling(level(), q.immutable(), Vec3.ZERO);
                if (f != null) {
                    f.setNoGravity(true);
                    chunk.add(f);
                }
            }
        }
        if (chunk.isEmpty()) { // nothing to grab (griefing off): punch the air at them instead
            charge();
            return;
        }
        sound(SoundEvents.BEACON_ACTIVATE, 3.0F, 0.6F);
        perform("cast", 56, -1, null);
        cooldown = recovery(70);
    }

    @Override
    protected void duringMove(String anim, int elapsed) {
        super.duringMove(anim, elapsed);
        LivingEntity t = getTarget();
        if (anim.equals("throw") && statue != null && statue.isAlive()) {
            statue.setPos(overhead().add(0, -1, 0));
        }
        if (anim.equals("cast") && t != null) {
            if (elapsed == 34) sound(SoundEvents.TRIDENT_THROW, 3.0F, 0.5F);
            boolean struck = false;
            for (int i = 0; i < chunk.size(); i++) {
                FallingBlockEntity f = chunk.get(i);
                if (!f.isAlive()) continue;
                Vec3 spot = overhead().add((i % 3 - 1) * 1.0, (i / 6) * 1.0, ((i / 3) % 2) * 1.0 - 0.5);
                if (elapsed < 34) f.setDeltaMovement(spot.subtract(f.position()).scale(0.25));
                else if (elapsed == 34) {
                    f.setDeltaMovement(t.position().subtract(f.position()).scale(0.13).add((i % 3 - 1) * 0.04, 0.1, 0));
                    f.setNoGravity(false);
                }
                f.hurtMarked = true;
                if (elapsed > 34 && !struck && f.getBoundingBox().inflate(0.8).intersects(t.getBoundingBox())) {
                    struck = strike(t, 12 * might(), getLookAngle().x * 0.6, 0.45, getLookAngle().z * 0.6);
                }
            }
        }
        if (anim.equals("curl")) {
            if (elapsed == 20 || elapsed == 40) pump();
        }
    }

    // ------------------------------------------------------------ barbell
    private void curl() {
        curlCooldown = 6;
        sound(SoundEvents.ARMOR_EQUIP_IRON, 3.0F, 0.5F);
        perform("curl", 52, -1, null);
        cooldown = recovery(60);
    }

    private void pump() {
        sound(SoundEvents.ANVIL_LAND, 2.0F, 1.4F);
        for (Crashout c : level().getEntitiesOfClass(Crashout.class, getBoundingBox().inflate(12))) {
            c.addEffect(new MobEffectInstance(MobEffects.DAMAGE_BOOST, 240, 0));
            c.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 240, 1));
            c.addEffect(new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, 240, 0));
            particles(ParticleTypes.ANGRY_VILLAGER, c.position().add(0, 2, 0), 5, 0.4, 0);
        }
    }

    @Override
    protected boolean interrupts(DamageSource source, float amount, String anim, int elapsed) {
        return switch (anim) {
            case "throw" -> elapsed < 22 && amount >= 6;
            case "cast" -> elapsed < 34 && amount >= 8;
            case "curl" -> amount >= 8;
            default -> super.interrupts(source, amount, anim, elapsed);
        };
    }

    @Override
    protected void onInterrupted() {
        super.onInterrupted();
        if (statue != null) statue.fling(position());
        statue = null;
        if (chunk != null) {
            for (FallingBlockEntity f : chunk) f.setNoGravity(false);
            chunk.clear();
        }
    }
}
