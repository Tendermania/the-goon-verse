package com.nicoverse.client;

import com.mojang.math.Axis;
import com.nicoverse.Nicoverse;
import com.nicoverse.net.Net;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;

/** Client-side timers for the screen effects. */
public final class ClientFx {
    private static final ResourceLocation JUMPSCARE = Nicoverse.id("textures/gui/jumpscare.png");
    private static final ResourceLocation BURGER = Nicoverse.id("textures/gui/splat_burger.png");
    private static final ResourceLocation PIE = Nicoverse.id("textures/gui/splat_pie.png");

    private static int splat, splatMax, scare, shake, fade, fadeMax, impact;
    private static ResourceLocation splatTexture = BURGER;

    private ClientFx() {
    }

    public static void play(Net.FxMsg msg) {
        switch (msg.fx()) {
            case SPLAT_BURGER, SPLAT_PIE -> {
                splat = splatMax = msg.ticks();
                splatTexture = msg.fx() == Net.Fx.SPLAT_PIE ? PIE : BURGER;
            }
            case JUMPSCARE -> {
                scare = msg.ticks();
                shake = msg.ticks();
            }
            case SHAKE -> shake = Math.max(shake, msg.ticks());
            case DREAM_FADE -> fade = fadeMax = msg.ticks();
            case IMPACT -> impact = msg.ticks();
        }
    }

    static void tick() {
        if (splat > 0) splat--;
        if (scare > 0) scare--;
        if (shake > 0) shake--;
        if (fade > 0) fade--;
        if (impact > 0) impact--;
    }

    static float shakeStrength() {
        return Math.min(1.0F, shake / 10.0F);
    }

    /** The anime hit frame: white with black speed lines, one inverted beat, then a fading flash. */
    private static void impactFrame(GuiGraphics g, int w, int h) {
        if (impact <= 3) {
            g.fill(0, 0, w, h, (impact * 55) << 24 | 0xFFC8EC);
            return;
        }
        boolean inverted = impact <= 5;
        g.fill(0, 0, w, h, inverted ? 0xD0140818 : 0xD8FFF0FA);
        RandomSource r = RandomSource.create(impact * 977L);
        int reach = w + h;
        for (int i = 0; i < 70; i++) {
            g.pose().pushPose();
            g.pose().translate(w / 2.0F, h / 2.0F, 0);
            g.pose().mulPose(Axis.ZP.rotationDegrees(r.nextFloat() * 360));
            int from = h / 5 + r.nextInt(h / 3 + 1), thick = 1 + r.nextInt(4);
            g.fill(from, -thick / 2, reach, -thick / 2 + thick, inverted ? 0xFFFFD0EE : 0xFF100610);
            g.pose().popPose();
        }
    }

    static void render(GuiGraphics g, int w, int h) {
        if (splat > 0) {
            g.setColor(1, 1, 1, Math.min(1.0F, splat / (splatMax * 0.5F)));
            g.blit(splatTexture, 0, 0, w, h, 0, 0, 256, 256, 256, 256);
            g.setColor(1, 1, 1, 1);
        }
        if (impact > 0) impactFrame(g, w, h);
        if (fade > 0) {
            int a = (int) (255 * Math.min(1.0F, fade / (fadeMax * 0.6F)));
            g.fill(0, 0, w, h, a << 24 | 0xF4F4F8);
        }
        if (scare > 0) {
            RandomSource r = RandomSource.create(scare * 31L);
            g.fill(0, 0, w, h, 0xFF000000);
            int size = (int) (h * (1.1F + r.nextFloat() * 0.25F));
            g.blit(JUMPSCARE, (w - size) / 2 + r.nextInt(17) - 8, (h - size) / 2 + r.nextInt(17) - 8, size, size,
                    0, 0, 256, 256, 256, 256);
        }
    }
}
