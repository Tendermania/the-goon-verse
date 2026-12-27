package com.nicoverse.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import com.nicoverse.item.WeaponMove;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.util.Mth;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3f;

import java.util.HashMap;
import java.util.Map;

/**
 * Weapon animations for players: what the hand does in first person, what the arms and body do in
 * third person, and the particles that trail the weapon.
 */
public final class WeaponFx {
    private static final class Act {
        WeaponMove move;
        int start;
        boolean power, alternate;
    }

    private static final Map<Integer, Act> ACTS = new HashMap<>();
    private static final Map<Integer, Integer> SWINGS = new HashMap<>();

    private WeaponFx() {
    }

    public static void play(int entityId, WeaponMove move) {
        ClientLevel level = Minecraft.getInstance().level;
        if (level != null && level.getEntity(entityId) instanceof Player p) start(p, move, true);
    }

    private static void start(Player p, WeaponMove move, boolean power) {
        Act old = ACTS.get(p.getId());
        // a right-click also swings the arm; the swing must not cut the power move short
        if (!power && old != null && old.power && p.tickCount - old.start < old.move.ticks) return;
        Act a = new Act();
        a.move = move;
        a.start = p.tickCount;
        a.power = power;
        a.alternate = old != null && !old.alternate; // swings come back the other way
        ACTS.put(p.getId(), a);
    }

    static void tick() {
        ClientLevel level = Minecraft.getInstance().level;
        if (level == null) {
            ACTS.clear();
            SWINGS.clear();
            return;
        }
        if (Minecraft.getInstance().isPaused()) return;
        for (Player p : level.players()) {
            int now = p.swinging ? p.swingTime : -1;
            Integer before = SWINGS.put(p.getId(), now);
            if (now >= 0 && (before == null || before < 0 || now < before)) {
                WeaponMove move = WeaponMove.swingOf(p.getItemInHand(p.swingingArm == null ? InteractionHand.MAIN_HAND : p.swingingArm));
                if (move != null) start(p, move, false);
            }
            if (p.tickCount % 3 == 0 && p.getMainHandItem().getItem() == com.nicoverse.Reg.ENERGY_SCYTHE.get()) wisp(level, p);
            Act a = ACTS.get(p.getId());
            if (a == null) continue;
            int age = p.tickCount - a.start;
            if (age < 0 || age > a.move.ticks) ACTS.remove(p.getId());
            else particles(level, p, a, age);
        }
    }

    /** Violet motes drifting off a held scythe, kept to the side so they never cloud the view. */
    private static void wisp(ClientLevel level, Player p) {
        double yaw = Math.toRadians(p.yBodyRot), side = p.getMainArm() == HumanoidArm.RIGHT ? 1 : -1;
        Vec3 right = new Vec3(-Math.cos(yaw), 0, -Math.sin(yaw)), ahead = new Vec3(-Math.sin(yaw), 0, Math.cos(yaw));
        var random = level.random;
        Vec3 at = p.position().add(right.scale(side * (0.55 + random.nextDouble() * 0.3)))
                .add(ahead.scale(0.2 + random.nextDouble() * 1.1)).add(0, 0.7 + random.nextDouble() * 0.9, 0);
        add(level, random.nextInt(4) == 0 ? ParticleTypes.END_ROD : dust(0xB445EE, 0.8F), at, Vec3.ZERO);
    }

    private static float progress(LivingEntity e, float partial, Act a) {
        return Mth.clamp((e.tickCount - a.start + partial) / a.move.ticks, 0, 1);
    }

    /** 0 to 1 between two points of the move, eased. */
    private static float span(float p, float from, float to) {
        float k = Mth.clamp((p - from) / (to - from), 0, 1);
        return k * k * (3 - 2 * k);
    }

    /** Rise, hold, fall. */
    private static float env(float p, float up, float hold, float down) {
        return span(p, 0, up) * (1 - span(p, hold, down));
    }

