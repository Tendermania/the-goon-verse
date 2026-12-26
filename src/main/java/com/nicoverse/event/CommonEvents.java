package com.nicoverse.event;

import com.nicoverse.Nicoverse;
import com.nicoverse.Reg;
import com.nicoverse.entity.Grabber;
import com.nicoverse.entity.NicoMob;
import com.nicoverse.item.Trinket;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.stats.Stats;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.enchantment.Enchantments;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.common.Tags;
import net.minecraftforge.event.entity.living.LivingFallEvent;
import net.minecraftforge.event.level.BlockEvent;
import com.nicoverse.net.Net;
import com.nicoverse.world.BiomeInjector;
import com.nicoverse.world.Stalking;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraftforge.event.RegisterCommandsEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.EntityMountEvent;
import net.minecraftforge.event.entity.living.LivingDropsEvent;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.event.entity.player.AttackEntityEvent;
import net.minecraftforge.event.entity.player.PlayerSleepInBedEvent;
import net.minecraftforge.event.server.ServerAboutToStartEvent;
import net.minecraftforge.event.server.ServerStoppedEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.registries.RegistryObject;

import java.util.List;

@Mod.EventBusSubscriber(modid = Nicoverse.ID)
public final class CommonEvents {
    private static final String FLIGHT = "NicoRegaliaFlight";

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void aboutToStart(ServerAboutToStartEvent e) {
        BiomeInjector.inject(e.getServer());
    }

    @SubscribeEvent
    public static void stopped(ServerStoppedEvent e) {
        Throws.clear();
    }

    @SubscribeEvent
    public static void commands(RegisterCommandsEvent e) {
        NicoCommands.register(e.getDispatcher());
    }

    @SubscribeEvent
    public static void serverTick(TickEvent.ServerTickEvent e) {
        if (e.phase == TickEvent.Phase.END) Throws.tick();
    }

    private static int pieces(Player p, List<RegistryObject<Item>> set) {
        int n = 0;
        for (EquipmentSlot s : new EquipmentSlot[]{EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET}) {
            Item worn = p.getItemBySlot(s).getItem();
            if (set.stream().anyMatch(i -> i.get() == worn)) n++;
        }
        return n;
    }

    private static void buff(Player p, net.minecraft.world.effect.MobEffect effect, int level) {
        p.addEffect(new MobEffectInstance(effect, 260, level, true, false, true));
    }

    private static final java.util.Map<java.util.UUID, long[]> STANDING = new java.util.HashMap<>();

    /** The dead ring around a quest arena gives way under anyone who stands dead still for 20 seconds. */
    private static void decay(ServerPlayer p) {
        net.minecraft.core.BlockPos under = p.blockPosition().below();
        if (!p.level().getBlockState(under).is(Reg.DECAY_GRASS.get()) || p.isCreative() || p.isSpectator()) {
            STANDING.remove(p.getUUID());
            return;
        }
        long[] at = STANDING.get(p.getUUID());
        if (at == null || at[0] != under.asLong()) {
            STANDING.put(p.getUUID(), new long[]{under.asLong(), 0});
            return;
        }
        int ticks = (int) ++at[1];
        if (ticks > 200 && ticks % 20 == 0) {
            p.level().destroyBlockProgress(-p.getId(), under, Math.min(9, (ticks - 200) / 20));
            p.level().playSound(null, under, net.minecraft.sounds.SoundEvents.GRAVEL_HIT, net.minecraft.sounds.SoundSource.BLOCKS, 1, 0.6F);
        }
        if (ticks >= 400) {
            p.level().destroyBlockProgress(-p.getId(), under, -1);
            p.level().destroyBlock(under, false);
            STANDING.remove(p.getUUID());
        }
    }

    @SubscribeEvent
    public static void playerTick(TickEvent.PlayerTickEvent e) {
        if (e.phase != TickEvent.Phase.END || !(e.player instanceof ServerPlayer p)) return;
        Stalking.tick(p);
        decay(p);
        if (p.level().dimension() == Stalking.DREAM && p.getY() < 60) p.teleportTo(0.5, 81, -14.5);
        if (p.tickCount % 2 == 0 && carries(p, Trinket.Kind.LOOT_MAGNET) && !p.isShiftKeyDown() && !p.isSpectator()) {
            for (ItemEntity item : p.level().getEntitiesOfClass(ItemEntity.class, p.getBoundingBox().inflate(7),
                    i -> !i.hasPickUpDelay())) {
                Vec3 pull = p.position().add(0, 0.6, 0).subtract(item.position()).normalize().scale(0.45);
                item.setDeltaMovement(pull);
                item.hurtMarked = true;
            }
        }
        if (carries(p, Trinket.Kind.POCKET_WATCH)) Trinket.remember(p);
        else Trinket.forget(p);
        if (p.tickCount % 20 != 0) return;
        if (carries(p, Trinket.Kind.SWEATBAND)) buff(p, MobEffects.DIG_SPEED, 0);
        if (carries(p, Trinket.Kind.LUCKY_CLOVER)) buff(p, MobEffects.LUCK, 1);
        if (carries(p, Trinket.Kind.DREAMCATCHER)) {
            p.removeEffect(MobEffects.DARKNESS);
            p.removeEffect(MobEffects.BLINDNESS);
            p.removeEffect(MobEffects.CONFUSION);
            p.resetStat(Stats.CUSTOM.get(Stats.TIME_SINCE_REST)); // no phantoms
        }
        if (pieces(p, Reg.TWEED_ARMOR) == 4) {
            buff(p, MobEffects.JUMP, 1);
            buff(p, MobEffects.LUCK, 0);
        }
        if (pieces(p, Reg.PIXEL_ARMOR) == 4) buff(p, MobEffects.MOVEMENT_SPEED, 0);
        if (pieces(p, Reg.DREAM_ARMOR) == 4) {
            p.removeEffect(MobEffects.DARKNESS);
            p.removeEffect(MobEffects.BLINDNESS);
            buff(p, MobEffects.NIGHT_VISION, 0);
        }
        if (pieces(p, Reg.TITAN_ARMOR) == 4) buff(p, MobEffects.DAMAGE_BOOST, 0);
        boolean regal = pieces(p, Reg.REGALIA) == 4;
        if (regal) {
            buff(p, MobEffects.DAMAGE_BOOST, 1);
            buff(p, MobEffects.DAMAGE_RESISTANCE, 0);
            if (!p.getAbilities().mayfly) {
                p.getAbilities().mayfly = true;
                p.getPersistentData().putBoolean(FLIGHT, true);
                p.onUpdateAbilities();
            }
        } else if (p.getPersistentData().getBoolean(FLIGHT)) {
            p.getPersistentData().remove(FLIGHT);
            if (!p.isCreative() && !p.isSpectator()) {
                p.getAbilities().mayfly = false;
                p.getAbilities().flying = false;
                p.onUpdateAbilities();
                buff(p, MobEffects.SLOW_FALLING, 0);
            }
        }
    }

