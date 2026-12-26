package com.nicoverse.client;

import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.world.phys.Vec3;
import org.joml.Matrix4f;

/** Untextured additive shapes: everything "made of energy" is drawn with these. */
final class Glow {
    private Glow() {
    }

    private static void v(VertexConsumer vc, Matrix4f m, Vec3 p, int rgb, int a) {
        vc.vertex(m, (float) p.x, (float) p.y, (float) p.z).color(rgb >> 16 & 255, rgb >> 8 & 255, rgb & 255, a).endVertex();
    }

    /** Visible from both sides. */
    static void quad(VertexConsumer vc, Matrix4f m, Vec3 a, Vec3 b, Vec3 c, Vec3 d, int rgb, int alpha) {
        v(vc, m, a, rgb, alpha);
        v(vc, m, b, rgb, alpha);
        v(vc, m, c, rgb, alpha);
        v(vc, m, d, rgb, alpha);
        v(vc, m, d, rgb, alpha);
        v(vc, m, c, rgb, alpha);
        v(vc, m, b, rgb, alpha);
        v(vc, m, a, rgb, alpha);
    }

    /** Two crossed ribbons, tapering from width w0 to w1. */
    static void beam(VertexConsumer vc, Matrix4f m, Vec3 a, Vec3 b, double w0, double w1, int rgb, int alpha) {
        Vec3 dir = b.subtract(a).normalize();
        Vec3 u = dir.cross(Math.abs(dir.y) > 0.9 ? new Vec3(1, 0, 0) : new Vec3(0, 1, 0)).normalize();
        Vec3 v = dir.cross(u).normalize();
        for (Vec3 s : new Vec3[]{u, v}) {
            quad(vc, m, a.add(s.scale(w0)), b.add(s.scale(w1)), b.subtract(s.scale(w1)), a.subtract(s.scale(w0)), rgb, alpha);
        }
    }

    /** A spinning eight-faced gem of light. */
    static void gem(VertexConsumer vc, Matrix4f m, Vec3 c, double r, double spin, int rgb, int alpha) {
        Vec3[] ring = new Vec3[4];
        for (int i = 0; i < 4; i++) {
            double a = spin + i * Math.PI / 2;
            ring[i] = c.add(Math.cos(a) * r, 0, Math.sin(a) * r);
        }
        Vec3 top = c.add(0, r, 0), bottom = c.add(0, -r, 0);
        for (int i = 0; i < 4; i++) {
            Vec3 p = ring[i], q = ring[(i + 1) % 4];
            quad(vc, m, top, p, q, top, rgb, alpha);
            quad(vc, m, bottom, q, p, bottom, rgb, alpha);
        }
    }

    /** White-hot heart inside two soft shells. */
    static void orb(VertexConsumer vc, Matrix4f m, Vec3 c, double r, double spin, int rgb) {
        gem(vc, m, c, r * 0.55, spin * 2, 0xFFFFFF, 230);
        gem(vc, m, c, r, -spin, rgb, 150);
        gem(vc, m, c, r * 1.6, spin * 0.6, rgb, 55);
    }
}