    // ------------------------------------------------------------------ first person
    static void firstPerson(PoseStack pose, Player player, float partial) {
        Act a = ACTS.get(player.getId());
        if (a == null) return;
        float p = progress(player, partial, a);
        float side = player.getMainArm() == HumanoidArm.RIGHT ? 1 : -1;
        float alt = a.alternate ? -1 : 1;
        float wind = env(p, 0.3F, 0.34F, 0.5F), hit = env(p - 0.3F, 0.18F, 0.4F, 0.7F);
        switch (a.move) {
            case PIXEL_SLASH, DREAM_SLASH, ANTENNA_SLASH -> {
                float k = env(p, 0.4F, 0.6F, 1.0F);
                pose.translate(side * alt * (0.25F * wind - 0.35F * hit), 0.08F * alt * k, -0.15F * k);
                turn(pose, -20 * hit, side * alt * (30 * wind - 45 * hit), side * alt * 25 * k);
            }
            case DAGGER_STAB -> {
                float k = env(p, 0.35F, 0.45F, 1.0F);
                pose.translate(-side * 0.18F * k, 0.05F * k, -0.5F * k);
                turn(pose, -30 * k, side * 15 * k, 0);
            }
            case HAMMER_SMASH -> {
                pose.translate(-side * 0.2F * wind, 0.35F * wind - 0.3F * hit, -0.25F * hit);
                turn(pose, 45 * wind - 55 * hit, 0, side * -18 * wind);
            }
            case CLAW_RAKE -> {
                float k = env(p, 0.35F, 0.55F, 1.0F);
                pose.translate(side * alt * (0.2F * wind - 0.4F * hit), -0.1F * hit, -0.3F * k);
                turn(pose, -15 * k, 0, side * alt * (35 * wind - 55 * hit));
            }
            case SCYTHE_SWEEP -> {
                pose.translate(side * (0.4F * wind - 0.6F * hit), 0.1F * wind, -0.2F * hit);
                turn(pose, -15 * hit, side * (50 * wind - 80 * hit), side * (40 * wind + 25 * hit));
            }
            case SCYTHE_REAP -> { // wound far back, then the whole blade crosses the screen in a flat circle
                float w = env(p, 0.3F, 0.34F, 0.46F), h = env(p - 0.32F, 0.2F, 0.36F, 0.68F);
                pose.translate(side * (0.55F * w - 0.85F * h), 0.2F * w, 0.1F * w - 0.35F * h);
                turn(pose, -20 * h, side * (75 * w - 110 * h), side * (70 * env(p, 0.3F, 0.6F, 1.0F)));
            }
            case STAFF_JAB, GAUNTLET_PUNCH -> {
                float k = env(p, 0.35F, 0.45F, 1.0F);
                pose.translate(-side * 0.25F * k, 0.1F * k, -0.45F * k);
                turn(pose, -12 * k, side * 10 * k, 0);
            }
            case STAFF_CAST -> { // lifted high, circled, then thrust at the target
                float up = env(p, 0.3F, 0.55F, 0.75F), jab = env(p - 0.55F, 0.12F, 0.25F, 0.45F);
                float circle = p * Mth.TWO_PI * 2;
                pose.translate(-side * 0.3F * up + Mth.cos(circle) * 0.1F * up, 0.35F * up + Mth.sin(circle) * 0.08F * up,
                        -0.5F * jab);
                turn(pose, 30 * up - 45 * jab, 0, side * Mth.sin(circle) * 14 * up);
            }
            case ANTENNA_BEAM -> { // levelled like a rifle, then kicks
                float aim = env(p, 0.2F, 0.7F, 1.0F), kick = env(p - 0.2F, 0.08F, 0.12F, 0.45F);
                pose.translate(-side * 0.4F * aim, 0.12F * aim, -0.2F * aim + 0.3F * kick);
                turn(pose, -62 * aim + 22 * kick, side * 12 * aim, 0);
            }
            case CLAW_BLINK -> {
                float k = env(p, 0.25F, 0.5F, 1.0F);
                pose.translate(-side * 0.45F * k, 0.15F * k, -0.25F * k);
                turn(pose, -30 * k, side * 40 * k, side * 60 * k);
            }
            case GAUNTLET_HURL -> {
                pose.translate(-side * (0.3F * hit) + side * 0.25F * wind, 0.15F * wind, 0.3F * wind - 0.65F * hit);
                turn(pose, 20 * wind - 30 * hit, side * 25 * wind, side * -20 * hit);
            }
            case GAUNTLET_SLAM -> {
                pose.translate(-side * 0.45F * env(p, 0.3F, 0.7F, 1.0F), 0.55F * wind - 0.55F * hit, -0.2F * hit);
                turn(pose, 60 * wind - 70 * hit, 0, 0);
            }
        }
    }

    private static void turn(PoseStack pose, float x, float y, float z) {
        pose.mulPose(Axis.XP.rotationDegrees(x));
        pose.mulPose(Axis.YP.rotationDegrees(y));
        pose.mulPose(Axis.ZP.rotationDegrees(z));
    }

