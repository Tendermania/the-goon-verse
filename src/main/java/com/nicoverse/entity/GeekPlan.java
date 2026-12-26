package com.nicoverse.entity;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtIo;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.Tag;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BedBlock;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BedPart;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraftforge.fml.loading.FMLPaths;

import java.io.File;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/** Turns the menu's choices into a list of blocks to place. */
public final class GeekPlan {
    public static final String[] TYPES = {"wall", "floor", "bridge", "shelter", "tower", "stairs", "import"};
    public static final String[] SIDES = {"front", "behind", "left", "right"};
    public static final int LIMIT = 4096;

    public record Step(BlockPos pos, BlockState state) {
        /** Upper door halves and bed heads come free with their other half. */
        public boolean free() {
            return state.hasProperty(BlockStateProperties.DOUBLE_BLOCK_HALF)
                    && state.getValue(BlockStateProperties.DOUBLE_BLOCK_HALF) == DoubleBlockHalf.UPPER
                    || state.hasProperty(BedBlock.PART) && state.getValue(BedBlock.PART) == BedPart.HEAD;
        }
    }

    public int type, side, width = 7, height = 4, length = 7, distance = 3;
    public String file = "";

    public CompoundTag save() {
        CompoundTag t = new CompoundTag();
        t.putInt("Type", type);
        t.putInt("Side", side);
        t.putInt("Width", width);
        t.putInt("Height", height);
        t.putInt("Length", length);
        t.putInt("Distance", distance);
        t.putString("File", file);
        return t;
    }

    /** Also used on what the client sends, so everything is clamped. */
    public static GeekPlan load(CompoundTag t) {
        GeekPlan p = new GeekPlan();
        if (!t.contains("Width")) return p;
        p.type = Math.floorMod(t.getInt("Type"), TYPES.length);
        p.side = Math.floorMod(t.getInt("Side"), SIDES.length);
        p.width = clamp(t.getInt("Width"), 1, 32);
        p.height = clamp(t.getInt("Height"), 1, 32);
        p.length = clamp(t.getInt("Length"), 1, 48);
        p.distance = clamp(t.getInt("Distance"), 1, 24);
        p.file = t.getString("File");
        return p;
    }

    private static int clamp(int v, int lo, int hi) {
        return Math.max(lo, Math.min(hi, v));
    }

    public static File folder() {
        File dir = FMLPaths.CONFIGDIR.get().resolve("nicoverse/builds").toFile();
        dir.mkdirs();
        return dir;
    }

    /** Structure-block style .nbt files the owner dropped in the builds folder. */
    public static List<String> imports() {
        String[] names = folder().list((d, n) -> n.endsWith(".nbt"));
        if (names == null) return List.of();
        Arrays.sort(names);
        return Arrays.stream(names).map(n -> n.substring(0, n.length() - 4)).limit(64).toList();
    }

    /** The blocks to place, bottom layer first. {@code material} is used by every plan except imports. */
    public List<Step> steps(Level level, BlockPos from, Direction facing, BlockState material) {
        Direction out = switch (side) {
            case 1 -> facing.getOpposite();
            case 2 -> facing.getCounterClockWise();
            case 3 -> facing.getClockWise();
            default -> facing;
        };
        Direction across = out.getClockWise();
        List<Step> steps = new ArrayList<>();
        if (TYPES[type].equals("import")) {
            imported(level, from.relative(out, distance), out, steps);
            return steps;
        }
        BlockPos start = from.relative(out, distance);
        int half = width / 2;
        switch (TYPES[type]) {
            case "wall" -> {
                for (int y = 0; y < height; y++)
                    for (int x = 0; x < width; x++) add(steps, start.relative(across, x - half).above(y), material);
            }
            case "floor", "bridge" -> {
                for (int z = 0; z < length; z++)
                    for (int x = 0; x < width; x++) add(steps, start.relative(out, z).relative(across, x - half).below(), material);
            }
            case "shelter" -> {
                int w = Math.max(3, width), l = Math.max(3, length), h = Math.max(3, height);
                for (int y = 0; y < h; y++)
                    for (int z = 0; z < l; z++)
                        for (int x = 0; x < w; x++) {
                            boolean shell = x == 0 || x == w - 1 || z == 0 || z == l - 1 || y == h - 1;
                            boolean door = z == 0 && x == w / 2 && y < 2;
                            if (shell && !door) add(steps, start.relative(out, z).relative(across, x - w / 2).above(y), material);
                        }
            }
            case "tower" -> {
                for (int y = 0; y < height; y++) add(steps, start.above(y), material);
            }
            default -> { // stairs
                for (int z = 0; z < height; z++)
                    for (int x = 0; x < width; x++)
                        add(steps, start.relative(out, z).relative(across, x - half).above(z), material);
            }
        }
        return steps;
    }

    private static void add(List<Step> steps, BlockPos p, BlockState s) {
        if (steps.size() < LIMIT && s != null) steps.add(new Step(p, s));
    }

    private void imported(Level level, BlockPos start, Direction out, List<Step> steps) {
        if (!imports().contains(file)) return;
        try {
            CompoundTag nbt = NbtIo.readCompressed(new File(folder(), file + ".nbt"));
            ListTag size = nbt.getList("size", Tag.TAG_INT), palette = nbt.getList("palette", Tag.TAG_COMPOUND);
            var lookup = level.holderLookup(Registries.BLOCK);
            List<BlockState> states = new ArrayList<>();
            for (int i = 0; i < palette.size(); i++) states.add(NbtUtils.readBlockState(lookup, palette.getCompound(i)));
            // the file's +z runs away from you
            Rotation turn = switch (out) {
                case WEST -> Rotation.CLOCKWISE_90;
                case NORTH -> Rotation.CLOCKWISE_180;
                case EAST -> Rotation.COUNTERCLOCKWISE_90;
                default -> Rotation.NONE;
            };
            int half = size.getInt(0) / 2;
            ListTag blocks = nbt.getList("blocks", Tag.TAG_COMPOUND);
            for (int i = 0; i < blocks.size() && steps.size() < LIMIT; i++) {
                CompoundTag b = blocks.getCompound(i);
                ListTag at = b.getList("pos", Tag.TAG_INT);
                BlockState s = states.get(b.getInt("state"));
                if (s.isAir() || s.getBlock().asItem() == net.minecraft.world.item.Items.AIR || !s.getFluidState().isEmpty() && s.liquid()) continue;
                BlockPos rel = new BlockPos(at.getInt(0) - half, at.getInt(1), at.getInt(2)).rotate(turn);
                steps.add(new Step(start.offset(rel), s.rotate(turn)));
            }
            steps.sort(java.util.Comparator.comparingInt(s -> s.pos().getY()));
        } catch (Exception e) {
            com.mojang.logging.LogUtils.getLogger().warn("Could not read build {}", file, e);
            steps.clear();
        }
    }
}
