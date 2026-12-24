package com.nicoverse.entity;

import com.nicoverse.Reg;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.BossEvent;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;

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
        if (landed && blast && !level().isClientSide && isAlive()) {
            particles(ParticleTypes.CRIT, position().add(0, 2, 0), 40, 1, 0.3);
            if (tickCount - staggeredAt > 100) { // reels once, not forever
                staggeredAt = tickCount;
                cancelMove();
                release();
                perform("stagger", 30, -1, null);
                cooldown = 40;
            }
        }
        return landed;
    }

    @Override
    protected void think(LivingEntity target, double distance) {
        if (distance < 5) {
            int r = random.nextInt(10);
            if (r < 5) {
                punch(18);
            } else if (r < 7) {
                slam(enraged() ? 12 : 9, 14);
            } else {
                perform("grab", 36, 9, () -> seize(target));
                cooldown = recovery(60);
            }
        } else if (distance < 30 && random.nextInt(3) == 0) {
            beamStart(target);
            perform("laser", 52, -1, null);
            cooldown = recovery(80);
        } else if (distance > 7) {
            startFlying(80);
            cooldown = 15;
        }
    }

    @Override
    protected void duringMove(String anim, int elapsed) {
        super.duringMove(anim, elapsed);
        if (anim.equals("grab") && elapsed == 25) hurl(2.2, 0.8, 10);
        if (anim.equals("laser") && getTarget() != null) beamTick(getTarget(), elapsed, 14, 46, 6);
    }

    @Override
    public void die(DamageSource source) {
        super.die(source);
        if (level() instanceof ServerLevel server && source.getEntity() instanceof Player player) {
            GeekSquad pet = Reg.GEEK_SQUAD.get().create(server);
            if (pet != null) {
                pet.moveTo(getX(), getY(), getZ(), 0, 0);
                pet.tame(player);
                server.addFreshEntity(pet);
                sound(SoundEvents.PLAYER_LEVELUP, 2.0F, 1.0F);
            }
        }
    }
}
