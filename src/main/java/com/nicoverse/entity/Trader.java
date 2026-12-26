package com.nicoverse.entity;

import com.nicoverse.Reg;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.trading.Merchant;
import net.minecraft.world.item.trading.MerchantOffer;
import net.minecraft.world.item.trading.MerchantOffers;
import net.minecraft.world.level.ItemLike;
import net.minecraft.world.level.Level;

/** The Golden King and the High Roller: seated, untouchable merchants. */
public class Trader extends Friendly implements Merchant {
    private Player customer;
    private MerchantOffers offers;
    private long restockDay;

    public Trader(EntityType<? extends Trader> type, Level level) {
        super(type, level);
        setPersistenceRequired();
    }

    public static AttributeSupplier.Builder attributes() {
        return createMobAttributes().add(Attributes.MAX_HEALTH, 100).add(Attributes.KNOCKBACK_RESISTANCE, 1)
                .add(Attributes.MOVEMENT_SPEED, 0);
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(1, new LookAtPlayerGoal(this, Player.class, 12));
    }

    private static MerchantOffer offer(ItemLike cost, int n, ItemLike result, int m) {
        return new MerchantOffer(new ItemStack(cost, n), new ItemStack(result, m), 16, 5, 0);
    }

    private MerchantOffers build() {
        MerchantOffers o = new MerchantOffers();
        Item pixel = Reg.PIXEL_SHARD.get();
        if (getType() == Reg.GOLDEN_KING.get()) {
            o.add(offer(pixel, 6, Items.GOLDEN_APPLE, 1));
            o.add(offer(pixel, 3, Reg.ENERGY_DRINK.get(), 3));
            o.add(offer(pixel, 12, Items.DIAMOND, 2));
            o.add(offer(pixel, 24, Items.ENCHANTED_GOLDEN_APPLE, 1));
            o.add(offer(Reg.ROACH_CHITIN.get(), 8, pixel, 4));
            o.add(offer(Items.GOLD_INGOT, 4, pixel, 6));
            o.add(offer(Reg.BURGER_BITS.get(), 10, Items.EMERALD, 3));
            o.add(offer(pixel, 32, Reg.PIXEL_SWORD.get(), 1));
            o.add(offer(Reg.RGB_DUST.get(), 16, Items.TOTEM_OF_UNDYING, 1));
            o.add(offer(pixel, 20, Reg.trinket(com.nicoverse.item.Trinket.Kind.GLITCH_DIE).get(), 1));
        } else {
            Item titan = Reg.TITAN_CHUNK.get();
            o.add(offer(titan, 3, Reg.PROTEIN_SHAKE.get(), 4));
            o.add(offer(titan, 4, Items.TNT, 8));
            o.add(offer(titan, 8, Items.ENCHANTED_GOLDEN_APPLE, 1));
            o.add(offer(titan, 10, Items.TOTEM_OF_UNDYING, 1));
            o.add(offer(titan, 6, Items.ENDER_PEARL, 8));
            o.add(offer(Items.EMERALD, 12, titan, 2));
            o.add(offer(Items.DIAMOND, 4, titan, 3));
            o.add(offer(titan, 20, Reg.TITAN_HAMMER.get(), 1));
            o.add(offer(titan, 12, Reg.trinket(com.nicoverse.item.Trinket.Kind.COACH_WHISTLE).get(), 1));
        }
        return o;
    }

    @Override
    protected InteractionResult mobInteract(Player player, InteractionHand hand) {
        if (!isAlive() || customer != null) return InteractionResult.PASS;
        if (!level().isClientSide) {
            long day = level().getDayTime() / 24000;
            if (day != restockDay) {
                restockDay = day;
                getOffers().forEach(MerchantOffer::resetUses);
            }
            animate("wave");
            setTradingPlayer(player);
            openTradingScreen(player, getDisplayName(), 5);
        }
        return InteractionResult.sidedSuccess(level().isClientSide);
    }

    @Override
    public void tick() {
        if (isNoGravity()) noPhysics = true; // sat on a throne, hips resting on the seat
        super.tick();
        if (!level().isClientSide && customer != null && (customer.distanceTo(this) > 8 || !customer.isAlive()
                || customer.containerMenu == customer.inventoryMenu)) {
            customer = null;
        }
    }

    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (source.isCreativePlayer() || source.is(net.minecraft.tags.DamageTypeTags.BYPASSES_INVULNERABILITY)) {
            return super.hurt(source, amount);
        }
        return false;
    }

    @Override
    public boolean isPushable() {
        return false;
    }

    @Override
    public boolean removeWhenFarAway(double d) {
        return false;
    }

    @Override
    public void setTradingPlayer(Player p) {
        customer = p;
    }

    @Override
    public Player getTradingPlayer() {
        return customer;
    }

    @Override
    public MerchantOffers getOffers() {
        if (offers == null) offers = build();
        return offers;
    }

    @Override
    public void overrideOffers(MerchantOffers o) {
        offers = o;
    }

    @Override
    public void notifyTrade(MerchantOffer offer) {
        offer.increaseUses();
        playSound(SoundEvents.AMETHYST_BLOCK_CHIME, 1, 1.2F);
        if (level() instanceof ServerLevel s) {
            s.sendParticles(ParticleTypes.WAX_ON, getX(), getY() + 1.8, getZ(), 12, 0.4, 0.4, 0.4, 0);
        }
    }

    @Override
    public void notifyTradeUpdated(ItemStack stack) {
    }

    @Override
    public int getVillagerXp() {
        return 0;
    }

    @Override
    public void overrideXp(int xp) {
    }

    @Override
    public boolean showProgressBar() {
        return false;
    }

    @Override
    public SoundEvent getNotifyTradeSound() {
        return SoundEvents.AMETHYST_BLOCK_CHIME;
    }

    @Override
    public boolean isClientSide() {
        return level().isClientSide;
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        if (offers != null) tag.put("Offers", offers.createTag());
        tag.putLong("Restock", restockDay);
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if (tag.contains("Offers")) offers = new MerchantOffers(tag.getCompound("Offers"));
        restockDay = tag.getLong("Restock");
    }
}
