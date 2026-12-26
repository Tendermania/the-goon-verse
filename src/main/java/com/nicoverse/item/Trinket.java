package com.nicoverse.item;

import net.minecraft.ChatFormatting;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Rarity;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

import javax.annotation.Nullable;
import java.util.ArrayDeque;
import java.util.Deque;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;

/**
 * The biome trinkets. Active ones fire on right-click; passive ones (see CommonEvents) work while they sit in
 * the hotbar or off hand.
 */
public class Trinket extends Item {
    public enum Kind {
        GLITCH_DIE(1200), LOOT_MAGNET(0), WARP_ROUTER(1200),
        GRAVE_BELL(600), POCKET_WATCH(900), DREAMCATCHER(0),
        CLOUD_JAR(0), BUBBLE_WAND(200), LUCKY_CLOVER(0),
        JUMP_ROPE(70), SWEATBAND(0), COACH_WHISTLE(900);

        final int cooldown;

        Kind(int cooldown) {
            this.cooldown = cooldown;
        }

        public String id() {
            return name().toLowerCase(java.util.Locale.ROOT);
        }
    }

    /** Where each watch-carrier stood over the last five seconds: x, y, z, health. */
    private static final Map<Player, Deque<double[]>> PAST = new WeakHashMap<>();

    private final Kind kind;

    public Trinket(Kind kind) {
        super(new Item.Properties().stacksTo(1).rarity(Rarity.UNCOMMON));
        this.kind = kind;
    }

    public static void remember(Player p) {
        Deque<double[]> past = PAST.computeIfAbsent(p, k -> new ArrayDeque<>());
        past.addLast(new double[]{p.getX(), p.getY(), p.getZ(), p.getHealth(), p.level().dimension().location().hashCode()});
        while (past.size() > 100) past.removeFirst();
    }

    public static void forget(Player p) {
        PAST.remove(p);
    }

    private static void sound(Player p, SoundEvent s, float pitch) {
        p.level().playSound(null, p.blockPosition(), s, SoundSource.PLAYERS, 1.2F, pitch);
    }

    private static void effect(LivingEntity e, MobEffect m, int ticks, int level) {
        e.addEffect(new MobEffectInstance(m, ticks, level));
    }

    @Override
    public InteractionResultHolder<ItemStack> use(Level level, Player player, InteractionHand hand) {
        ItemStack stack = player.getItemInHand(hand);
        if (kind.cooldown == 0) return InteractionResultHolder.pass(stack);
        if (!(level instanceof ServerLevel server)) return InteractionResultHolder.sidedSuccess(stack, true);
        if (!act(server, (ServerPlayer) player, stack)) return InteractionResultHolder.fail(stack);
        return InteractionResultHolder.sidedSuccess(stack, false);
    }

