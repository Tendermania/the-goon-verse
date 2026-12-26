package com.nicoverse.client;

import com.nicoverse.entity.GeekPlan;
import com.nicoverse.net.Net;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.network.chat.Component;

/** Tell Geek Squad what to build, how big, where, and see what it will cost before he starts. */
public class GeekScreen extends Screen {
    private static final int W = 320, H = 214;
    private final int entity;
    private CompoundTag state;

    private GeekScreen(int entity, CompoundTag state) {
        super(Component.translatable("nicoverse.geek.menu"));
        this.entity = entity;
        this.state = state;
    }

    public static void show(Net.GeekMsg msg) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.screen instanceof GeekScreen s && s.entity == msg.entity()) {
            s.state = msg.state();
            s.rebuildWidgets();
        } else {
            mc.setScreen(new GeekScreen(msg.entity(), msg.state()));
        }
    }

    private void send(String action) {
        Net.geekAction(entity, action, state.copy());
    }

    private void set(String key, int value) {
        state.putInt(key, value);
        send("set");
    }

    private void button(int x, int y, int w, Component label, Runnable press) {
        addRenderableWidget(Button.builder(label, b -> press.run()).bounds(x, y, w, 16).build());
    }

    private static Component key(String k, Object... args) {
        return Component.translatable("nicoverse.geek." + k, args);
    }

    private void stepper(int x, int y, String name) {
        int v = state.getInt(name);
        int jump = hasShiftDown() ? 5 : 1;
        button(x + 62, y, 18, Component.literal("-"), () -> set(name, v - jump));
        button(x + 108, y, 18, Component.literal("+"), () -> set(name, v + jump));
    }

    @Override
    protected void init() {
        int x = (width - W) / 2 + 10, y = (height - H) / 2 + 22;
        int type = state.getInt("Type");
        button(x, y, 126, key("type." + GeekPlan.TYPES[type]), () -> set("Type", (type + 1) % GeekPlan.TYPES.length));
        int side = state.getInt("Side");
        button(x, y + 18, 126, key("side." + GeekPlan.SIDES[side]), () -> set("Side", (side + 1) % GeekPlan.SIDES.length));
        stepper(x, y + 36, "Distance");
        if (GeekPlan.TYPES[type].equals("import")) {
            ListTag files = state.getList("Files", Tag.TAG_STRING);
            String current = state.getString("File");
            int at = -1;
            for (int i = 0; i < files.size(); i++) if (files.getString(i).equals(current)) at = i;
            int next = at + 1;
            button(x, y + 54, 126, current.isEmpty() ? key("pick_file") : Component.literal(current), () -> {
                if (files.isEmpty()) return;
                state.putString("File", files.getString(next % files.size()));
                send("set");
            });
        } else {
            stepper(x, y + 54, "Width");
            stepper(x, y + 72, "Height");
            stepper(x, y + 90, "Length");
            String m = state.getString("Material");
            button(x, y + 108, 126, m.isEmpty() ? key("no_blocks") : Component.translatable(m), () -> send("material"));
        }
        button(x, y + 132, 62, key("preview"), () -> {
            send("preview");
            onClose();
        });
        boolean building = state.getBoolean("Building");
        button(x + 64, y + 132, 62, key(building ? "stop_build" : "build"), () -> send(building ? "stop" : "build"));
        button(x, y + 150, 62, key("take"), () -> send("take"));
        button(x + 64, y + 150, 62, key(state.getBoolean("Staying") ? "staying" : "following"), () -> send("follow"));
    }

    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float partialTick) {
        renderBackground(g);
        int left = (width - W) / 2, top = (height - H) / 2;
        g.fill(left, top, left + W, top + H, 0xE0101420);
        g.renderOutline(left, top, W, H, 0xFF30D0E0);
        g.drawString(font, title, left + 10, top + 8, 0xFF30D0E0);
        super.render(g, mouseX, mouseY, partialTick);
        int x = left + 10, y = top + 22;
        boolean imported = GeekPlan.TYPES[state.getInt("Type")].equals("import");
        String[] rows = imported ? new String[]{"Distance"} : new String[]{"Distance", "Width", "Height", "Length"};
        for (int i = 0; i < rows.length; i++) {
            int ry = y + 36 + i * 18 + 4;
            g.drawString(font, key(rows[i].toLowerCase()), x, ry, 0xFFFFFF);
            g.drawCenteredString(font, String.valueOf(state.getInt(rows[i])), x + 94, ry, 0xFFE060);
        }
        int rx = left + 150, ry = top + 24;
        g.drawString(font, key(state.getBoolean("Free") ? "needs_free" : "needs"), rx, ry, 0xFFFFFF);
        ListTag need = state.getList("Need", Tag.TAG_COMPOUND);
        for (int i = 0; i < need.size() && i < 12; i++) {
            CompoundTag e = need.getCompound(i);
            int have = e.getInt("Have"), n = e.getInt("Need");
            int color = state.getBoolean("Free") || have >= n ? 0x60E070 : 0xFF6060;
            g.drawString(font, font.plainSubstrByWidth(Component.translatable(e.getString("Name")).getString(), 104), rx, ry + 14 + i * 11, color);
            g.drawString(font, have + "/" + n, rx + 110, ry + 14 + i * 11, color);
        }
        if (need.size() > 12) g.drawString(font, "+" + (need.size() - 12), rx, ry + 146, 0xAAAAAA);
        if (state.getBoolean("Building")) g.drawString(font, key("left", state.getInt("Left")), rx, ry + 160, 0xFFE060);
        g.drawWordWrap(font, key(imported ? "help_import" : "help"), left + 10, top + H - 22, W - 20, 0x909090);
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
