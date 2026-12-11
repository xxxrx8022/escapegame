import unittest

from game_data import CARD, PHOTO, ROOMS
from game_logic import add_item, check_password, inspect_object, next_level, start_game, use_item


class InventoryTests(unittest.TestCase):
    def test_consumption_and_unique_reward(self):
        state = start_game("NORMAL", now=0)
        self.assertFalse(add_item(state, CARD, now=1))
        for key in ROOMS[0]["objects"]:
            inspect_object(state, key, now=1)
        self.assertFalse(add_item(state, PHOTO, now=1))
        self.assertFalse(use_item(state, PHOTO, "L01_FRAME", now=1)[0])
        check_password(state, "472", now=1)
        next_level(state, now=1)
        for key in ROOMS[1]["objects"]:
            inspect_object(state, key, now=1)
        self.assertFalse(check_password(state, "863", now=1)[0])
        self.assertTrue(use_item(state, PHOTO, "L01_FRAME", now=1)[0])
        self.assertFalse(use_item(state, PHOTO, "L01_FRAME", now=1)[0])
        self.assertIn(PHOTO, state["used_items"])
        self.assertEqual(state["inventory"], [])
        self.assertTrue(check_password(state, "863", now=1)[0])
        self.assertFalse(check_password(state, "863", now=1)[0])
        self.assertEqual(state["inventory"], [CARD])
