package com.nicoverse.client;

import com.nicoverse.Reg;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import com.mojang.math.Axis;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.nicoverse.client.model.JackBlackData;
import com.nicoverse.entity.JackBlack;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.layers.RenderLayer;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix4f;

/** The shared mob renderer, plus the energy scythe, aura, gathering orbs and ki beam. */
public class JackBlackRenderer extends NicoRenderer<JackBlack> {
    private static final float SCALE = 1.3F;

    public JackBlackRenderer(EntityRendererProvider.Context ctx, ModelLayerLocation layer) {
        super(ctx, "jack_black", layer, JackBlackData.ANIMATIONS, JackBlackData.GLOW, SCALE);
        addLayer(new RenderLayer<JackBlack, NicoModel<JackBlack>>(this) {
            @Override
            public void render(PoseStack pose, MultiBufferSource buffers, int light, JackBlack boss, float limbSwing,
                               float amount, float partialTick, float age, float yaw, float pitch) {
                if (boss.deathTime > 0) return;
                VertexConsumer vc = buffers.getBuffer(RenderType.lightning());
                energy(pose, vc, boss, age);
                ModelPart hand = getParentModel().root();
                pose.pushPose();
                for (String part : new String[]{"root", "body", "right_arm", "right_forearm"}) {
                    hand = hand.getChild(part);
                    hand.translateAndRotate(pose);
                }
                scythe(pose, buffers, light, boss);
                pose.popPose();
            }
        });
    }

    /** The very scythe he drops, only bigger: the item's own model laid along his forearm. */
    private static void scythe(PoseStack pose, MultiBufferSource buffers, int light, JackBlack boss) {
        if (SCYTHE == null) SCYTHE = new ItemStack(Reg.ENERGY_SCYTHE.get());
        float size = boss.powered() ? 1.55F : 1.3F;
        pose.translate(0, 0.47, 0); // the fist
        pose.mulPose(Axis.XP.rotationDegrees(-90)); // staff pointing ahead
        pose.mulPose(Axis.YP.rotationDegrees(90)); // blade sweeping down and back
        pose.scale(size, size, size);
        pose.translate(0, 0.25, 0); // held a quarter block below the model's middle
        Minecraft.getInstance().getItemRenderer().renderStatic(SCYTHE, ItemDisplayContext.NONE, light,
                OverlayTexture.NO_OVERLAY, pose, buffers, boss.level(), boss.getId());
    }

    private static ItemStack SCYTHE;

    @Override
    public boolean shouldRender(JackBlack boss, net.minecraft.client.renderer.culling.Frustum frustum, double x, double y, double z) {
        return boss.riftAge() > 0 || super.shouldRender(boss, frustum, x, y, z);
    }

    /** The tear in time: a jagged slit that rips open, seethes, then zips shut. */
    private void rift(JackBlack boss, float partialTick, PoseStack pose, MultiBufferSource buffers) {
        float age = boss.riftAge() + partialTick;
        float open = Math.min(1, age / 12.0F) * Math.min(1, Math.max(0, JackBlack.RIFT_LIFE - age) / 22.0F);
        float tall = Math.min(1, age / 6.0F);
        Vec3 at = new Vec3(boss.rift()).subtract(boss.getPosition(partialTick));
        pose.pushPose();
        pose.translate(at.x, at.y + 2.0, at.z);
        pose.mulPose(Axis.YP.rotationDegrees(-entityRenderDispatcher.camera.getYRot()));
        Matrix4f m = pose.last().pose();
        int frame = (int) (age / 2);
        slit(buffers.getBuffer(RenderType.debugQuads()), m, frame, tall, 0.95 * open, 0x12001F, 235, 0.02);
        VertexConsumer vc = buffers.getBuffer(RenderType.lightning());
        slit(vc, m, frame, tall, 1.55 * open, 0x5A10A0, 70, 0.0);
        slit(vc, m, frame, tall, 1.2 * open, 0xA030F0, 110, -0.01);
        for (int i = 0; i < 9; i++) { // cracks splitting off into the air around it
            int seed = i * 37 + frame / 3 * 11;
            double y = ((seed % 17) / 17.0 - 0.5) * 3.2 * tall, side = i % 2 == 0 ? 1 : -1;
            double x = side * (0.7 + (seed % 7) * 0.09) * open;
            Vec3 a = new Vec3(x * 0.6, y, 0), b = new Vec3(x, y + ((seed % 5) - 2) * 0.16, 0);
            Glow.beam(vc, m, a, b, 0.045 * open, 0.02 * open, 0xD070FF, 210);
            Glow.beam(vc, m, b, b.add(side * 0.35 * open, ((seed % 3) - 1) * 0.3, 0), 0.02 * open, 0.004, 0xF0D0FF, 170);
        }
        pose.popPose();
    }

