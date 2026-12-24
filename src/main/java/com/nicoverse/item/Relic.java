package com.nicoverse.item;

import com.nicoverse.Reg;
import com.nicoverse.entity.GeekSquad;
import com.nicoverse.event.Throws;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LightningBolt;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ProjectileUtil;
import net.minecraft.world.item.*;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

import javax.annotation.Nullable;
import java.util.List;

/** Boss rewards. Each right-click power has a cooldown. */
public final class Relic {
    private Relic() {
    }

    @Nullable
    static LivingEntity lookedAt(Player player, double range) {
        Vec3 from = player.getEyePosition();
        HitResult wall = player.level().clip(new ClipContext(from, from.add(player.getLookAngle().scale(range)),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, player));
        Vec3 to = wall.getLocation();
        EntityHitResult hit = ProjectileUtil.getEntityHitResult(player.level(), player, from, to,
                new AABB(from, to).inflate(1), e -> e instanceof LivingEntity && e.isAlive() && e != player);
        return hit == null ? null : (LivingEntity) hit.getEntity();
    }

    private static void tip(List<Component> list, Item item) {
        list.add(Component.translatable(item.getDescriptionId() + ".tip").withStyle(net.minecraft.ChatFormatting.GRAY));
    }

    /** Right-click: fire an eye-beam like Nico's. */
    public static class AntennaBlade extends SwordItem {
        public AntennaBlade(Tier t, int d, float s, Properties p) {
            super(t, d, s, p);
        }

        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            if (level instanceof ServerLevel server) {
                Vec3 from = player.getEyePosition().add(0, -0.2, 0);
                LivingEntity target = lookedAt(player, 24);
                for (int i = 2; i < 48; i++) {
                    Vec3 p = from.add(player.getLookAngle().scale(i * 0.5));
                    if (!level.getBlockState(BlockPos.containing(p)).getCollisionShape(level, BlockPos.containing(p)).isEmpty()) break;
                    server.sendParticles(ParticleTypes.FLAME, p.x, p.y, p.z, 1, 0, 0, 0, 0);
                    if (target != null && target.getBoundingBox().inflate(0.3).contains(p)) break;
                }
                if (target != null) {
                    target.hurt(player.damageSources().indirectMagic(player, player), 12);
                    target.setSecondsOnFire(3);
                }
                level.playSound(null, player.blockPosition(), SoundEvents.BEACON_DEACTIVATE, SoundSource.PLAYERS, 1, 2);
                player.getCooldowns().addCooldown(this, 50);
            }
            return InteractionResultHolder.sidedSuccess(player.getItemInHand(hand), level.isClientSide);
        }

