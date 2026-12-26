package com.nicoverse.client;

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

    /** In the forearm's space: y runs down the arm, -z is forward. */
    private static void scythe(VertexConsumer vc, Matrix4f m, float age, boolean powered) {
        double pulse = 1 + Math.sin(age * 0.7) * 0.12;
        Vec3 hand = new Vec3(0, 0.47, 0);
        Vec3 butt = hand.add(0, 0, 0.8), head = hand.add(0, 0, -1.7);
        Glow.beam(vc, m, butt, head, 0.035, 0.035, 0xFFE8F8, 240);
        Glow.beam(vc, m, butt, head, 0.085 * pulse, 0.085 * pulse, 0xFF38A8, 130);
        Glow.gem(vc, m, head, 0.17 * pulse, age * 0.3, 0xFF60C0, 220);
        Glow.gem(vc, m, butt, 0.09 * pulse, -age * 0.3, 0xFF60C0, 220);
        double size = powered ? 1.3 : 1.0;
        Vec3 lastOuter = null, lastInner = null;
        int steps = 12;
        for (int i = 0; i <= steps; i++) {
            double t = i / (double) steps;
            // sweeps out from the head and hooks back toward the hand
            Vec3 outer = head.add(0, t * 1.35 * size, (t * t * 0.95 - Math.sin(t * Math.PI) * 0.12) * size);
            double width = 0.46 * (1 - t) * size + 0.01;
            Vec3 inner = outer.add(0, -width * 0.25, width);
            if (lastOuter != null) {
                Glow.quad(vc, m, lastOuter, outer, inner, lastInner, 0xFF30A8, 180);
                Glow.beam(vc, m, lastOuter, outer, 0.045, 0.045, 0xFFFFFF, 230);
                Glow.beam(vc, m, lastOuter, outer, 0.12 * pulse, 0.12 * pulse, 0xFF50B8, 70);
            }
            lastOuter = outer;
            lastInner = inner;
        }
    }

    /** The burning aura: two rings of tongues that lick upward and sway, hot pink with pale cores. */
    private static void flames(VertexConsumer vc, Matrix4f m, float age, double power) {
        for (int ring = 0; ring < 2; ring++) {
            int count = ring == 0 ? 14 : 10;
            for (int i = 0; i < count; i++) {
                double a = i * Math.PI * 2 / count + ring * 0.3 + age * 0.015;
                double r = (ring == 0 ? 0.72 : 0.5) * (0.8 + power * 0.25);
                double height = (ring == 0 ? 1.7 : 2.6) * (0.5 + power * 0.6)
                        * (0.8 + 0.2 * Math.sin(age * 0.31 + i * 2.7 + ring));
                Vec3 side = new Vec3(-Math.sin(a), 0, Math.cos(a)).scale(0.2 * (0.6 + power * 0.5));
                Vec3 last = new Vec3(Math.cos(a) * r, 1.5, Math.sin(a) * r);
                Vec3 lastSide = side;
                for (int s = 1; s <= 6; s++) {
                    double k = s / 6.0;
                    double sway = Math.sin(age * 0.42 - k * 5 + i * 1.9) * 0.16 * k;
                    double pull = r * (1 - k * 0.45) + Math.sin(k * Math.PI) * 0.18;
                    Vec3 next = new Vec3(Math.cos(a) * pull - Math.sin(a) * sway, 1.5 - k * height,
                            Math.sin(a) * pull + Math.cos(a) * sway);
                    Vec3 nextSide = side.scale(1 - k);
                    int alpha = (int) ((ring == 0 ? 75 : 50) * (1 - k * 0.7) * (0.6 + power * 0.4));
                    Glow.quad(vc, m, last.add(lastSide), next.add(nextSide), next.subtract(nextSide), last.subtract(lastSide),
                            0xFF2FA8, alpha);
                    Glow.beam(vc, m, last, next, 0.025 * (1 - k), 0.02 * (1 - k), 0xFFC8EC, alpha + 40);
                    last = next;
                    lastSide = nextSide;
                }
            }
        }
    }

    /** Model space: the floor is at y = 1.5 and up is -y. */
    private static void energy(PoseStack pose, VertexConsumer vc, JackBlack boss, float age) {
        Matrix4f m = pose.last().pose();
        int charge = boss.charge();
        boolean powered = boss.powered();
        flames(vc, m, age, powered ? 1.0 : 0.55);
        if (powered || charge != 0) {
            int rgb = powered ? 0xFF48B0 : 0x9048E0;
            for (int i = 0; i < 16; i++) {
                double phase = (age * 0.09 + i * 0.37) % 1.0;
                double a = i * 2.4 + age * 0.04;
                double r = 0.55 + (i % 3) * 0.12 - phase * 0.2;
                Vec3 base = new Vec3(Math.cos(a) * r, 1.5 - phase * 1.7, Math.sin(a) * r);
                Vec3 tip = base.add(0, -0.55 - (i % 4) * 0.15, 0);
                Glow.beam(vc, m, base, tip, 0.09 * (1 - phase), 0, rgb, (int) (150 * (1 - phase)));
            }
        }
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