    private static void slit(VertexConsumer vc, Matrix4f m, int frame, double tall, double width, int rgb, int alpha, double z) {
        final int n = 22;
        double[] left = new double[n + 1], right = new double[n + 1], y = new double[n + 1];
        for (int i = 0; i <= n; i++) {
            double t = i / (double) n, lens = Math.pow(Math.sin(Math.PI * t), 0.7) * width * 0.62;
            y[i] = (t - 0.5) * 4.0 * tall;
            left[i] = -lens * (0.7 + ((i * 29 + frame * 13) % 10) / 16.0);
            right[i] = lens * (0.7 + ((i * 17 + frame * 7) % 10) / 16.0);
        }
        for (int i = 0; i < n; i++) {
            Glow.quad(vc, m, new Vec3(left[i], y[i], z), new Vec3(right[i], y[i], z), new Vec3(right[i + 1], y[i + 1], z),
                    new Vec3(left[i + 1], y[i + 1], z), rgb, alpha);
        }
    }

    /** He banks into his flight around the hips. */
    @Override
    protected void setupRotations(JackBlack boss, PoseStack pose, float age, float yaw, float partialTick) {
        super.setupRotations(boss, pose, age, yaw, partialTick);
        float hips = 0.9F * SCALE;
        pose.translate(0, hips, 0);
        pose.mulPose(Axis.XP.rotationDegrees(-boss.lean(partialTick)));
        pose.mulPose(Axis.ZP.rotationDegrees(-boss.roll(partialTick)));
        pose.translate(0, -hips, 0);
    }

    @Override
    public void render(JackBlack boss, float yaw, float partialTick, PoseStack pose, MultiBufferSource buffers, int light) {
        super.render(boss, yaw, partialTick, pose, buffers, light);
        if (boss.riftAge() > 0) rift(boss, partialTick, pose, buffers);
        if (boss.deathTime > 0 || boss.isInvisible() || boss.echo()) return;
        aura(boss, boss.tickCount + partialTick, partialTick, pose, buffers.getBuffer(RenderType.lightning()));
    }

    /**
     * A pixel-art flame shell: an upright sheet of square texels that always faces the camera, with jagged
     * teeth crawling up its edges.  It sits just behind him, so it frames him without washing him out.
     */
    private void aura(JackBlack boss, float age, float partialTick, PoseStack pose, VertexConsumer vc) {
        boolean powered = boss.powered();
        double power = powered ? 1.0 : 0.55;
        double size = powered ? 1.0 : 0.82;
        if (boss.actionName().equals("powerup")) { // it gutters small while he braces, then erupts
            int t = boss.actionTicks();
            if (t < 20) {
                size = 0.55 + t * 0.012 + (t % 4 < 2 ? 0.08 : 0);
                power = 0.4 + t * 0.02;
            } else {
                size = 1.0 + Math.max(0, 34 - t) * 0.045;
                power = 1.25;
            }
        }
        final double cell = 0.13;
        int rows = (int) (5.4 * size / cell), cols = (int) (1.55 * size / cell) + 3;
        int frame = (int) (age / 1.6F); // stepped, like sprite frames
        pose.pushPose();
        float view = entityRenderDispatcher.camera.getYRot();
        pose.mulPose(Axis.YP.rotationDegrees(-view));
        pose.translate(0, -0.15, 0.55); // away from the camera
        pose.mulPose(Axis.ZP.rotationDegrees(boss.roll(partialTick) * 0.5F));
        Matrix4f m = pose.last().pose();
        for (int row = 0; row < rows; row++) {
            double h = row / (double) rows;
            double profile = h < 0.28 ? 0.62 + h * 1.36 : Math.pow((1 - h) / 0.72, 0.75);
            for (int side = -1; side <= 1; side += 2) {
                double tooth = (h * 8.5 - frame * 0.23 + side * 0.31) % 1.0;
                if (tooth < 0) tooth += 1;
                double flicker = ((row * 31 + frame * 17 + side * 7) & 7) / 7.0 * 0.09;
                double half = 1.45 * size * profile * (0.86 + tooth * 0.3 + flicker);
                int reach = (int) Math.round(half / cell);
                for (int col = 0; col < Math.min(reach, cols); col++) {
                    double d = (col + 0.5) / reach;
                    int rgb = d > 0.8 ? 0xFF1F9C : d > 0.6 ? 0xFF5CC0 : d > 0.36 ? 0xFF9AD8 : 0xFFE0F4;
                    int alpha = (int) ((d > 0.8 ? 190 : d > 0.6 ? 105 : d > 0.36 ? 52 : 34) * power * (1 - h * 0.35));
                    pixel(vc, m, side * col * cell + (side < 0 ? -cell : 0), row * cell, cell, rgb, Math.min(255, alpha));
                }
            }
        }
        for (int i = 0; i < (powered ? 26 : 12); i++) { // loose pixels torn off the top
            double phase = (frame * 0.06 + i * 0.618) % 1.0;
            double x = Math.sin(i * 12.9) * 1.7 * size * (1 - phase * 0.5);
            double s = cell * (i % 3 == 0 ? 2 : 1);
            pixel(vc, m, Math.floor(x / cell) * cell, Math.floor(phase * 5.8 * size / cell) * cell, s,
                    i % 4 == 0 ? 0xFFFFFF : 0xFF48B0, (int) (220 * (1 - phase) * power));
        }
        pose.popPose();
        // the light it throws on the ground, in square steps
        Matrix4f floor = pose.last().pose();
        int radius = (int) (10 * size);
        for (int x = -radius; x < radius; x++) {
            for (int z = -radius; z < radius; z++) {
                double d = Math.sqrt((x + 0.5) * (x + 0.5) + (z + 0.5) * (z + 0.5)) / radius;
                if (d >= 1 || !boss.onGround()) continue;
                double s = 0.25;
                Glow.quad(vc, floor, new Vec3(x * s, 0.02, z * s), new Vec3((x + 1) * s, 0.02, z * s),
                        new Vec3((x + 1) * s, 0.02, (z + 1) * s), new Vec3(x * s, 0.02, (z + 1) * s), 0xFF38A8,
                        (int) ((1 - d) * 34 * power));
            }
        }
    }

