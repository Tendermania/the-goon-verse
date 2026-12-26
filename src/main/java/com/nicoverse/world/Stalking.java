package com.nicoverse.world;

import com.nicoverse.Nicoverse;
import com.nicoverse.Reg;
import com.nicoverse.entity.NightStalker;
import com.nicoverse.net.Net;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.ChestBlockEntity;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.saveddata.SavedData;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/** Everything about the Murphy Stalker: random haunting, the hotel bed, the dream arena. */
public final class Stalking {
    public static final ResourceKey<Level> DREAM = ResourceKey.create(Registries.DIMENSION, Nicoverse.id("dreamscape"));
    private static final BlockPos ARENA = new BlockPos(0, 80, 0);
    private static final String BED = "NicoBed", NEXT = "NicoNextHaunt", PENDING = "NicoBossDue";

    private Stalking() {
    }

    /** World-wide: has he been beaten? */
    public static class Data extends SavedData {
        public boolean defeated;
        /** The one dream boss that is allowed to exist. */
        public UUID boss;

        public static Data get(MinecraftServer server) {
            return server.overworld().getDataStorage().computeIfAbsent(tag -> {
                Data d = new Data();
                d.defeated = tag.getBoolean("Defeated");
                if (tag.hasUUID("Boss")) d.boss = tag.getUUID("Boss");
                return d;
            }, Data::new, "nicoverse_stalker");
        }

        @Override
        public CompoundTag save(CompoundTag tag) {
            tag.putBoolean("Defeated", defeated);
            if (boss != null) tag.putUUID("Boss", boss);
            return tag;
        }
    }

    public static boolean isTheBoss(NightStalker s) {
        return s.getUUID().equals(Data.get(s.level().getServer()).boss);
    }

    private static void spawnBoss(ServerLevel dream) {
        NightStalker s = Reg.NIGHT_STALKER.get().create(dream);
        if (s == null) return;
        s.moveTo(0.5, ARENA.getY() + 1, 8.5, 0, 0);
        s.setMode(NightStalker.Mode.BOSS);
        Data data = Data.get(dream.getServer());
        data.boss = s.getUUID();
        data.setDirty();
        dream.addFreshEntity(s);
    }

    /** Gives a saved boss time to load before deciding he is missing. */
    private static void awaitBoss(ServerPlayer p) {
        long due = p.getPersistentData().getLong(PENDING);
        if (due == 0 || p.level().dimension() != DREAM || p.level().getGameTime() < due) return;
        p.getPersistentData().remove(PENDING);
        ServerLevel dream = p.serverLevel();
        Data data = Data.get(p.server);
        if (data.boss == null || dream.getEntity(data.boss) == null) spawnBoss(dream);
    }

    public static boolean haunted(ServerPlayer p) {
        return p.level().getBiome(p.blockPosition()).is(Nicoverse.id("murphy")) && !Data.get(p.server).defeated
                && !p.getInventory().contains(new ItemStack(Reg.LUCID_CHARM.get()));
    }

    public static void screech(ServerPlayer p) {
        p.playNotifySound(Reg.SCREECH.get(), SoundSource.HOSTILE, 1.0F, 1.0F);
    }

    /** Runs every player tick. Events are about 1 to 3 minutes apart: often enough to know he is there. */
    public static void tick(ServerPlayer p) {
        awaitBoss(p);
        if (p.tickCount % 20 != 0 || p.isSpectator() || p.isCreative() || !haunted(p)) return;
        CompoundTag data = p.getPersistentData();
        long now = p.level().getGameTime();
        long next = data.getLong(NEXT);
        RandomSource r = p.getRandom();
        if (next == 0 || next - now > 20 * 170) {
            data.putLong(NEXT, now + 20 * (25 + r.nextInt(45)));
            return;
        }
        if (now < next) {
            if (r.nextInt(90) == 0) { // little unease between events
                p.playNotifySound(r.nextBoolean() ? SoundEvents.AMBIENT_CAVE.value() : SoundEvents.WARDEN_HEARTBEAT,
                        SoundSource.AMBIENT, 0.8F, 0.7F);
            }
            return;
        }
        data.putLong(NEXT, now + 20 * (60 + r.nextInt(100)));
        int roll = r.nextInt(10);
        if (roll < 5) peek(p);
        else if (roll < 8) lunge(p);
        else if (p.level().isNight()) {
            Net.fx(p, Net.Fx.JUMPSCARE, 16);
            screech(p);
        } else peek(p);
    }