    // ------------------------------------------------------------------ third person
    public static void thirdPerson(HumanoidModel<?> model, LivingEntity entity, float age) {
        if (!(entity instanceof Player player)) return;
        Act a = ACTS.get(player.getId());
        if (a == null) return;
        float p = progress(player, Mth.frac(age), a);
        float s = player.getMainArm() == HumanoidArm.RIGHT ? 1 : -1;
        boolean right = s > 0;
        var arm = right ? model.rightArm : model.leftArm;
        var off = right ? model.leftArm : model.rightArm;
        float alt = a.alternate ? -1 : 1;
        float wind = span(p, 0, 0.3F), hit = span(p, 0.3F, 0.55F);
        float blend = 1 - span(p, 0.75F, 1.0F); // ease back into the normal pose at the end
        float x = arm.xRot, y = arm.yRot, z = arm.zRot, twist = 0;
        float ox = off.xRot, oy = off.yRot, oz = off.zRot;
        switch (a.move) {
            case PIXEL_SLASH, DREAM_SLASH, ANTENNA_SLASH, CLAW_RAKE -> {
                x = Mth.lerp(hit, -2.2F, -0.7F);
                y = s * alt * Mth.lerp(hit, 0.9F, -0.9F);
                z = 0;
                twist = s * alt * Mth.lerp(hit, 0.45F, -0.5F);
            }
            case DAGGER_STAB, STAFF_JAB, GAUNTLET_PUNCH -> {
                float k = env(p, 0.35F, 0.5F, 0.9F);
                x = Mth.lerp(k, -0.6F, -1.65F);
                y = -s * 0.15F * k;
                twist = -s * 0.4F * k;
                ox = -0.5F * k;
            }
            case HAMMER_SMASH, GAUNTLET_SLAM -> {
                x = Mth.lerp(hit, -3.0F, -0.5F);
                y = -s * 0.25F;
                ox = x;
                oy = s * 0.45F;
                model.body.xRot += Mth.lerp(hit, -0.2F * wind, 0.45F);
            }
            case SCYTHE_SWEEP, SCYTHE_REAP -> {
                float turns = a.move == WeaponMove.SCYTHE_REAP ? 1.5F : 0.8F;
                x = -1.45F;
                y = s * Mth.lerp(span(p, 0.3F, 0.65F), 1.3F, -1.2F);
                z = s * 0.2F;
                ox = -1.2F;
                oy = y * 0.6F + s * 0.5F;
                twist = s * turns * Mth.lerp(span(p, 0.3F, 0.65F), 0.7F * wind, -0.7F);
            }
            case STAFF_CAST -> {
                float up = env(p, 0.3F, 0.55F, 0.7F), jab = span(p, 0.55F, 0.68F);
                x = Mth.lerp(jab, -2.95F * up, -1.55F);
                z = Mth.sin(p * Mth.TWO_PI * 2) * 0.3F * up;
                ox = -1.3F * up;
                oz = -s * 0.6F * up;
                model.head.xRot -= 0.25F * up;
            }
            case ANTENNA_BEAM -> {
                float kick = env(p - 0.2F, 0.08F, 0.12F, 0.45F);
                x = -1.57F + model.head.xRot - 0.45F * kick;
                y = model.head.yRot;
                ox = x;
                oy = model.head.yRot + s * 0.55F;
            }
            case CLAW_BLINK -> {
                x = -1.3F;
                y = -s * 0.7F;
                ox = -1.3F;
                oy = s * 0.7F;
                model.body.xRot += 0.35F * blend;
            }
            case GAUNTLET_HURL -> {
                x = Mth.lerp(hit, -0.2F - 0.4F * wind, -1.7F);
                z = s * Mth.lerp(hit, 0.7F * wind, 0);
                ox = -1.2F * (1 - hit);
                twist = s * Mth.lerp(hit, 0.7F * wind, -0.55F);
            }
        }
        arm.xRot = Mth.lerp(blend, arm.xRot, x);
        arm.yRot = Mth.lerp(blend, arm.yRot, y);
        arm.zRot = Mth.lerp(blend, arm.zRot, z);
        off.xRot = Mth.lerp(blend, off.xRot, ox);
        off.yRot = Mth.lerp(blend, off.yRot, oy);
        off.zRot = Mth.lerp(blend, off.zRot, oz);
        twist *= blend;
        model.body.yRot += twist;
        model.rightArm.yRot += twist;
        model.leftArm.yRot += twist;
        float cos = Mth.cos(twist), sin = Mth.sin(twist);
        model.rightArm.x = -5 * cos;
        model.rightArm.z = 5 * sin;
        model.leftArm.x = 5 * cos;
        model.leftArm.z = -5 * sin;
    }

