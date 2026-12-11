import unittest

from game_data import CARD, PHOTO, ROOMS
from game_logic import check_password, get_hint, inspect_object, next_level, start_game, use_item


class PuzzleTests(unittest.TestCase):
    def test_all_rooms_and_space_changes(self):
        state = start_game("NORMAL", now=0)
        self.assertFalse(next_level(state, now=1))
        for key in ("L00_WALL", "L00_LIGHT"):
            inspect_object(state, key, now=1)
        self.assertFalse(state["room_states"][0]["changed"])
        inspect_object(state, "L00_CARPET", now=1)
        self.assertTrue(state["room_states"][0]["changed"])
        inspect_object(state, "L00_NOTE", now=1)
        self.assertFalse(check_password(state, "472", now=1)[0])
        for level, password in enumerate(("472", "863", "961")):
            if level == 1:
                self.assertTrue(use_item(state, PHOTO, "L01_FRAME", now=2)[0])
                self.assertIn("3", inspect_object(state, "L01_TV", now=2)[1])
                self.assertEqual(inspect_object(state, "L01_FRAME", now=2)[2], "items/bedroom_photo.webp")
            if level == 2:
                self.assertTrue(use_item(state, CARD, "L02_DEVICE", now=2)[0])
            for key in ROOMS[level]["objects"]:
                inspect_object(state, key, now=3)
                inspect_object(state, key, now=3)
            self.assertTrue(state["room_states"][level]["changed"])
            self.assertTrue(check_password(state, password, now=4)[0])
            self.assertFalse(check_password(state, password, now=4)[0])
            if level < 2:
                self.assertTrue(next_level(state, now=5))
        self.assertTrue(state["result"]["success"])
        self.assertEqual(state["escaped_rooms"], 3)
        self.assertEqual(len(state["discovered_clues"]), 16)
        self.assertEqual(len(state["play_history"]), 1)

    def test_invalid_attempts_and_hints(self):
        state = start_game("EASY", now=0)
        self.assertFalse(check_password(state, "123", now=1)[0])
        for key in ROOMS[0]["objects"]:
            inspect_object(state, key, now=1)
        for entry in ("", " 472", "47", "a72", "४७२"):
            self.assertFalse(check_password(state, entry, now=1)[0])
        self.assertEqual(state["wrong_attempts"], 0)
        for _ in range(3):
            self.assertTrue(get_hint(state, 0, now=1)[0])
        self.assertEqual(get_hint(state, 0, now=1), (False, ROOMS[0]["hints"][-1]))
        self.assertEqual(state["hints_remaining"], 2)
        self.assertEqual(state["time_penalty"], 0)
        hard = start_game("HARD", now=0)
        self.assertTrue(get_hint(hard, 0, now=1)[0])
        self.assertFalse(get_hint(hard, 0, now=1)[0])
        self.assertEqual(hard["hints_used"], 1)
