package com.nicoverse.entity;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayDeque;
import java.util.Deque;
import java.util.UUID;

/** Loyal pet. Fights monsters, follows (flying if needed) and builds from the blocks you hand it. */
public class GeekSquad extends Friendly {
    private static final String[] PLANS = {"wall", "bridge", "shelter", "tower"};
    private UUID owner;
    private boolean staying;
    private int plan;
    private int attackCooldown;
    private final Deque<BlockPos> queue = new ArrayDeque<>();
    private BlockState material;

    public GeekSquad(EntityType<? extends GeekSquad> type, Level level) {
        super(type, level);
        setPersistenceRequired();
        setMaxUpStep(1.2F);
    }

    public static AttributeSupplier.Builder attributes() {
        return createMobAttributes().add(Attributes.MAX_HEALTH, 120).add(Attributes.ARMOR, 10)
                .add(Attributes.MOVEMENT_SPEED, 0.32).add(Attributes.ATTACK_DAMAGE, 10)
                .add(Attributes.FOLLOW_RANGE, 32);
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(0, new FloatGoal(this));
        goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 8));
    }

    public void tame(Player player) {
        owner = player.getUUID();
        player.displayClientMessage(Component.translatable("nicoverse.geek.tamed"), false);
    }

    public Player owner() {
        return owner == null ? null : level().getPlayerByUUID(owner);
    }

    @Override
    protected InteractionResult mobInteract(Player player, InteractionHand hand) {
        if (hand != InteractionHand.MAIN_HAND) return InteractionResult.PASS;
        if (owner == null) tame(player);
        if (!player.getUUID().equals(owner)) return InteractionResult.PASS;
        if (level().isClientSide) return InteractionResult.SUCCESS;
        ItemStack held = player.getItemInHand(hand);
        if (held.getItem() instanceof BlockItem block && queue.isEmpty()) {
            startBuild(player, held, block.getBlock().defaultBlockState());
        } else if (player.isShiftKeyDown()) {
            plan = (plan + 1) % PLANS.length;
            player.displayClientMessage(Component.translatable("nicoverse.geek.plan." + PLANS[plan]), true);
        } else {
            staying = !staying;
            getNavigation().stop();
            player.displayClientMessage(Component.translatable(staying ? "nicoverse.geek.stay" : "nicoverse.geek.follow"), true);
        }
        return InteractionResult.CONSUME;
    }

    private void startBuild(Player player, ItemStack held, BlockState state) {
        if (state.hasBlockEntity() || state.getBlock() instanceof net.minecraft.world.level.block.DoorBlock) return;
        Direction f = player.getDirection();
        Direction s = f.getClockWise();
        BlockPos base = player.blockPosition();
        Deque<BlockPos> want = new ArrayDeque<>();
        switch (PLANS[plan]) {
            case "wall" -> {
                for (int y = 0; y < 4; y++)
                    for (int x = -3; x <= 3; x++) want.add(base.relative(f, 3).relative(s, x).above(y));
            }
            case "bridge" -> {
                for (int z = 1; z <= 20; z++)
                    for (int x = -1; x <= 1; x++) want.add(base.relative(f, z).relative(s, x).below());
            }
            case "shelter" -> {
                for (int y = 0; y <= 3; y++)
                    for (int x = -3; x <= 3; x++)
                        for (int z = -3; z <= 3; z++) {
                            boolean wall = Math.abs(x) == 3 || Math.abs(z) == 3;
                            boolean door = x == 0 && z == -3 && y < 2;
                            if ((y == 3 || wall) && !door) want.add(base.offset(x, y, z));
                        }
            }
            default -> {
                for (int y = 0; y < 16; y++) want.add(base.relative(f, 2).above(y));
            }
        }
        int limit = player.getAbilities().instabuild ? want.size() : held.getCount();
        int used = 0;
        for (BlockPos p : want) {
            if (used >= limit) break;
            if (level().getBlockState(p).canBeReplaced() && level().mayInteract(player, p)) {
                queue.add(p);
                used++;
            }
        }
        if (!player.getAbilities().instabuild) held.shrink(used);
        material = state;
        animate("cast");
        playSound(SoundEvents.BEACON_ACTIVATE, 1, 1.6F);
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (level().isClientSide) return;
        if (tickCount % 40 == 0) heal(1);
        if (!queue.isEmpty()) {
            for (int i = 0; i < 2 && !queue.isEmpty(); i++) {
                BlockPos p = queue.poll();
                if (level().getBlockState(p).canBeReplaced()) {
                    level().setBlockAndUpdate(p, material);
                    ((net.minecraft.server.level.ServerLevel) level()).sendParticles(ParticleTypes.ELECTRIC_SPARK,
                            p.getX() + 0.5, p.getY() + 0.5, p.getZ() + 0.5, 6, 0.4, 0.4, 0.4, 0.05);
                    playSound(material.getSoundType().getPlaceSound(), 0.7F, 1);
                }
            }
            return;
        }
        if (attackCooldown > 0) attackCooldown--;
        Player o = owner();
        LivingEntity t = getTarget();
        if (t != null && (!t.isAlive() || (o != null && t.distanceTo(o) > 24))) setTarget(t = null);
        if (t == null && tickCount % 10 == 0) {
            t = level().getEntitiesOfClass(Monster.class, getBoundingBox().inflate(12),
                            m -> m.isAlive() && hasLineOfSight(m))
                    .stream().min(java.util.Comparator.comparingDouble(this::distanceToSqr)).orElse(null);
            setTarget(t);
        }
        if (t != null && !staying) {
            getNavigation().moveTo(t, 1.1);
            getLookControl().setLookAt(t);
            if (attackCooldown == 0) {
                if (distanceTo(t) < 3.0) {
                    animate("attack");
                    t.hurt(damageSources().mobAttack(this), 10);
                    t.knockback(0.8, getX() - t.getX(), getZ() - t.getZ());
                    attackCooldown = 18;
                } else if (distanceTo(t) < 16 && hasLineOfSight(t)) { // eye zap
                    animate("cast");
                    Vec3 from = getEyePosition();
                    Vec3 d = t.getEyePosition().subtract(from);
                    for (int i = 1; i < 20; i++) {
                        Vec3 p = from.add(d.scale(i / 20.0));
                        ((net.minecraft.server.level.ServerLevel) level()).sendParticles(ParticleTypes.ELECTRIC_SPARK,
                                p.x, p.y, p.z, 2, 0.05, 0.05, 0.05, 0);
                    }
                    t.hurt(damageSources().indirectMagic(this, this), 7);
                    playSound(SoundEvents.TRIDENT_THUNDER, 0.3F, 2.0F);
                    attackCooldown = 40;
                }
            }
        } else if (o != null && !staying) {
            double d = distanceTo(o);
            boolean fly = d > 14 || o.getY() - getY() > 4;
            if (fly) {
                Vec3 to = o.position().add(0, 1, 0).subtract(position()).normalize();
                setNoGravity(true);
                setDeltaMovement(getDeltaMovement().scale(0.8).add(to.scale(0.13)));
                setYRot((float) Math.toDegrees(Math.atan2(to.z, to.x)) - 90);
                yBodyRot = getYRot();
            } else if (d > 4) {
                getNavigation().moveTo(o, 1.0);
            } else {
                getNavigation().stop();
            }
            if (d > 48) teleportTo(o.getX(), o.getY(), o.getZ());
            if (!fly) setNoGravity(false);
            setFlyingPose(fly);
            return;
        }
        setNoGravity(false);
        setFlyingPose(false);
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (source.getEntity() != null && source.getEntity().getUUID().equals(owner)) return false;
        return super.hurt(source, amount);
    }

    @Override
    public boolean causeFallDamage(float d, float m, DamageSource s) {
        return false;
    }

    @Override
    public boolean removeWhenFarAway(double d) {
        return false;
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        if (owner != null) tag.putUUID("Owner", owner);
        tag.putBoolean("Staying", staying);
        tag.putInt("Plan", plan);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if (tag.hasUUID("Owner")) owner = tag.getUUID("Owner");
        staying = tag.getBoolean("Staying");
        plan = tag.getInt("Plan");
    }
}