    /** Passive trinkets work from the hotbar or off hand. */
    private static boolean carries(Player p, Trinket.Kind kind) {
        Item item = Reg.trinket(kind).get();
        if (p.getOffhandItem().is(item)) return true;
        for (int i = 0; i < 9; i++) {
            if (p.getInventory().getItem(i).is(item)) return true;
        }
        return false;
    }

    @SubscribeEvent
    public static void fall(LivingFallEvent e) {
        if (e.getEntity() instanceof Player p && carries(p, Trinket.Kind.CLOUD_JAR)) e.setCanceled(true);
    }

    /** Lucky Clover: now and then an ore gives its drops twice. */
    @SubscribeEvent
    public static void mined(BlockEvent.BreakEvent e) {
        Player p = e.getPlayer();
        if (!(e.getLevel() instanceof ServerLevel level) || p.isCreative() || !e.getState().is(Tags.Blocks.ORES)
                || !carries(p, Trinket.Kind.LUCKY_CLOVER) || !p.hasCorrectToolForDrops(e.getState())
                || p.getMainHandItem().getEnchantmentLevel(Enchantments.SILK_TOUCH) > 0 || p.getRandom().nextFloat() > 0.15F) {
            return;
        }
        for (ItemStack drop : Block.getDrops(e.getState(), level, e.getPos(), null, p, p.getMainHandItem())) {
            Block.popResource(level, e.getPos(), drop);
        }
    }

    /** Each tier takes less from our mobs, so gear progression matters. */
    @SubscribeEvent
    public static void hurt(LivingHurtEvent e) {
        if (!(e.getEntity() instanceof Player p) || !(e.getSource().getEntity() instanceof NicoMob)) return;
        float cut = pieces(p, Reg.PIXEL_ARMOR) * 0.05F + pieces(p, Reg.TWEED_ARMOR) * 0.06F + pieces(p, Reg.DREAM_ARMOR) * 0.07F
                + pieces(p, Reg.TITAN_ARMOR) * 0.08F + pieces(p, Reg.REGALIA) * 0.09F;
        e.setAmount(e.getAmount() * (1 - cut));
    }

    @SubscribeEvent
    public static void drops(LivingDropsEvent e) {
        if (e.getEntity() instanceof ServerPlayer p && p.level().dimension() == Stalking.DREAM
                && Stalking.stashDrops(p, List.copyOf(e.getDrops()))) {
            e.setCanceled(true);
        }
    }

    @SubscribeEvent
    public static void mount(EntityMountEvent e) {
        if (e.isDismounting() && e.getEntityBeingMounted() instanceof Grabber g && g.isHolding(e.getEntityMounting())) {
            e.setCanceled(true);
        }
    }

    @SubscribeEvent
    public static void jump(LivingEvent.LivingJumpEvent e) {
        if (e.getEntity().hasEffect(Reg.STUNNED.get()) || e.getEntity().hasEffect(Reg.GRAPPLED.get())) {
            e.getEntity().setDeltaMovement(e.getEntity().getDeltaMovement().multiply(1, 0, 1));
        }
    }

    @SubscribeEvent
    public static void attack(AttackEntityEvent e) {
        if (e.getEntity().hasEffect(Reg.STUNNED.get())) e.setCanceled(true);
    }

    @SubscribeEvent
    public static void sleep(PlayerSleepInBedEvent e) {
        if (e.getEntity() instanceof ServerPlayer p && Stalking.haunted(p) && p.getRandom().nextFloat() < 0.35F) {
            e.setResult(Player.BedSleepingProblem.OTHER_PROBLEM);
            Net.fx(p, Net.Fx.JUMPSCARE, 24);
            Stalking.screech(p);
            p.displayClientMessage(Component.translatable("nicoverse.stalker.no_sleep"), true);
        }
    }
}
