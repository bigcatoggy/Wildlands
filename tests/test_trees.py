"""Deterministic tree spacing and procedural pixel-art smoke tests."""
import unittest

from game.art import TREE_VARIANTS, object_image
from game.config import CHUNK_SIZE
from game.noise import hash01
from game.world import World


class TreeTests(unittest.TestCase):
    def test_sparse_trees_do_not_touch_across_chunk_boundaries(self):
        world = World(778812)
        trees = set()
        old_density_count = 0
        for cy in range(-2, 3):
            for cx in range(-2, 3):
                chunk = world.get_chunk(cx, cy)
                for index, terrain in enumerate(chunk.tiles):
                    tx = cx * CHUNK_SIZE + index % CHUNK_SIZE
                    ty = cy * CHUNK_SIZE + index // CHUNK_SIZE
                    roll = hash01(tx, ty, world.seed + 9461)
                    if (terrain == "forest" and roll < 0.13 or
                            terrain in ("grass", "dry_grass", "dirt") and roll < 0.047):
                        old_density_count += 1
                for index, resource in chunk.resources.items():
                    if resource == "tree":
                        trees.add((cx * CHUNK_SIZE + index % CHUNK_SIZE,
                                   cy * CHUNK_SIZE + index // CHUNK_SIZE))

        self.assertGreater(len(trees), 5)
        self.assertLess(len(trees), old_density_count * 0.8)
        for tx, ty in trees:
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dx or dy:
                        self.assertNotIn((tx + dx, ty + dy), trees)

    def test_tree_generation_survives_chunk_unload(self):
        world = World(12547)
        before = dict(world.get_chunk(-3, 2).resources)
        world.forget_distant_chunks(set())
        self.assertEqual(before, world.get_chunk(-3, 2).resources)

    def test_tree_sprites_are_larger_and_have_variants(self):
        self.assertEqual(TREE_VARIANTS, 3)
        images = [object_image("tree", i) for i in range(TREE_VARIANTS)]
        self.assertTrue(all(image.size == (32, 48) for image in images))
        self.assertTrue(all(image.getbbox() for image in images))
        self.assertNotEqual(images[0].tobytes(), images[1].tobytes())
        self.assertEqual(object_image("rock").size, (16, 24))


if __name__ == "__main__":
    unittest.main()
