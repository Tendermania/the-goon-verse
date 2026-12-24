package com.nicoverse.entity;

import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.world.entity.AnimationState;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.PathfinderMob;
import net.minecraft.world.level.Level;

/** Non-hostile counterpart of NicoMob. */
public abstract class Friendly extends PathfinderMob implements Animated {
    private static final EntityDataAccessor<String> ACTION = SynchedEntityData.defineId(Friendly.class, EntityDataSerializers.STRING);
    private static final EntityDataAccessor<Boolean> FLY = SynchedEntityData.defineId(Friendly.class, EntityDataSerializers.BOOLEAN);
    private final AnimationState idle = new AnimationState();
    private final AnimationState action = new AnimationState();
    private String actionName = "";
    private int serial;

    protected Friendly(EntityType<? extends Friendly> type, Level level) {
        super(type, level);
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        entityData.define(ACTION, "");
        entityData.define(FLY, false);
    }

    public void animate(String anim) {
        entityData.set(ACTION, anim + "#" + (++serial));
    }

    protected void setFlyingPose(boolean fly) {
        entityData.set(FLY, fly);
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        if (ACTION.equals(key)) {
            String v = entityData.get(ACTION);
            actionName = v.isEmpty() ? "" : v.substring(0, v.indexOf('#'));
            if (level().isClientSide && !actionName.isEmpty()) action.start(tickCount);
        }
        super.onSyncedDataUpdated(key);
    }

    @Override
    public void tick() {
        if (level().isClientSide) idle.startIfStopped(tickCount);
        super.tick();
    }

    @Override
    public AnimationState idleState() {
        return idle;
    }

    @Override
    public AnimationState actionState() {
        return action;
    }

    @Override
    public String actionName() {
        return actionName;
    }

    @Override
    public boolean isFlyingPose() {
        return entityData.get(FLY);
    }
}
