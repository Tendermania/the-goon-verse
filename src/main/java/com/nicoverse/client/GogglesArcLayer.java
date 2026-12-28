package com.nicoverse.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.nicoverse.Nicoverse;
import com.nicoverse.entity.Animated;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.RenderLayerParent;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Mob;
import org.joml.Matrix3f;
import org.joml.Matrix4f;

/**
 * Lightning jumping from a Murphy's glasses: hard pixel frames that snap rather
 * than blend, coming and going in surges. The frames (tools/goggles_arc.py) are blank over his skin.
 */
public class GogglesArcLayer<T extends Mob & Animated> extends RenderLayer<T, NicoModel<T>> {
    private final RenderType arcs;
    private static final int FRAMES = 8;
    private static final int CYCLE = 90;   // ticks: at most one surge in each
    private static final float FADE = 8;  // ticks to fade in, and to fade out
    /** The sheet the bolts are drawn on, in model pixels on the head (-y is up), well ahead of the frames. */
    private static final float LEFT = -7.0F, RIGHT = 7.0F, TOP = -8.5F, BOTTOM = -2.0F, FRONT = -4.95F;

    private final float front;
    private final boolean steady;   // a constant throb instead of surges of lightning

    public GogglesArcLayer(RenderLayerParent<T, NicoModel<T>> parent, String name) {
        this(parent, name, FRONT, false);
    }

    public GogglesArcLayer(RenderLayerParent<T, NicoModel<T>> parent, String name, float front, boolean steady) {
        super(parent);
        this.front = front;
        this.steady = steady;
        arcs = RenderType.entityTranslucentEmissive(Nicoverse.id("textures/entity/" + name + "_arc.png"));
    }

    @Override
    public void render(PoseStack pose, MultiBufferSource buffers, int light, T mob, float limbSwing, float amount,
                       float partialTick, float age, float yaw, float pitch) {
        if (mob.deathTime > 0 || mob.isInvisible()) return;
        float power = steady ? 1 : surge(mob.getId(), age);
        if (power <= 0.03F) return; // gone for now
        ModelPart part = getParentModel().root();
        pose.pushPose();
        for (String name : new String[]{"root", "body", "head"}) {
            part = part.getChild(name);
            part.translateAndRotate(pose);
        }
        pose.scale(1 / 16.0F, 1 / 16.0F, 1 / 16.0F);
        Matrix4f m = pose.last().pose();
        Matrix3f n = pose.last().normal();
        VertexConsumer vc = buffers.getBuffer(arcs);
        int frame = Math.floorMod((int) (age / (steady ? 3.0F : 2.0F)) + mob.getId(), FRAMES); // the sword's two ticks a frame
        int alpha = (int) (255 * power * (steady ? 1 : 0.8F + 0.2F * Mth.sin(age * 0.3F)));
        float v0 = frame / (float) FRAMES, v1 = (frame + 1) / (float) FRAMES;
        corner(vc, m, n, LEFT, TOP, 0, v0, alpha);
        corner(vc, m, n, LEFT, BOTTOM, 0, v1, alpha);
        corner(vc, m, n, RIGHT, BOTTOM, 1, v1, alpha);
        corner(vc, m, n, RIGHT, TOP, 1, v0, alpha);
        pose.popPose();
    }

    /**
     * How strong the current is, 0 to 1: every few seconds it fades in at a random moment, holds, and dies away
     * again, with nothing in between.
     */
    private static float surge(int id, float age) {
        float time = age + Math.floorMod(id * 37, CYCLE);
        RandomSource rand = RandomSource.create(id * 341873128712L + (long) (time / CYCLE) * 132897987541L);
        float length = 24 + rand.nextInt(28);
        float start = rand.nextFloat() * (CYCLE - length);
        float t = time % CYCLE - start;
        if (t <= 0 || t >= length) return 0;
        return Mth.clamp(Math.min(t, length - t) / FADE, 0, 1);
    }

    private void corner(VertexConsumer vc, Matrix4f m, Matrix3f n, float x, float y, float u, float v, int alpha) {
        vc.vertex(m, x, y, front).color(255, 255, 255, alpha).uv(u, v).overlayCoords(OverlayTexture.NO_OVERLAY)
                .uv2(0xF000F0).normal(n, 0, 0, -1).endVertex();
    }
}