    // ------------------------------------------------------------------ particles
    private static DustParticleOptions dust(int rgb, float size) {
        return new DustParticleOptions(new Vector3f((rgb >> 16 & 255) / 255F, (rgb >> 8 & 255) / 255F, (rgb & 255) / 255F), size);
    }

    private static void add(ClientLevel level, ParticleOptions o, Vec3 at, Vec3 motion) {
        level.addParticle(o, at.x, at.y, at.z, motion.x, motion.y, motion.z);
    }

    private static void particles(ClientLevel level, Player player, Act a, int age) {
        Vec3 look = player.getViewVector(1);
        Vec3 right = look.cross(new Vec3(0, 1, 0));
        right = right.lengthSqr() < 1.0E-4 ? new Vec3(1, 0, 0) : right.normalize();
        Vec3 up = right.cross(look);
        Vec3 eye = player.getEyePosition().add(0, -0.35, 0);
        Vec3 tip = eye.add(look.scale(1.5)).add(right.scale(0.25));
        float p = age / (float) a.move.ticks, next = (age + 1) / (float) a.move.ticks;
        var random = level.random;
        switch (a.move) {
            case PIXEL_SLASH -> {
                arc(level, eye, look, right, up, a, p, next, 1.9, dust(0x2FE08A, 1.0F), ParticleTypes.ELECTRIC_SPARK);
                if (p > 0.2F && p < 0.7F) { // forks of lightning jumping out of the swing
                    Vec3 at = tip;
                    for (int i = 0; i < 6; i++) {
                        at = at.add(look.scale(0.18)).add((random.nextDouble() - 0.5) * 0.4,
                                (random.nextDouble() - 0.5) * 0.4, (random.nextDouble() - 0.5) * 0.4);
                        add(level, dust(0xD8FFE8, 0.5F), at, Vec3.ZERO);
                    }
                }
            }
            case DREAM_SLASH -> {
                arc(level, eye, look, right, up, a, p, next, 2.0, dust(0x7A58E8, 1.3F), dust(0x48E0E8, 0.9F));
                if (p > 0.3F && p < 0.6F) add(level, ParticleTypes.END_ROD, tip, look.scale(0.08));
            }
            case ANTENNA_SLASH -> arc(level, eye, look, right, up, a, p, next, 1.9, dust(0x28D8FF, 1.1F), ParticleTypes.ELECTRIC_SPARK);
            case DAGGER_STAB -> {
                for (int i = 0; i < 5; i++) add(level, dust(0x50E060, 0.7F), eye.add(look.scale(0.8 + i * 0.3 + p)), Vec3.ZERO);
                if (age == 2) add(level, ParticleTypes.CRIT, tip.add(look.scale(0.6)), look.scale(0.5));
            }
            case HAMMER_SMASH -> {
                if (p < 0.4F) for (int i = 0; i < 2; i++) add(level, dust(0xFF5424, 1.2F),
                        eye.add(up.scale(0.9)).add((random.nextDouble() - 0.5) * 0.6, random.nextDouble() * 0.3, (random.nextDouble() - 0.5) * 0.6), Vec3.ZERO);
                if (age == a.move.ticks / 2) ring(level, player.position().add(look.x * 2, 0.15, look.z * 2), 1.2, 28,
                        ParticleTypes.FLAME, 0.22);
            }
            case CLAW_RAKE -> {
                for (int k = -1; k <= 1; k++) {
                    arc(level, eye.add(up.scale(k * 0.22)), look, right, up, a, p, next, 1.7, dust(0xD81828, 0.6F), null);
                }
            }
            case SCYTHE_SWEEP -> arc(level, eye, look, right, up, a, p, next, 2.5, dust(0xB445EE, 1.6F), dust(0xF8E8FF, 0.9F));
            case SCYTHE_REAP -> {
                if (p > 0.2F && p < 0.75F) {
                    for (int i = 0; i < 9; i++) { // a full disc of rose light
                        double ang = (p - 0.2 + i * 0.011) / 0.55 * Math.PI * 2;
                        Vec3 out = new Vec3(Math.cos(ang), 0, Math.sin(ang));
                        add(level, dust(i % 3 == 0 ? 0xF8E8FF : 0xB445EE, 1.5F), eye.add(out.scale(2.0 + i % 3 * 0.25)), out.scale(0.05));
                    }
                }
                if (age == a.move.ticks / 3) add(level, ParticleTypes.FLASH, tip, Vec3.ZERO);
            }
            case STAFF_JAB -> {
                if (p < 0.6F) for (int i = 0; i < 3; i++) add(level, dust(0xFF9828, 0.9F), tip.add(look.scale(p * 1.5 + i * 0.2)), Vec3.ZERO);
            }
            case STAFF_CAST -> {
                Vec3 head = eye.add(up.scale(0.9)).add(look.scale(0.8));
                for (int i = 0; i < 4 && p < 0.6F; i++) { // sparks spiralling into the orb
                    double ang = age * 0.9 + i * Math.PI / 2, r = 1.1 * (1 - p);
                    add(level, dust(i % 2 == 0 ? 0xFF9828 : 0xFFE860, 1.0F),
                            head.add(right.scale(Math.cos(ang) * r)).add(up.scale(Math.sin(ang) * r)), Vec3.ZERO);
                }
                if (age == (int) (a.move.ticks * 0.6F)) ring(level, head, 0.2, 20, ParticleTypes.ELECTRIC_SPARK, 0.6);
            }
            case ANTENNA_BEAM -> {
                for (int i = 0; i < 6 && p < 0.5F; i++) { // a helix round the beam as it leaves the blade
                    double d = 1 + age * 2.0 + i * 0.35, ang = d * 2.2;
                    add(level, i % 2 == 0 ? dust(0x28D8FF, 0.9F) : ParticleTypes.ELECTRIC_SPARK,
                            eye.add(look.scale(d)).add(right.scale(Math.cos(ang) * 0.35)).add(up.scale(Math.sin(ang) * 0.35)), Vec3.ZERO);
                }
            }
            case CLAW_BLINK -> {
                for (int i = 0; i < 6; i++) {
                    add(level, i % 2 == 0 ? dust(0xD81828, 1.2F) : ParticleTypes.SMOKE, player.position().add(
                            (random.nextDouble() - 0.5) * 0.8, random.nextDouble() * 1.8, (random.nextDouble() - 0.5) * 0.8), Vec3.ZERO);
                }
            }
            case GAUNTLET_PUNCH, GAUNTLET_HURL -> {
                for (int i = 0; i < 4; i++) add(level, dust(0x48A0FF, 1.1F), tip.add((random.nextDouble() - 0.5) * 0.4,
                        (random.nextDouble() - 0.5) * 0.4, (random.nextDouble() - 0.5) * 0.4), look.scale(0.1));
                if (age == a.move.ticks / 2) {
                    ring(level, tip.add(look.scale(0.6)), 0.3, 18, dust(0xD8F0FF, 1.0F), 0);
                    ring(level, tip.add(look.scale(1.1)), 0.6, 24, dust(0x48A0FF, 1.2F), 0);
                }
            }
            case GAUNTLET_SLAM -> {
                if (age >= a.move.ticks / 2 && age < a.move.ticks / 2 + 6) {
                    double r = 1 + (age - a.move.ticks / 2) * 1.1;
                    ring(level, player.position().add(0, 0.2, 0), r, (int) (r * 12), dust(0x48A0FF, 1.8F), 0);
                }
            }
        }
    }

