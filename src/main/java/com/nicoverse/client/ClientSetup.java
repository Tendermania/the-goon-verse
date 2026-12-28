package com.nicoverse.client;

// Keep the scale values in step with entity sizes in Reg.
import com.nicoverse.entity.GeekSquad;
import com.nicoverse.entity.MurphyQuest;
import com.nicoverse.entity.NightStalker;
import com.nicoverse.Nicoverse;
import com.nicoverse.Reg;
import com.nicoverse.client.model.*;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.renderer.entity.player.PlayerRenderer;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.EntityRenderersEvent;
import net.minecraftforge.client.event.RegisterGuiOverlaysEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = Nicoverse.ID, value = Dist.CLIENT, bus = Mod.EventBusSubscriber.Bus.MOD)
public final class ClientSetup {
    private static ModelLayerLocation layer(String name) {
        return new ModelLayerLocation(Nicoverse.id(name), "main");
    }

    @SubscribeEvent
    public static void layers(EntityRenderersEvent.RegisterLayerDefinitions e) {
        e.registerLayerDefinition(layer("nico_cockroach"), NicoCockroachData::layer);
        e.registerLayerDefinition(layer("claude_burger"), ClaudeBurgerData::layer);
        e.registerLayerDefinition(layer("comedy_professor"), ComedyProfessorData::layer);
        e.registerLayerDefinition(layer("joker"), JokerData::layer);
        e.registerLayerDefinition(layer("golden_king"), GoldenKingData::layer);
        e.registerLayerDefinition(layer("geek_squad"), GeekSquadData::layer);
        e.registerLayerDefinition(layer("night_stalker"), NightStalkerData::layer);
        e.registerLayerDefinition(layer("chill_pup"), ChillPupData::layer);
        e.registerLayerDefinition(layer("bong_walker"), BongWalkerData::layer);
        e.registerLayerDefinition(layer("murphyquest"), MurphyquestData::layer);
        e.registerLayerDefinition(layer("jagg"), JaggData::layer);
        e.registerLayerDefinition(layer("crashout"), CrashoutData::layer);
        e.registerLayerDefinition(layer("fuse_fiend"), com.nicoverse.client.model.FuseFiendData::layer);
        e.registerLayerDefinition(layer("high_roller"), HighRollerData::layer);
        e.registerLayerDefinition(layer("roachling"), RoachlingData::layer);
        e.registerLayerDefinition(layer("jack_black"), JackBlackData::layer);
    }

