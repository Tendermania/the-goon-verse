package com.nicoverse.test;

import com.mojang.datafixers.util.Pair;
import com.nicoverse.Nicoverse;
import com.nicoverse.Reg;
import com.nicoverse.entity.*;
import com.nicoverse.world.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.HolderSet;
import net.minecraft.core.registries.Registries;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.dimension.LevelStem;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.phys.AABB;
import net.minecraftforge.event.server.ServerAboutToStartEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.gametest.GameTestHolder;
import net.minecraftforge.gametest.PrefixGameTestTemplate;

import java.util.*;

@GameTestHolder(Nicoverse.ID)
@PrefixGameTestTemplate(false)
@Mod.EventBusSubscriber(modid = Nicoverse.ID)
public class SmokeTest {
    @SubscribeEvent
    public static void inject(ServerAboutToStartEvent e) {
        BiomeInjector.inject(e.getServer(), ResourceKey.create(Registries.LEVEL_STEM, Nicoverse.id("testland")));
    }

    private static void log(String s) {
        System.out.println("[SMOKE] " + s);
    }

    private static void check(boolean ok, String what) {
        log((ok ? "PASS " : "FAIL ") + what);
        if (!ok) FAILED.add(what);
    }

    private static final List<String> FAILED = new ArrayList<>();

    @GameTest(template = "empty", timeoutTicks = 8000)
    public static void everything(GameTestHelper helper) {
        ServerLevel level = helper.getLevel();
        worldgen(level.getServer().getLevel(ResourceKey.create(Registries.DIMENSION, Nicoverse.id("testland"))));

        // Every landmark built by command, each on its own floor, then bosses fight golems.
        List<Mob> fighters = new ArrayList<>();
        Map<Mob, LivingEntity> targets = new HashMap<>();
        int x = 200;
        for (String kind : Landmarks.KINDS) {
            BlockPos anchor = new BlockPos(x, -40, 200);
            force(level, anchor, 3);
            Landmarks.build(kind, new Canvas(level, anchor, null));
            x += 120;
        }
        Map<Mob, BlockPos> homes = new HashMap<>();
        int i = 0;
        for (var type : Reg.ALL_MOBS) {
            BlockPos at = new BlockPos(200 + (i % 5) * 80, -59, 500 + (i / 5) * 80);
            force(level, at, 3);
            for (BlockPos q : BlockPos.betweenClosed(at.offset(-24, -1, -12), at.offset(24, 14, 12))) {
                level.setBlock(q, (q.getY() < at.getY() ? Blocks.STONE : Blocks.AIR).defaultBlockState(), 2);
            }
            Mob mob = type.get().create(level);
            mob.moveTo(at.getX(), at.getY(), at.getZ(), 0, 0);
            mob.setPersistenceRequired();
            level.addFreshEntity(mob);
            if (mob instanceof NicoMob nm) {
                Mob golem = EntityType.IRON_GOLEM.create(level);
                golem.setNoAi(true);
                golem.moveTo(at.getX() + 3, at.getY(), at.getZ(), 0, 0);
                golem.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.MAX_HEALTH).setBaseValue(1024);
                golem.setHealth(1024);
                level.addFreshEntity(golem);
                targets.put(nm, golem);
                fighters.add(nm);
                homes.put(nm, at);
            }
            i++;
        }
        ServerPlayer player = fakePlayer(level);
        var source = player.createCommandSourceStack().withPermission(4);
        for (String cmd : new String[]{"goon help", "goon kit pixel", "goon kit trinkets", "goon kit relics", "goon kit supplies",
                "goon spawn joker 3", "goon build hotel", "goon clear", "goon stalker peek", "goon stalker lunge",
                "goon stalker jumpscare"}) {
            int result = level.getServer().getCommands().performPrefixedCommand(source, cmd);
            check(result > 0 || cmd.equals("goon clear"), "command " + cmd + " -> " + result);
        }

