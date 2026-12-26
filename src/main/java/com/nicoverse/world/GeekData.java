package com.nicoverse.world;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.saveddata.SavedData;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/** One Geek Squad per player: which entity is the real one, and a snapshot to recall him from anywhere. */
public class GeekData extends SavedData {
    public static final class Record {
        public UUID pet;
        public CompoundTag snapshot = new CompoundTag();
    }

    private final Map<UUID, Record> byOwner = new HashMap<>();

    public static GeekData get(MinecraftServer server) {
        return server.overworld().getDataStorage().computeIfAbsent(GeekData::load, GeekData::new, "nicoverse_geeks");
    }

    private static GeekData load(CompoundTag tag) {
        GeekData d = new GeekData();
        for (String key : tag.getAllKeys()) {
            CompoundTag e = tag.getCompound(key);
            Record r = new Record();
            r.pet = e.getUUID("Pet");
            r.snapshot = e.getCompound("Snapshot");
            d.byOwner.put(UUID.fromString(key), r);
        }
        return d;
    }

    @Override
    public CompoundTag save(CompoundTag tag) {
        byOwner.forEach((owner, r) -> {
            CompoundTag e = new CompoundTag();
            e.putUUID("Pet", r.pet);
            e.put("Snapshot", r.snapshot);
            tag.put(owner.toString(), e);
        });
        return tag;
    }

    public Record of(UUID owner) {
        return byOwner.get(owner);
    }

    public void put(UUID owner, UUID pet, CompoundTag snapshot) {
        Record r = byOwner.computeIfAbsent(owner, k -> new Record());
        r.pet = pet;
        r.snapshot = snapshot;
        setDirty();
    }

    public void forget(UUID owner) {
        byOwner.remove(owner);
        setDirty();
    }
}
