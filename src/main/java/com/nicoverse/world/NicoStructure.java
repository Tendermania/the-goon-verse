package com.nicoverse.world;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.nicoverse.Reg;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureType;

import java.util.Optional;

public class NicoStructure extends Structure {
    public static final Codec<NicoStructure> CODEC = RecordCodecBuilder.create(i -> i.group(
            settingsCodec(i), Codec.STRING.fieldOf("kind").forGetter(s -> s.kind)).apply(i, NicoStructure::new));

    private final String kind;

    public NicoStructure(StructureSettings settings, String kind) {
        super(settings);
        this.kind = kind;
    }

    @Override
    protected Optional<GenerationStub> findGenerationPoint(GenerationContext ctx) {
        int x = ctx.chunkPos().getMiddleBlockX(), z = ctx.chunkPos().getMiddleBlockZ();
        int y = ctx.chunkGenerator().getFirstOccupiedHeight(x, z, Heightmap.Types.WORLD_SURFACE_WG,
                ctx.heightAccessor(), ctx.randomState());
        if (y < ctx.chunkGenerator().getSeaLevel()) return Optional.empty();
        BlockPos anchor = new BlockPos(x, y, z);
        return Optional.of(new GenerationStub(anchor, builder -> builder.addPiece(new NicoPiece(kind, anchor))));
    }

    @Override
    public StructureType<?> type() {
        return Reg.STRUCTURE.get();
    }
}