    private boolean act(ServerLevel level, ServerPlayer p, ItemStack stack) {
        int cooldown = kind.cooldown;
        switch (kind) {
            case GLITCH_DIE -> {
                int roll = p.getRandom().nextInt(6);
                switch (roll) {
                    case 0 -> effect(p, MobEffects.MOVEMENT_SPEED, 600, 2);
                    case 1 -> effect(p, MobEffects.DAMAGE_BOOST, 600, 1);
                    case 2 -> effect(p, MobEffects.DAMAGE_RESISTANCE, 600, 1);
                    case 3 -> effect(p, MobEffects.DIG_SPEED, 900, 2);
                    case 4 -> effect(p, MobEffects.ABSORPTION, 900, 3);
                    default -> effect(p, MobEffects.LEVITATION, 60, 1); // a bad roll
                }
                p.displayClientMessage(Component.translatable("nicoverse.glitch." + roll), true);
                level.sendParticles(ParticleTypes.WITCH, p.getX(), p.getY() + 1, p.getZ(), 30, 0.4, 0.6, 0.4, 0.1);
                sound(p, SoundEvents.AMETHYST_BLOCK_CHIME, 0.6F + roll * 0.2F);
            }
            case WARP_ROUTER -> {
                CompoundTag tag = stack.getOrCreateTag();
                if (p.isShiftKeyDown()) {
                    tag.putDouble("X", p.getX());
                    tag.putDouble("Y", p.getY());
                    tag.putDouble("Z", p.getZ());
                    tag.putString("Dim", level.dimension().location().toString());
                    p.displayClientMessage(Component.translatable("nicoverse.router.saved"), true);
                    sound(p, SoundEvents.BEACON_POWER_SELECT, 1.8F);
                    return true;
                }
                if (!tag.getString("Dim").equals(level.dimension().location().toString())) {
                    p.displayClientMessage(Component.translatable("nicoverse.router.none"), true);
                    return false;
                }
                level.sendParticles(ParticleTypes.PORTAL, p.getX(), p.getY() + 1, p.getZ(), 60, 0.3, 0.8, 0.3, 0.4);
                p.teleportTo(tag.getDouble("X"), tag.getDouble("Y"), tag.getDouble("Z"));
                p.resetFallDistance();
                sound(p, SoundEvents.ENDERMAN_TELEPORT, 1.4F);
            }
            case GRAVE_BELL -> {
                for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, p.getBoundingBox().inflate(32),
                        e -> e instanceof Monster)) {
                    effect(e, MobEffects.GLOWING, 200, 0);
                }
                sound(p, SoundEvents.BELL_BLOCK, 0.6F);
                level.sendParticles(ParticleTypes.SOUL, p.getX(), p.getY() + 1, p.getZ(), 40, 2, 0.4, 2, 0.03);
            }
            case POCKET_WATCH -> {
                Deque<double[]> past = PAST.get(p);
                double[] then = past == null ? null : past.peekFirst();
                if (then == null || then[4] != level.dimension().location().hashCode()) return false;
                level.sendParticles(ParticleTypes.REVERSE_PORTAL, p.getX(), p.getY() + 1, p.getZ(), 50, 0.3, 0.8, 0.3, 0.1);
                p.teleportTo(then[0], then[1], then[2]);
                p.setHealth((float) Math.max(p.getHealth(), then[3]));
                p.resetFallDistance();
                p.clearFire();
                past.clear();
                sound(p, SoundEvents.BEACON_DEACTIVATE, 1.8F);
            }
            case BUBBLE_WAND -> {
                LivingEntity t = Relic.lookedAt(p, 20);
                if (t == null) return false;
                effect(t, MobEffects.LEVITATION, 70, 1);
                level.sendParticles(ParticleTypes.BUBBLE_POP, t.getX(), t.getY() + 1, t.getZ(), 60, 0.6, 0.8, 0.6, 0.02);
                sound(p, SoundEvents.BUBBLE_COLUMN_UPWARDS_INSIDE, 1.6F);
            }
            case JUMP_ROPE -> {
                Vec3 look = p.getLookAngle();
                p.push(look.x * 1.3, Math.max(0.45, look.y), look.z * 1.3);
                p.hurtMarked = true;
                p.resetFallDistance();
                level.sendParticles(ParticleTypes.CLOUD, p.getX(), p.getY(), p.getZ(), 16, 0.4, 0.1, 0.4, 0.05);
                sound(p, SoundEvents.PHANTOM_FLAP, 1.5F);
            }
            case COACH_WHISTLE -> {
                for (Player mate : level.getEntitiesOfClass(Player.class, p.getBoundingBox().inflate(12))) {
                    effect(mate, MobEffects.DAMAGE_BOOST, 300, 0);
                    effect(mate, MobEffects.MOVEMENT_SPEED, 300, 0);
                }
                for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, p.getBoundingBox().inflate(6),
                        e -> e instanceof Monster)) {
                    Vec3 out = e.position().subtract(p.position()).normalize();
                    e.knockback(1.6, -out.x, -out.z);
                }
                level.sendParticles(ParticleTypes.NOTE, p.getX(), p.getY() + 2, p.getZ(), 12, 1, 0.4, 1, 1);
                sound(p, SoundEvents.NOTE_BLOCK_FLUTE.value(), 2.0F);
            }
            default -> {
                return false;
            }
        }
        p.getCooldowns().addCooldown(this, cooldown);
        return true;
    }

    @Override
    public void appendHoverText(ItemStack s, @Nullable Level l, List<Component> list, TooltipFlag f) {
        list.add(Component.translatable(getDescriptionId() + ".tip").withStyle(ChatFormatting.GRAY));
    }
}
