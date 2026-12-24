package com.nicoverse.entity;

import com.nicoverse.Reg;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.BossEvent;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;

public class NicoCockroach extends NicoBoss {
    private int summonClock = 3; // counted in attacks, not ticks

    public NicoCockroach(EntityType<? extends NicoCockroach> type, Level level) {
        super(type, level, BossEvent.BossBarColor.YELLOW);
        setMaxUpStep(1.5F);
    }

    public static AttributeSupplier.Builder attributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 300).add(Attributes.ARMOR, 8)
                .add(Attributes.MOVEMENT_SPEED, 0.3).add(Attributes.KNOCKBACK_RESISTANCE, 0.9)
                .add(Attributes.FOLLOW_RANGE, 40).add(Attributes.ATTACK_DAMAGE, 8);
    }

    @Override
    protected void think(LivingEntity target, double distance) {
        if (--summonClock <= 0) {
            sound(SoundEvents.RAVAGER_ROAR, 2.0F, 1.5F);
            perform("summon", 40, 22, () -> summon(Reg.CLAUDE_BURGER.get(), enraged() ? 3 : 2, 6));
            summonClock = enraged() ? 4 : 5;
            cooldown = 50;
        } else if (distance < 4.5) {
            if (random.nextInt(3) == 0) {
                leapSlam(enraged() ? 11 : 8, 9);
            } else {
                perform("attack", 16, 8, () -> {
                    sound(SoundEvents.PLAYER_ATTACK_SWEEP, 2.0F, 0.6F);
                    melee(2.8, 9, 1.1);
                });
                cooldown = recovery(26);
            }
        } else if (distance < 28 && random.nextInt(5) < 3) {
            beamStart(target);
            sound(SoundEvents.ELDER_GUARDIAN_CURSE, 1.0F, 1.6F);
            perform("laser", 52, -1, null);
            cooldown = recovery(80);
        } else {
            if (distance < 14 && random.nextBoolean()) {
                leapSlam(enraged() ? 11 : 8, 9);
            } else {
                startFlying(70);
                cooldown = 20;
            }
        }
    }

    @Override
    protected void duringMove(String anim, int elapsed) {
        super.duringMove(anim, elapsed);
        if (anim.equals("laser") && getTarget() != null) beamTick(getTarget(), elapsed, 14, 46, 4);
    }
}
