package com.nicoverse.event;

import com.nicoverse.Nicoverse;
import com.nicoverse.Reg;
import com.nicoverse.entity.*;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.SpawnPlacements;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraftforge.event.entity.EntityAttributeCreationEvent;
import net.minecraftforge.event.entity.SpawnPlacementRegisterEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = Nicoverse.ID, bus = Mod.EventBusSubscriber.Bus.MOD)
public final class ModBusEvents {
    @SubscribeEvent
    public static void attributes(EntityAttributeCreationEvent e) {
        e.put(Reg.NICO_COCKROACH.get(), NicoCockroach.attributes().build());
        e.put(Reg.CLAUDE_BURGER.get(), ClaudeBurger.attributes().build());
        e.put(Reg.COMEDY_PROFESSOR.get(), ComedyProfessor.attributes().build());
        e.put(Reg.JOKER.get(), Joker.attributes().build());
        e.put(Reg.GOLDEN_KING.get(), Trader.attributes().build());
        e.put(Reg.GEEK_SQUAD.get(), GeekSquad.attributes().build());
        e.put(Reg.NIGHT_STALKER.get(), NightStalker.attributes().build());
        e.put(Reg.CHILL_PUP.get(), Critter.attributes().build());
        e.put(Reg.BONG_WALKER.get(), Critter.attributes().build());
        e.put(Reg.MURPHYQUEST.get(), MurphyQuest.attributes().build());
        e.put(Reg.JAGG.get(), Jagg.attributes().build());
        e.put(Reg.CRASHOUT.get(), Crashout.attributes().build());
        e.put(Reg.FUSE_FIEND.get(), com.nicoverse.entity.FuseFiend.attributes().build());
        e.put(Reg.HIGH_ROLLER.get(), Trader.attributes().build());
        e.put(Reg.ROACHLING.get(), NicoRoach.attributes().build());
        e.put(Reg.JACK_BLACK.get(), JackBlack.attributes().build());
    }

    @SubscribeEvent
    public static void spawnRules(SpawnPlacementRegisterEvent e) {
        wild(e, Reg.CLAUDE_BURGER.get()); // about in daylight too, just peaceful then
        wild(e, Reg.ROACHLING.get());
        wild(e, Reg.JOKER.get());
        hostile(e, Reg.CRASHOUT.get());
        hostile(e, Reg.FUSE_FIEND.get());
        for (EntityType<Critter> t : java.util.List.of(Reg.CHILL_PUP.get(), Reg.BONG_WALKER.get())) {
            e.register(t, SpawnPlacements.Type.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                    Mob::checkMobSpawnRules, SpawnPlacementRegisterEvent.Operation.REPLACE);
        }
    }

    private static <T extends Monster> void wild(SpawnPlacementRegisterEvent e, EntityType<T> type) {
        e.register(type, SpawnPlacements.Type.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                Mob::checkMobSpawnRules, SpawnPlacementRegisterEvent.Operation.REPLACE);
    }

    private static <T extends Monster> void hostile(SpawnPlacementRegisterEvent e, EntityType<T> type) {
        e.register(type, SpawnPlacements.Type.ON_GROUND, Heightmap.Types.MOTION_BLOCKING_NO_LEAVES,
                Monster::checkMonsterSpawnRules, SpawnPlacementRegisterEvent.Operation.REPLACE);
    }
}