        @Override
        public void appendHoverText(ItemStack s, Level l, List<Component> list, TooltipFlag f) {
            tip(list, this);
        }
    }

    /** Right-click: drop a punchline (lightning) on whatever you are looking at. */
    public static class Staff extends Item {
        public Staff(Properties p) {
            super(p);
        }

        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            ItemStack stack = player.getItemInHand(hand);
            LivingEntity target = lookedAt(player, 32);
            if (target == null) return InteractionResultHolder.pass(stack);
            if (!level.isClientSide) {
                LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(level);
                if (bolt != null) {
                    bolt.moveTo(target.position());
                    bolt.setVisualOnly(true);
                    level.addFreshEntity(bolt);
                }
                target.hurt(player.damageSources().lightningBolt(), 16);
                player.getCooldowns().addCooldown(this, 60);
                stack.hurtAndBreak(1, player, p -> p.broadcastBreakEvent(hand));
            }
            return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
        }

        @Override
        public void appendHoverText(ItemStack s, Level l, List<Component> list, TooltipFlag f) {
            tip(list, this);
        }
    }

    /** Right-click: blink up to 12 blocks. */
    public static class Claw extends SwordItem {
        public Claw(Tier t, int d, float s, Properties p) {
            super(t, d, s, p);
        }

        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            if (!level.isClientSide) {
                Vec3 look = player.getLookAngle();
                for (int d = 12; d >= 2; d--) {
                    Vec3 to = player.position().add(look.scale(d));
                    AABB box = player.getBoundingBox().move(to.subtract(player.position()));
                    if (level.noCollision(player, box)) {
                        ((ServerLevel) level).sendParticles(ParticleTypes.LARGE_SMOKE, player.getX(), player.getY() + 1,
                                player.getZ(), 20, 0.3, 0.6, 0.3, 0.02);
                        player.teleportTo(to.x, to.y, to.z);
                        player.resetFallDistance();
                        level.playSound(null, player.blockPosition(), SoundEvents.ENDERMAN_TELEPORT, SoundSource.PLAYERS, 1, 0.5F);
                        player.getCooldowns().addCooldown(this, 60);
                        break;
                    }
                }
            }
            return InteractionResultHolder.sidedSuccess(player.getItemInHand(hand), level.isClientSide);
        }

        @Override
        public void appendHoverText(ItemStack s, Level l, List<Component> list, TooltipFlag f) {
            tip(list, this);
        }
    }

    /** Right-click: grab-and-hurl what you look at. Sneak right-click: ground slam. */
    public static class Gauntlet extends Item {
        public Gauntlet(Properties p) {
            super(p);
        }

        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            ItemStack stack = player.getItemInHand(hand);
            if (level instanceof ServerLevel server) {
                if (player.isShiftKeyDown()) {
                    server.sendParticles(ParticleTypes.EXPLOSION, player.getX(), player.getY(), player.getZ(), 20, 3, 0.2, 3, 0);
                    level.playSound(null, player.blockPosition(), SoundEvents.GENERIC_EXPLODE, SoundSource.PLAYERS, 1.5F, 0.6F);
                    for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, player.getBoundingBox().inflate(7),
                            e -> e != player && !(e instanceof GeekSquad))) {
                        e.hurt(player.damageSources().playerAttack(player), 14);
                        Vec3 out = e.position().subtract(player.position()).normalize();
                        Throws.launch(e, new Vec3(out.x, 0.7, out.z));
                    }
                    player.getCooldowns().addCooldown(this, 100);
                } else {
                    LivingEntity target = lookedAt(player, 8);
                    if (target == null) return InteractionResultHolder.pass(stack);
                    target.hurt(player.damageSources().playerAttack(player), 12);
                    Throws.launch(target, player.getLookAngle().scale(2.2).add(0, 0.5, 0));
                    level.playSound(null, player.blockPosition(), SoundEvents.TRIDENT_THROW, SoundSource.PLAYERS, 1.5F, 0.5F);
                    player.getCooldowns().addCooldown(this, 40);
                }
            }
            player.swing(hand);
            return InteractionResultHolder.sidedSuccess(stack, level.isClientSide);
        }

        @Override
        public void appendHoverText(ItemStack s, Level l, List<Component> list, TooltipFlag f) {
            tip(list, this);
        }
    }

    /** Recall your Geek Squad, or call a new one if it has fallen. */
    public static class GeekBeacon extends Item {
        public GeekBeacon(Properties p) {
            super(p);
        }

        @Override
        public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
            if (level instanceof ServerLevel server) {
                GeekSquad pet = null;
                for (Entity e : server.getAllEntities()) {
                    if (e instanceof GeekSquad g && g.isAlive() && g.owner() == player) pet = g;
                }
                if (pet == null) {
                    pet = Reg.GEEK_SQUAD.get().create(server);
                    pet.moveTo(player.getX(), player.getY(), player.getZ(), 0, 0);
                    pet.tame(player);
                    server.addFreshEntity(pet);
                } else {
                    pet.teleportTo(player.getX(), player.getY(), player.getZ());
                }
                level.playSound(null, player.blockPosition(), SoundEvents.BEACON_ACTIVATE, SoundSource.PLAYERS, 1, 1.5F);
                player.getCooldowns().addCooldown(this, 600);
            }
            return InteractionResultHolder.sidedSuccess(player.getItemInHand(hand), level.isClientSide);
        }

        @Override
        public void appendHoverText(ItemStack s, Level l, List<Component> list, TooltipFlag f) {
            tip(list, this);
        }
    }
}
