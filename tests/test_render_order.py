"""Unit tests for global top-down draw order without a GPU."""
from types import SimpleNamespace
import unittest

from game.render_order import y_sort_key


class YOrderingTests(unittest.TestCase):
    def draw_order(self, sprites):
        return [sprite.name for sprite in sorted(
            sprites, key=y_sort_key, reverse=True)]

    def test_player_behind_tree_is_drawn_first(self):
        tree = SimpleNamespace(name="tree", bottom=128)
        player = SimpleNamespace(name="player", bottom=160)
        self.assertEqual(self.draw_order([tree, player]), ["player", "tree"])

    def test_player_in_front_of_tree_is_drawn_last(self):
        tree = SimpleNamespace(name="tree", bottom=128)
        player = SimpleNamespace(name="player", bottom=96)
        self.assertEqual(self.draw_order([player, tree]), ["tree", "player"])

    def test_uses_feet_not_center_of_tall_sprites(self):
        tree = SimpleNamespace(name="tree", bottom=128, center_y=176)
        player = SimpleNamespace(name="player", bottom=144, center_y=160)
        self.assertEqual(self.draw_order([tree, player]), ["player", "tree"])

    def test_cross_chunk_sorted_independently_of_input_order(self):
        sprites = [
            SimpleNamespace(name="rock", bottom=40),
            SimpleNamespace(name="tree", bottom=250),
            SimpleNamespace(name="player", bottom=100),
            SimpleNamespace(name="campfire", bottom=80),
            SimpleNamespace(name="berry", bottom=160),
        ]
        self.assertEqual(
            self.draw_order(sprites),
            ["tree", "berry", "player", "campfire", "rock"],
        )
        self.assertEqual(self.draw_order(list(reversed(sprites))),
                         self.draw_order(sprites))


if __name__ == "__main__":
    unittest.main()
