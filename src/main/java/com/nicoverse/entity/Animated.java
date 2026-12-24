package com.nicoverse.entity;

import net.minecraft.world.entity.AnimationState;

/** Anything drawn with the shared generated-model renderer. */
public interface Animated {
    AnimationState idleState();

    AnimationState actionState();

    /** Name of the one-shot animation currently requested, or "". */
    String actionName();

    default boolean isFlyingPose() {
        return false;
    }
}