    /** The sheet of particles the blade sweeps through between this tick and the next. */
    private static void arc(ClientLevel level, Vec3 eye, Vec3 look, Vec3 right, Vec3 up, Act a, float from, float to,
                            double reach, ParticleOptions body, ParticleOptions edge) {
        float f = Mth.clamp((from - 0.2F) / 0.5F, 0, 1), t = Mth.clamp((to - 0.2F) / 0.5F, 0, 1);
        if (t <= f) return;
        double alt = a.alternate ? -1 : 1;
        for (float k = f; k < t; k += 0.035F) {
            double ang = (0.5 - k) * 2.4 * alt; // across the view, falling from one shoulder to the other
            Vec3 dir = look.scale(Math.cos(ang)).add(right.scale(Math.sin(ang))).add(up.scale(Math.sin(ang) * 0.45));
            add(level, body, eye.add(dir.scale(reach)), Vec3.ZERO);
            add(level, body, eye.add(dir.scale(reach - 0.25)), Vec3.ZERO);
            if (edge != null) add(level, edge, eye.add(dir.scale(reach + 0.2)), Vec3.ZERO);
        }
    }

    private static void ring(ClientLevel level, Vec3 centre, double radius, int count, ParticleOptions o, double speed) {
        for (int i = 0; i < count; i++) {
            double ang = i * Math.PI * 2 / count;
            Vec3 out = new Vec3(Math.cos(ang), 0, Math.sin(ang));
            add(level, o, centre.add(out.scale(radius)), out.scale(speed));
        }
    }
}
