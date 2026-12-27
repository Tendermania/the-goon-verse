package com.nicoverse.net;

import com.nicoverse.Nicoverse;
import com.nicoverse.client.ClientFx;
import net.minecraft.nbt.CompoundTag;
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
    public enum Fx { SPLAT_BURGER, SPLAT_PIE, JUMPSCARE, SHAKE, DREAM_FADE, IMPACT }

    public record FxMsg(Fx fx, int ticks) {
        void encode(FriendlyByteBuf buf) {
            buf.writeEnum(fx);
            buf.writeVarInt(ticks);
        }

        static FxMsg decode(FriendlyByteBuf buf) {
            return new FxMsg(buf.readEnum(Fx.class), buf.readVarInt());
        }
    }

    /** Server to client: open or refresh the Geek Squad menu. */
    public record GeekMsg(int entity, CompoundTag state) {
        void encode(FriendlyByteBuf buf) {
            buf.writeVarInt(entity);
            buf.writeNbt(state);
        }

        static GeekMsg decode(FriendlyByteBuf buf) {
            return new GeekMsg(buf.readVarInt(), buf.readNbt());
        }
    }

    /** Client to server: a button on that menu. */
    public record GeekAction(int entity, String action, CompoundTag settings) {
        void encode(FriendlyByteBuf buf) {
            buf.writeVarInt(entity);
            buf.writeUtf(action, 16);
            buf.writeNbt(settings);
        }

        static GeekAction decode(FriendlyByteBuf buf) {
            return new GeekAction(buf.readVarInt(), buf.readUtf(16), buf.readNbt());
        }
    }

    /** Server to everyone who can see them: a player used a weapon's power. */
    public record WeaponMsg(int entity, com.nicoverse.item.WeaponMove move) {
        void encode(FriendlyByteBuf buf) {
            buf.writeVarInt(entity);
            buf.writeEnum(move);
        }

        static WeaponMsg decode(FriendlyByteBuf buf) {
            return new WeaponMsg(buf.readVarInt(), buf.readEnum(com.nicoverse.item.WeaponMove.class));
        }
    }

    public static void weapon(Entity user, com.nicoverse.item.WeaponMove move) {
        CHANNEL.send(PacketDistributor.TRACKING_ENTITY_AND_SELF.with(() -> user), new WeaponMsg(user.getId(), move));
    }

    public static void geek(ServerPlayer player, int entity, CompoundTag state) {
        CHANNEL.send(PacketDistributor.PLAYER.with(() -> player), new GeekMsg(entity, state));
    }

    public static void geekAction(int entity, String action, CompoundTag settings) {
        CHANNEL.sendToServer(new GeekAction(entity, action, settings));
    }

    private static final SimpleChannel CHANNEL = NetworkRegistry.newSimpleChannel(
            Nicoverse.id("main"), () -> "1", "1"::equals, "1"::equals);

    public static void init() {
        CHANNEL.registerMessage(3, WeaponMsg.class, WeaponMsg::encode, WeaponMsg::decode, (msg, ctx) -> {
            ctx.get().enqueueWork(() -> DistExecutor.unsafeRunWhenOn(Dist.CLIENT,
                    () -> () -> com.nicoverse.client.WeaponFx.play(msg.entity(), msg.move())));
            ctx.get().setPacketHandled(true);
        });
        CHANNEL.registerMessage(1, GeekMsg.class, GeekMsg::encode, GeekMsg::decode, (msg, ctx) -> {
            ctx.get().enqueueWork(() -> DistExecutor.unsafeRunWhenOn(Dist.CLIENT,
                    () -> () -> com.nicoverse.client.GeekScreen.show(msg)));
            ctx.get().setPacketHandled(true);
        });
        CHANNEL.registerMessage(2, GeekAction.class, GeekAction::encode, GeekAction::decode, (msg, ctx) -> {
            ctx.get().enqueueWork(() -> {
                ServerPlayer p = ctx.get().getSender();
                if (p != null && msg.settings() != null
                        && p.level().getEntity(msg.entity()) instanceof com.nicoverse.entity.GeekSquad g) {
                    g.menuAction(p, msg.action(), msg.settings());
                }
            });
            ctx.get().setPacketHandled(true);
        });
        CHANNEL.registerMessage(0, FxMsg.class, FxMsg::encode, FxMsg::decode, (msg, ctx) -> {
            ctx.get().enqueueWork(() -> DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> ClientFx.play(msg)));
            ctx.get().setPacketHandled(true);
        });
    }

    public static void fx(ServerPlayer player, Fx fx, int ticks) {
        CHANNEL.send(PacketDistributor.PLAYER.with(() -> player), new FxMsg(fx, ticks));
    }

    /** A screen effect for everyone near something big. */
    public static void fxNear(Entity source, double radius, Fx fx, int ticks) {
        for (var p : source.level().players()) {
            if (p instanceof ServerPlayer sp && sp.distanceTo(source) < radius) fx(sp, fx, ticks);
        }
    }

    /** Shake the camera of everyone near an impact. */
    public static void shake(Entity source, double radius, int ticks) {
        for (var p : source.level().players()) {
            if (p instanceof ServerPlayer sp && sp.distanceTo(source) < radius) fx(sp, Fx.SHAKE, ticks);
        }
    }
}
