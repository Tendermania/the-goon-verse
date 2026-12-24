package com.nicoverse.net;

import com.nicoverse.Nicoverse;
import com.nicoverse.client.ClientFx;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.network.NetworkRegistry;
import net.minecraftforge.network.PacketDistributor;
import net.minecraftforge.network.simple.SimpleChannel;

/** One server-to-client packet drives every screen effect. */
public final class Net {
    public enum Fx { SPLAT_BURGER, SPLAT_PIE, JUMPSCARE, SHAKE, DREAM_FADE }

    public record FxMsg(Fx fx, int ticks) {
        void encode(FriendlyByteBuf buf) {
            buf.writeEnum(fx);
            buf.writeVarInt(ticks);
        }

        static FxMsg decode(FriendlyByteBuf buf) {
            return new FxMsg(buf.readEnum(Fx.class), buf.readVarInt());
        }
    }

    private static final SimpleChannel CHANNEL = NetworkRegistry.newSimpleChannel(
            Nicoverse.id("main"), () -> "1", "1"::equals, "1"::equals);

    public static void init() {
        CHANNEL.registerMessage(0, FxMsg.class, FxMsg::encode, FxMsg::decode, (msg, ctx) -> {
            ctx.get().enqueueWork(() -> DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ClientFx.play(msg)));
            ctx.get().setPacketHandled(true);
        });
    }

    public static void fx(ServerPlayer player, Fx fx, int ticks) {
        CHANNEL.send(PacketDistributor.PLAYER.with(() -> player), new FxMsg(fx, ticks));
    }

    /** Shake the camera of everyone near an impact. */
    public static void shake(Entity source, double radius, int ticks) {
        for (var p : source.level().players()) {
            if (p instanceof ServerPlayer sp && sp.distanceTo(source) < radius) fx(sp, Fx.SHAKE, ticks);
        }
    }
}
