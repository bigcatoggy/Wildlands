"""Deterministic, chunked, (practically) unbounded terrain and player changes."""
from dataclasses import dataclass
from .config import CHUNK_SIZE, TILE_SIZE
from .noise import fractal, hash01

# Sparse canopy trees. Values are per suitable terrain tile before spacing.
TREE_CHANCES = {
    "forest": 0.095,
    "grass": 0.036,
    "dry_grass": 0.036,
    "dirt": 0.036,
}
MAX_TREE_CHANCE = max(TREE_CHANCES.values())


@dataclass(slots=True)
class Chunk:
    cx: int
    cy: int
    tiles: list[str]
    resources: dict[int, str]  # local index = ly * CHUNK_SIZE + lx


class World:
    def __init__(self, seed: int, removed=None, campfires=None):
        self.seed = int(seed)
        self.removed: dict[str, set[int]] = {
            str(key): set(map(int, indices))
            for key, indices in (removed or {}).items()
        }
        self.campfires: set[tuple[int, int]] = {
            (int(x), int(y)) for x, y in (campfires or [])
        }
        self.campfires_by_chunk: dict[tuple[int, int], set[tuple[int, int]]] = {}
        for tx, ty in self.campfires:
            self.campfires_by_chunk.setdefault(self.chunk_coord(tx, ty), set()).add((tx, ty))
        self.chunks: dict[tuple[int, int], Chunk] = {}

    @staticmethod
    def chunk_coord(tx: int, ty: int) -> tuple[int, int]:
        return tx // CHUNK_SIZE, ty // CHUNK_SIZE

    @staticmethod
    def _index(tx: int, ty: int) -> int:
        return (ty % CHUNK_SIZE) * CHUNK_SIZE + tx % CHUNK_SIZE

    @staticmethod
    def _key(cx: int, cy: int) -> str:
        return f"{cx},{cy}"

    def _terrain(self, tx: int, ty: int) -> str:
        elevation = fractal(tx, ty, self.seed)
        moisture = fractal(tx + 82731, ty - 4832, self.seed + 734)
        if elevation < 0.32:
            return "water"
        if elevation < 0.385:
            return "shallow"
        if elevation < 0.425:
            return "sand"
        if elevation > 0.76:
            return "stone"
        if elevation > 0.675:
            return "dirt"
        if moisture < 0.33:
            return "dry_grass"
        if moisture > 0.56:
            return "forest"
        return "grass"

    def _tree_has_space(self, tx: int, ty: int, roll: float) -> bool:
        """Keep tree trunks at least two tiles apart, even across chunk borders.

        Competing candidate trees are resolved from coordinate hashes; no
        neighboring chunks must be generated, so results remain deterministic.
        """
        for ny in range(ty - 1, ty + 2):
            for nx in range(tx - 1, tx + 2):
                if nx == tx and ny == ty:
                    continue
                neighbor_roll = hash01(nx, ny, self.seed + 9461)
                if neighbor_roll >= MAX_TREE_CHANCE:
                    continue  # Avoid expensive terrain noise for most neighbors.
                neighbor_chance = TREE_CHANCES.get(self._terrain(nx, ny), 0.0)
                if neighbor_roll < neighbor_chance and (
                    neighbor_roll, nx, ny
                ) < (roll, tx, ty):
                    return False
        return True

    def _resource(self, tx: int, ty: int, terrain: str) -> str | None:
        roll = hash01(tx, ty, self.seed + 9461)
        tree_chance = TREE_CHANCES.get(terrain, 0.0)
        if roll < tree_chance and self._tree_has_space(tx, ty, roll):
            return "tree"

        # Preserve the original berry/rock frequencies for the terrain.
        if terrain == "forest":
            if tree_chance <= roll < tree_chance + 0.027:
                return "berry"
            if tree_chance + 0.027 <= roll < tree_chance + 0.047:
                return "rock"
        elif terrain in ("grass", "dry_grass", "dirt"):
            if tree_chance <= roll < tree_chance + 0.027:
                return "rock"
            if tree_chance + 0.027 <= roll < tree_chance + 0.047:
                return "berry"
        elif terrain in ("sand", "stone") and roll < 0.065:
            return "rock"
        return None

    def get_chunk(self, cx: int, cy: int) -> Chunk:
        coord = (cx, cy)
        if coord in self.chunks:
            return self.chunks[coord]
        tiles: list[str] = []
        resources: dict[int, str] = {}
        removed = self.removed.get(self._key(cx, cy), set())
        for ly in range(CHUNK_SIZE):
            for lx in range(CHUNK_SIZE):
                tx = cx * CHUNK_SIZE + lx
                ty = cy * CHUNK_SIZE + ly
                terrain = self._terrain(tx, ty)
                tiles.append(terrain)
                local_i = ly * CHUNK_SIZE + lx
                if local_i not in removed:
                    resource = self._resource(tx, ty, terrain)
                    if resource:
                        resources[local_i] = resource
        chunk = Chunk(cx, cy, tiles, resources)
        self.chunks[coord] = chunk
        return chunk

    def terrain_at(self, tx: int, ty: int) -> str:
        cx, cy = self.chunk_coord(tx, ty)
        return self.get_chunk(cx, cy).tiles[self._index(tx, ty)]

    def resource_at(self, tx: int, ty: int) -> str | None:
        cx, cy = self.chunk_coord(tx, ty)
        return self.get_chunk(cx, cy).resources.get(self._index(tx, ty))

    def harvest(self, tx: int, ty: int) -> str | None:
        cx, cy = self.chunk_coord(tx, ty)
        chunk = self.get_chunk(cx, cy)
        index = self._index(tx, ty)
        resource = chunk.resources.pop(index, None)
        if resource:
            self.removed.setdefault(self._key(cx, cy), set()).add(index)
        return resource

    def place_campfire(self, tx: int, ty: int) -> bool:
        if ((tx, ty) in self.campfires or
                self.terrain_at(tx, ty) in ("water", "shallow") or
                self.resource_at(tx, ty)):
            return False
        self.campfires.add((tx, ty))
        self.campfires_by_chunk.setdefault(self.chunk_coord(tx, ty), set()).add((tx, ty))
        return True

    def forget_distant_chunks(self, keep: set[tuple[int, int]]) -> None:
        for key in list(self.chunks):
            if key not in keep:
                del self.chunks[key]

    def safe_spawn(self) -> tuple[float, float]:
        """Search outward so we do not spawn inside a lake."""
        for radius in range(0, 81):
            for tx, ty in ((radius, i) for i in range(-radius, radius + 1)):
                if self.terrain_at(tx, ty) not in ("water", "shallow"):
                    return ((tx + 0.5) * TILE_SIZE, (ty + 0.5) * TILE_SIZE)
            for tx, ty in ((-radius, i) for i in range(-radius, radius + 1)):
                if self.terrain_at(tx, ty) not in ("water", "shallow"):
                    return ((tx + 0.5) * TILE_SIZE, (ty + 0.5) * TILE_SIZE)
            for tx, ty in ((i, radius) for i in range(-radius, radius + 1)):
                if self.terrain_at(tx, ty) not in ("water", "shallow"):
                    return ((tx + 0.5) * TILE_SIZE, (ty + 0.5) * TILE_SIZE)
            for tx, ty in ((i, -radius) for i in range(-radius, radius + 1)):
                if self.terrain_at(tx, ty) not in ("water", "shallow"):
                    return ((tx + 0.5) * TILE_SIZE, (ty + 0.5) * TILE_SIZE)
        return TILE_SIZE / 2, TILE_SIZE / 2
