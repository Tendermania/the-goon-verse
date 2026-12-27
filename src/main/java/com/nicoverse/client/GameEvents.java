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
        if (e.phase == TickEvent.Phase.END) {
            ClientFx.tick();
            WeaponFx.tick();
        }
    }

    /** Add the weapon move to the main hand, and take it back off before the other hand is drawn. */
    @SubscribeEvent
    public static void hand(net.minecraftforge.client.event.RenderHandEvent e) {
        var player = net.minecraft.client.Minecraft.getInstance().player;
        if (player == null) return;
        var pose = e.getPoseStack();
        if (e.getHand() == net.minecraft.world.InteractionHand.MAIN_HAND) {
            mainHand.identity();
            var before = new org.joml.Matrix4f(pose.last().pose());
            var beforeNormal = new org.joml.Matrix3f(pose.last().normal());
            WeaponFx.firstPerson(pose, player, e.getPartialTick());
            mainHand.set(before.invert().mul(pose.last().pose()));
            mainNormal.set(beforeNormal.invert().mul(pose.last().normal()));
        } else {
            pose.last().pose().mul(new org.joml.Matrix4f(mainHand).invert());
            pose.last().normal().mul(new org.joml.Matrix3f(mainNormal).invert());
            mainHand.identity();
            mainNormal.identity();
        }
    }

    private static final org.joml.Matrix4f mainHand = new org.joml.Matrix4f();
    private static final org.joml.Matrix3f mainNormal = new org.joml.Matrix3f();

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
