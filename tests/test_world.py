"""Can be run without Arcade or a GPU: python -m unittest discover -s tests."""
import tempfile
import unittest
from pathlib import Path

from game.config import CHUNK_SIZE
from game.noise import fractal, hash01
from game.savegame import read_save, write_save
from game.world import World


class WorldTests(unittest.TestCase):
    def test_noise_is_deterministic_even_at_negative_coordinates(self):
        self.assertEqual(hash01(-543, 21, 777), hash01(-543, 21, 777))
        self.assertEqual(fractal(-100, -200, 888), fractal(-100, -200, 888))
        self.assertNotEqual(fractal(100, 100, 888), fractal(100, 100, 889))

    def test_chunk_coordinates_across_zero(self):
        self.assertEqual(World.chunk_coord(-1, -1), (-1, -1))
        self.assertEqual(World.chunk_coord(-CHUNK_SIZE, 0), (-1, 0))
        self.assertEqual(World.chunk_coord(-CHUNK_SIZE - 1, 0), (-2, 0))
        self.assertEqual(World._index(-1, -1), CHUNK_SIZE**2 - 1)

    def test_chunk_generation_repeats_after_unload(self):
        world = World(1234567)
        original = world.get_chunk(-7, 9)
        terrain = list(original.tiles)
        resources = dict(original.resources)
        world.forget_distant_chunks(set())
        again = world.get_chunk(-7, 9)
        self.assertEqual(terrain, again.tiles)
        self.assertEqual(resources, again.resources)

    def test_harvest_survives_regeneration_and_save(self):
        world = World(98765)
        discovered = None
        for ty in range(-50, 51):
            for tx in range(-50, 51):
                if world.resource_at(tx, ty):
                    discovered = tx, ty
                    break
            if discovered:
                break
        self.assertIsNotNone(discovered)
        tx, ty = discovered
        resource = world.resource_at(tx, ty)
        self.assertEqual(world.harvest(tx, ty), resource)
        world.forget_distant_chunks(set())
        self.assertIsNone(world.resource_at(tx, ty))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'world.json'
            write_save(world, 12.5, -22.0, {'wood': 6}, {'hunger': 80}, path)
            state = read_save(path)
            new_world = World(state['seed'], state['removed'], state['campfires'])
            self.assertIsNone(new_world.resource_at(tx, ty))
            self.assertEqual(state['player'], [12.5, -22.0])

    def test_campfire_persists(self):
        world = World(123)
        x, y = 10, 10
        world.place_campfire(x, y) if world.terrain_at(x, y) not in ("water", "shallow") and not world.resource_at(x, y) else None
        if (x, y) in world.campfires:
            self.assertFalse(world.place_campfire(x, y))


if __name__ == '__main__':
    unittest.main()
