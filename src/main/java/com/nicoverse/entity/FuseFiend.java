package com.nicoverse.entity;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;

/** A walking bomb. Get too close and the fuse catches: a much bigger bang than a burger ever made. */
public class FuseFiend extends NicoMob {
    public FuseFiend(EntityType<? extends FuseFiend> type, Level level) {
        super(type, level);
    }

    public static AttributeSupplier.Builder attributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 20)
                .add(Attributes.MOVEMENT_SPEED, 0.3).add(Attributes.FOLLOW_RANGE, 32);
    }

    @Override
    protected void think(LivingEntity target, double distance) {
        if (distance > 3.2) return;
        sound(SoundEvents.TNT_PRIMED, 2.0F, 1.2F);
        telegraph(position(), 4.5, 28);
        perform("fuse", 32, 28, this::blow);
        cooldown = 60;
    }

    @Override
    protected void duringMove(String anim, int elapsed) {
        if (anim.equals("fuse") && elapsed % 3 == 0) {
            particles(ParticleTypes.FLAME, position().add(0, getBbHeight() + 0.3, 0), 4, 0.1, 0.03);
            particles(ParticleTypes.SMOKE, position().add(0, getBbHeight() + 0.4, 0), 6, 0.15, 0.02);
        }
    }

    private void blow() {
        particles(ParticleTypes.EXPLOSION_EMITTER, position().add(0, 1, 0), 1, 0, 0);
        particles(ParticleTypes.LAVA, position().add(0, 1, 0), 30, 1.0, 0.1);
        sound(SoundEvents.GENERIC_EXPLODE, 4.0F, 0.8F);
        for (LivingEntity e : victims(4.5)) {
            double near = 1.0 - Math.min(1, distanceTo(e) / 6.0);
            var out = e.position().subtract(position()).multiply(1, 0, 1).normalize();
            e.hurt(damageSources().explosion(this, this), (float) (6 + 12 * near));
            e.push(out.x * 1.2, 0.6, out.z * 1.2);
            e.hurtMarked = true;
        }
        Terrain.burst(level(), position(), 3.5, 0.5);
        discard();
    }
}
