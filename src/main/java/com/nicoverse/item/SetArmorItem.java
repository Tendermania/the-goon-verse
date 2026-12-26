package com.nicoverse.item;

import com.nicoverse.client.ArmorModels;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ArmorMaterial;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.client.extensions.common.IClientItemExtensions;

import java.util.function.Consumer;

/** Armor drawn with its set's own 3D model and texture. */
public class SetArmorItem extends ArmorItem {
    private final String set;

    public SetArmorItem(String set, ArmorMaterial material, Type type, Properties p) {
        super(material, type, p);
        this.set = set;
    }

    public String set() {
        return set;
    }

    public String key() {
        return set + "_" + getType().getName();
    }

    public boolean glows() {
        return !set.equals("tweed") && !set.equals("regalia") || set.equals("regalia") && getType() != Type.LEGGINGS;
    }

    @Override
    public void initializeClient(Consumer<IClientItemExtensions> consumer) {
        consumer.accept(new IClientItemExtensions() {
            @Override
            public HumanoidModel<?> getHumanoidArmorModel(LivingEntity wearer, ItemStack stack, EquipmentSlot slot,
                                                          HumanoidModel<?> original) {
                return ArmorModels.get(set + "_" + getType().getName());
            }
        });
    }

    @Override
    public String getArmorTexture(ItemStack stack, Entity entity, EquipmentSlot slot, String type) {
        return "nicoverse:textures/models/armor/" + set + (type == null ? "" : "_" + type) + ".png";
    }
}
