package com.nicoverse.event;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.datafixers.util.Pair;
import com.nicoverse.Nicoverse;
import com.nicoverse.Reg;
import com.nicoverse.entity.NicoMob;
import com.nicoverse.entity.NightStalker;
import com.nicoverse.net.Net;
import com.nicoverse.world.Canvas;
import com.nicoverse.world.Landmarks;
import com.nicoverse.world.Stalking;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Holder;
import net.minecraft.core.HolderSet;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.chunk.ChunkStatus;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraftforge.registries.RegistryObject;

import java.util.ArrayList;
import java.util.List;

/** /goon ... : testing tools (needs cheats / operator). */
public final class NicoCommands {
    private NicoCommands() {
    }

    static void register(CommandDispatcher<CommandSourceStack> d) {
        LiteralArgumentBuilder<CommandSourceStack> root = Commands.literal("goon").requires(s -> s.hasPermission(2));
        root.executes(c -> help(c.getSource()));
        root.then(Commands.literal("help").executes(c -> help(c.getSource())));

        var tp = Commands.literal("tp");
        var build = Commands.literal("build");
        for (String kind : Landmarks.KINDS) {
            tp.then(Commands.literal(kind).executes(c -> teleport(c.getSource(), kind)));
            build.then(Commands.literal(kind).executes(c -> build(c.getSource(), kind)));
        }
        root.then(tp).then(build);

        var biome = Commands.literal("biome");
        for (String name : List.of("nico", "nico_fun", "murphy", "murphy_grove", "gym")) {
            biome.then(Commands.literal(name).executes(c -> biome(c.getSource(), name)));
        }
        root.then(biome);

        var spawn = Commands.literal("spawn");
        for (RegistryObject<? extends EntityType<? extends Mob>> mob : Reg.ALL_MOBS) {
            String name = mob.getId().getPath();
            spawn.then(Commands.literal(name).executes(c -> spawn(c.getSource(), mob.get(), 1))
                    .then(Commands.argument("count", IntegerArgumentType.integer(1, 20))
                            .executes(c -> spawn(c.getSource(), mob.get(), IntegerArgumentType.getInteger(c, "count")))));
        }
        root.then(spawn);

        var kit = Commands.literal("kit");
        for (String name : List.of("pixel", "tweed", "dreamweave", "titan", "regalia", "relics", "trinkets", "supplies")) {
            kit.then(Commands.literal(name).executes(c -> kit(c.getSource(), name)));
        }
        root.then(kit);

        root.then(Commands.literal("stalker")
                .then(Commands.literal("peek").executes(c -> {
                    Stalking.peek(c.getSource().getPlayerOrException());
                    return 1;
                }))
                .then(Commands.literal("lunge").executes(c -> {
                    Stalking.lunge(c.getSource().getPlayerOrException());
                    return 1;
                }))
                .then(Commands.literal("jumpscare").executes(c -> {
                    ServerPlayer p = c.getSource().getPlayerOrException();
                    Net.fx(p, Net.Fx.JUMPSCARE, 22);
                    Stalking.screech(p);
                    return 1;
                }))
                .then(Commands.literal("fight").executes(c -> {
                    ServerPlayer p = c.getSource().getPlayerOrException();
                    Stalking.enter(p, p.blockPosition());
                    return 1;
                }))
                .then(Commands.literal("leave").executes(c -> {
                    Stalking.wake(c.getSource().getPlayerOrException());
                    return 1;
                }))
                .then(Commands.literal("reset").executes(c -> {
                    Stalking.Data data = Stalking.Data.get(c.getSource().getServer());
                    data.defeated = false;
                    data.setDirty();
                    return say(c.getSource(), "The Murphy Stalker is back.");
                })));

        // save a region as a build Geek Squad can reproduce
        root.then(Commands.literal("copy").then(Commands.argument("name", com.mojang.brigadier.arguments.StringArgumentType.word())
                .then(Commands.argument("from", net.minecraft.commands.arguments.coordinates.BlockPosArgument.blockPos())
                        .then(Commands.argument("to", net.minecraft.commands.arguments.coordinates.BlockPosArgument.blockPos())
                                .executes(c -> copy(c.getSource(),
                                        com.mojang.brigadier.arguments.StringArgumentType.getString(c, "name"),
                                        net.minecraft.commands.arguments.coordinates.BlockPosArgument.getLoadedBlockPos(c, "from"),
                                        net.minecraft.commands.arguments.coordinates.BlockPosArgument.getLoadedBlockPos(c, "to")))))));
        root.then(Commands.literal("clear").executes(c -> clear(c.getSource())));
        d.register(root);
    }

