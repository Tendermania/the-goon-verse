package com.nicoverse.item;

import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

import com.nicoverse.Reg;

/** The animations a player's weapons play, both on a swing and on their right-click powers. */
public enum WeaponMove {
    PIXEL_SLASH(8), DREAM_SLASH(9), DAGGER_STAB(6), HAMMER_SMASH(14), ANTENNA_SLASH(9), ANTENNA_BEAM(16),
    STAFF_JAB(9), STAFF_CAST(22), CLAW_RAKE(8), CLAW_BLINK(12), GAUNTLET_PUNCH(9), GAUNTLET_HURL(16),
    GAUNTLET_SLAM(20), SCYTHE_SWEEP(11), SCYTHE_REAP(18);

    public final int ticks;

    WeaponMove(int ticks) {
        this.ticks = ticks;
    }

    /** What a plain swing of this stack looks like, or null for anything that is not one of our weapons. */
    public static WeaponMove swingOf(ItemStack stack) {
        Item item = stack.getItem();
        if (item == Reg.PIXEL_SWORD.get()) return PIXEL_SLASH;
        if (item == Reg.DREAM_BLADE.get()) return DREAM_SLASH;
        if (item == Reg.JOKER_DAGGER.get()) return DAGGER_STAB;
        if (item == Reg.TITAN_HAMMER.get()) return HAMMER_SMASH;
        if (item == Reg.ANTENNA_BLADE.get()) return ANTENNA_SLASH;
        if (item == Reg.PUNCHLINE_STAFF.get()) return STAFF_JAB;
        if (item == Reg.NIGHTMARE_CLAW.get()) return CLAW_RAKE;
        if (item == Reg.MURPHY_GAUNTLET.get()) return GAUNTLET_PUNCH;
        if (item == Reg.ENERGY_SCYTHE.get()) return SCYTHE_SWEEP;
        return null;
    }
}
