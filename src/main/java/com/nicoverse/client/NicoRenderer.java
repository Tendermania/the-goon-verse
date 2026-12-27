package com.nicoverse.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.nicoverse.Nicoverse;
import com.nicoverse.entity.Animated;
import com.nicoverse.entity.NicoBoss;
import net.minecraft.client.animation.AnimationDefinition;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.culling.Frustum;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.MobRenderer;
import net.minecraft.client.renderer.entity.layers.EyesLayer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix4f;

import java.util.Map;

public class NicoRenderer<T extends Mob & Animated> extends MobRenderer<T, NicoModel<T>> {
    private final ResourceLocation texture;
    private final float scale;

    public NicoRenderer(EntityRendererProvider.Context ctx, String name, ModelLayerLocation layer,
                        Map<String, AnimationDefinition> animations, boolean glow, float scale) {
        super(ctx, new NicoModel<>(ctx.bakeLayer(layer), animations,
                name.equals("bong_walker") ? RenderType::entityTranslucent : RenderType::entityCutoutNoCull), 0.45F * scale);
        this.texture = Nicoverse.id("textures/entity/" + name + ".png");
        this.scale = scale;
        if (glow) {
            RenderType eyes = RenderType.eyes(Nicoverse.id("textures/entity/" + name + "_glow.png"));
            addLayer(new EyesLayer<T, NicoModel<T>>(this) {
                @Override
                public RenderType renderType() {
                    return eyes;
                }
            });
        }
    }

    @Override
    public ResourceLocation getTextureLocation(T entity) {
        if (entity instanceof com.nicoverse.entity.Crashout c && c.statue()) return Nicoverse.id("textures/entity/crashout_statue.png");
        return texture;
    }

    @Override
    protected RenderType getRenderType(T entity, boolean visible, boolean translucent, boolean glowing) {
        if (entity instanceof com.nicoverse.entity.NightStalker s && s.ghost()) return RenderType.entityTranslucent(texture);
        if (entity instanceof com.nicoverse.entity.JackBlack j && j.echo()) return RenderType.entityTranslucent(texture);
        return super.getRenderType(entity, visible, translucent, glowing);
    }

    /** Bosses play their own death animation. */
    @Override
    protected float getFlipDegrees(T entity) {
        return entity instanceof NicoBoss ? 0.0F : super.getFlipDegrees(entity);
    }

    @Override
    protected void scale(T entity, PoseStack pose, float partialTick) {
        pose.scale(scale, scale, scale);
    }

    @Override
    public boolean shouldRender(T entity, Frustum frustum, double x, double y, double z) {
        return entity instanceof NicoBoss b && b.isBeaming() || super.shouldRender(entity, frustum, x, y, z);
    }

    @Override
    public void render(T entity, float yaw, float partialTick, PoseStack pose, MultiBufferSource buffers, int light) {
        super.render(entity, yaw, partialTick, pose, buffers, light);
        if (entity instanceof NicoBoss boss && boss.isBeaming()) drawBeam(entity, partialTick, pose, buffers);
    }

    protected void drawBeam(T entity, float partialTick, PoseStack pose, MultiBufferSource buffers) {
        NicoBoss boss = (NicoBoss) entity;
        Vec3 base = entity.getPosition(partialTick);
        Vec3 aim = new Vec3(boss.aim()).subtract(base);
        Vec3 forward = Vec3.directionFromRotation(0, entity.yBodyRot);
        Vec3 side = new Vec3(-forward.z, 0, forward.x).scale(0.14 * scale);
        Vec3 eyes = new Vec3(0, boss.eyeBeamHeight(), 0).add(forward.scale(0.35 * scale));
        VertexConsumer vc = buffers.getBuffer(RenderType.lightning());
        Matrix4f m = pose.last().pose();
        for (Vec3 from : new Vec3[]{eyes.add(side), eyes.subtract(side)}) {
            beam(vc, m, from, aim, 0.11F, 255, 40, 20, 110);
            beam(vc, m, from, aim, 0.04F, 255, 240, 210, 255);
        }
    }

    /** Two crossed ribbons make a beam that looks solid from any angle. */
    private static void beam(VertexConsumer vc, Matrix4f m, Vec3 a, Vec3 b, float width, int r, int g, int bl, int alpha) {
        Vec3 dir = b.subtract(a).normalize();
        Vec3 u = dir.cross(Math.abs(dir.y) > 0.9 ? new Vec3(1, 0, 0) : new Vec3(0, 1, 0)).normalize().scale(width);
        Vec3 v = dir.cross(u).normalize().scale(width);
        for (Vec3 s : new Vec3[]{u, v}) {
            Vec3[] q = {a.add(s), b.add(s), b.subtract(s), a.subtract(s)};
            for (Vec3 p : q) vc.vertex(m, (float) p.x, (float) p.y, (float) p.z).color(r, g, bl, alpha).endVertex();
            for (int i = 3; i >= 0; i--) vc.vertex(m, (float) q[i].x, (float) q[i].y, (float) q[i].z).color(r, g, bl, alpha).endVertex();
        }
    }
}
