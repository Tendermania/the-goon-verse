package com.nicoverse.mixin;

import com.nicoverse.client.WeaponFx;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.world.entity.LivingEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Poses the arms and body after vanilla has, while one of our weapon moves is playing. */
@Mixin(value = HumanoidModel.class, remap = false)
public abstract class HumanoidModelMixin {
    @Inject(method = {"setupAnim(Lnet/minecraft/world/entity/LivingEntity;FFFFF)V",
            "m_6973_(Lnet/minecraft/world/entity/LivingEntity;FFFFF)V"}, at = @At("TAIL"), require = 1)
    private void nicoverse$weaponPose(LivingEntity entity, float limbSwing, float amount, float age, float yaw, float pitch,
                                      CallbackInfo ci) {
        WeaponFx.thirdPerson((HumanoidModel<?>) (Object) this, entity, age);
    }
}
