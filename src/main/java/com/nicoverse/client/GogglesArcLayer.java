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
import net.minecraft.world.entity.Mob;
import org.joml.Matrix3f;
import org.joml.Matrix4f;

/**
 * Electricity crawling over MurphyQuest's glasses, like the Pixel Sword's blade: hard pixel frames that snap rather
 * than fade, swelling and ebbing in a pulse. The frames (tools/goggles_arc.py) are blank off the lenses and frames.
 */
public class GogglesArcLayer<T extends Mob & Animated> extends RenderLayer<T, NicoModel<T>> {
    private static final RenderType ARCS = RenderType.entityTranslucentEmissive(
            Nicoverse.id("textures/entity/murphyquest_arc.png"));
    private static final int FRAMES = 8;
    /** The glasses on the head in model pixels (-y is up), sitting just ahead of the frames. */
    private static final float LEFT = -3.75F, RIGHT = 3.75F, TOP = -6.25F, BOTTOM = -3.5F, FRONT = -4.43F;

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
        Matrix3f n = pose.last().normal();
        VertexConsumer vc = buffers.getBuffer(ARCS);
        int frame = Math.floorMod((int) (age / 2.0F) + mob.getId(), FRAMES); // the sword's two ticks a frame
        int alpha = (int) (255 * (0.65F + 0.35F * Mth.sin(age * 0.3F)));
        float v0 = frame / (float) FRAMES, v1 = (frame + 1) / (float) FRAMES;
        corner(vc, m, n, LEFT, TOP, 0, v0, alpha);
        corner(vc, m, n, LEFT, BOTTOM, 0, v1, alpha);
        corner(vc, m, n, RIGHT, BOTTOM, 1, v1, alpha);
        corner(vc, m, n, RIGHT, TOP, 1, v0, alpha);
        pose.popPose();
    }

    private static void corner(VertexConsumer vc, Matrix4f m, Matrix3f n, float x, float y, float u, float v, int alpha) {
        vc.vertex(m, x, y, FRONT).color(255, 255, 255, alpha).uv(u, v).overlayCoords(OverlayTexture.NO_OVERLAY)
                .uv2(0xF000F0).normal(n, 0, 0, -1).endVertex();
    }
}
