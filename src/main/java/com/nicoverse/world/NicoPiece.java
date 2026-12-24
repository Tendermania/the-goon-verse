package com.nicoverse.world;

import com.nicoverse.Reg;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.StructureManager;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.chunk.ChunkGenerator;
import net.minecraft.world.level.levelgen.structure.BoundingBox;
import net.minecraft.world.level.levelgen.structure.StructurePiece;
import net.minecraft.world.level.levelgen.structure.pieces.StructurePieceSerializationContext;

public class NicoPiece extends StructurePiece {
    private final String kind;
    private final BlockPos anchor;

    public NicoPiece(String kind, BlockPos anchor) {
        super(Reg.PIECE.get(), 0, Landmarks.bounds(kind, anchor));
        this.kind = kind;
        this.anchor = anchor;
    }

    public NicoPiece(CompoundTag tag) {
        super(Reg.PIECE.get(), tag);
        kind = tag.getString("Kind");
        anchor = BlockPos.of(tag.getLong("Anchor"));
    }

    @Override
    protected void addAdditionalSaveData(StructurePieceSerializationContext ctx, CompoundTag tag) {
        tag.putString("Kind", kind);
        tag.putLong("Anchor", anchor.asLong());
    }

    @Override
    public void postProcess(WorldGenLevel level, StructureManager structures, ChunkGenerator gen, RandomSource random,
                            BoundingBox chunk, ChunkPos chunkPos, BlockPos pos) {
        Landmarks.build(kind, new Canvas(level, anchor, chunk));
    }
}