    private static NightStalker spawn(ServerLevel level, Vec3 at, NightStalker.Mode mode) {
        NightStalker s = Reg.NIGHT_STALKER.get().create(level);
        if (s == null) return null;
        s.moveTo(at.x, at.y, at.z, 0, 0);
        s.setMode(mode);
        level.addFreshEntity(s);
        return s;
    }

    private static Vec3 ground(ServerLevel level, double x, double y, double z) {
        BlockPos p = BlockPos.containing(x, y, z);
        BlockPos top = level.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, p);
        return new Vec3(x, Math.abs(top.getY() - y) < 12 ? top.getY() : y, z);
    }

    /** Stands watching from a distance; gone when you look too long. */
    public static void peek(ServerPlayer p) {
        double a = Math.toRadians(p.getYRot() + (p.getRandom().nextBoolean() ? 45 : -45) + 90);
        double d = 18 + p.getRandom().nextInt(10);
        spawn(p.serverLevel(), ground(p.serverLevel(), p.getX() + Math.cos(a) * d, p.getY(), p.getZ() + Math.sin(a) * d),
                NightStalker.Mode.PEEK);
    }

    /** Bursts from the ground behind you. */
    public static void lunge(ServerPlayer p) {
        Vec3 back = Vec3.directionFromRotation(0, p.getYRot()).scale(-5);
        spawn(p.serverLevel(), ground(p.serverLevel(), p.getX() + back.x, p.getY(), p.getZ() + back.z), NightStalker.Mode.LUNGE);
    }

    // ------------------------------------------------------------ the dream fight
    public static void sleep(ServerPlayer p, BlockPos bed, InteractionHand hand) {
        Data data = Data.get(p.server);
        ItemStack held = p.getItemInHand(hand);
        if (data.defeated) {
            if (held.is(Reg.STALKER_EFFIGY.get())) {
                data.defeated = false;
                data.setDirty();
                if (!p.getAbilities().instabuild) held.shrink(1);
                p.displayClientMessage(Component.translatable("nicoverse.stalker.resummoned"), false);
                screech(p);
                Net.fx(p, Net.Fx.JUMPSCARE, 14);
            } else {
                p.displayClientMessage(Component.translatable("nicoverse.stalker.peaceful"), true);
            }
            return;
        }
        if (!p.level().isNight() && !p.level().isThundering() && !p.isCreative()) {
            p.displayClientMessage(Component.translatable("nicoverse.stalker.day"), true);
            return;
        }
        enter(p, bed);
    }

    public static void enter(ServerPlayer p, BlockPos bed) {
        ServerLevel dream = p.server.getLevel(DREAM);
        if (dream == null) return;
        CompoundTag ret = new CompoundTag();
        ret.putLong("Pos", bed.asLong());
        ret.putString("Dim", p.level().dimension().location().toString());
        p.getPersistentData().put(BED, ret);
        buildArena(dream);
        Net.fx(p, Net.Fx.DREAM_FADE, 60);
        p.teleportTo(dream, ARENA.getX() + 0.5, ARENA.getY() + 1, ARENA.getZ() - 14.5, 0, 0);
        if (Data.get(p.server).boss == null) spawnBoss(dream);
        else p.getPersistentData().putLong(PENDING, dream.getGameTime() + 60);
    }

    private static void buildArena(ServerLevel level) {
        for (int x = -22; x <= 22; x++) {
            for (int z = -22; z <= 22; z++) {
                double d = Math.sqrt(x * x + z * z);
                if (d > 22) continue;
                boolean dark = ((Math.floorDiv(x, 3) + Math.floorDiv(z, 3)) & 1) == 0 && d < 20;
                level.setBlock(ARENA.offset(x, 0, z), (dark ? Reg.VOID_BLACK.get() : Reg.VOID_WHITE.get()).defaultBlockState(), 2);
                for (int y = 1; y <= 8; y++) {
                    BlockPos at = ARENA.offset(x, y, z);
                    if (d > 21) level.setBlock(at, Blocks.BARRIER.defaultBlockState(), 2);
                    else if (!level.getBlockState(at).isAir()) level.setBlock(at, Blocks.AIR.defaultBlockState(), 2);
                }
            }
        }
        // a few upside-down "memories" floating overhead
        for (int i = 0; i < 6; i++) {
            double a = i * Math.PI / 3;
            BlockPos at = ARENA.offset((int) (Math.cos(a) * 26), 8 + i % 3 * 4, (int) (Math.sin(a) * 26));
            level.setBlock(at, Reg.VOID_WHITE.get().defaultBlockState(), 2);
            level.setBlock(at.above(), Blocks.WHITE_BED.defaultBlockState(), 2 | 16);
        }
    }

    /** Send a player back beside the hotel bed (or world spawn). */
    public static void wake(ServerPlayer p) {
        CompoundTag ret = p.getPersistentData().getCompound(BED);
        ServerLevel over = p.server.overworld();
        BlockPos pos = ret.contains("Pos") ? BlockPos.of(ret.getLong("Pos")) : over.getSharedSpawnPos();
        p.teleportTo(over, pos.getX() + 0.5, pos.getY() + 1, pos.getZ() + 0.5, p.getYRot(), 0);
        Net.fx(p, Net.Fx.DREAM_FADE, 40);
    }

    public static void victory(NightStalker boss) {
        ServerLevel level = (ServerLevel) boss.level();
        if (level.dimension() != DREAM) return;
        Data data = Data.get(level.getServer());
        data.defeated = true;
        data.boss = null;
        data.setDirty();
    }

    /** Rewards and the trip home, once he has finished falling. */
    public static void reward(NightStalker boss) {
        ServerLevel level = (ServerLevel) boss.level();
        if (level.dimension() != DREAM) return;
        for (ServerPlayer p : new ArrayList<>(level.players())) {
            give(p, new ItemStack(Reg.NIGHTMARE_CLAW.get()));
            give(p, new ItemStack(Reg.LUCID_CHARM.get()));
            give(p, new ItemStack(Reg.STALKER_EFFIGY.get()));
            give(p, new ItemStack(Reg.SHADOW_THREAD.get(), 4));
            give(p, new ItemStack(Reg.DREAM_SHARD.get(), 24));
            p.displayClientMessage(Component.translatable("nicoverse.stalker.victory"), false);
            wake(p);
        }
    }

    private static void give(ServerPlayer p, ItemStack s) {
        if (!p.getInventory().add(s)) p.drop(s, false);
    }

    /** Died in the dream: everything goes into chests beside the bed. */
    public static boolean stashDrops(ServerPlayer p, List<ItemEntity> drops) {
        CompoundTag ret = p.getPersistentData().getCompound(BED);
        if (!ret.contains("Pos") || drops.isEmpty()) return false;
        ServerLevel over = p.server.overworld();
        BlockPos bed = BlockPos.of(ret.getLong("Pos"));
        List<ItemStack> items = new ArrayList<>(drops.stream().map(ItemEntity::getItem).toList());
        over.getChunkAt(bed);
        for (BlockPos at : BlockPos.withinManhattan(bed, 4, 2, 4)) {
            if (items.isEmpty()) break;
            if (!over.getBlockState(at).isAir() || !over.getBlockState(at.below()).isSolid()) continue;
            over.setBlockAndUpdate(at, Blocks.CHEST.defaultBlockState());
            if (over.getBlockEntity(at) instanceof ChestBlockEntity chest) {
                for (int i = 0; i < chest.getContainerSize() && !items.isEmpty(); i++) chest.setItem(i, items.remove(0));
            }
        }
        for (ItemStack rest : items) {
            over.addFreshEntity(new ItemEntity(over, bed.getX() + 0.5, bed.getY() + 1.2, bed.getZ() + 0.5, rest));
        }
        p.displayClientMessage(Component.translatable("nicoverse.stalker.stashed"), false);
        return true;
    }
}
