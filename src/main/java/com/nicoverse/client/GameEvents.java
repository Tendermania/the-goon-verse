package com.nicoverse.client;

import com.nicoverse.Nicoverse;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.ViewportEvent;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = Nicoverse.ID, value = Dist.CLIENT)
public final class GameEvents {
    @SubscribeEvent
    public static void tick(TickEvent.ClientTickEvent e) {
        if (e.phase == TickEvent.Phase.END) ClientFx.tick();
    }

    @SubscribeEvent
    public static void camera(ViewportEvent.ComputeCameraAngles e) {
        float s = ClientFx.shakeStrength();
        if (s <= 0) return;
        double t = (System.currentTimeMillis() % 100000) / 18.0;
        e.setYaw(e.getYaw() + (float) Math.sin(t * 1.7) * 1.4F * s);
        e.setPitch(e.getPitch() + (float) Math.sin(t * 2.3) * 1.2F * s);
        e.setRoll(e.getRoll() + (float) Math.sin(t) * 1.8F * s);
    }
}
