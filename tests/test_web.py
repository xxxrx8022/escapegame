from importlib.util import find_spec
from pathlib import Path
import unittest

from game_data import ROOMS

ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(find_spec("streamlit"), "웹 테스트에는 Streamlit이 필요합니다.")
class WebTests(unittest.TestCase):
    def run_app(self):
        self.app.run(timeout=15)
        self.assertFalse(self.app.exception, self.app.exception)

    def press(self, label):
        next(button for button in self.app.button if button.label == label).click()
        self.run_app()

    def setUp(self):
        from streamlit.testing.v1 import AppTest

        self.app = AppTest.from_file(str(ROOT / "app.py"))
        self.run_app()
        self.app.toggle("widget_markers").set_value(False)
        self.app.toggle("widget_effects").set_value(False)
        self.run_app()
        for label in ("게임 시작", "프롤로그", "탐색 시작"):
            self.press(label)
        self.assertFalse(self.app.session_state["game"]["show_hotspots"])
        self.assertFalse(self.app.session_state["game"]["effects_enabled"])

    def test_full_escape_retry_and_history(self):
        for level, room in enumerate(ROOMS):
            for object_id in room["objects"]:
                self.app.button(object_id).click()
                self.run_app()
                self.assertIn(object_id, self.app.session_state["inspected"])
                self.assertIn("조사 완료", self.app.button(object_id).label)
                if object_id in ("L01_FRAME", "L02_DEVICE"):
                    next(button for button in self.app.button if button.label.endswith(" 사용")).click()
                    self.run_app()
                else:
                    # AppTest에서 Streamlit 내장 X는 위젯으로 노출되지 않는다.
                    self.app.session_state["dialog_request"] = None
                    self.run_app()
            run_number = self.app.session_state["run_number"]
            self.app.session_state[f"code_{run_number}_{level}"] = {
                "code": room["password"], "nonce": f"test-{level}",
            }
            self.run_app()
            if level < 2:
                self.app.session_state[f"scene_{run_number}_{level}_changed"] = {
                    "id": "exit", "nonce": f"door-{level}",
                }
                self.run_app()
                self.assertEqual(self.app.session_state["game"]["current_level"], level + 1)
        result = self.app.session_state["game"]["result"]
        self.assertTrue(result["success"])
        self.assertEqual(result["clues"], 16)
        self.press("결과 보기")
        self.press("빠른 재도전")
        self.press("탐색 시작")
        self.assertEqual(len(self.app.session_state["game"]["play_history"]), 1)
        self.press("포기")
        self.press("취소")
        self.assertEqual(self.app.session_state["screen"], "play")
        self.press("포기")
        self.press("확인")
        self.press("결과 보기")
        self.assertEqual(len(self.app.session_state["game"]["play_history"]), 2)
        self.press("기록 초기화")
        self.press("확인")
        self.assertEqual(self.app.session_state["game"]["play_history"], [])

    def test_timeout_with_dialog_open(self):
        self.press("힌트 요청")
        self.press("취소")
        self.assertEqual(self.app.session_state["game"]["hints_used"], 0)
        self.press("힌트 요청")
        self.press("확인")
        self.assertEqual(self.app.session_state["game"]["hints_used"], 1)
        self.press("벽지")
        self.app.session_state["game"]["start_time"] -= 601
        self.run_app()
        self.assertEqual(self.app.session_state["screen"], "ending")
        self.assertEqual(self.app.session_state["game"]["result"]["reason"], "timeout")
