package com.nicoverse.client;

import java.util.WeakHashMap;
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

    /** Legs stream out and arms sweep back the harder he flies; the hair sways segment by segment. */
    private void flight(JackBlack god, float age, boolean acting) {
        float speed = Mth.clamp(god.lean(Mth.frac(age)) / 60.0F, -0.4F, 1.0F);
        if (!acting && speed > 0.05F) {
            for (ModelPart p : legsA) p.xRot = Mth.lerp(speed, p.xRot, 0.22F);
            for (ModelPart p : legsB) p.xRot = Mth.lerp(speed, p.xRot, 0.05F);
            for (ModelPart p : shinsA) p.xRot = Mth.lerp(speed, p.xRot, 0.5F);
            for (ModelPart p : shinsB) p.xRot = Mth.lerp(speed, p.xRot, 0.15F);
            if (rightArm != null) rightArm.xRot += speed * 0.75F;
            if (leftArm != null) leftArm.xRot += speed * 0.75F;
            if (head != null) head.xRot -= speed * 0.7F;
        }
        boolean wild = god.powered();
        float sway = wild ? 0.035F : 0.018F;
        for (int i = 0; i < 52; i++) {
            for (int seg = 1; seg < 4; seg++) {
                ModelPart p = find((wild ? "gd" : "lk") + i + "_" + seg);
                if (p == null) continue;
                float wave = Mth.sin(age * (wild ? 0.45F : 0.16F) - seg * 1.1F + i * 1.7F);
                p.zRot += wave * sway * seg;
                p.xRot += Mth.cos(age * 0.31F + i) * sway * 0.5F + Math.max(0, speed) * 0.1F;
            }
        }
    }

    private static final Map<Object, Blend> BLENDS = new WeakHashMap<>();

    private static final class Blend {
        String key = "";
        float start;
        float[] from, last;
    }

    /** Ease from whatever pose was on screen whenever a move starts or ends, so nothing ever snaps. */
    private void blend(Object mob, float age, String key) {
        Blend b = BLENDS.computeIfAbsent(mob, m -> new Blend());
        List<ModelPart> parts = root.getAllParts().toList();
        if (b.last == null || b.last.length != parts.size() * 6) {
            b.last = new float[parts.size() * 6];
            b.from = null;
            b.key = key;
        } else if (!key.equals(b.key)) {
            b.key = key;
            b.start = age;
            b.from = b.last.clone();
        }
        float k = b.from == null ? 1 : Mth.clamp((age - b.start) / 4.0F, 0, 1);
        k = k * k * (3 - 2 * k);
        int i = 0;
        for (ModelPart p : parts) {
            if (k < 1) {
                float rest = 1 - k;
                p.x += (b.from[i] - p.x) * rest;
                p.y += (b.from[i + 1] - p.y) * rest;
                p.z += (b.from[i + 2] - p.z) * rest;
                p.xRot += turn(b.from[i + 3] - p.xRot) * rest;
                p.yRot += turn(b.from[i + 4] - p.yRot) * rest;
                p.zRot += turn(b.from[i + 5] - p.zRot) * rest;
            }
            b.last[i++] = p.x;
            b.last[i++] = p.y;
            b.last[i++] = p.z;
            b.last[i++] = p.xRot;
            b.last[i++] = p.yRot;
            b.last[i++] = p.zRot;
        }
    }

    /** The short way round, so a finished spin does not unwind itself. */
    private static float turn(float radians) {
        return Mth.wrapDegrees(radians * Mth.RAD_TO_DEG) * Mth.DEG_TO_RAD;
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
            boolean pink = god.powered();
            if (god.actionName().equals("powerup") && !pink && god.actionTicks() > 12) pink = god.actionTicks() % 4 < 2;
            hair.visible = !pink;
            godHair.visible = pink;
            walk = 0;
        }
        ghost = mob instanceof com.nicoverse.entity.NightStalker s && s.ghost();
        echo = mob instanceof JackBlack j && j.echo();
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
            if (mob instanceof JackBlack god && !dead) flight(god, age, acting);
        blend(mob, age, acting ? mob.actionName() : "");
    }

    private boolean ghost, echo;

    @Override
    public void renderToBuffer(com.mojang.blaze3d.vertex.PoseStack pose, com.mojang.blaze3d.vertex.VertexConsumer vc, int light,
                               int overlay, float r, float g, float b, float a) {
        if (ghost) super.renderToBuffer(pose, vc, light, overlay, r * 0.45F, g * 0.9F, b, a * 0.45F);
        else if (echo) super.renderToBuffer(pose, vc, light, overlay, r * 0.72F, g * 0.3F, b, a * 0.62F);
        else super.renderToBuffer(pose, vc, light, overlay, r, g, b, a);
    }
}