    private static int say(CommandSourceStack s, String text) {
        s.sendSuccess(() -> Component.literal(text), false);
        return 1;
    }

    private static int help(CommandSourceStack s) {
        for (String line : new String[]{
                "/goon tp <landmark>    - go to the nearest natural structure (builds one if none is near)",
                "/goon build <landmark> - build a structure in front of you right now",
                "/goon biome <name>     - go to the nearest mod biome",
                "/goon spawn <mob> [n]  - spawn mobs or bosses",
                "/goon kit <set>        - pixel, tweed, dreamweave, titan, regalia, relics, trinkets, supplies",
                "/goon stalker <peek|lunge|jumpscare|fight|leave|reset>",
                "/goon copy <name> <from> <to> - save a build for Geek Squad",
                "/goon clear            - remove Goon Verse hostiles within 64 blocks"}) {
            say(s, line);
        }
        return 1;
    }

    private static void sendTo(ServerPlayer p, ServerLevel level, BlockPos column) {
        level.getChunk(column.getX() >> 4, column.getZ() >> 4, ChunkStatus.FULL, true);
        int y = level.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, column.getX(), column.getZ());
        p.teleportTo(level, column.getX() + 0.5, y + 0.5, column.getZ() + 0.5, 0, 0);
    }

    private static int teleport(CommandSourceStack src, String kind) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
        ServerPlayer p = src.getPlayerOrException();
        ServerLevel level = src.getServer().overworld();
        Holder<Structure> holder = level.registryAccess().registryOrThrow(Registries.STRUCTURE)
                .getHolder(ResourceKey.create(Registries.STRUCTURE, Nicoverse.id(kind))).orElse(null);
        if (holder == null) return say(src, "Unknown structure " + kind);
        say(src, "Searching for a " + kind + "...");
        Pair<BlockPos, Holder<Structure>> found = level.getChunkSource().getGenerator()
                .findNearestMapStructure(level, HolderSet.direct(holder), p.blockPosition(), 100, false);
        if (found == null) {
            say(src, "None nearby, so I'm building one here.");
            return build(src, kind);
        }
        // Generation anchors sit at the middle of the start chunk; arrive just outside the north door.
        BlockPos at = found.getFirst();
        BlockPos door = new BlockPos((at.getX() & ~15) + 8, 0, (at.getZ() & ~15) + 8 - Landmarks.radius(kind) - 5);
        sendTo(p, level, door);
        return say(src, "The entrance is to the south.");
    }

    private static int build(CommandSourceStack src, String kind) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
        ServerPlayer p = src.getPlayerOrException();
        ServerLevel level = p.serverLevel();
        BlockPos anchor = p.blockPosition().offset(0, -1, Landmarks.radius(kind) + 6);
        Landmarks.build(kind, new Canvas(level, anchor, null));
        p.teleportTo(level, p.getX(), p.getY(), p.getZ(), 0, -10);
        return say(src, "Built " + kind + " to the south of you.");
    }

    private static int biome(CommandSourceStack src, String name) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
        ServerPlayer p = src.getPlayerOrException();
        ServerLevel level = src.getServer().overworld();
        var found = level.findClosestBiome3d(h -> h.is(Nicoverse.id(name)), p.blockPosition().atY(80), 6400, 32, 64);
        if (found == null) return say(src, "No " + name + " biome within 6400 blocks (superflat worlds have none).");
        sendTo(p, level, found.getFirst());
        return say(src, "Welcome to " + name + ".");
    }

    private static int spawn(CommandSourceStack src, EntityType<? extends Mob> type, int count)
            throws com.mojang.brigadier.exceptions.CommandSyntaxException {
        ServerPlayer p = src.getPlayerOrException();
        var look = p.getLookAngle().multiply(1, 0, 1).normalize().scale(7);
        for (int i = 0; i < count; i++) {
            Mob mob = type.create(p.serverLevel());
            if (mob == null) continue;
            mob.moveTo(p.getX() + look.x + i % 5 - 2, p.getY(), p.getZ() + look.z + i / 5, p.getYRot() + 180, 0);
            mob.finalizeSpawn(p.serverLevel(), p.serverLevel().getCurrentDifficultyAt(mob.blockPosition()),
                    MobSpawnType.COMMAND, null, null);
            p.serverLevel().addFreshEntity(mob);
        }
        return count;
    }

    private static int kit(CommandSourceStack src, String name) throws com.mojang.brigadier.exceptions.CommandSyntaxException {
        ServerPlayer p = src.getPlayerOrException();
        List<ItemStack> out = new ArrayList<>();
        switch (name) {
            case "pixel" -> {
                Reg.PIXEL_ARMOR.forEach(i -> out.add(new ItemStack(i.get())));
                out.add(new ItemStack(Reg.PIXEL_SWORD.get()));
                out.add(new ItemStack(Reg.PIXEL_PICKAXE.get()));
            }
            case "tweed" -> Reg.TWEED_ARMOR.forEach(i -> out.add(new ItemStack(i.get())));
            case "trinkets" -> Reg.TRINKETS.forEach(i -> out.add(new ItemStack(i.get())));
            case "dreamweave" -> {
                Reg.DREAM_ARMOR.forEach(i -> out.add(new ItemStack(i.get())));
                out.add(new ItemStack(Reg.DREAM_BLADE.get()));
                out.add(new ItemStack(Reg.DREAM_PICKAXE.get()));
            }
            case "titan" -> {
                Reg.TITAN_ARMOR.forEach(i -> out.add(new ItemStack(i.get())));
                out.add(new ItemStack(Reg.TITAN_HAMMER.get()));
                out.add(new ItemStack(Reg.TITAN_PICKAXE.get()));
            }
            case "regalia" -> Reg.REGALIA.forEach(i -> out.add(new ItemStack(i.get())));
            case "relics" -> {
                for (var i : List.of(Reg.ANTENNA_BLADE, Reg.PUNCHLINE_STAFF, Reg.JOKER_DAGGER, Reg.NIGHTMARE_CLAW,
                        Reg.LUCID_CHARM, Reg.STALKER_EFFIGY, Reg.MURPHY_GAUNTLET, Reg.GEEK_BEACON, Reg.ENERGY_SCYTHE)) {
                    out.add(new ItemStack(i.get()));
                }
            }
            default -> {
                for (var i : List.of(Reg.PIXEL_SHARD, Reg.RGB_DUST, Reg.DREAM_SHARD, Reg.TITAN_CHUNK,
                        Reg.ROACH_CHITIN, Reg.BURGER_BITS, Reg.ROACH_CORE, Reg.TENURE_DIPLOMA, Reg.SHADOW_THREAD,
                        Reg.QUEST_CORE)) {
                    out.add(new ItemStack(i.get(), 64));
                }
                out.add(new ItemStack(Reg.PROTEIN_SHAKE.get(), 16));
                out.add(new ItemStack(Reg.ENERGY_DRINK.get(), 16));
            }
        }
        for (ItemStack s : out) if (!p.getInventory().add(s)) p.drop(s, false);
        return say(src, "Gave you the " + name + " kit.");
    }

    private static int copy(CommandSourceStack src, String name, BlockPos a, BlockPos b) {
        var box = net.minecraft.world.level.levelgen.structure.BoundingBox.fromCorners(a, b);
        long volume = (long) box.getXSpan() * box.getYSpan() * box.getZSpan();
        if (volume > 32768) return say(src, "Too big: copy at most 32x32x32 blocks at a time.");
        var template = new net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate();
        template.fillFromWorld(src.getLevel(), new BlockPos(box.minX(), box.minY(), box.minZ()),
                new net.minecraft.core.Vec3i(box.getXSpan(), box.getYSpan(), box.getZSpan()), false,
                net.minecraft.world.level.block.Blocks.STRUCTURE_VOID);
        try {
            net.minecraft.nbt.NbtIo.writeCompressed(template.save(new net.minecraft.nbt.CompoundTag()),
                    new java.io.File(com.nicoverse.entity.GeekPlan.folder(), name + ".nbt"));
        } catch (java.io.IOException e) {
            return say(src, "Could not save: " + e.getMessage());
        }
        return say(src, "Saved '" + name + "'. Pick it in the Geek Squad menu (sneak + right-click him).");
    }

    private static int clear(CommandSourceStack src) {
        int n = 0;
        List<Entity> doomed = new ArrayList<>();
        for (Entity e : src.getLevel().getAllEntities()) {
            if (e instanceof NicoMob && e.position().distanceTo(src.getPosition()) < 64) doomed.add(e);
        }
        for (Entity e : doomed) {
            e.discard();
            n++;
        }
        return say(src, "Removed " + n + " mobs.");
    }
}
