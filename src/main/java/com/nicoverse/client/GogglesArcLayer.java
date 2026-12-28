package com.nicoverse.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.nicoverse.entity.Animated;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Mob;
import org.joml.Matrix4f;

/** Little white arcs crackling out of MurphyQuest's eyes and across his glasses, swelling and fading in a pulse. */
public class GogglesArcLayer<T extends Mob & Animated> extends RenderLayer<T, NicoModel<T>> {
    /** {start x, start y, end x, end y} in model pixels on the head: -y is up, the lenses sit at x = +-2.1. */
    private static final float[][] ARCS = {
            {-3.4F, -5.9F, -5.3F, -7.3F}, {-3.5F, -4.3F, -5.6F, -3.6F}, {-2.0F, -6.2F, -1.2F, -7.8F},
            {3.4F, -5.9F, 5.3F, -7.3F}, {3.5F, -4.3F, 5.6F, -3.6F}, {2.0F, -6.2F, 1.2F, -7.8F},
            {-3.2F, -5.6F, -1.0F, -4.3F}, {1.0F, -5.6F, 3.2F, -4.3F}, {-0.8F, -5.3F, 0.8F, -5.3F}};
    private static final float FRONT = -4.6F; // just ahead of the frames
    private static final int STEPS = 5;

    public GogglesArcLayer(RenderLayerParent<T, NicoModel<T>> parent) {
        super(parent);
    }

    @Override
    public void render(PoseStack pose, MultiBufferSource buffers, int light, T mob, float limbSwing, float amount,
                       float partialTick, float age, float yaw, float pitch) {
        if (mob.deathTime > 0 || mob.isInvisible()) return;
        ModelPart part = getParentModel().root();
        pose.pushPose();
        for (String name : new String[]{"root", "body", "head"}) {
            part = part.getChild(name);
            part.translateAndRotate(pose);
        }
        pose.scale(1 / 16.0F, 1 / 16.0F, 1 / 16.0F);
        Matrix4f m = pose.last().pose();
        VertexConsumer vc = buffers.getBuffer(RenderType.lightning());
        float pulse = 0.5F + 0.5F * Mth.sin(age * 0.3F);
        long frame = (long) (age / 2.0F); // the bolts take a new shape every other tick
        for (int i = 0; i < ARCS.length; i++) {
            RandomSource rand = RandomSource.create(mob.getId() * 31L + frame * 131L + i * 7919L);
            if (rand.nextFloat() > 0.3F + 0.5F * pulse) continue; // more of them at the top of the pulse
            float[] a = ARCS[i];
            float reach = 0.7F + 0.35F * pulse;
            float x = a[0], y = a[1];
            float dx = (a[2] - a[0]) * reach, dy = (a[3] - a[1]) * reach;
            float length = Mth.sqrt(dx * dx + dy * dy);
            for (int s = 1; s <= STEPS; s++) {
                float t = s / (float) STEPS;
                float kink = s == STEPS ? 0 : (rand.nextFloat() - 0.5F) * 1.1F;
                float nx = a[0] + dx * t - dy / length * kink;
                float ny = a[1] + dy * t + dx / length * kink;
                float taper = 1.0F - 0.55F * t;
                segment(vc, m, x, y, nx, ny, 0.2F * taper, FRONT, 170, 205, 255, (int) (50 + 70 * pulse));
                segment(vc, m, x, y, nx, ny, 0.07F * taper, FRONT - 0.02F, 255, 255, 255, (int) (190 + 65 * pulse));
                x = nx;
                y = ny;
            }
        }
        pose.popPose();
    }

    /** One flat stroke of a bolt, wound both ways so it shows from either side. */
    private static void segment(VertexConsumer vc, Matrix4f m, float x0, float y0, float x1, float y1, float half,
                                float z, int r, int g, int b, int alpha) {
        float dx = x1 - x0, dy = y1 - y0;
        float length = Mth.sqrt(dx * dx + dy * dy);
        if (length < 1.0E-4F) return;
        float ox = -dy / length * half, oy = dx / length * half;
        float[][] q = {{x0 + ox, y0 + oy}, {x1 + ox, y1 + oy}, {x1 - ox, y1 - oy}, {x0 - ox, y0 - oy}};
        for (float[] p : q) vc.vertex(m, p[0], p[1], z).color(r, g, b, alpha).endVertex();
        for (int i = 3; i >= 0; i--) vc.vertex(m, q[i][0], q[i][1], z).color(r, g, b, alpha).endVertex();
    }
}
