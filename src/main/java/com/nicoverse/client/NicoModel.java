package com.nicoverse.client;

import com.nicoverse.entity.Animated;
import com.nicoverse.entity.JackBlack;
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
    private final ModelPart body, cape, skirt, rightWing, leftWing;
    private final List<ModelPart> shinsA = new ArrayList<>(), shinsB = new ArrayList<>();
    private final List<ModelPart> forearms = new ArrayList<>();
    private final List<ModelPart> antennae = new ArrayList<>();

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
        body = find("body");
        cape = find("cape");
        skirt = find("skirt");
        rightWing = find("right_wing");
        leftWing = find("left_wing");
        if (find("right_shin") != null) shinsA.add(find("right_shin"));
        if (find("left_shin") != null) shinsB.add(find("left_shin"));
        for (String n : new String[]{"right_forearm", "left_forearm"}) {
            if (find(n) != null) forearms.add(find(n));
        }
        for (int i = 1; i <= 4; i++) {
            for (String n : new String[]{"right_antenna", "left_antenna"}) {
                if (find(n + i) != null) antennae.add(find(n + i));
            }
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
        AnimationDefinition action = animations.get(mob.actionName());
        boolean dead = mob.deathTime > 0;
        boolean acting = action != null && mob.actionState().isStarted()
                && mob.actionState().getAccumulatedTime() < action.lengthInSeconds() * 1000;
        if (head != null && !dead) {
            float follow = acting ? 0.3F : 0.8F; // let choreography own the head
            head.yRot = yaw * Mth.DEG_TO_RAD * follow;
            head.xRot = pitch * Mth.DEG_TO_RAD * follow;
        }
        boolean flying = mob.isFlyingPose() && animations.containsKey("fly");
        float walk = dead || flying ? 0 : Math.min(1, amount);
        if (mob instanceof JackBlack god) { // he glides instead of walking, and swaps hair when he transforms
            ModelPart hair = find("hair"), godHair = find("godhair");
            hair.visible = !god.powered();
            godHair.visible = god.powered();
            if (!dead && body != null) body.xRot += walk * 0.3F;
            walk = 0;
        }
        ghost = mob instanceof com.nicoverse.entity.NightStalker s && s.ghost();
        ModelPart barbell = find("barbell");
        if (barbell != null) barbell.visible = mob.actionName().equals("curl");
        ModelPart flap = find("right_flap");
        if (flap != null) { // membrane wings, only out while he is airborne
            boolean air = mob.isFlyingPose() || mob.actionName().equals("missile");
            ModelPart other = find("left_flap");
            flap.visible = other.visible = air;
            float beat = 0.35F + Mth.sin(age * 2.1F) * 0.55F;
            flap.zRot = beat;
            other.zRot = -beat;
        }
        if (walk > 0 && find("right_leg2") != null) { // many legs: a tripod scuttle, never all off the floor
            float phase = limbSwing * 1.5F;
            for (int i = 0; i < 3; i++) {
                for (int side = -1; side <= 1; side += 2) {
                    ModelPart p = find((side < 0 ? "right_leg" : "left_leg") + i);
                    if (p == null) continue;
                    float t = phase + ((i % 2 == 0) == (side < 0) ? 0 : Mth.PI);
                    p.yRot = Mth.cos(t) * 0.45F * walk * side;
                    p.zRot = Math.max(0, Mth.sin(t)) * 0.4F * walk * -side;
                }
            }
            if (body != null) body.zRot += Mth.sin(phase) * walk * 0.04F;
        } else if (walk > 0) {
            float phase = limbSwing * 0.6662F;
            float swing = Mth.cos(phase) * walk;
            for (ModelPart p : legsA) p.xRot = swing * 1.0F;
            for (ModelPart p : legsB) p.xRot = -swing * 1.0F;
            // knees bend as each foot swings through
            for (ModelPart p : shinsA) p.xRot = Math.max(0, Mth.sin(phase)) * walk * 1.0F;
            for (ModelPart p : shinsB) p.xRot = Math.max(0, -Mth.sin(phase)) * walk * 1.0F;
            if (rightArm != null) rightArm.xRot = -swing * 0.7F;
            if (leftArm != null) leftArm.xRot = swing * 0.7F;
            for (ModelPart p : forearms) p.xRot = -walk * 0.3F;
            if (body != null) {
                body.y += Math.abs(Mth.sin(phase)) * walk * 0.8F;
                body.xRot += walk * 0.08F;
                body.yRot += Mth.cos(phase) * walk * 0.07F;
            }
        }
        if (!dead) {
            float breeze = Mth.sin(age * 0.09F) * 0.05F;
            if (cape != null) cape.xRot += walk * 0.75F + breeze + 0.04F;
            if (skirt != null) skirt.xRot += walk * 0.2F + breeze * 0.4F;
            for (int i = 0; i < antennae.size(); i++) { // each segment lags the one before: a whip
                ModelPart p = antennae.get(i);
                p.zRot += Mth.sin(age * 0.11F - i * 0.45F) * 0.07F * (i % 2 == 0 ? 1 : -1);
                p.xRot += Mth.sin(age * 0.07F - i * 0.35F) * 0.05F + walk * 0.1F;
            }
            float twitch = Mth.sin(age * 0.05F) > 0.92F ? Mth.sin(age * 2.2F) * 0.12F : 0;
            if (rightWing != null) rightWing.zRot -= Math.abs(twitch);
            if (leftWing != null) leftWing.zRot += Math.abs(twitch);
        }
        if (!dead && animations.containsKey("idle")) animate(mob.idleState(), animations.get("idle"), age);
        if (flying && !dead) {
            // Looping wing/body pose, driven straight from entity age.
            net.minecraft.client.animation.KeyframeAnimations.animate(this, animations.get("fly"), (long) (age * 50), 1.0F,
                    new org.joml.Vector3f());
        }
        if (action != null) animate(mob.actionState(), action, age);
    }

    private boolean ghost;

    @Override
    public void renderToBuffer(com.mojang.blaze3d.vertex.PoseStack pose, com.mojang.blaze3d.vertex.VertexConsumer vc, int light,
                               int overlay, float r, float g, float b, float a) {
        if (ghost) super.renderToBuffer(pose, vc, light, overlay, r * 0.45F, g * 0.9F, b, a * 0.45F);
        else super.renderToBuffer(pose, vc, light, overlay, r, g, b, a);
    }
}
