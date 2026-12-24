package com.nicoverse.entity;

import com.nicoverse.Reg;
import com.nicoverse.net.Net;
import net.minecraft.core.particles.ItemParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

/** Scuttles up, swells, and bursts into burger bits. Never damages blocks. */
public class ClaudeBurger extends NicoMob {
    public ClaudeBurger(EntityType<? extends ClaudeBurger> type, Level level) {
        super(type, level);
        cooldown = 10;
    }

    public static AttributeSupplier.Builder attributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 14)
                .add(Attributes.MOVEMENT_SPEED, 0.32).add(Attributes.FOLLOW_RANGE, 32);
    }

    @Override
    public double preferredRange() {
        return 1.2;
    }

    @Override
    protected void think(LivingEntity target, double distance) {
        if (distance > 2.4) return;
        sound(SoundEvents.CREEPER_PRIMED, 1.0F, 1.4F);
        perform("fuse", 30, 28, this::burst);
    }

    private void burst() {
        sound(SoundEvents.GENERIC_EXPLODE, 1.0F, 1.5F);
        sound(SoundEvents.SLIME_SQUISH, 2.0F, 0.6F);
        particles(ParticleTypes.EXPLOSION, position().add(0, 0.6, 0), 3, 0.5, 0);
        particles(new ItemParticleOption(ParticleTypes.ITEM, new ItemStack(Reg.BURGER_BITS.get())),
                position().add(0, 0.8, 0), 80, 0.4, 0.3);
        for (LivingEntity e : victims(3.0)) {
            e.hurt(damageSources().explosion(this, this), 7);
            e.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, 70));
            if (e instanceof ServerPlayer p) Net.fx(p, Net.Fx.SPLAT_BURGER, 100);
        }
        discard();
    }
}
