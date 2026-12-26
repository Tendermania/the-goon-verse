package com.nicoverse.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.nicoverse.entity.EnergySpike;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.texture.TextureAtlas;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix4f;

/** A warning sigil on the floor, then a cluster of crystal blades that overshoots, settles and sinks. */
public class EnergySpikeRenderer extends EntityRenderer<EnergySpike> {
    public EnergySpikeRenderer(EntityRendererProvider.Context ctx) {
        super(ctx);
    }

    @Override
    public void render(EnergySpike spike, float yaw, float partialTick, PoseStack pose, MultiBufferSource buffers, int light) {
        VertexConsumer vc = buffers.getBuffer(RenderType.lightning());
        Matrix4f m = pose.last().pose();
        float age = spike.tickCount + partialTick - spike.delay();
        if (age < 0) {
            float k = Mth.clamp(1 + age / spike.delay(), 0, 1);
            ring(vc, m, 0.75, 0.08, 0xFF40B0, 90 + (int) (130 * k));
            ring(vc, m, 0.75 * k, 0.05, 0xFFD0F0, 220);
        } else {
            float up = Mth.clamp(age / 4F, 0, 1);
            float t = up - 1;
            float rise = 1 + 2.7F * t * t * t + 1.7F * t * t; // ease out with overshoot
            float fade = Mth.clamp((EnergySpike.LIFE - age) / 7F, 0, 1);
            double h = 2.8 * rise * (0.3 + 0.7 * fade);
            blade(vc, m, Vec3.ZERO, new Vec3(0, h, 0), 0.34, fade);
            for (int i = 0; i < 4; i++) {
                double a = i * Math.PI / 2 + spike.getId();
                Vec3 base = new Vec3(Math.cos(a) * 0.3, 0, Math.sin(a) * 0.3);
                blade(vc, m, base, base.scale(2.6).add(0, h * (0.4 + 0.1 * (i % 3)), 0), 0.17, fade);
            }
            ring(vc, m, 0.5 + age * 0.09, 0.14, 0xFF80D0, (int) (200 * fade));
        }
        super.render(spike, yaw, partialTick, pose, buffers, light);
    }

    private static void blade(VertexConsumer vc, Matrix4f m, Vec3 from, Vec3 tip, double width, float fade) {
        Glow.beam(vc, m, from, tip, width, 0, 0xE0208C, (int) (190 * fade));
        Glow.beam(vc, m, from, from.lerp(tip, 0.85), width * 0.4, 0, 0xFFE8F8, (int) (240 * fade));
    }

    private static void ring(VertexConsumer vc, Matrix4f m, double r, double width, int rgb, int alpha) {
        for (int i = 0; i < 20; i++) {
            double a = i * Math.PI / 10, b = (i + 1) * Math.PI / 10;
            Vec3 p = new Vec3(Math.cos(a), 0, Math.sin(a)), q = new Vec3(Math.cos(b), 0, Math.sin(b));
            Vec3 up = new Vec3(0, 0.04, 0);
            Glow.quad(vc, m, p.scale(r).add(up), q.scale(r).add(up), q.scale(r - width).add(up), p.scale(r - width).add(up), rgb, alpha);
        }
    }

    @Override
    @SuppressWarnings("deprecation")
    public ResourceLocation getTextureLocation(EnergySpike spike) {
        return TextureAtlas.LOCATION_BLOCKS;
    }
}
