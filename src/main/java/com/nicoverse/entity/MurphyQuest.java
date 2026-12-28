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

public class MurphyQuest extends Bruiser {
    private int staggeredAt = -1000;

    public MurphyQuest(EntityType<? extends MurphyQuest> type, Level level) {
        super(type, level, BossEvent.BossBarColor.WHITE);
    }

    public static AttributeSupplier.Builder attributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 500).add(Attributes.ARMOR, 14)
                .add(Attributes.ARMOR_TOUGHNESS, 8).add(Attributes.MOVEMENT_SPEED, 0.32)
                .add(Attributes.KNOCKBACK_RESISTANCE, 1).add(Attributes.FOLLOW_RANGE, 48);
    }

    /** Explosions are his weakness: triple damage and a stagger. */
    @Override
    public boolean hurt(DamageSource source, float amount) {
        boolean blast = source.is(DamageTypeTags.IS_EXPLOSION);
        boolean landed = super.hurt(source, blast ? amount * 3 : amount);
        if (landed && blast && !level().isClientSide && isAlive() && tickCount - staggeredAt > 100) {
            staggeredAt = tickCount; // reels once, not forever
            stun(30);
        }
        return landed;
    }

    @Override
    protected void think(LivingEntity target, double distance) {
        if (distance < 5) {
            if (random.nextInt(10) < 6) punch(12);
            else launcher(9);
        } else if (distance < 22 && random.nextInt(5) < 2) {
            charge();
        } else if (distance < 30 && random.nextInt(3) == 0) {
            laser(target);
        } else if (distance > 7) {
            startFlying(80);
            cooldown = 15;
        }
    }

    @Override
    public void die(DamageSource source) {
        super.die(source);
        if (level() instanceof ServerLevel server && source.getEntity() instanceof Player player
                && com.nicoverse.world.GeekData.get(server.getServer()).of(player.getUUID()) == null) {
            GeekSquad pet = Reg.GEEK_SQUAD.get().create(server);
            if (pet != null) {
                pet.moveTo(getX(), getY(), getZ(), 0, 0);
                pet.tame(player);
                pet.born(player);
                server.addFreshEntity(pet);
                sound(SoundEvents.PLAYER_LEVELUP, 2.0F, 1.0F);
            }
        }
    }
}
