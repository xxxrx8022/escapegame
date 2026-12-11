"""터미널에서 시작하는 방탈출 게임."""

from game_data import CARD, DIFFICULTIES, FAILURE_ENDING, ITEMS, PHOTO, PHOTO_TEXT, PROLOGUE, ROOMS, SUCCESS_ENDING, SYSTEM_MESSAGES
from game_logic import (
    check_password, clue_text, finish_game, get_hint, inspect_object, next_level, restart_game, tick, use_item,
)

RESULT_LABELS = {
    "difficulty": "난이도", "escaped_rooms": "탈출 공간", "elapsed": "실제 소요 시간(초)",
    "time_penalty": "시간 차감(초)", "remaining_time": "남은 시간(초)", "clues": "발견 단서",
    "hints": "사용 힌트", "wrongs": "오답", "score": "점수", "rank": "등급",
}
REASONS = {"success": "탈출 성공", "timeout": "시간 초과", "abandon": "플레이어가 복귀를 포기했습니다."}
INSTRUCTIONS = "공간을 조사하고 단서와 소지품을 모아 세 자리 암호를 푸세요. 세 공간이 10분을 공유합니다."
HISTORY_NOTICE = "이 세션에서만 전적을 유지합니다. 창을 닫거나 새 세션을 열면 기록이 사라질 수 있습니다."


def clock_text(seconds):
    """초를 받아 시:분:초 문자열로 반환한다."""
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours:02}:{minutes:02}:{seconds:02}"


def read_action(state, prompt):
    """입력 전후 타이머를 확인하고 유효한 입력 문자열을 반환한다."""
    if not tick(state):
        return None
    response = input(prompt).strip()
    return response if tick(state) else None


def print_history(state):
    """현재 세션의 최고점과 누적 전적을 터미널에 출력하고 None을 반환한다."""
    history = state["play_history"] if state else []
    print(f"최고 점수 {state['high_score'] if state else 0}점 · {len(history)}전 "
          f"{sum(row['success'] for row in history)}승")
    for index, row in enumerate(history, 1):
        print(f"{index}. {row['difficulty']} · {REASONS[row['reason']]} · {row['rank']} · {row['score']}점")
    print(HISTORY_NOTICE)


def explore(state):
    """명령을 읽고 공통 규칙을 호출하며 결과가 확정되면 None을 반환한다."""
    while tick(state):
        level = state["current_level"]
        room = ROOMS[level]
        visual = state["room_states"][level]
        keys = list(room["objects"])
        # 출력 영역
        warning = " · 시간 경고" if state["remaining_time"] <= 60 else ""
        print(f"\nLEVEL {level:02} · {room['title']} · {clock_text(state['remaining_time'])}{warning}")
        if visual["changed"]:
            print(room["change"])
        for index, obj in enumerate(room["objects"].values(), 1):
            print(f"{index}. {obj[0]}")
        print("소지품:", ", ".join(ITEMS[item] for item in state["inventory"]) or "없음")
        print("노트 / 힌트 / 사진 / 사용 / 암호 / 이동 / 포기 / 재시작")
        # 입력 영역
        action = read_action(state, "> ")
        if action is None:
            break
        # 처리 영역 · 공통 함수가 조건을 검증하고 진행을 변경한다.
        if action in [str(number) for number in range(1, len(keys) + 1)]:
            result = inspect_object(state, keys[int(action) - 1])
            if result:
                print(result[0], result[1])
        elif action == "노트":
            for previous in ROOMS:
                for key, obj in previous["objects"].items():
                    if key in state["discovered_clues"]:
                        print(obj[0], clue_text(state["difficulty"], key, obj[2]))
            for hint_level, hint in state["hint_history"]:
                print(f"LEVEL {hint_level:02} 힌트 · {hint}")
        elif action == "사진" and (PHOTO in state["inventory"] or PHOTO in state["used_items"]):
            print(PHOTO_TEXT)
        elif action == "사용" and level in (1, 2):
            item, target = (PHOTO, "L01_FRAME") if level == 1 else (CARD, "L02_DEVICE")
            print(use_item(state, item, target)[1])
        elif action == "힌트":
            print(f"남은 힌트 {state['hints_remaining']}회")
            if read_action(state, "힌트를 요청할까요? (y/N) ") == "y":
                print(get_hint(state, level)[1])
        elif action == "암호" and visual["changed"]:
            password = read_action(state, "세 자리 암호 > ")
            if password is not None:
                print(check_password(state, password)[1])
        elif action == "이동":
            print("다음 공간으로 이동합니다." if next_level(state) else "아직 이동할 수 없습니다.")
        elif action in {"포기", "재시작"}:
            if read_action(state, f"{action}할까요? 현재 판은 포기로 기록됩니다. (y/N) ") == "y":
                finish_game(state, "abandon")
                return action == "재시작"
        else:
            print("현재 공간에서 실행할 수 없는 명령입니다.")
    return False


def main():
    """메인에서 결과까지의 화면 흐름을 실행한다. 입력이 끝나면 종료한다."""
    state = None
    retry = None
    while True:
        if retry is None:
            print("\n노답탈출 / BACKROOMS\nSYSTEM ERROR: REALITY NOT FOUND")
            command = input("시작 / 방법 / 기록 / 기록 초기화 / 종료 > ").strip()
            if command == "종료":
                return
            if command == "방법":
                print(INSTRUCTIONS)
            elif command == "기록":
                print_history(state)
            elif command == "기록 초기화" and state and input("기록을 초기화할까요? (y/N) ").strip() == "y":
                state["play_history"].clear()
                state["high_score"] = 0
            if command != "시작":
                continue
            difficulty = input("EASY / NORMAL / HARD > ").strip().upper()
            if difficulty not in DIFFICULTIES:
                continue
        else:
            difficulty = retry
            retry = None
        print("\n".join(PROLOGUE))
        input("Enter · 탐색 시작 ")
        state = restart_game(difficulty, state)
        restart = explore(state)
        result = state["result"]
        if result["success"]:
            print("\n".join(SYSTEM_MESSAGES))
        print("\n".join(SUCCESS_ENDING if result["success"] else FAILURE_ENDING))
        print(REASONS[result["reason"]], result["title"])
        for key, label in RESULT_LABELS.items():
            print(f"{label} {result[key]}")
        print_history(state)
        choice = "재도전" if restart else input("재도전 / 난이도 / 메인 / 종료 > ").strip()
        if choice == "재도전":
            retry = difficulty
        elif choice == "난이도":
            choice = input("EASY / NORMAL / HARD > ").strip().upper()
            if choice in DIFFICULTIES:
                retry = choice
        elif choice == "종료":
            return


if __name__ == "__main__":
    try:
        main()
    except (EOFError, KeyboardInterrupt):
        print("\n게임을 종료합니다.")
