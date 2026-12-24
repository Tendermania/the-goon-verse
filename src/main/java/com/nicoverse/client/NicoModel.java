package com.nicoverse.client;

import com.nicoverse.entity.Animated;
import net.minecraft.client.animation.AnimationDefinition;
import net.minecraft.client.model.HierarchicalModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.function.Function;

/** One model class for every mob: geometry and keyframes are generated data. */
public class NicoModel<T extends LivingEntity & Animated> extends HierarchicalModel<T> {
    private final ModelPart root;
    private final Map<String, AnimationDefinition> animations;
    private final ModelPart head;
    private final List<ModelPart> legsA = new ArrayList<>(), legsB = new ArrayList<>();
    private final ModelPart rightArm, leftArm;

    public NicoModel(ModelPart root, Map<String, AnimationDefinition> animations, Function<ResourceLocation, RenderType> type) {
        super(type);
        this.root = root;
        this.animations = animations;
        head = find("head");
        rightArm = find("right_arm");
        leftArm = find("left_arm");
        for (int i = -1; i < 3; i++) {
            String n = i < 0 ? "" : String.valueOf(i);
            ModelPart r = find("right_leg" + n), l = find("left_leg" + n);
            boolean odd = i > 0 && i % 2 == 1;
            if (r != null) (odd ? legsB : legsA).add(r);
            if (l != null) (odd ? legsA : legsB).add(l);
        }
    }

    private ModelPart find(String name) {
        return getAnyDescendantWithName(name).orElse(null);
    }

    @Override
    public ModelPart root() {
        return root;
    }

    @Override
    public void setupAnim(T mob, float limbSwing, float amount, float age, float yaw, float pitch) {
        root.getAllParts().forEach(ModelPart::resetPose);
        if (head != null) {
            head.yRot = yaw * Mth.DEG_TO_RAD * 0.8F;
            head.xRot = pitch * Mth.DEG_TO_RAD * 0.8F;
        }
        boolean flying = mob.isFlyingPose() && animations.containsKey("fly");
        if (!flying) {
            float swing = Mth.cos(limbSwing * 0.6662F) * Math.min(1, amount);
            for (ModelPart p : legsA) p.xRot = swing * 1.1F;
            for (ModelPart p : legsB) p.xRot = -swing * 1.1F;
            if (rightArm != null) rightArm.xRot = -swing * 0.7F;
            if (leftArm != null) leftArm.xRot = swing * 0.7F;
        }
        if (animations.containsKey("idle")) animate(mob.idleState(), animations.get("idle"), age);
        if (flying) {
            // Looping wing/body pose, driven straight from entity age.
            net.minecraft.client.animation.KeyframeAnimations.animate(this, animations.get("fly"), (long) (age * 50), 1.0F,
                    new org.joml.Vector3f());
        }
        AnimationDefinition action = animations.get(mob.actionName());
        if (action != null) animate(mob.actionState(), action, age);
    }
}
