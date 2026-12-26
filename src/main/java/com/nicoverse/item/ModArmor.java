package com.nicoverse.item;

import com.nicoverse.Nicoverse;
import com.nicoverse.Reg;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.crafting.Ingredient;

/** defense order: helmet, chestplate, leggings, boots. */
public enum ModArmor implements ArmorMaterial {
    PIXEL("pixel", 24, new int[]{3, 6, 5, 2}, 1.0F, 0),
    TWEED("tweed", 28, new int[]{3, 7, 5, 3}, 1.5F, 0),
    DREAM("dreamweave", 34, new int[]{3, 8, 6, 3}, 2.5F, 0.05F),
    TITAN("titan", 42, new int[]{4, 9, 7, 4}, 3.5F, 0.15F),
    REGALIA("regalia", 60, new int[]{5, 11, 8, 5}, 5.0F, 0.2F);

    private final String id;
    private final int durability;
    private final int[] defense;
    private final float toughness, knockback;

    ModArmor(String id, int durability, int[] defense, float toughness, float knockback) {
        this.id = id;
        this.durability = durability;
        this.defense = defense;
        this.toughness = toughness;
        this.knockback = knockback;
    }

    private static int slot(ArmorItem.Type t) {
        return switch (t) {
            case HELMET -> 0;
            case CHESTPLATE -> 1;
            case LEGGINGS -> 2;
            case BOOTS -> 3;
        };
    }

    @Override
    public int getDurabilityForType(ArmorItem.Type type) {
        return new int[]{11, 16, 15, 13}[slot(type)] * durability;
    }

    @Override
    public int getDefenseForType(ArmorItem.Type type) {
        return defense[slot(type)];
    }

    @Override
    public int getEnchantmentValue() {
        return 18;
    }

    @Override
    public SoundEvent getEquipSound() {
        return SoundEvents.ARMOR_EQUIP_NETHERITE;
    }

    @Override
    public Ingredient getRepairIngredient() {
        return Ingredient.of(switch (this) {
            case PIXEL -> Reg.RGB_DUST.get();
            case TWEED -> Reg.RGB_DUST.get();
            case DREAM -> Reg.DREAM_SHARD.get();
            case TITAN -> Reg.TITAN_CHUNK.get();
            case REGALIA -> Items.NETHERITE_INGOT;
        });
    }

    @Override
    public String getName() {
        return Nicoverse.ID + ":" + id;
    }

    @Override
    public float getToughness() {
        return toughness;
    }

    @Override
    public float getKnockbackResistance() {
        return knockback;
    }
}
