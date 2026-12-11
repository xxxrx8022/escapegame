import unittest

from game_data import ROOMS
from game_logic import calculate_time, check_password, get_hint, inspect_object, start_game, tick


class TimerTests(unittest.TestCase):
    def test_expiration_blocks_actions(self):
        state = start_game("NORMAL", now=100)
        self.assertEqual(calculate_time(100, 680, 10), 10)
        self.assertTrue(tick(state, now=699.9))
        self.assertEqual(state["remaining_time"], 1)
        self.assertIsNone(inspect_object(state, "L00_PHOTO", now=700))
        self.assertFalse(get_hint(state, 0, now=700)[0])
        self.assertEqual(state["result"]["reason"], "timeout")
        self.assertEqual(state["inventory"], [])
        self.assertEqual(state["hints_used"], 0)
        self.assertFalse(tick(state, now=701))
        self.assertEqual(len(state["play_history"]), 1)

    def test_difficulty_and_wrong_password_penalties(self):
        for name, hints, penalty in (("EASY", 5, 0), ("NORMAL", 3, 10), ("HARD", 1, 20)):
            with self.subTest(name=name):
                state = start_game(name, now=0)
                self.assertEqual(state["hints_remaining"], hints)
                for key in ROOMS[0]["objects"]:
                    inspect_object(state, key, now=1)
                check_password(state, "999", now=590)
                self.assertEqual(state["wrong_attempts"], 1)
                self.assertEqual(state["time_penalty"], penalty)
                self.assertEqual(state["game_status"], "failed" if penalty else "playing")
