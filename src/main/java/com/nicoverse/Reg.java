package com.nicoverse;

import com.mojang.serialization.Codec;
import com.nicoverse.entity.*;
import com.nicoverse.item.*;
import com.nicoverse.world.*;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.valueproviders.UniformInt;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.food.FoodProperties;
import net.minecraft.world.item.*;
import net.minecraft.world.level.biome.BiomeSource;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.structure.StructureType;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceType;
import net.minecraft.world.level.material.MapColor;
import net.minecraftforge.common.ForgeSpawnEggItem;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

import java.util.ArrayList;
import java.util.List;
import java.util.function.Supplier;

public final class Reg {
    private static final DeferredRegister<Block> BLOCKS = DeferredRegister.create(ForgeRegistries.BLOCKS, Nicoverse.ID);
    private static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, Nicoverse.ID);
    private static final DeferredRegister<EntityType<?>> ENTITIES = DeferredRegister.create(ForgeRegistries.ENTITY_TYPES, Nicoverse.ID);
    private static final DeferredRegister<SoundEvent> SOUNDS = DeferredRegister.create(ForgeRegistries.SOUND_EVENTS, Nicoverse.ID);
    private static final DeferredRegister<MobEffect> EFFECTS = DeferredRegister.create(ForgeRegistries.MOB_EFFECTS, Nicoverse.ID);
    private static final DeferredRegister<Feature<?>> FEATURES = DeferredRegister.create(ForgeRegistries.FEATURES, Nicoverse.ID);
    private static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, Nicoverse.ID);
    private static final DeferredRegister<StructureType<?>> STRUCTURES = DeferredRegister.create(Registries.STRUCTURE_TYPE, Nicoverse.ID);
    private static final DeferredRegister<StructurePieceType> PIECES = DeferredRegister.create(Registries.STRUCTURE_PIECE, Nicoverse.ID);
    private static final DeferredRegister<Codec<? extends BiomeSource>> SOURCES = DeferredRegister.create(Registries.BIOME_SOURCE, Nicoverse.ID);

    public static final List<RegistryObject<? extends Item>> TAB_ITEMS = new ArrayList<>();

    // ---------------------------------------------------------------- blocks
    private static <T extends Block> RegistryObject<T> block(String name, Supplier<T> s) {
        RegistryObject<T> b = BLOCKS.register(name, s);
        item(name, () -> new BlockItem(b.get(), new Item.Properties()));
        return b;
    }

    private static BlockBehaviour.Properties stone(MapColor c, float hardness) {
        return BlockBehaviour.Properties.of().mapColor(c).strength(hardness, 6).requiresCorrectToolForDrops().sound(SoundType.STONE);
    }

    private static BlockBehaviour.Properties soil(MapColor c) {
        return BlockBehaviour.Properties.of().mapColor(c).strength(0.6F).sound(SoundType.GRAVEL);
    }

    private static RegistryObject<Block> ore(String name, float hardness) {
        return block(name, () -> new DropExperienceBlock(stone(MapColor.STONE, hardness), UniformInt.of(2, 5)));
    }

    private static RegistryObject<Block> flower(String name, int light) {
        return block(name, () -> new FlowerBlock(() -> MobEffects.GLOWING, 5, BlockBehaviour.Properties.of()
                .noCollission().instabreak().sound(SoundType.GRASS).lightLevel(s -> light).offsetType(BlockBehaviour.OffsetType.XZ)));
    }

    public static final RegistryObject<Block> CIRCUIT_TURF = block("circuit_turf", () -> new Block(soil(MapColor.COLOR_GREEN)));
    public static final RegistryObject<Block> NIGHTMARE_SOIL = block("nightmare_soil", () -> new Block(soil(MapColor.COLOR_PURPLE)));
    public static final RegistryObject<Block> GYM_TURF = block("gym_turf", () -> new Block(soil(MapColor.COLOR_GRAY)));
    public static final RegistryObject<Block> CONFETTI_TURF = block("confetti_turf", () -> new Block(soil(MapColor.COLOR_PINK)));
    public static final RegistryObject<Block> DECAY_GRASS = block("decay_grass", () -> new Block(soil(MapColor.COLOR_BROWN)));
    public static final RegistryObject<Block> FOOLS_GOLD = block("fools_gold", () -> new com.nicoverse.world.FoolsGoldBlock(
            BlockBehaviour.Properties.of().mapColor(MapColor.GOLD).strength(3.0F, 6).sound(SoundType.METAL).lightLevel(s -> 4)));
    public static final RegistryObject<Block> PIXEL_ORE = ore("pixel_ore", 3.0F);
    public static final RegistryObject<Block> RGB_ORE = ore("rgb_ore", 3.0F);
    public static final RegistryObject<Block> DREAMSTONE_ORE = ore("dreamstone_ore", 3.5F);
    public static final RegistryObject<Block> TITAN_ORE = ore("titan_ore", 6.0F);
    public static final RegistryObject<Block> NEON_BLOCK = block("neon_block",
            () -> new Block(stone(MapColor.COLOR_MAGENTA, 1.5F).lightLevel(s -> 14).sound(SoundType.GLASS)));
    public static final RegistryObject<Block> RGB_CRYSTAL = block("rgb_crystal",
            () -> new AmethystBlock(stone(MapColor.COLOR_CYAN, 1.5F).lightLevel(s -> 12).sound(SoundType.AMETHYST)));
    public static final RegistryObject<Block> ARCADE_CABINET = block("arcade_cabinet",
            () -> new Block(stone(MapColor.COLOR_BLACK, 2.0F).lightLevel(s -> 9).sound(SoundType.METAL)));
    public static final RegistryObject<Block> DATA_TRUNK = block("data_trunk", () -> new net.minecraft.world.level.block.RotatedPillarBlock(
            stone(MapColor.COLOR_BLACK, 2.0F).lightLevel(s -> 5).sound(SoundType.NETHERITE_BLOCK)));
    public static final RegistryObject<Block> DATA_LEAVES = block("data_leaves", () -> new Block(BlockBehaviour.Properties.of()
            .mapColor(MapColor.COLOR_CYAN).strength(0.3F).lightLevel(s -> 11).sound(SoundType.AZALEA_LEAVES).noOcclusion()
            .isViewBlocking((s, l, p) -> false).isSuffocating((s, l, p) -> false)));
    public static final RegistryObject<Block> ENERGY_CAN = block("energy_can", () -> new SmallPropBlock(
            BlockBehaviour.Properties.of().instabreak().sound(SoundType.METAL).noOcclusion(), 6, 9));
    public static final RegistryObject<Block> PROTEIN_TUB = block("protein_tub", () -> new SmallPropBlock(
            BlockBehaviour.Properties.of().strength(0.4F).sound(SoundType.WOOD).noOcclusion(), 10, 12));
    public static final RegistryObject<Block> GLITCH_BLOOM = flower("glitch_bloom", 8);
    public static final RegistryObject<Block> MOONPETAL = flower("moonpetal", 7);
    public static final RegistryObject<Block> VOID_WHITE = block("void_white",
            () -> new Block(BlockBehaviour.Properties.of().strength(-1, 3600000).lightLevel(s -> 15).noLootTable()));
    public static final RegistryObject<Block> VOID_BLACK = block("void_black",
            () -> new Block(BlockBehaviour.Properties.of().strength(-1, 3600000).noLootTable()));
    public static final RegistryObject<Block> HOTEL_BED = block("hotel_bed", () -> new HotelBedBlock(
            BlockBehaviour.Properties.of().strength(-1, 3600000).sound(SoundType.WOOL).noOcclusion().noLootTable()));

    // ---------------------------------------------------------------- items
    private static <T extends Item> RegistryObject<T> item(String name, Supplier<T> s) {
        RegistryObject<T> r = ITEMS.register(name, s);
        TAB_ITEMS.add(r);
        return r;
    }

    private static RegistryObject<Item> simple(String name) {
        return item(name, () -> new Item(new Item.Properties()));
    }

    public static final RegistryObject<Item> ROACH_CORE = item("roach_core", () -> new Item(new Item.Properties().rarity(Rarity.RARE).fireResistant()));
    public static final RegistryObject<Item> TENURE_DIPLOMA = item("tenure_diploma", () -> new Item(new Item.Properties().rarity(Rarity.RARE).fireResistant()));
    public static final RegistryObject<Item> SHADOW_THREAD = item("shadow_thread", () -> new Item(new Item.Properties().rarity(Rarity.RARE).fireResistant()));
    public static final RegistryObject<Item> QUEST_CORE = item("quest_core", () -> new Item(new Item.Properties().rarity(Rarity.RARE).fireResistant()));

    private static Item.Properties rare() {
        return new Item.Properties().stacksTo(1).rarity(Rarity.EPIC).fireResistant();
    }

    public static final RegistryObject<Item> PIXEL_SHARD = simple("pixel_shard");
    public static final RegistryObject<Item> RGB_DUST = simple("rgb_dust");
    public static final RegistryObject<Item> DREAM_SHARD = simple("dream_shard");
    public static final RegistryObject<Item> TITAN_CHUNK = simple("titan_chunk");
    public static final RegistryObject<Item> ROACH_CHITIN = simple("roach_chitin");
    public static final RegistryObject<Item> ROACH_SCALE = simple("roach_scale");
    public static final RegistryObject<Block> ROACH_SCALE_BLOCK = block("roach_scale_block",
            () -> new Block(stone(MapColor.COLOR_BROWN, 1.8F).sound(SoundType.NETHERITE_BLOCK)));
    public static final RegistryObject<Item> BURGER_BITS = item("burger_bits", () -> new Item(new Item.Properties()
            .food(new FoodProperties.Builder().nutrition(4).saturationMod(0.5F).build())));
    public static final RegistryObject<Item> ENERGY_DRINK = item("energy_drink", () -> new DrinkItem(new Item.Properties()
            .food(new FoodProperties.Builder().alwaysEat().nutrition(2).saturationMod(0.2F)
                    .effect(() -> new MobEffectInstance(MobEffects.MOVEMENT_SPEED, 1200, 1), 1)
                    .effect(() -> new MobEffectInstance(MobEffects.DIG_SPEED, 1200, 0), 1).build())));
    public static final RegistryObject<Item> PROTEIN_SHAKE = item("protein_shake", () -> new DrinkItem(new Item.Properties()
            .food(new FoodProperties.Builder().alwaysEat().nutrition(8).saturationMod(0.8F)
                    .effect(() -> new MobEffectInstance(MobEffects.DAMAGE_BOOST, 1800, 1), 1)
                    .effect(() -> new MobEffectInstance(MobEffects.DAMAGE_RESISTANCE, 1800, 0), 1).build())));
    public static final RegistryObject<Item> CHILL_TONIC = item("chill_tonic", () -> new DrinkItem(new Item.Properties()
            .food(new FoodProperties.Builder().alwaysEat().nutrition(1).saturationMod(0.1F)
                    .effect(() -> new MobEffectInstance(MobEffects.REGENERATION, 300, 1), 1)
                    .effect(() -> new MobEffectInstance(MobEffects.SLOW_FALLING, 600, 0), 1).build())));

    public static final RegistryObject<Item> PIXEL_SWORD = item("pixel_sword",
            () -> new SwordItem(ModTiers.PIXEL, 3, -2.4F, new Item.Properties()));
    public static final RegistryObject<Item> PIXEL_PICKAXE = item("pixel_pickaxe",
            () -> new PickaxeItem(ModTiers.PIXEL, 1, -2.8F, new Item.Properties()));
    public static final RegistryObject<Item> DREAM_BLADE = item("dream_blade",
            () -> new SwordItem(ModTiers.DREAM, 4, -2.4F, new Item.Properties()));
    public static final RegistryObject<Item> DREAM_PICKAXE = item("dream_pickaxe",
            () -> new PickaxeItem(ModTiers.DREAM, 1, -2.8F, new Item.Properties()));
    public static final RegistryObject<Item> TITAN_HAMMER = item("titan_hammer",
            () -> new TitanHammerItem(ModTiers.TITAN, 8, -3.2F, new Item.Properties().fireResistant()));
    public static final RegistryObject<Item> TITAN_PICKAXE = item("titan_pickaxe",
            () -> new PickaxeItem(ModTiers.TITAN, 1, -2.8F, new Item.Properties().fireResistant()));

    public static final RegistryObject<Item> ANTENNA_BLADE = item("antenna_blade",
            () -> new Relic.AntennaBlade(ModTiers.DREAM, 4, -2.2F, rare()));
    public static final RegistryObject<Item> PUNCHLINE_STAFF = item("punchline_staff", () -> new Relic.Staff(rare().durability(250)));
    public static final RegistryObject<Item> JOKER_DAGGER = item("joker_dagger",
            () -> new SwordItem(ModTiers.PIXEL, 2, -1.6F, new Item.Properties()));
    public static final RegistryObject<Item> NIGHTMARE_CLAW = item("nightmare_claw",
            () -> new Relic.Claw(ModTiers.TITAN, 4, -1.8F, rare()));
    public static final RegistryObject<Item> LUCID_CHARM = item("lucid_charm", () -> new Item(rare()));
    public static final RegistryObject<Item> STALKER_EFFIGY = item("stalker_effigy", () -> new Item(new Item.Properties().stacksTo(1)));
    public static final RegistryObject<Item> MURPHY_GAUNTLET = item("murphy_gauntlet", () -> new Relic.Gauntlet(rare()));
    public static final RegistryObject<Item> GEEK_BEACON = item("geek_beacon", () -> new Relic.GeekBeacon(rare()));

    public static final RegistryObject<Item> ENERGY_SCYTHE = item("energy_scythe",
            () -> new ScytheItem(ModTiers.TITAN, 7, -2.6F, rare()));

    public static final List<RegistryObject<Item>> TRINKETS = java.util.Arrays.stream(Trinket.Kind.values())
            .map(k -> item(k.id(), () -> (Item) new Trinket(k))).toList();

    public static RegistryObject<Item> trinket(Trinket.Kind kind) {
        return TRINKETS.get(kind.ordinal());
    }

    public static final List<RegistryObject<Item>> PIXEL_ARMOR = armor("pixel", ModArmor.PIXEL);
    public static final List<RegistryObject<Item>> TWEED_ARMOR = armor("tweed", ModArmor.TWEED);
    public static final List<RegistryObject<Item>> DREAM_ARMOR = armor("dreamweave", ModArmor.DREAM);
    public static final List<RegistryObject<Item>> TITAN_ARMOR = armor("titan", ModArmor.TITAN);
    public static final List<RegistryObject<Item>> REGALIA = armor("regalia", ModArmor.REGALIA);

    private static List<RegistryObject<Item>> armor(String name, ArmorMaterial mat) {
        List<RegistryObject<Item>> out = new ArrayList<>();
        for (ArmorItem.Type t : ArmorItem.Type.values()) {
            out.add(item(name + "_" + t.getName(), () -> new SetArmorItem(name, mat, t,
                    mat == ModArmor.REGALIA ? rare() : new Item.Properties())));
        }
        return out;
    }

    // ---------------------------------------------------------------- entities
    public static final List<RegistryObject<? extends EntityType<? extends Mob>>> ALL_MOBS = new ArrayList<>();

    private static <T extends Mob> RegistryObject<EntityType<T>> mob(String name, EntityType.EntityFactory<T> f,
                                                                    MobCategory cat, float w, float h, int egg1, int egg2) {
        RegistryObject<EntityType<T>> r = ENTITIES.register(name, () -> EntityType.Builder.of(f, cat)
                .sized(w, h).clientTrackingRange(10).build(name));
        ALL_MOBS.add(r);
        item(name + "_spawn_egg", () -> new ForgeSpawnEggItem(r, egg1, egg2, new Item.Properties()));
        return r;
    }

    public static final RegistryObject<EntityType<NicoCockroach>> NICO_COCKROACH =
            mob("nico_cockroach", NicoCockroach::new, MobCategory.MONSTER, 1.8F, 3.4F, 0x6e3418, 0xc99060);
    public static final RegistryObject<EntityType<ClaudeBurger>> CLAUDE_BURGER =
            mob("claude_burger", ClaudeBurger::new, MobCategory.MONSTER, 1.2F, 1.4F, 0xc87828, 0x5a9a2a);
    public static final RegistryObject<EntityType<ComedyProfessor>> COMEDY_PROFESSOR =
            mob("comedy_professor", ComedyProfessor::new, MobCategory.MONSTER, 1.1F, 3.0F, 0x4a3328, 0xff8a20);
    public static final RegistryObject<EntityType<Joker>> JOKER =
            mob("joker", Joker::new, MobCategory.MONSTER, 0.7F, 2.1F, 0x147d78, 0xd86018);
    public static final RegistryObject<EntityType<Trader>> GOLDEN_KING =
            mob("golden_king", Trader::new, MobCategory.MISC, 0.9F, 2.0F, 0x1d1a18, 0xe0a828);
    public static final RegistryObject<EntityType<GeekSquad>> GEEK_SQUAD =
            mob("geek_squad", GeekSquad::new, MobCategory.CREATURE, 0.8F, 2.2F, 0x171425, 0x8a3cf0);
    public static final RegistryObject<EntityType<NightStalker>> NIGHT_STALKER =
            mob("night_stalker", NightStalker::new, MobCategory.MONSTER, 0.8F, 2.4F, 0x101014, 0x2a1840);
    public static final RegistryObject<EntityType<Critter>> CHILL_PUP =
            mob("chill_pup", Critter::new, MobCategory.CREATURE, 0.9F, 1.6F, 0xc47a2e, 0x8a5ae0);
    public static final RegistryObject<EntityType<Critter>> BONG_WALKER =
            mob("bong_walker", Critter::new, MobCategory.CREATURE, 1.0F, 2.2F, 0xcfeef4, 0x8a50e0);
    public static final RegistryObject<EntityType<MurphyQuest>> MURPHYQUEST =
            mob("murphyquest", MurphyQuest::new, MobCategory.MONSTER, 1.6F, 3.4F, 0x6e6a6e, 0x121216);
    public static final RegistryObject<EntityType<Jagg>> JAGG =
            mob("jagg", Jagg::new, MobCategory.MONSTER, 1.8F, 3.9F, 0xa41c14, 0xd8d4cc);
    public static final RegistryObject<EntityType<FuseFiend>> FUSE_FIEND =
            mob("fuse_fiend", FuseFiend::new, MobCategory.MONSTER, 0.9F, 1.6F, 0x16121c, 0xffa020);
    public static final RegistryObject<EntityType<Crashout>> CRASHOUT =
            mob("crashout", Crashout::new, MobCategory.MONSTER, 0.9F, 2.2F, 0xc4705a, 0x141216);
    public static final RegistryObject<EntityType<Trader>> HIGH_ROLLER =
            mob("high_roller", Trader::new, MobCategory.MISC, 0.8F, 1.9F, 0x1a1410, 0xdca024);
    public static final RegistryObject<EntityType<NicoRoach>> ROACHLING =
            mob("roachling", NicoRoach::new, MobCategory.MONSTER, 0.9F, 0.7F, 0x7a3c1a, 0xc99060);

    public static final RegistryObject<EntityType<JackBlack>> JACK_BLACK =
            mob("jack_black", JackBlack::new, MobCategory.MONSTER, 1.0F, 3.1F, 0x1a141c, 0xff50b0);

    public static final RegistryObject<EntityType<KiBolt>> KI_BOLT = ENTITIES.register("ki_bolt",
            () -> EntityType.Builder.<KiBolt>of(KiBolt::new, MobCategory.MISC).sized(0.5F, 0.5F).noSave().noSummon()
                    .clientTrackingRange(8).updateInterval(20).build("ki_bolt"));
    public static final RegistryObject<EntityType<EnergySpike>> ENERGY_SPIKE = ENTITIES.register("energy_spike",
            () -> EntityType.Builder.<EnergySpike>of(EnergySpike::new, MobCategory.MISC).sized(1.1F, 2.6F).noSummon()
                    .clientTrackingRange(6).updateInterval(20).build("energy_spike"));

    // ---------------------------------------------------------------- misc
    public static final RegistryObject<SoundEvent> SCREECH = SOUNDS.register("jumpscare",
            () -> SoundEvent.createVariableRangeEvent(Nicoverse.id("jumpscare")));

    public static final RegistryObject<MobEffect> STUNNED = EFFECTS.register("stunned", () -> new StunEffect()
            .addAttributeModifier(Attributes.MOVEMENT_SPEED, "6b1f4a52-3c0e-4b9d-9a53-2f7f0a1d9e41", -1.0,
                    AttributeModifier.Operation.MULTIPLY_TOTAL));

    /** Held fast by a Claude Burger: rooted, but still able to swing at it. */
    public static final RegistryObject<MobEffect> GRAPPLED = EFFECTS.register("grappled", () -> new StunEffect()
            .addAttributeModifier(Attributes.MOVEMENT_SPEED, "0f6c9d2a-7a3e-4a57-8d51-6f0e5b7c2a19", -1.0,
                    AttributeModifier.Operation.MULTIPLY_TOTAL));

    private static final class StunEffect extends MobEffect {
        StunEffect() {
            super(MobEffectCategory.HARMFUL, 0xF2E34C);
        }
    }

    public static final RegistryObject<Feature<DecorFeature.Config>> DECOR = FEATURES.register("decor", DecorFeature::new);
    public static final RegistryObject<StructureType<NicoStructure>> STRUCTURE =
            STRUCTURES.register("landmark", () -> () -> NicoStructure.CODEC);
    public static final RegistryObject<StructurePieceType> PIECE =
            PIECES.register("landmark", () -> (ctx, tag) -> new NicoPiece(tag));

    static {
        SOURCES.register("patched", () -> NicoBiomeSource.CODEC);
        TABS.register("main", () -> CreativeModeTab.builder()
                .title(Component.translatable("itemGroup.nicoverse"))
                .icon(() -> new ItemStack(PIXEL_SHARD.get()))
                .displayItems((params, out) -> TAB_ITEMS.forEach(i -> out.accept(i.get())))
                .build());
    }

    public static void register(IEventBus bus) {
        for (DeferredRegister<?> r : List.of(BLOCKS, ITEMS, ENTITIES, SOUNDS, EFFECTS, FEATURES, TABS, STRUCTURES, PIECES, SOURCES)) {
            r.register(bus);
        }
    }
}
