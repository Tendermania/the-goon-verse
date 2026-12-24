package com.nicoverse.entity;

import net.minecraft.world.entity.Entity;

/** A boss that can hold a player as a passenger; the player may not dismount. */
public interface Grabber {
    boolean isHolding(Entity passenger);
}
