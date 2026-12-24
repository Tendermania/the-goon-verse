package com.nicoverse.entity;

import com.nicoverse.Reg;
import com.nicoverse.net.Net;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.BossEvent;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LightningBolt;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.List;

public class ComedyProfessor extends NicoBoss {
    private static final int JOKES = 4;
    private final List<Vec3> marks = new ArrayList<>();
    private int markTicks;
    private int summonClock = 4;

    public ComedyProfessor(EntityType<? extends ComedyProfessor> type, Level level) {
        super(type, level, BossEvent.BossBarColor.PURPLE);
    }

    public static AttributeSupplier.Builder attributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 260).add(Attributes.ARMOR, 6)
                .add(Attributes.MOVEMENT_SPEED, 0.28).add(Attributes.KNOCKBACK_RESISTANCE, 0.7)
                .add(Attributes.FOLLOW_RANGE, 40);
    }

    @Override
    protected void think(LivingEntity target, double distance) {
        if (--summonClock <= 0) {
            announce("lecture");
            perform("summon", 40, 22, () -> summon(Reg.JOKER.get(), enraged() ? 3 : 2, 5));
            summonClock = 5;
            cooldown = recovery(50);
        } else if (distance < 3.5) {
            perform("attack", 16, 8, () -> {
                sound(SoundEvents.PLAYER_ATTACK_KNOCKBACK, 1.5F, 1.2F);
                melee(2.4, 7, 1.6);
            });
            cooldown = recovery(24);
        } else if (random.nextInt(5) < 3) {
            sound(SoundEvents.ILLUSIONER_PREPARE_MIRROR, 2.0F, 1.0F);
            perform("cast", 28, 14, () -> callLightning(target));
            cooldown = recovery(50);
        } else {
            int joke = random.nextInt(JOKES);
            announce("joke" + joke);
            perform("prank", 40, 24, () -> prank(target, joke));
            cooldown = recovery(60);
        }
    }

    private void callLightning(LivingEntity target) {
        marks.clear();
        marks.add(target.position());
        int extra = enraged() ? 5 : 2;
        for (int i = 0; i < extra; i++) {
            marks.add(target.position().add(random.nextInt(9) - 4, 0, random.nextInt(9) - 4));
        }
        markTicks = 20;
        marks.forEach(m -> telegraph(m, 1.6, 20));
    }

    private void prank(LivingEntity target, int joke) {
        sound(SoundEvents.WITCH_CELEBRATE, 2.0F, 0.9F);
        switch (joke) {
            case 0 -> { // cream pie
                particles(ParticleTypes.SNOWFLAKE, target.getEyePosition(), 60, 0.3, 0.1);
                target.hurt(damageSources().indirectMagic(this, this), 5);
                target.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, 40));
                if (target instanceof ServerPlayer p) Net.fx(p, Net.Fx.SPLAT_PIE, 70);
            }
            case 1 -> { // banana peel
                sound(SoundEvents.SLIME_SQUISH, 2.0F, 1.8F);
                Vec3 v = new Vec3(random.nextDouble() - 0.5, 0, random.nextDouble() - 0.5).normalize().scale(1.4);
                strike(target, 4, v.x, 0.6, v.z);
                target.addEffect(new MobEffectInstance(MobEffects.CONFUSION, 100));
            }
            case 2 -> { // detention: up you go
                target.addEffect(new MobEffectInstance(MobEffects.LEVITATION, 30, 3));
                target.addEffect(new MobEffectInstance(MobEffects.GLOWING, 80));
            }
            default -> { // pop quiz: punchline shockwave
                particles(ParticleTypes.NOTE, position().add(0, 2.6, 0), 24, 1.2, 1);
                shockwave(9, 8);
            }
        }
    }

    private void announce(String key) {
        for (var p : level().players()) {
            if (p.distanceTo(this) < 32) {
                p.displayClientMessage(Component.translatable("nicoverse.professor." + key), true);
            }
        }
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (level().isClientSide || isDeadOrDying() || markTicks <= 0) return;
        markTicks--;
        if (markTicks > 0) {
            if (markTicks % 4 == 0) marks.forEach(m -> {
                particles(ParticleTypes.ELECTRIC_SPARK, m.add(0, 1.0, 0), 6, 0.3, 0.05);
            });
            return;
        }
        for (Vec3 m : marks) {
            LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(level());
            if (bolt == null) continue;
            bolt.moveTo(m);
            bolt.setVisualOnly(true); // damage is ours, so no fire and no self-hits
            level().addFreshEntity(bolt);
            for (LivingEntity e : victims(32)) {
                if (e.position().distanceTo(m) < 1.8) e.hurt(damageSources().lightningBolt(), 9);
            }
        }
    }
}
