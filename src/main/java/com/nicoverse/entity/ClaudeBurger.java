package com.nicoverse.entity;

import com.nicoverse.Reg;
import net.minecraft.core.particles.ItemParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

/**
 * Scuttles rings around you, pounces and latches on. A latched burger roots you, and unless you knock it off
 * it takes a bite that nothing walks away from. Only one can hold you at a time.
 */
public class ClaudeBurger extends NicoMob {
    private static final int BITE_AT = 50;

    private LivingEntity prey;
    private int latched, shakes, orbit = 1, thrownTicks;
    private boolean carried;

    public ClaudeBurger(EntityType<? extends ClaudeBurger> type, Level level) {
        super(type, level);
        cooldown = 30;
    }

    public static AttributeSupplier.Builder attributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 18)
                .add(Attributes.MOVEMENT_SPEED, 0.42).add(Attributes.FOLLOW_RANGE, 32);
    }

    @Override
    protected boolean huntsOnSight() {
        return !daytime();
    }

    /** Circle the target just out of reach, switching direction now and then. */
    @Override
    protected void chase(LivingEntity t) {
        if (tickCount % 4 != 0) return;
        if (random.nextInt(18) == 0) orbit = -orbit;
        Vec3 from = position().subtract(t.position()).multiply(1, 0, 1);
        double d = from.length();
        Vec3 ring = d < 0.1 ? new Vec3(1, 0, 0) : from.normalize();
        Vec3 next = ring.yRot(orbit * 0.7F).scale(d > 8 ? 2 : 3.4);
        getNavigation().moveTo(t.getX() + next.x, t.getY(), t.getZ() + next.z, 1.15);
    }

    public boolean latchedOn() {
        return prey != null;
    }

    private boolean taken(LivingEntity t) {
        return !level().getEntitiesOfClass(ClaudeBurger.class, t.getBoundingBox().inflate(4), b -> b != this && b.prey == t)
                .isEmpty();
    }

    private void latch(LivingEntity t) {
        if (prey != null || taken(t) || t instanceof Player p && (p.isCreative() || p.isSpectator())) return;
        cancelMove();
        prey = t;
        latched = 0;
        shakes = 0;
        setNoGravity(true);
        sound(SoundEvents.SLIME_ATTACK, 2.0F, 0.6F);
        if (t instanceof Player p) p.displayClientMessage(net.minecraft.network.chat.Component.translatable("nicoverse.burger.latched"), true);
    }

    private void letGo() {
        if (prey != null) prey.removeEffect(Reg.GRAPPLED.get());
        prey = null;
        setNoGravity(false);
        cooldown = 60;
    }

    @Override
    protected void think(LivingEntity target, double distance) {
        if (prey != null || carried || distance > 6 || !onGround() || taken(target)) return;
        sound(SoundEvents.SLIME_JUMP, 1.5F, 0.7F);
        perform("pounce", 22, 8, () -> {
            Vec3 v = target.position().subtract(position()).multiply(1, 0, 1);
            double reach = Math.min(v.length(), 6);
            v = v.normalize().scale(reach * 0.17);
            setDeltaMovement(v.x, 0.38, v.z);
            hasImpulse = true;
        });
        cooldown = 45;
    }

    @Override
    public void aiStep() {
        super.aiStep();
        if (level().isClientSide || !isAlive()) return;
        if (prey != null) {
            hold();
            return;
        }
        LivingEntity t = getTarget();
        boolean airborne = busy() && actionName().equals("pounce") && actionTicks() > 7 || thrownTicks > 0;
        if (thrownTicks > 0) thrownTicks = onGround() && thrownTicks < 36 ? 0 : thrownTicks - 1;
        if (airborne && t != null && getBoundingBox().inflate(0.45).intersects(t.getBoundingBox())) latch(t);
    }

    private void hold() {
        if (!prey.isAlive() || prey.level() != level() || distanceTo(prey) > 8) {
            letGo();
            return;
        }
        Vec3 look = Vec3.directionFromRotation(0, prey.getYRot());
        setPos(prey.getX() + look.x * 0.75, prey.getY() + 0.35, prey.getZ() + look.z * 0.75);
        setDeltaMovement(Vec3.ZERO);
        face(prey.position());
        prey.addEffect(new MobEffectInstance(Reg.GRAPPLED.get(), 8, 0, false, false, true));
        if (latched % 18 == 0) animate("latch");
        if (latched % 12 == 0) sound(SoundEvents.GENERIC_EAT, 1.0F, 0.7F + latched / 90F);
        if (++latched >= BITE_AT) {
            LivingEntity victim = prey;
            letGo();
            sound(SoundEvents.PLAYER_BURP, 2.0F, 0.6F);
            particles(new ItemParticleOption(ParticleTypes.ITEM, new ItemStack(Reg.BURGER_BITS.get())),
                    victim.position().add(0, 1.2, 0), 60, 0.3, 0.2);
            victim.hurt(damageSources().indirectMagic(this, this), 40); // goes through armour
        }
    }

    /** Two hits shake it loose. */
    @Override
    public boolean hurt(DamageSource source, float amount) {
        if (carried) return false;
        boolean landed = super.hurt(source, prey != null ? Math.min(amount, 8) : amount);
        if (landed && prey != null && ++shakes >= 2) {
            Vec3 away = position().subtract(prey.position()).multiply(1, 0, 1).normalize();
            letGo();
            setDeltaMovement(away.x * 0.6, 0.35, away.z * 0.6);
        }
        return landed;
    }

    @Override
    public void die(DamageSource source) {
        letGo();
        super.die(source);
    }

    // ------------------------------------------------------------ being picked up by the Giga Roach
    public void pickUp() {
        letGo();
        cancelMove();
        carried = true;
        setNoGravity(true);
        setNoAi(true);
    }

    public void drop() {
        carried = false;
        setNoGravity(false);
        setNoAi(false);
    }

    public void throwAt(LivingEntity target) {
        drop();
        setTarget(target);
        Vec3 v = target.position().add(0, 0.8, 0).subtract(position());
        double flat = v.horizontalDistance();
        Vec3 h = v.multiply(1, 0, 1).normalize().scale(Math.min(1.3, 0.25 + flat * 0.07));
        setDeltaMovement(h.x, 0.25 + v.y * 0.05 + flat * 0.012, h.z);
        hasImpulse = true;
        thrownTicks = 40;
        cooldown = 40;
    }

    @Override
    public boolean isPushable() {
        return prey == null && !carried && super.isPushable();
    }
}