    private static void pixel(VertexConsumer vc, Matrix4f m, double x, double y, double s, int rgb, int alpha) {
        Glow.quad(vc, m, new Vec3(x, y, 0), new Vec3(x + s, y, 0), new Vec3(x + s, y + s, 0), new Vec3(x, y + s, 0), rgb, alpha);
    }

    /** Model space: the floor is at y = 1.5 and up is -y. */
    private static void energy(PoseStack pose, VertexConsumer vc, JackBlack boss, float age) {
        Matrix4f m = pose.last().pose();
        int charge = boss.charge();
        boolean powered = boss.powered();
        int t = boss.actionTicks();
        double spin = age * 0.4;
        if (charge == 2 && t < 34) {
            double k = t / 34.0;
            Vec3 at = new Vec3(-0.45, 0.65, -0.1);
            Glow.orb(vc, m, at, 0.08 + k * 0.3, spin, 0xB050FF);
            for (int i = 0; i < 7; i++) {
                double a = i * 0.9 + age * 0.2, far = 1.2 * (1 - (age * 0.06 + i * 0.14) % 1.0);
                Vec3 off = new Vec3(Math.cos(a), Math.sin(a * 2.1), Math.sin(a)).scale(far);
                Glow.beam(vc, m, at.add(off), at.add(off.scale(0.5)), 0.03, 0.005, 0xE0B0FF, 200);
            }
        }
        if (charge == 3 && t < 37) {
            Glow.orb(vc, m, new Vec3(0, -1.25, 0), 0.15 + Math.min(1, t / 34.0) * 0.75, spin, 0xFF40B0);
        }
    }

    /** The ki beam pours from his joined palms. */
    @Override
    protected void drawBeam(JackBlack boss, float partialTick, PoseStack pose, MultiBufferSource buffers) {
        Vec3 base = boss.getPosition(partialTick);
        Vec3 aim = new Vec3(boss.aim()).subtract(base);
        Vec3 forward = Vec3.directionFromRotation(0, boss.yBodyRot);
        Vec3 from = new Vec3(0, 1.55, 0).add(forward.scale(1.0));
        double age = boss.tickCount + partialTick;
        double pulse = 1 + Math.sin(age * 1.7) * 0.15;
        VertexConsumer vc = buffers.getBuffer(RenderType.lightning());
        Matrix4f m = pose.last().pose();
        Glow.beam(vc, m, from, aim, 0.16 * pulse, 0.22 * pulse, 0xFFFFFF, 240);
        Glow.beam(vc, m, from, aim, 0.34 * pulse, 0.5 * pulse, 0xC060FF, 130);
        Glow.beam(vc, m, from, aim, 0.6 * pulse, 0.85 * pulse, 0xFF40B0, 55);
        Glow.orb(vc, m, from, 0.42 * pulse, age * 0.5, 0xC060FF);
        Glow.orb(vc, m, aim, 0.7 * pulse, -age * 0.4, 0xFF40B0);
        Vec3 dir = aim.subtract(from);
        Vec3 u = dir.cross(new Vec3(0, 1, 0)).normalize(), v = u.cross(dir).normalize();
        Vec3 last = null;
        for (int i = 0; i <= 40; i++) { // a helix winding down the beam
            double s = i / 40.0, a = s * dir.length() * 2.2 - age * 0.9;
            Vec3 p = from.add(dir.scale(s)).add(u.scale(Math.cos(a) * 0.55)).add(v.scale(Math.sin(a) * 0.55));
            if (last != null) Glow.beam(vc, m, last, p, 0.04, 0.04, 0xFFC0F0, 170);
            last = p;
        }
    }
}