        // stand by Jagg so the minions he summons are not despawned for being far from everyone
        for (var home : homes.entrySet()) {
            if (home.getKey().getType() == Reg.JAGG.get()) {
                player.teleportTo(level, home.getValue().getX(), -50, home.getValue().getZ() + 30, 0, 0);
            }
        }
        Set<String> moves = new TreeSet<>();
        Map<Mob, Float> start = new HashMap<>();
        for (int t = 1; t <= 3000; t++) {
            final int tick = t;
            helper.runAtTickTime(tick, () -> {
                for (Mob m : fighters) {
                    LivingEntity golem = targets.get(m);
                    if (!m.isAlive()) continue;
                    m.setTarget(golem);
                    golem.setHealth(1024);
                    // keep the golem in reach for a while, then far away, to exercise ranged moves
                    if (tick % 200 == 0 && !golem.isPassenger()) {
                        double d = (tick / 200) % 2 == 0 ? 3 : 14;
                        BlockPos home = homes.get(m); // both stay on their own test floor
                        m.teleportTo(home.getX() - 7, -59, home.getZ());
                        golem.teleportTo(home.getX() - 7 + d, -59, home.getZ());
                    }
                    String a = ((Animated) m).actionName();
                    if (!a.isEmpty()) moves.add(m.getType().toShortString() + ":" + a);
                    if (tick == 1500 && m instanceof NicoBoss) m.setHealth(m.getMaxHealth() * 0.4F);
                }
            });
        }
        helper.runAtTickTime(3001, () -> {
            log("moves seen: " + moves);
            for (String want : new String[]{"nico_cockroach:summon", "nico_cockroach:quake", "nico_cockroach:uppercut",
                    "nico_cockroach:missile", "nico_cockroach:spin", "roachling:attack",
                    "comedy_professor:cast", "comedy_professor:prank", "murphyquest:charge", "murphyquest:uppercut", "jagg:throw", "jagg:curl", "jagg:cast",
                    "claude_burger:pounce", "claude_burger:latch", "joker:attack", "crashout:attack",
                    "night_stalker:slash", "night_stalker:souls",
                    "jack_black:summon", "fuse_fiend:fuse",
                    "nico_cockroach:intro", "comedy_professor:intro", "murphyquest:intro", "jagg:intro",
                    "nico_cockroach:roar", "jagg:roar", "jagg:drag", "murphyquest:drag", "jack_black:intro",
                    "jack_black:attack", "jack_black:slash", "jack_black:reap", "jack_black:barrage", "jack_black:beam",
                    "jack_black:sphere", "jack_black:spikes", "jack_black:powerup"}) {
                check(moves.contains(want), "move " + want);
            }
            geek(level, player);
            dream(level, player);
            for (ItemCheck c : new ItemCheck[]{new ItemCheck("jagg", 4), new ItemCheck("murphyquest", 2)}) {
                var table = level.getServer().getLootData().getLootTable(Nicoverse.id("entities/" + c.name()));
                check(table != net.minecraft.world.level.storage.loot.LootTable.EMPTY, "loot " + c.name());
            }
            check(level.getServer().getRecipeManager().byKey(Nicoverse.id("titan_chestplate")).isPresent(), "recipes load");
            check(level.getServer().getAdvancements().getAdvancement(Nicoverse.id("jagg")) != null, "advancements load");
            log("failures: " + FAILED);
            if (FAILED.isEmpty()) helper.succeed();
            else helper.fail(String.join("; ", FAILED));
        });
    }

    /** Forge cannot use vanilla's mock player, so give one a real in-memory channel. */
    private static ServerPlayer fakePlayer(ServerLevel level) {
        ServerPlayer p = new ServerPlayer(level.getServer(), level,
                new com.mojang.authlib.GameProfile(UUID.randomUUID(), "smoke"));
        var connection = new net.minecraft.network.Connection(net.minecraft.network.protocol.PacketFlow.SERVERBOUND);
        new io.netty.channel.embedded.EmbeddedChannel(connection);
        level.getServer().getPlayerList().placeNewPlayer(connection, p);
        p.setGameMode(net.minecraft.world.level.GameType.CREATIVE);
        return p;
    }

    private record ItemCheck(String name, int min) {
    }

    private static void geek(ServerLevel level, ServerPlayer player) {
        level.getServer().getPlayerList().getPlayers();
        player.setGameMode(net.minecraft.world.level.GameType.SURVIVAL);
        BlockPos home = player.blockPosition();
        var pet = com.nicoverse.entity.GeekSquad.recall(player);
        check(pet != null, "geek recall creates him");
        var again = com.nicoverse.entity.GeekSquad.recall(player);
        check(again == pet, "second recall moves the same one");
        for (BlockPos q : BlockPos.betweenClosed(home.offset(-8, 0, -8), home.offset(8, 6, 8))) level.removeBlock(q, false);
        pet.storage().addItem(new net.minecraft.world.item.ItemStack(net.minecraft.world.level.block.Blocks.COBBLESTONE, 20));
        net.minecraft.nbt.CompoundTag wall = new com.nicoverse.entity.GeekPlan().save();
        wall.putInt("Width", 3);
        wall.putInt("Height", 2);
        pet.menuAction(player, "build", wall);
        for (int t = 0; t < 10; t++) pet.aiStep();
        check(pet.storage().countItem(net.minecraft.world.item.Items.COBBLESTONE) == 14, "wall of 6 used 6 blocks, left "
                + pet.storage().countItem(net.minecraft.world.item.Items.COBBLESTONE));
        check(com.nicoverse.world.GeekData.get(level.getServer()).of(player.getUUID()).pet.equals(pet.getUUID()), "geek on record");
        player.setGameMode(net.minecraft.world.level.GameType.CREATIVE);
    }

    private static void dream(ServerLevel level, ServerPlayer player) {
        Stalking.Data data = Stalking.Data.get(level.getServer());
        data.defeated = false;
        Stalking.enter(player, new BlockPos(0, -59, 0));
        ServerLevel dream = level.getServer().getLevel(Stalking.DREAM);
        check(dream != null, "dream dimension exists");
        check(player.level() == dream, "player moved into the dream");
        dream.getChunk(0, 0);
        check(dream.getBlockState(new BlockPos(0, 80, 0)).getBlock() == Reg.VOID_WHITE.get()
                || dream.getBlockState(new BlockPos(0, 80, 0)).getBlock() == Reg.VOID_BLACK.get(), "arena floor built");
        NightStalker boss = Reg.NIGHT_STALKER.get().create(dream);
        boss.moveTo(0, 81, 0, 0, 0);
        dream.addFreshEntity(boss);
        boss.hurt(dream.damageSources().genericKill(), Float.MAX_VALUE);
        check(data.defeated, "defeating him is remembered");
        for (int t = 0; t < 100 && !boss.isRemoved(); t++) boss.tick();
        check(boss.isRemoved(), "death animation ends and removes him");
        check(player.level().dimension() == Level.OVERWORLD, "winner is sent home");
        check(player.getInventory().contains(new net.minecraft.world.item.ItemStack(Reg.NIGHTMARE_CLAW.get())), "stalker reward");
    }

    private static void force(ServerLevel level, BlockPos at, int r) {
        for (int x = -r; x <= r; x++)
            for (int z = -r; z <= r; z++) level.setChunkForced((at.getX() >> 4) + x, (at.getZ() >> 4) + z, true);
    }

    private static void worldgen(ServerLevel land) {
        check(land != null, "test dimension exists");
        check(land.getChunkSource().getGenerator().getBiomeSource() instanceof PatchedBiomes p && p.nicoverse$patches() != null,
                "biome patches installed, game biome source kept");
        Map<String, Block> ground = Map.of("nico", Reg.CIRCUIT_TURF.get(), "murphy", Reg.NIGHTMARE_SOIL.get(),
                "gym", Reg.GYM_TURF.get(), "murphy_grove", Blocks.GRASS_BLOCK,
                "nico_fun", Reg.CONFETTI_TURF.get());
        for (var e : ground.entrySet()) {
            var found = land.findClosestBiome3d(h -> h.is(Nicoverse.id(e.getKey())), new BlockPos(0, 80, 0), 6400, 32, 64);
            check(found != null, "biome " + e.getKey() + " exists");
            if (found == null) continue;
            BlockPos at = found.getFirst();
            int hits = 0, ores = 0;
            // ore is rare and the biome search lands on an edge, so look over a generous area
            for (int cx = -3; cx <= 3; cx++)
                for (int cz = -3; cz <= 3; cz++) {
                    var chunk = land.getChunk((at.getX() >> 4) + cx, (at.getZ() >> 4) + cz);
                    for (int x = 0; x < 16; x++)
                        for (int z = 0; z < 16; z++) {
                            int wx = chunk.getPos().getMinBlockX() + x, wz = chunk.getPos().getMinBlockZ() + z;
                            for (int y = -60; y < 130; y++) {
                                Block b = land.getBlockState(new BlockPos(wx, y, wz)).getBlock();
                                if (b == e.getValue()) hits++;
                                if (b == Reg.PIXEL_ORE.get() || b == Reg.DREAMSTONE_ORE.get() || b == Reg.TITAN_ORE.get()) ores++;
                            }
                        }
                }
            check(hits > 0, e.getKey() + " ground blocks: " + hits + " at " + at);
            check(ores > 0, e.getKey() + " ore blocks: " + ores);
        }
        Map<String, EntityType<?>> bosses = new LinkedHashMap<>();
        bosses.put("reddit_head", Reg.GOLDEN_KING.get());
        bosses.put("roach_base", Reg.NICO_COCKROACH.get());
        bosses.put("clown_mansion", Reg.COMEDY_PROFESSOR.get());
        bosses.put("hotel", null);
        bosses.put("colosseum", Reg.MURPHYQUEST.get());
        bosses.put("glass_village", Reg.BONG_WALKER.get());
        bosses.put("gym_castle", Reg.JAGG.get());
        bosses.put("gym_lounge", Reg.HIGH_ROLLER.get());
        bosses.put("church", Reg.JACK_BLACK.get());
        for (var e : bosses.entrySet()) {
            Holder<Structure> h = land.registryAccess().registryOrThrow(Registries.STRUCTURE)
                    .getHolder(ResourceKey.create(Registries.STRUCTURE, Nicoverse.id(e.getKey()))).orElseThrow();
            Pair<BlockPos, Holder<Structure>> found = land.getChunkSource().getGenerator()
                    .findNearestMapStructure(land, HolderSet.direct(h), BlockPos.ZERO, 100, false);
            check(found != null, "structure " + e.getKey() + " generates naturally");
            if (found == null) continue;
            BlockPos at = found.getFirst();
            for (int cx = -3; cx <= 3; cx++)
                for (int cz = -3; cz <= 3; cz++) land.getChunk((at.getX() >> 4) + cx, (at.getZ() >> 4) + cz);
            log(e.getKey() + " at " + at);
        }
    }
}
