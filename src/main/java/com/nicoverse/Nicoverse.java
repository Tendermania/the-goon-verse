package com.nicoverse;

import com.nicoverse.net.Net;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;

@Mod(Nicoverse.ID)
public class Nicoverse {
    public static final String ID = "nicoverse";

    public Nicoverse() {
        Reg.register(FMLJavaModLoadingContext.get().getModEventBus());
        Net.init();
    }

    public static ResourceLocation id(String path) {
        return new ResourceLocation(ID, path);
    }
}
