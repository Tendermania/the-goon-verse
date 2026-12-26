package com.nicoverse.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.nicoverse.Nicoverse;
import com.nicoverse.item.SetArmorItem;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;

/** The gems, eyes and molten seams of a set stay lit in the dark. */
public class ArmorGlowLayer<T extends LivingEntity, M extends HumanoidModel<T>> extends RenderLayer<T, M> {
    public ArmorGlowLayer(RenderLayerParent<T, M> parent) {
        super(parent);
    }

    @Override
    @SuppressWarnings("unchecked")
    public void render(PoseStack pose, MultiBufferSource buffers, int light, T wearer, float limbSwing, float amount,
                       float partialTick, float age, float yaw, float pitch) {
        for (EquipmentSlot slot : new EquipmentSlot[]{EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET}) {
            if (!(wearer.getItemBySlot(slot).getItem() instanceof SetArmorItem item) || !item.glows()) continue;
            HumanoidModel<T> model = (HumanoidModel<T>) (HumanoidModel<?>) ArmorModels.get(item.key());
            getParentModel().copyPropertiesTo(model);
            model.renderToBuffer(pose, buffers.getBuffer(RenderType.eyes(Nicoverse.id("textures/models/armor/" + item.set() + "_glow.png"))),
                    light, OverlayTexture.NO_OVERLAY, 1, 1, 1, 1);
        }
    }
}