    @SubscribeEvent
    public static void renderers(EntityRenderersEvent.RegisterRenderers e) {
        e.registerEntityRenderer(Reg.NICO_COCKROACH.get(), c -> new NicoRenderer<>(c, "nico_cockroach", layer("nico_cockroach"),
                NicoCockroachData.ANIMATIONS, NicoCockroachData.GLOW, 1.15F));
        e.registerEntityRenderer(Reg.CLAUDE_BURGER.get(), c -> new NicoRenderer<>(c, "claude_burger", layer("claude_burger"),
                ClaudeBurgerData.ANIMATIONS, ClaudeBurgerData.GLOW, 0.85F));
        e.registerEntityRenderer(Reg.COMEDY_PROFESSOR.get(), c -> new NicoRenderer<>(c, "comedy_professor", layer("comedy_professor"),
                ComedyProfessorData.ANIMATIONS, ComedyProfessorData.GLOW, 1.45F));
        e.registerEntityRenderer(Reg.JOKER.get(), c -> new NicoRenderer<>(c, "joker", layer("joker"),
                JokerData.ANIMATIONS, JokerData.GLOW, 1.0F));
        e.registerEntityRenderer(Reg.GOLDEN_KING.get(), c -> new NicoRenderer<>(c, "golden_king", layer("golden_king"),
                GoldenKingData.ANIMATIONS, GoldenKingData.GLOW, 1.05F));
        e.registerEntityRenderer(Reg.GEEK_SQUAD.get(), c -> new NicoRenderer<GeekSquad>(c, "geek_squad", layer("geek_squad"),
                GeekSquadData.ANIMATIONS, GeekSquadData.GLOW, 1.05F) {
            {
                addLayer(new GogglesArcLayer<>(this, "geek_squad"));
            }
        });
        e.registerEntityRenderer(Reg.NIGHT_STALKER.get(), c -> new NicoRenderer<NightStalker>(c, "night_stalker", layer("night_stalker"),
                NightStalkerData.ANIMATIONS, NightStalkerData.GLOW, 1.15F) {
            {
                addLayer(new GogglesArcLayer<>(this, "night_stalker", -4.05F, true));   // inside the frames
            }
        });
        e.registerEntityRenderer(Reg.CHILL_PUP.get(), c -> new NicoRenderer<>(c, "chill_pup", layer("chill_pup"),
                ChillPupData.ANIMATIONS, ChillPupData.GLOW, 0.95F));
        e.registerEntityRenderer(Reg.BONG_WALKER.get(), c -> new NicoRenderer<>(c, "bong_walker", layer("bong_walker"),
                BongWalkerData.ANIMATIONS, BongWalkerData.GLOW, 1.0F));
        e.registerEntityRenderer(Reg.MURPHYQUEST.get(), c -> new NicoRenderer<MurphyQuest>(c, "murphyquest", layer("murphyquest"),
                MurphyquestData.ANIMATIONS, MurphyquestData.GLOW, 1.35F) {
            {
                addLayer(new GogglesArcLayer<>(this, "murphyquest"));
            }
        });
        e.registerEntityRenderer(Reg.JAGG.get(), c -> new NicoRenderer<>(c, "jagg", layer("jagg"),
                JaggData.ANIMATIONS, JaggData.GLOW, 1.55F));
        e.registerEntityRenderer(Reg.FUSE_FIEND.get(), c -> new NicoRenderer<>(c, "fuse_fiend", layer("fuse_fiend"),
                com.nicoverse.client.model.FuseFiendData.ANIMATIONS, com.nicoverse.client.model.FuseFiendData.GLOW, 1.0F));
        e.registerEntityRenderer(Reg.CRASHOUT.get(), c -> new NicoRenderer<>(c, "crashout", layer("crashout"),
                CrashoutData.ANIMATIONS, CrashoutData.GLOW, 1.05F));
        e.registerEntityRenderer(Reg.HIGH_ROLLER.get(), c -> new NicoRenderer<>(c, "high_roller", layer("high_roller"),
                HighRollerData.ANIMATIONS, HighRollerData.GLOW, 1.0F));
        e.registerEntityRenderer(Reg.ROACHLING.get(), c -> new NicoRenderer<>(c, "roachling", layer("roachling"),
                RoachlingData.ANIMATIONS, RoachlingData.GLOW, 1.0F));
    }

    @SubscribeEvent
    public static void effectRenderers(EntityRenderersEvent.RegisterRenderers e) {
        e.registerEntityRenderer(Reg.JACK_BLACK.get(), c -> new JackBlackRenderer(c, layer("jack_black")));
        e.registerEntityRenderer(Reg.KI_BOLT.get(), KiBoltRenderer::new);
        e.registerEntityRenderer(Reg.ENERGY_SPIKE.get(), EnergySpikeRenderer::new);
    }

    @SubscribeEvent
    public static void armorGlow(EntityRenderersEvent.AddLayers e) {
        for (String skin : e.getSkins()) {
            if (e.getSkin(skin) instanceof PlayerRenderer player) player.addLayer(new ArmorGlowLayer<>(player));
        }
    }

    @SubscribeEvent
    public static void overlays(RegisterGuiOverlaysEvent e) {
        e.registerAboveAll("fx", (gui, graphics, partialTick, w, h) -> ClientFx.render(graphics, w, h));
    }
}
