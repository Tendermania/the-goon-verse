package com.nicoverse.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.nicoverse.entity.KiBolt;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix4f;

public class KiBoltRenderer extends EntityRenderer<KiBolt> {
    public KiBoltRenderer(EntityRendererProvider.Context ctx) {
        super(ctx);
    }

    @Override
    public void render(KiBolt bolt, float yaw, float partialTick, PoseStack pose, MultiBufferSource buffers, int light) {
        VertexConsumer vc = buffers.getBuffer(RenderType.lightning());
        Matrix4f m = pose.last().pose();
        double age = bolt.tickCount + partialTick;
        Vec3 dir = bolt.getDeltaMovement().normalize();
        switch (bolt.kind()) {
            case KiBolt.CRESCENT -> crescent(vc, m, dir, 1.7 + Math.sin(age * 0.8) * 0.08);
            case KiBolt.SOUL -> {
                double r = 1.2 + Math.sin(age * 1.1) * 0.1;
                Glow.orb(vc, m, Vec3.ZERO, r, age * 0.3, 0x30D8E0);
                Glow.orb(vc, m, Vec3.ZERO, r * 0.55, -age * 0.5, 0xE0FFFF);
                for (int i = 0; i < 10; i++) { // trapped souls streaming off the back
                    double a = age * 0.4 + i * 0.63;
                    Vec3 side = new Vec3(Math.cos(a), Math.sin(a * 1.3), Math.sin(a)).normalize().scale(r);
                    Glow.beam(vc, m, side, side.scale(0.4).subtract(dir.scale(2.6 + i % 3)), 0.14, 0.0, 0x60F0FF, 150);
                }
            }
            case KiBolt.SPHERE -> {
                double r = 1.1 + Math.sin(age * 0.9) * 0.08;
                Glow.orb(vc, m, Vec3.ZERO, r, age * 0.25, 0xFF40B0);
                for (int i = 0; i < 6; i++) { // arcs crawling over it
                    double a = age * 0.3 + i * 1.05;
                    Vec3 p = new Vec3(Math.cos(a), Math.sin(a * 1.7), Math.sin(a)).normalize().scale(r * 1.9);
                    Glow.beam(vc, m, p.scale(0.4), p, 0.07, 0.01, 0xFFC0F0, 200);
                }
            }
            default -> {
                int rgb = bolt.kind() == KiBolt.GOLD ? 0xFFB030 : 0x9050FF;
                Glow.orb(vc, m, Vec3.ZERO, 0.3, age * 0.35, rgb);
                Glow.beam(vc, m, Vec3.ZERO, dir.scale(-1.3), 0.2, 0.0, rgb, 110);
            }
        }
        super.render(bolt, yaw, partialTick, pose, buffers, light);
    }

    /** A flat curved blade of light, horns trailing. */
    static void crescent(VertexConsumer vc, Matrix4f m, Vec3 dir, double radius) {
        Vec3 side = dir.cross(new Vec3(0, 1, 0));
        side = side.lengthSqr() < 1e-4 ? new Vec3(1, 0, 0) : side.normalize();
        int steps = 14;
        Vec3 lastOuter = null, lastInner = null, lastMid = null;
        for (int i = 0; i <= steps; i++) {
            double t = i / (double) steps * 2 - 1;
            double a = t * 1.35;
            double thick = 0.55 * (1 - t * t) + 0.02;
            Vec3 outer = side.scale(Math.sin(a) * radius).add(dir.scale(Math.cos(a) * radius - radius * 0.6));
            Vec3 inner = outer.subtract(dir.scale(thick));
            Vec3 mid = outer.subtract(dir.scale(thick * 0.35));
            if (lastOuter != null) {
                Glow.quad(vc, m, lastOuter, outer, inner, lastInner, 0xFF30A8, 170);
                Glow.quad(vc, m, lastOuter.add(0, 0.04, 0), outer.add(0, 0.04, 0), mid.add(0, 0.04, 0), lastMid.add(0, 0.04, 0),
                        0xFFE8F8, 235);
                Glow.quad(vc, m, lastInner, inner, inner.subtract(dir.scale(thick)), lastInner.subtract(dir.scale(thick)),
                        0xC0106C, 70);
            }
            lastOuter = outer;
            lastInner = inner;
            lastMid = mid;
        }
    }

    @Override
    @SuppressWarnings("deprecation")
    public ResourceLocation getTextureLocation(KiBolt bolt) {
        return TextureAtlas.LOCATION_BLOCKS;
    }
}
