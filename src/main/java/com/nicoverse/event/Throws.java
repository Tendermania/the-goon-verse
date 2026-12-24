package com.nicoverse.event;

import com.nicoverse.entity.NicoBoss;
import net.minecraft.core.BlockPos;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

/** A thrown body crashes through ordinary blocks for a moment. */
public final class Throws {
    private static final class Flight {
        final LivingEntity who;
        final Vec3 velocity;
        int ticks = 14;

        Flight(LivingEntity who, Vec3 velocity) {
            this.who = who;
            this.velocity = velocity;
        }
    }

    private static final List<Flight> FLIGHTS = new ArrayList<>();

    private Throws() {
    }

    public static void launch(LivingEntity who, Vec3 velocity) {
        who.setDeltaMovement(velocity);
        who.hurtMarked = true;
        FLIGHTS.add(new Flight(who, velocity));
    }

    static void tick() {
        for (Iterator<Flight> it = FLIGHTS.iterator(); it.hasNext(); ) {
            Flight f = it.next();
            if (--f.ticks <= 0 || !f.who.isAlive()) {
                it.remove();
                continue;
            }
            // Clear the path slightly ahead, before the body gets there.
            Vec3 ahead = f.who.position().add(f.velocity.x, 1.2, f.velocity.z);
            NicoBoss.smash(f.who.level(), BlockPos.containing(ahead), 1, 2.0F);
        }
    }

    static void clear() {
        FLIGHTS.clear();
    }
}
