package com.nicoverse.client;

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
                scythe(vc, pose.last().pose(), age, boss.powered());
                pose.popPose();
            }
        });
    }

    /** In the forearm's space: y runs down the arm, -z is forward.  Pure light: no solid part anywhere. */
    private static void scythe(VertexConsumer vc, Matrix4f m, float age, boolean powered) {
        double pulse = 1 + Math.sin(age * 0.7) * 0.1;
        double size = powered ? 1.25 : 1.0;
        Vec3 hand = new Vec3(0, 0.47, 0);
        Vec3 butt = hand.add(0, 0, 0.95), head = hand.add(0, 0, -1.8);
        Glow.beam(vc, m, butt, head, 0.026, 0.032, 0xF8E8FF, 250);
        Glow.beam(vc, m, butt, head, 0.055 * pulse, 0.066 * pulse, 0xC860FF, 170);
        Glow.beam(vc, m, butt, head, 0.11 * pulse, 0.13 * pulse, 0x9020E0, 60);
        for (double at : new double[]{0.04, 0.4, 0.86}) { // pointed collars along the staff
            Vec3 c = butt.lerp(head, at);
            Glow.gem(vc, m, c, 0.075, 0, 0xE49AFF, 230);
        }
        Glow.beam(vc, m, butt, butt.add(0, 0, 0.28), 0.045, 0.002, 0xF8E8FF, 240);
        Glow.beam(vc, m, head, head.add(0, -0.22 * size, -0.34 * size), 0.075, 0.004, 0xE49AFF, 230); // the horn
        Vec3 lastOuter = null, lastInner = null;
        int steps = 28;
        for (int i = 0; i <= steps; i++) {
            double t = i / (double) steps;
            Vec3 outer = head.add(crescent(t, -0.14, 0.02, 0.15, -0.95, 1.45, -0.95, 2.1, 0.75).scale(size));
            Vec3 inner = head.add(crescent(t, 0.34, 0.08, 0.5, -0.35, 1.3, -0.3, 2.1, 0.75).scale(size));
            if (lastOuter != null) {
                Vec3 a = lastOuter.lerp(lastInner, 0.25), b = outer.lerp(inner, 0.25);
                Vec3 c = lastOuter.lerp(lastInner, 0.75), d = outer.lerp(inner, 0.75);
                Glow.quad(vc, m, lastOuter, outer, b, a, 0xE49AFF, 235);
                int body = (i + (int) (age / 2)) % 4 == 0 ? 0xC860FF : 0xA838EC; // the light crawls inside it
                Glow.quad(vc, m, a, b, d, c, body, 190);
                Glow.quad(vc, m, c, d, inner, lastInner, 0xE49AFF, 235);
                Glow.beam(vc, m, lastOuter, outer, 0.028, 0.028, 0xFFFFFF, 250);
                Glow.beam(vc, m, lastInner, inner, 0.028, 0.028, 0xFFFFFF, 250);
                Glow.beam(vc, m, lastOuter, outer, 0.1 * pulse, 0.1 * pulse, 0xB040FF, 65);
                // torn crimson flame licking off the back of the blade
                Vec3 away = outer.subtract(inner).normalize();
                double reach = (0.14 + 0.2 * Math.abs(Math.sin(i * 2.4 + age * 0.35))) * size * Math.sin(Math.PI * Math.min(1, t * 1.15));
                Vec3 tip = lastOuter.lerp(outer, 0.5).add(away.scale(reach)).add(0, -reach * 0.3, reach * 0.4);
                Glow.quad(vc, m, lastOuter, outer, tip, tip, 0xC0103C, 150);
            }
            lastOuter = outer;
            lastInner = inner;
        }
    }

    /** A cubic curve in the plane the blade lies in: y down the arm, z back toward the hand. */
    private static Vec3 crescent(double t, double y0, double z0, double y1, double z1, double y2, double z2, double y3, double z3) {
        double u = 1 - t, a = u * u * u, b = 3 * u * u * t, c = 3 * u * t * t, d = t * t * t;
        return new Vec3(0, a * y0 + b * y1 + c * y2 + d * y3, a * z0 + b * z1 + c * z2 + d * z3);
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
        if (boss.deathTime > 0 || boss.isInvisible()) return;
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
