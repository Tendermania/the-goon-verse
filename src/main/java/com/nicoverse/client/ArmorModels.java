package com.nicoverse.client;

import com.nicoverse.client.model.ArmorData;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.world.entity.LivingEntity;

import java.util.HashMap;
import java.util.Map;

/** Baked once on first use, then shared. */
public final class ArmorModels {
    private static final Map<String, HumanoidModel<LivingEntity>> CACHE = new HashMap<>();

    private ArmorModels() {
    }

    public static HumanoidModel<LivingEntity> get(String key) {
        return CACHE.computeIfAbsent(key, k -> new HumanoidModel<>(ArmorData.layer(k).bakeRoot()));
    }
}
