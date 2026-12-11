import unittest

from game_logic import calculate_score, finish_game, get_rank, restart_game, start_game


class ScoreTests(unittest.TestCase):
    def test_prd_example_and_ranks(self):
        result = dict(success=True, remaining_time=180, difficulty="NORMAL", escaped_rooms=3,
                      clues=16, hints=1, wrongs=2)
        self.assertEqual(calculate_score(result), 1910)
        result["success"] = False
        self.assertEqual(calculate_score(result), 1130)
        for score, rank in ((2000, "S"), (1999, "A"), (1700, "A"), (1699, "B"),
                            (1400, "B"), (1399, "C"), (0, "C")):
            self.assertEqual(get_rank(score, True)[0], rank)
        self.assertEqual(get_rank(9999, False)[0], "F")
        self.assertEqual(calculate_score(dict(result, escaped_rooms=0, clues=0, wrongs=10)), 0)

    def test_result_idempotency_and_restart(self):
        state = start_game("HARD", now=0)
        state["show_hotspots"] = False
        result = finish_game(state, "abandon", now=10)
        self.assertIs(finish_game(state, "timeout", now=60), result)
        new = restart_game("NORMAL", state, now=20)
        self.assertEqual(new["play_history"], [result])
        self.assertEqual(new["remaining_time"], 600)
        self.assertEqual(new["difficulty"], "NORMAL")
        self.assertFalse(new["show_hotspots"])
        self.assertFalse(new["result_recorded"])
