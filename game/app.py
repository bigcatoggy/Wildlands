"""Arcade renderer and main game loop. No offscreen terrain is simulated."""
from __future__ import annotations

from dataclasses import dataclass
import math
import secrets

import arcade

from . import art
from .config import (CHUNK_PIXELS, CHUNK_SIZE, PLAYER_SPEED,
                     RUN_MULTIPLIER, SAVE_INTERVAL, TILE_SIZE,
                     WINDOW_HEIGHT, WINDOW_TITLE, WINDOW_WIDTH)
from .noise import hash01
from .render_order import y_sort_key
from .savegame import read_save, write_save
from .world import World
from .zoom import change_zoom, smooth_zoom


@dataclass
class ChunkView:
    ground: arcade.SpriteList
    objects: list[arcade.Sprite]
    resource_sprites: dict[int, arcade.Sprite]


class SurvivalGame(arcade.Window):
    def __init__(self):
        super().__init__(WINDOW_WIDTH, WINDOW_HEIGHT, WINDOW_TITLE,
                         update_rate=1 / 60, draw_rate=1 / 60, vsync=True,
                         resizable=False)
        self.background_color = (20, 45, 55)
        state = read_save()
        self.world = World(
            (state or {}).get("seed", secrets.randbits(32)),
            removed=(state or {}).get("removed", {}),
            campfires=(state or {}).get("campfires", []),
        )
        if state and "player" in state:
            self.player_x, self.player_y = map(float, state["player"])
        else:
            self.player_x, self.player_y = self.world.safe_spawn()
        self.inventory = {"wood": 0, "stone": 0, "berries": 0}
        self.inventory.update((state or {}).get("inventory", {}))
        self.needs = {"hunger": 100.0, "thirst": 100.0}
        self.needs.update((state or {}).get("needs", {}))

        self.textures = self._build_textures()
        self.camera = arcade.Camera2D(position=(self.player_x, self.player_y),
                                      zoom=1.0)
        self.zoom_target = 1.0
        self.ui_camera = arcade.Camera2D(position=(self.width / 2, self.height / 2))
        self.player = arcade.Sprite(self.textures["player"], scale=2,
                                    center_x=self.player_x, center_y=self.player_y)
        # All interactive world objects and the player share ONE render list.
        # This makes Y ordering correct even when objects cross chunk borders.
        self.entities = arcade.SpriteList()
        self.entities.append(self.player)
        self.depth_order_dirty = True
        self.keys_down: set[int] = set()
        self.facing = (0, 1)
        self.views: dict[tuple[int, int], ChunkView] = {}
        self.visible_chunks: set[tuple[int, int]] = set()
        self.elapsed_since_save = 0.0
        self.message = "Explore, gather resources, and build a campfire!"
        self.message_timer = 7.0
        self.hud = arcade.Text("", 14, self.height - 24, arcade.color.WHITE,
                               font_size=13)
        self.instructions = arcade.Text(
            "WASD move | Shift sprint | E harvest | Q eat berries | "
            "C campfire | Mouse wheel zoom | R reset zoom | F5 save | Esc exit",
            14, 13, (233, 237, 225), font_size=12)
        self.status = arcade.Text("", 14, 40, (255, 237, 177), font_size=13)
        self._stream_chunks(4)

    @staticmethod
    def _build_textures() -> dict[str, arcade.Texture]:
        textures = {}

        for name in art.TERRAIN_COLORS:
            for variant in range(3):
                tag = f"{name}_{variant}"
                textures[tag] = arcade.Texture(
                    art.terrain_image(name, variant),
                    hash=f"wildlands_terrain_{tag}"
                )

        for variant in range(art.TREE_VARIANTS):
            tag = f"tree_{variant}"
            textures[tag] = arcade.Texture(
                art.object_image("tree", variant),
                hash=f"wildlands_obj_{tag}"
            )

        for name in ("berry", "rock", "campfire"):
            textures[name] = arcade.Texture(
                art.object_image(name),
                hash=f"wildlands_obj_{name}"
            )

        textures["player"] = arcade.Texture(
            art.player_image(),
            hash="wildlands_player"
        )

        return textures

    def _make_sprite(self, texture: arcade.Texture, tx: int, ty: int,
                     scale: float = 2.0, offset_y: float = 0.0) -> arcade.Sprite:
        return arcade.Sprite(texture, scale=scale,
                             center_x=(tx + 0.5) * TILE_SIZE,
                             center_y=(ty + 0.5) * TILE_SIZE + offset_y)

    def _build_chunk_view(self, cx: int, cy: int) -> ChunkView:
        chunk = self.world.get_chunk(cx, cy)
        ground = arcade.SpriteList(capacity=CHUNK_SIZE ** 2)
        objects: list[arcade.Sprite] = []
        resources: dict[int, arcade.Sprite] = {}
        for local_index, terrain in enumerate(chunk.tiles):
            tx = cx * CHUNK_SIZE + local_index % CHUNK_SIZE
            ty = cy * CHUNK_SIZE + local_index // CHUNK_SIZE
            variant = int(hash01(tx, ty, self.world.seed + 8821) * 3)
            ground.append(self._make_sprite(self.textures[f"{terrain}_{variant}"],
                                            tx, ty))
        for local_index, name in chunk.resources.items():
            tx = cx * CHUNK_SIZE + local_index % CHUNK_SIZE
            ty = cy * CHUNK_SIZE + local_index // CHUNK_SIZE
            if name == "tree":
                variant = int(hash01(tx, ty, self.world.seed + 27182)
                              * art.TREE_VARIANTS)
                # Tree texture 32x48 at 4x displays as 128x192 pixels.
                # Offset keeps the sprite's bottom at the same ground position
                # as before, preserving foot-based Y ordering.
                sprite = self._make_sprite(self.textures[f"tree_{variant}"],
                                           tx, ty, scale=4.0, offset_y=80)
            else:
                sprite = self._make_sprite(self.textures[name], tx, ty,
                                           offset_y=8)
            resources[local_index] = sprite
            objects.append(sprite)
            self.entities.append(sprite)
        for tx, ty in self.world.campfires_by_chunk.get((cx, cy), ()):
            sprite = self._make_sprite(self.textures["campfire"],
                                       tx, ty, offset_y=8)
            objects.append(sprite)
            self.entities.append(sprite)
        self.depth_order_dirty = True
        return ChunkView(ground, objects, resources)

    def _stream_chunks(self, budget: int = 2) -> None:
        cx = math.floor(self.player_x / CHUNK_PIXELS)
        cy = math.floor(self.player_y / CHUNK_PIXELS)
        # Only stream chunks covering the actual camera view at this zoom.
        rx = math.ceil(self.width / (2 * CHUNK_PIXELS * self.camera.zoom)) + 1
        ry = math.ceil(self.height / (2 * CHUNK_PIXELS * self.camera.zoom)) + 1
        wanted = {(x, y) for x in range(cx - rx, cx + rx + 1)
                  for y in range(cy - ry, cy + ry + 1)}
        if wanted != self.visible_chunks:
            for coord in list(self.views):
                if coord not in wanted:
                    # Unregister offscreen objects from the shared sprite batch;
                    # otherwise distant sprites accumulate in GPU memory.
                    view = self.views.pop(coord)
                    for sprite in view.objects:
                        sprite.remove_from_sprite_lists()
                    self.depth_order_dirty = True
            self.visible_chunks = wanted
        missing = sorted(wanted - self.views.keys(),
                         key=lambda p: (p[0] - cx)**2 + (p[1] - cy)**2)
        for key in missing[:budget]:
            self.views[key] = self._build_chunk_view(*key)
        self.world.forget_distant_chunks(wanted)

    def _walkable(self, px: float, py: float) -> bool:
        radius = 8.0
        for ox in (-radius, radius):
            for oy in (-radius, radius):
                tx = math.floor((px + ox) / TILE_SIZE)
                ty = math.floor((py + oy) / TILE_SIZE)
                if self.world.terrain_at(tx, ty) in ("water", "shallow"):
                    return False
        return True

    def on_update(self, dt: float) -> None:
        dt = min(dt, 0.05)
        ax = int(arcade.key.D in self.keys_down or arcade.key.RIGHT in self.keys_down) - \
             int(arcade.key.A in self.keys_down or arcade.key.LEFT in self.keys_down)
        ay = int(arcade.key.W in self.keys_down or arcade.key.UP in self.keys_down) - \
             int(arcade.key.S in self.keys_down or arcade.key.DOWN in self.keys_down)
        previous_player_y = self.player_y
        if ax or ay:
            length = math.hypot(ax, ay)
            dx, dy = ax / length, ay / length
            if abs(dx) >= abs(dy):
                self.facing = (1 if dx > 0 else -1, 0)
            else:
                self.facing = (0, 1 if dy > 0 else -1)
            sprint = arcade.key.LSHIFT in self.keys_down or arcade.key.RSHIFT in self.keys_down
            speed = PLAYER_SPEED * (RUN_MULTIPLIER if sprint else 1.0)
            sx, sy = dx * speed * dt, dy * speed * dt
            if self._walkable(self.player_x + sx, self.player_y):
                self.player_x += sx
            if self._walkable(self.player_x, self.player_y + sy):
                self.player_y += sy
            self.player.position = (self.player_x, self.player_y)
        # Horizontal movement doesn't change depth; avoid sorting needlessly.
        if self.player_y != previous_player_y:
            self.depth_order_dirty = True
        self.camera.position = (round(self.player_x), round(self.player_y))
        self.camera.zoom = smooth_zoom(self.camera.zoom, self.zoom_target, dt)
        self._stream_chunks(3)
        self.needs["hunger"] = max(0.0, self.needs["hunger"] - dt * 0.05)
        self.needs["thirst"] = max(0.0, self.needs["thirst"] - dt * 0.085)
        self.message_timer = max(0.0, self.message_timer - dt)
        self.elapsed_since_save += dt
        if self.elapsed_since_save >= SAVE_INTERVAL:
            self.save()
        self.hud.text = (
            f"HP 100  |  Hunger {self.needs['hunger']:.0f}  |  "
            f"Thirst {self.needs['thirst']:.0f}  |  "
            f"Wood {self.inventory['wood']}  Stone {self.inventory['stone']}  "
            f"Berries {self.inventory['berries']}  |  "
            f"Pos {math.floor(self.player_x / TILE_SIZE)},"
            f"{math.floor(self.player_y / TILE_SIZE)}  "
            f"Chunks {len(self.views)}  Zoom {self.camera.zoom:.2f}x")
        self.status.text = self.message if self.message_timer > 0 else ""

    def _notice(self, text: str) -> None:
        self.message = text
        self.message_timer = 3.0

    def harvest_nearest(self) -> None:
        px, py = self.player_x, self.player_y
        base_x = math.floor(px / TILE_SIZE)
        base_y = math.floor(py / TILE_SIZE)
        nearest: tuple[int, int, str] | None = None
        best_sq = (TILE_SIZE * 1.7) ** 2
        for ty in range(base_y - 2, base_y + 3):
            for tx in range(base_x - 2, base_x + 3):
                distance_sq = ((tx + 0.5) * TILE_SIZE - px) ** 2 + \
                              ((ty + 0.5) * TILE_SIZE - py) ** 2
                if distance_sq < best_sq:
                    kind = self.world.resource_at(tx, ty)
                    if kind:
                        best_sq = distance_sq
                        nearest = (tx, ty, kind)
        if not nearest:
            self._notice("No resource nearby. Move closer to a tree, rock, or bush.")
            return
        tx, ty, kind = nearest
        self.world.harvest(tx, ty)
        gained = {"tree": ("wood", 3), "rock": ("stone", 2),
                  "berry": ("berries", 3)}[kind]
        self.inventory[gained[0]] += gained[1]
        coord = (tx // CHUNK_SIZE, ty // CHUNK_SIZE)
        view = self.views.get(coord)
        if view:
            idx = (ty % CHUNK_SIZE) * CHUNK_SIZE + tx % CHUNK_SIZE
            sprite = view.resource_sprites.pop(idx, None)
            if sprite:
                sprite.remove_from_sprite_lists()
                view.objects.remove(sprite)
                self.depth_order_dirty = True
        self._notice(f"Collected +{gained[1]} {gained[0]}!")

    def eat_berries(self) -> None:
        if self.inventory["berries"] <= 0:
            self._notice("Find a berry bush and press E to harvest it.")
            return
        self.inventory["berries"] -= 1
        self.needs["hunger"] = min(100.0, self.needs["hunger"] + 18)
        self.needs["thirst"] = min(100.0, self.needs["thirst"] + 6)
        self._notice("You ate a handful of berries.")

    def craft_campfire(self) -> None:
        if self.inventory["wood"] < 5 or self.inventory["stone"] < 3:
            self._notice("Campfire needs 5 wood and 3 stone.")
            return
        tx = math.floor(self.player_x / TILE_SIZE) + self.facing[0]
        ty = math.floor(self.player_y / TILE_SIZE) + self.facing[1]
        if not self.world.place_campfire(tx, ty):
            self._notice("Can't build here. Choose an empty, dry tile.")
            return
        self.inventory["wood"] -= 5
        self.inventory["stone"] -= 3
        view = self.views.get((tx // CHUNK_SIZE, ty // CHUNK_SIZE))
        if view:
            sprite = self._make_sprite(self.textures["campfire"],
                                       tx, ty, offset_y=8)
            view.objects.append(sprite)
            self.entities.append(sprite)
            self.depth_order_dirty = True
        self._notice("Campfire built and will persist after saving!")

    def save(self) -> None:
        write_save(self.world, self.player_x, self.player_y,
                   self.inventory, self.needs)
        self.elapsed_since_save = 0.0

    def on_draw(self) -> None:
        self.clear()
        self.camera.use()
        # Ground remains below everything, independent of world Y.
        for view in self.views.values():
            view.ground.draw(pixelated=True)
        # In Arcade world coordinates, higher Y means farther 'behind'.
        # Sort by the feet (sprite.bottom), not the sprite's center.
        # One shared batch ensures correct order across chunk boundaries.
        if self.depth_order_dirty:
            self.entities.sort(key=y_sort_key, reverse=True)
            self.depth_order_dirty = False
        self.entities.draw(pixelated=True)
        self.ui_camera.use()
        self.hud.draw()
        self.instructions.draw()
        self.status.draw()

    def on_mouse_scroll(self, x: int, y: int,
                        scroll_x: float, scroll_y: float) -> None:
        # The zoom always moves towards the player at screen center.
        self.zoom_target = change_zoom(self.zoom_target, scroll_y)

    def on_key_press(self, key: int, modifiers: int) -> None:
        self.keys_down.add(key)
        if key == arcade.key.E:
            self.harvest_nearest()
        elif key == arcade.key.Q:
            self.eat_berries()
        elif key == arcade.key.C:
            self.craft_campfire()
        elif key == arcade.key.R:
            self.zoom_target = 1.0
        elif key == arcade.key.F5:
            self.save()
            self._notice("World saved!")
        elif key == arcade.key.ESCAPE:
            self.close()

    def on_key_release(self, key: int, modifiers: int) -> None:
        self.keys_down.discard(key)

    def on_close(self) -> None:
        self.save()
        super().on_close()
