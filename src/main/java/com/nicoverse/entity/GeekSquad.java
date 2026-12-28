package com.nicoverse.entity;

import com.nicoverse.Reg;
import com.nicoverse.net.Net;
import com.nicoverse.world.GeekData;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.StringTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.SimpleContainer;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.block.Block;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.entity.LightningBolt;
import org.joml.Vector3f;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayDeque;
import java.util.Deque;
import java.util.UUID;

/** Loyal pet. Fights monsters, follows (flying if needed) and builds from the blocks you hand it. */
public class GeekSquad extends Friendly {
    private UUID owner;
    private boolean staying;
    private int attackCooldown;
    private final Deque<GeekPlan.Step> queue = new ArrayDeque<>();
    private final SimpleContainer storage = new SimpleContainer(27);
    private GeekPlan plan = new GeekPlan();
    private int material;
    private static final int BIRTH_TICKS = 120; // the length of his "birth" animation
    private int birth;

    public GeekSquad(EntityType<? extends GeekSquad> type, Level level) {
        super(type, level);
        setPersistenceRequired();
        setMaxUpStep(1.2F);
    }

    public static AttributeSupplier.Builder attributes() {
        return createMobAttributes().add(Attributes.MAX_HEALTH, 120).add(Attributes.ARMOR, 10)
                .add(Attributes.MOVEMENT_SPEED, 0.32).add(Attributes.ATTACK_DAMAGE, 10)
                .add(Attributes.FOLLOW_RANGE, 32);
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(0, new FloatGoal(this));
        goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 8));
    }

    /** His entrance out of MurphyQuest's remains: under the ground until the big one is gone, then up in a storm. */
    public void born(Player player) {
        birth = BIRTH_TICKS;
        float yaw = (float) Math.toDegrees(Math.atan2(player.getZ() - getZ(), player.getX() - getX())) - 90;
        setYRot(yaw);
        yBodyRot = yHeadRot = yaw;
        animate("birth");
    }

    private void emerge(ServerLevel level) {
        int age = BIRTH_TICKS - birth--;
        getNavigation().stop();
        setDeltaMovement(0, Math.min(0, getDeltaMovement().y), 0);
        var blue = new DustParticleOptions(new Vector3f(0.22F, 0.6F, 1.0F), 1.2F);
        var violet = new DustParticleOptions(new Vector3f(0.6F, 0.28F, 0.96F), 1.2F);
        if (age >= 30 && age < 90) { // two arms of current spiral up, tightening as he rises
            double rise = (age - 30) / 60.0;
            for (int arm = 0; arm < 2; arm++) {
                for (int i = 0; i < 4; i++) {
                    double a = age * 0.42 + arm * Math.PI + i * 0.35;
                    double r = 1.5 - rise * 0.8;
                    double x = getX() + Math.cos(a) * r, z = getZ() + Math.sin(a) * r, y = getY() + rise * 2.4 + i * 0.12;
                    level.sendParticles(arm == 0 ? blue : violet, x, y, z, 1, 0.02, 0.02, 0.02, 0);
                    if (i == 0) level.sendParticles(ParticleTypes.ELECTRIC_SPARK, x, y, z, 2, 0.06, 0.1, 0.06, 0.02);
                }
            }
            level.sendParticles(ParticleTypes.ELECTRIC_SPARK, getX(), getY() + 0.1, getZ(), 4, 0.6, 0.05, 0.6, 0.2);
        }
        if (age == 30) playSound(SoundEvents.BEACON_ACTIVATE, 2.0F, 0.6F);
        if (age == 60) playSound(SoundEvents.RESPAWN_ANCHOR_CHARGE, 2.0F, 0.8F);
        if (age == 90) { // the burst
            LightningBolt bolt = EntityType.LIGHTNING_BOLT.create(level);
            if (bolt != null) {
                bolt.moveTo(position());
                bolt.setVisualOnly(true);
                level.addFreshEntity(bolt);
            }
            level.sendParticles(ParticleTypes.END_ROD, getX(), getY() + 1.6, getZ(), 40, 0.1, 0.1, 0.1, 0.22);
            level.sendParticles(ParticleTypes.ELECTRIC_SPARK, getX(), getY() + 1.6, getZ(), 90, 0.4, 0.6, 0.4, 0.8);
            level.sendParticles(violet, getX(), getY() + 1.6, getZ(), 60, 1.1, 0.9, 1.1, 0);
            level.sendParticles(blue, getX(), getY() + 1.6, getZ(), 60, 1.1, 0.9, 1.1, 0);
            playSound(SoundEvents.TRIDENT_THUNDER, 1.5F, 1.4F);
        }
        if (age == 104) { // he lands
            level.sendParticles(ParticleTypes.CLOUD, getX(), getY() + 0.1, getZ(), 24, 0.7, 0.05, 0.7, 0.03);
            playSound(SoundEvents.IRON_GOLEM_STEP, 1.5F, 0.6F);
        }
        if (birth == 0) animate(""); // so nobody who walks up later sees it again
    }

    public void tame(Player player) {
        owner = player.getUUID();
        record();
        player.displayClientMessage(Component.translatable("nicoverse.geek.tamed"), false);
    }

    /** Writes the snapshot that the beacon recalls him from; whoever is on record is the only real one. */
    private void record() {
        if (owner == null || level().isClientSide || level().getServer() == null) return;
        CompoundTag snapshot = new CompoundTag();
        saveWithoutId(snapshot);
        snapshot.remove("UUID");
        GeekData.get(level().getServer()).put(owner, getUUID(), snapshot);
    }

    private boolean replaced() {
        if (owner == null) return false;
        GeekData.Record r = GeekData.get(level().getServer()).of(owner);
        return r != null && !r.pet.equals(getUUID());
    }

    @Override
    public void remove(RemovalReason reason) {
        if (!level().isClientSide && owner != null && !replaced()) {
            if (reason == RemovalReason.KILLED) GeekData.get(level().getServer()).forget(owner);
            else if (reason.shouldSave()) record();
        }
        super.remove(reason);
    }

    /** Bring the owner's one and only Geek Squad to them, from anywhere. */
    public static GeekSquad recall(ServerPlayer player) {
        ServerLevel level = player.serverLevel();
        GeekData data = GeekData.get(level.getServer());
        GeekData.Record r = data.of(player.getUUID());
        CompoundTag snapshot = null;
        if (r != null) {
            for (ServerLevel l : level.getServer().getAllLevels()) {
                if (l.getEntity(r.pet) instanceof GeekSquad old && old.isAlive()) {
                    if (l == level) {
                        old.teleportTo(player.getX(), player.getY(), player.getZ());
                        return old;
                    }
                    old.record();
                    r = data.of(player.getUUID());
                    old.setRemoved(RemovalReason.CHANGED_DIMENSION);
                }
            }
            snapshot = r.snapshot;
        }
        GeekSquad pet = Reg.GEEK_SQUAD.get().create(level);
        if (pet == null) return null;
        if (snapshot != null) {
            UUID id = pet.getUUID();
            pet.load(snapshot.copy());
            pet.setUUID(id);
        }
        pet.moveTo(player.getX(), player.getY(), player.getZ(), 0, 0);
        pet.owner = player.getUUID();
        pet.record(); // the copy left behind removes itself when its chunk loads
        level.addFreshEntity(pet);
        return pet;
    }

    public Player owner() {
        return owner == null ? null : level().getPlayerByUUID(owner);
    }

    @Override
    protected InteractionResult mobInteract(Player player, InteractionHand hand) {
        if (hand != InteractionHand.MAIN_HAND) return InteractionResult.PASS;
        if (owner == null) tame(player);
        if (!player.getUUID().equals(owner)) return InteractionResult.PASS;
        if (level().isClientSide) return InteractionResult.SUCCESS;
        ItemStack held = player.getItemInHand(hand);
        if (player.isShiftKeyDown()) {
            openMenu((ServerPlayer) player);
        } else if (held.getItem() instanceof BlockItem) {
            int before = held.getCount();
            ItemStack rest = storage.addItem(held.copy());
            if (!player.getAbilities().instabuild) player.setItemInHand(hand, rest);
            record();
            player.displayClientMessage(Component.translatable("nicoverse.geek.stored", before - rest.getCount(),
                    held.getHoverName()), true);
            playSound(SoundEvents.ITEM_PICKUP, 1, 0.8F);
        } else {
            staying = !staying;
            getNavigation().stop();
            player.displayClientMessage(Component.translatable(staying ? "nicoverse.geek.stay" : "nicoverse.geek.follow"), true);
        }
        return InteractionResult.CONSUME;
    }

    // ------------------------------------------------------------ the build menu
    public SimpleContainer storage() {
        return storage;
    }

    /** The kinds of block he is carrying; the menu picks one for the simple plans. */
    private List<Block> materials() {
        List<Block> out = new ArrayList<>();
        for (int i = 0; i < storage.getContainerSize(); i++) {
            if (storage.getItem(i).getItem() instanceof BlockItem b && !out.contains(b.getBlock())
                    && !b.getBlock().defaultBlockState().hasBlockEntity()) {
                out.add(b.getBlock());
            }
        }
        return out;
    }

    private BlockState material(Player player) {
        List<Block> have = materials();
        if (!have.isEmpty()) return have.get(Math.floorMod(material, have.size())).defaultBlockState();
        return player.getMainHandItem().getItem() instanceof BlockItem b && player.getAbilities().instabuild
                ? b.getBlock().defaultBlockState() : null;
    }

    private List<GeekPlan.Step> steps(Player player) {
        BlockState m = material(player);
        if (m == null && !GeekPlan.TYPES[plan.type].equals("import")) return List.of();
        return plan.steps(level(), player.blockPosition(), player.getDirection(), m);
    }

    private Map<Item, Integer> cost(List<GeekPlan.Step> steps) {
        Map<Item, Integer> need = new LinkedHashMap<>();
        for (GeekPlan.Step s : steps) if (!s.free()) need.merge(s.state().getBlock().asItem(), 1, Integer::sum);
        return need;
    }

    /** Everything the screen shows. */
    public CompoundTag menuState(Player player) {
        CompoundTag t = plan.save();
        t.putBoolean("Staying", staying);
        t.putBoolean("Building", !queue.isEmpty());
        t.putBoolean("Free", player.getAbilities().instabuild);
        t.putInt("Left", queue.size());
        BlockState m = material(player);
        t.putString("Material", m == null ? "" : m.getBlock().getDescriptionId());
        ListTag need = new ListTag();
        cost(steps(player)).forEach((item, n) -> {
            CompoundTag e = new CompoundTag();
            e.putString("Name", item.getDescriptionId());
            e.putInt("Need", n);
            e.putInt("Have", storage.countItem(item));
            need.add(e);
        });
        t.put("Need", need);
        ListTag files = new ListTag();
        GeekPlan.imports().forEach(n -> files.add(StringTag.valueOf(n)));
        t.put("Files", files);
        return t;
    }

    public void openMenu(ServerPlayer player) {
        Net.geek(player, getId(), menuState(player));
    }

    /** A button press from the owner's screen. */
    public void menuAction(ServerPlayer player, String action, CompoundTag settings) {
        if (!player.getUUID().equals(owner) || distanceTo(player) > 24) return;
        plan = GeekPlan.load(settings);
        switch (action) {
            case "material" -> material++;
            case "preview" -> {
                for (GeekPlan.Step s : steps(player)) {
                    player.serverLevel().sendParticles(player, ParticleTypes.END_ROD, true, s.pos().getX() + 0.5,
                            s.pos().getY() + 0.5, s.pos().getZ() + 0.5, 1, 0, 0, 0, 0);
                }
            }
            case "build" -> build(player);
            case "stop" -> queue.clear();
            case "take" -> {
                for (ItemStack stack : storage.removeAllItems()) {
                    if (!player.getInventory().add(stack)) player.drop(stack, false);
                }
            }
            case "follow" -> staying = !staying;
            default -> {
            }
        }
        record();
        openMenu(player);
    }

    private void build(ServerPlayer player) {
        List<GeekPlan.Step> steps = steps(player);
        if (steps.isEmpty()) {
            player.displayClientMessage(Component.translatable("nicoverse.geek.nothing"), false);
            return;
        }
        if (!player.getAbilities().instabuild) {
            for (var need : cost(steps).entrySet()) {
                int missing = need.getValue() - storage.countItem(need.getKey());
                if (missing > 0) {
                    player.displayClientMessage(Component.translatable("nicoverse.geek.missing", missing,
                            Component.translatable(need.getKey().getDescriptionId())), false);
                    return;
                }
            }
        }
        queue.clear();
        for (GeekPlan.Step s : steps) if (level().mayInteract(player, s.pos())) queue.add(s);
        animate("cast");
        playSound(SoundEvents.BEACON_ACTIVATE, 1, 1.6F);
    }

    private void placeNext() {
        GeekPlan.Step s = queue.poll();
        if (s == null || !level().getBlockState(s.pos()).canBeReplaced()) return;
        Player o = owner();
        boolean free = s.free() || o != null && o.getAbilities().instabuild;
        if (!free) { // blocks leave his pack one at a time, so stopping never loses any
            Item item = s.state().getBlock().asItem();
            if (storage.countItem(item) == 0) {
                queue.clear();
                if (o != null) o.displayClientMessage(Component.translatable("nicoverse.geek.ran_out"), false);
                return;
            }
            storage.removeItemType(item, 1);
        }
        level().setBlock(s.pos(), s.state(), 3);
        ((ServerLevel) level()).sendParticles(ParticleTypes.ELECTRIC_SPARK,
                s.pos().getX() + 0.5, s.pos().getY() + 0.5, s.pos().getZ() + 0.5, 6, 0.4, 0.4, 0.4, 0.05);
        playSound(s.state().getSoundType().getPlaceSound(), 0.7F, 1);
    }

    @Override
    protected void dropCustomDeathLoot(DamageSource source, int looting, boolean recentlyHit) {
        super.dropCustomDeathLoot(source, looting, recentlyHit);
        for (ItemStack stack : storage.removeAllItems()) spawnAtLocation(stack);
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (level().isClientSide) return;
        if (tickCount % 20 == 5 && replaced()) {
            discard(); // a newer copy was recalled elsewhere
            return;
        }
        if (birth > 0) {
            emerge((ServerLevel) level());
            return;
        }
        if (tickCount % 100 == 7) record();
        if (tickCount % 40 == 0) heal(1);
        if (!queue.isEmpty()) {
            for (int i = 0; i < 2 && !queue.isEmpty(); i++) placeNext();
            return;
        }
        if (attackCooldown > 0) attackCooldown--;
        Player o = owner();
        LivingEntity t = getTarget();
        if (t != null && (!t.isAlive() || (o != null && t.distanceTo(o) > 24))) setTarget(t = null);
        if (t == null && tickCount % 10 == 0) {
            t = level().getEntitiesOfClass(Monster.class, getBoundingBox().inflate(12),
                            m -> m.isAlive() && hasLineOfSight(m))
                    .stream().min(java.util.Comparator.comparingDouble(this::distanceToSqr)).orElse(null);
            setTarget(t);
        }
        if (t != null && !staying) {
            getNavigation().moveTo(t, 1.1);
            getLookControl().setLookAt(t);
            if (attackCooldown == 0) {
                if (distanceTo(t) < 3.0) {
                    animate("attack");
                    t.hurt(damageSources().mobAttack(this), 10);
                    t.knockback(0.8, getX() - t.getX(), getZ() - t.getZ());
                    attackCooldown = 18;
                } else if (distanceTo(t) < 16 && hasLineOfSight(t)) { // eye zap
                    animate("cast");
                    Vec3 from = getEyePosition();
                    Vec3 d = t.getEyePosition().subtract(from);
                    for (int i = 1; i < 20; i++) {
                        Vec3 p = from.add(d.scale(i / 20.0));
                        ((net.minecraft.server.level.ServerLevel) level()).sendParticles(ParticleTypes.ELECTRIC_SPARK,
                                p.x, p.y, p.z, 2, 0.05, 0.05, 0.05, 0);
                    }
                    t.hurt(damageSources().indirectMagic(this, this), 7);
                    playSound(SoundEvents.TRIDENT_THUNDER, 0.3F, 2.0F);
                    attackCooldown = 40;
                }
            }
        } else if (o != null && !staying) {
            double d = distanceTo(o);
            boolean fly = d > 14 || o.getY() - getY() > 4;
            if (fly) {
                Vec3 to = o.position().add(0, 1, 0).subtract(position()).normalize();
                setNoGravity(true);
                setDeltaMovement(getDeltaMovement().scale(0.8).add(to.scale(0.13)));
                setYRot((float) Math.toDegrees(Math.atan2(to.z, to.x)) - 90);
                yBodyRot = getYRot();
            } else if (d > 4) {
                getNavigation().moveTo(o, 1.0);
            } else {
                getNavigation().stop();
            }
            if (d > 48) teleportTo(o.getX(), o.getY(), o.getZ());
            if (!fly) setNoGravity(false);
            setFlyingPose(fly);
            return;
        }
        setNoGravity(false);
        setFlyingPose(false);
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (birth > 0 && !source.is(DamageTypeTags.BYPASSES_INVULNERABILITY)) return false;
        if (source.getEntity() != null && source.getEntity().getUUID().equals(owner)) return false;
        return super.hurt(source, amount);
    }

    @Override
    public boolean causeFallDamage(float d, float m, DamageSource s) {
        return false;
    }

    @Override
    public boolean removeWhenFarAway(double d) {
        return false;
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        if (owner != null) tag.putUUID("Owner", owner);
        tag.putBoolean("Staying", staying);
        tag.put("Build", plan.save());
        tag.putInt("Material", material);
        ListTag items = new ListTag();
        for (int i = 0; i < storage.getContainerSize(); i++) {
            if (!storage.getItem(i).isEmpty()) items.add(storage.getItem(i).save(new CompoundTag()));
        }
        tag.put("Storage", items);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if (tag.hasUUID("Owner")) owner = tag.getUUID("Owner");
        staying = tag.getBoolean("Staying");
        plan = GeekPlan.load(tag.getCompound("Build"));
        material = tag.getInt("Material");
        storage.clearContent();
        for (Tag item : tag.getList("Storage", Tag.TAG_COMPOUND)) storage.addItem(ItemStack.of((CompoundTag) item));
    }
}
