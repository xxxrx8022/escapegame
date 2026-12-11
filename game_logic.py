"""콘솔과 웹에서 함께 사용하는 게임 규칙."""

from math import ceil, floor
import re
from time import monotonic

from game_data import CARD, DETAIL, DIFFICULTIES, LIMIT, PHOTO, ROOMS


def start_game(difficulty, *, now=None):
    """난이도 이름과 선택적 시작 시각을 받아 새 진행 상태 딕셔너리를 반환한다."""
    return {
        "current_level": 0, "difficulty": difficulty,
        "start_time": monotonic() if now is None else now, "remaining_time": LIMIT,
        "time_penalty": 0, "inventory": [], "discovered_clues": set(), "used_items": set(),
        "room_states": {index: {"changed": False, "unlocked": False} for index in range(len(ROOMS))},
        "hints_remaining": DIFFICULTIES[difficulty]["hints"], "hints_used": 0, "hint_history": [],
        "wrong_attempts": 0, "score": 0, "game_status": "playing", "result_recorded": False,
        "play_history": [], "high_score": 0, "show_hotspots": True, "effects_enabled": True,
        "escaped_rooms": 0, "result": None,
    }


def restart_game(difficulty, previous, *, now=None):
    """이전 상태의 전적과 화면 설정을 이어받은 새 진행 상태를 반환한다."""
    state = start_game(difficulty, now=now)
    if previous:
        for key in ("play_history", "high_score", "show_hotspots", "effects_enabled"):
            state[key] = previous[key]
    return state


def calculate_time(start, current, penalty):
    """시작·현재 시각과 누적 차감 초를 받아 실제로 남은 초를 반환한다."""
    return max(0, LIMIT - max(0, current - start) - penalty)


def tick(state, *, now=None):
    """진행 중 타이머를 갱신하고 행동을 계속할 수 있으면 True를 반환한다."""
    if state["game_status"] != "playing":
        return False
    current = monotonic() if now is None else now
    remaining = calculate_time(state["start_time"], current, state["time_penalty"])
    # 1초 미만이 남았을 때 0초가 먼저 표시되지 않도록 올림한다.
    state["remaining_time"] = ceil(remaining)
    if remaining == 0:
        finish_game(state, "timeout", now=current)
        return False
    return True


def clue_text(difficulty, object_id, default):
    """난이도와 조사 대상에 맞는 설명 문자열을 반환한다."""
    easy, hard = DETAIL.get(object_id, (default, default))
    return {"EASY": easy, "NORMAL": default, "HARD": hard}[difficulty]


def add_item(state, item, *, now=None):
    """현재 공간의 획득 조건을 확인하고 새 아이템을 넣었으면 True를 반환한다."""
    if not tick(state, now=now) or item in state["inventory"] or item in state["used_items"]:
        return False
    level = state["current_level"]
    if not ((level == 0 and item == PHOTO) or
            (level == 1 and item == CARD and state["room_states"][1]["unlocked"])):
        return False
    state["inventory"].append(item)
    return True


def check_anomaly(state, *, now=None):
    """현재 공간의 변화 조건을 반영하고 변화가 적용된 상태인지 반환한다."""
    if not tick(state, now=now):
        return False
    level = state["current_level"]
    changed = (
        {"L00_WALL", "L00_LIGHT", "L00_CARPET"} <= state["discovered_clues"],
        PHOTO in state["used_items"],
        CARD in state["used_items"],
    )[level]
    state["room_states"][level]["changed"] = changed
    return changed


def inspect_object(state, object_id, *, now=None):
    """현재 공간의 대상 ID를 조사하고 (이름, 설명, 이미지 경로)를 반환한다."""
    current = monotonic() if now is None else now
    if not tick(state, now=current):
        return None
    room = ROOMS[state["current_level"]]
    obj = room["objects"].get(object_id)
    if obj is None:
        return None
    title, kind, description, _, image = obj
    # 집합에 같은 ID를 여러 번 넣어도 한 단서로 기록된다.
    if kind in {"required", "optional"}:
        state["discovered_clues"].add(object_id)
    if object_id == "L00_PHOTO":
        add_item(state, PHOTO, now=current)
    check_anomaly(state, now=current)
    if object_id == "L01_FRAME" and PHOTO in state["used_items"]:
        title, description, image = "사진이 끼워진 액자", "사진 속 침실을 다시 확인할 수 있다.", "items/bedroom_photo.webp"
    if object_id == "L02_DEVICE" and CARD in state["used_items"]:
        description = room["change"]
    return title, clue_text(state["difficulty"], object_id, description), image


def use_item(state, item, target, *, now=None):
    """지정 대상에 소지품을 사용하고 (성공 여부, 안내 문구)를 반환한다."""
    current = monotonic() if now is None else now
    if not tick(state, now=current):
        return False, "게임이 종료되었습니다."
    allowed = {1: (PHOTO, "L01_FRAME"), 2: (CARD, "L02_DEVICE")}
    if allowed.get(state["current_level"]) != (item, target) or item not in state["inventory"]:
        return False, "이 대상에 사용할 수 있는 소지품이 없습니다."
    state["inventory"].remove(item)
    state["used_items"].add(item)
    check_anomaly(state, now=current)
    return True, ROOMS[state["current_level"]]["change"]


def check_conditions(state, *, now=None):
    """필수 단서와 아이템 조건을 확인해 (충족 여부, 안내 문구)를 반환한다."""
    if not tick(state, now=now):
        return False, "게임이 종료되었습니다."
    level = state["current_level"]
    required = {key for key, obj in ROOMS[level]["objects"].items() if obj[1] == "required"}
    if not required <= state["discovered_clues"]:
        return False, "필수 단서를 더 조사해야 합니다."
    item_ready = (PHOTO in state["inventory"], PHOTO in state["used_items"], CARD in state["used_items"])
    if not item_ready[level]:
        return False, ("낡은 사진을 찾아야 합니다.", "액자에 사진을 넣어야 합니다.", "복귀 장치에 카드를 삽입해야 합니다.")[level]
    return True, ""


def apply_penalty(state, difficulty, *, now=None):
    """진행 중 난이도에 해당하는 초를 차감하고 상태를 반환한다."""
    current = monotonic() if now is None else now
    if tick(state, now=current):
        state["time_penalty"] += DIFFICULTIES[difficulty]["penalty"]
        tick(state, now=current)
    return state


def check_password(state, password, *, now=None):
    """입력과 선행 조건을 검사하고 (정답 여부, 안내 문구)를 반환한다."""
    current = monotonic() if now is None else now
    allowed, message = check_conditions(state, now=current)
    if not allowed:
        return False, message
    level = state["current_level"]
    room_state = state["room_states"][level]
    if room_state["unlocked"]:
        return False, "이미 잠금이 해제되었습니다."
    if not re.fullmatch(r"[0-9]{3}", password):
        return False, "숫자 세 자리를 입력하세요."
    # 형식과 선행 조건을 통과한 입력만 실제 오답 횟수에 반영한다.
    if password != ROOMS[level]["password"]:
        state["wrong_attempts"] += 1
        apply_penalty(state, state["difficulty"], now=current)
        return False, "암호가 일치하지 않습니다."
    room_state["unlocked"] = True
    state["escaped_rooms"] += 1
    if level == 1:
        add_item(state, CARD, now=current)
        return True, "기억 검증 완료. 현실 복귀 카드를 획득했습니다."
    if level == 2:
        finish_game(state, "success", now=current)
        return True, "현실 복원 중"
    return True, "공간 검증 완료. 문을 통과할 수 있습니다."


def get_hint(state, level, *, now=None):
    """확인된 요청을 처리하고 (새 힌트 지급 여부, 문구)를 반환한다."""
    if not tick(state, now=now) or level != state["current_level"]:
        return False, "현재 공간에서만 힌트를 요청할 수 있습니다."
    stages = ROOMS[level]["hints"]
    seen = [message for room, message in state["hint_history"] if room == level]
    if len(seen) == len(stages):
        return False, seen[-1]
    if state["hints_remaining"] == 0:
        return False, "남은 힌트가 없습니다."
    hint = stages[len(seen)]
    state["hints_remaining"] -= 1
    state["hints_used"] += 1
    state["hint_history"].append((level, hint))
    return True, hint


def next_level(state, *, now=None):
    """잠금 해제와 시간을 확인하고 다음 공간으로 이동했으면 True를 반환한다."""
    if not tick(state, now=now):
        return False
    level = state["current_level"]
    if level < len(ROOMS) - 1 and state["room_states"][level]["unlocked"]:
        state["current_level"] += 1
        return True
    return False


def calculate_score(result):
    """플레이 집계 딕셔너리에서 0점 이상인 최종 점수를 계산한다."""
    bonus = 0
    if result["success"]:
        bonus = 500 + result["remaining_time"] + DIFFICULTIES[result["difficulty"]]["bonus"]
    return max(0, result["escaped_rooms"] * 300 + result["clues"] * 20
               - result["hints"] * 50 - result["wrongs"] * 20 + bonus)


def get_rank(score, success):
    """점수와 성공 여부에 해당하는 (등급, 칭호)를 반환한다."""
    if not success:
        return "F", "공간에 남겨진 자"
    for boundary, grade, title in ((2000, "S", "현실의 해독자"), (1700, "A", "공간의 탐험가"),
                                   (1400, "B", "기억의 생존자"), (0, "C", "간신히 돌아온 자")):
        if score >= boundary:
            return grade, title


def update_history(state, result):
    """현재 판의 결과를 한 번만 저장하고 세션의 전적 목록을 반환한다."""
    if not state["result_recorded"]:
        state["play_history"].append(result)
        state["high_score"] = max(state["high_score"], result["score"])
        state["result_recorded"] = True
    return state["play_history"]


def finish_game(state, reason, *, now=None):
    """종료 사유와 종료 시각으로 결과를 확정하고 같은 판에서는 기존 결과를 반환한다."""
    if state["result"] is not None:
        return state["result"]
    current = monotonic() if now is None else now
    remaining = calculate_time(state["start_time"], current, state["time_penalty"])
    if remaining == 0:
        reason = "timeout"
    if reason == "success" and not all(room["unlocked"] for room in state["room_states"].values()):
        return None
    success = reason == "success"
    state["game_status"] = {"success": "success", "timeout": "failed", "abandon": "abandoned"}[reason]
    state["remaining_time"] = floor(remaining)
    result = {
        "success": success, "reason": reason, "difficulty": state["difficulty"],
        "elapsed": floor(max(0, current - state["start_time"])), "time_penalty": state["time_penalty"],
        "remaining_time": state["remaining_time"], "escaped_rooms": state["escaped_rooms"],
        "clues": len(state["discovered_clues"]), "hints": state["hints_used"], "wrongs": state["wrong_attempts"],
    }
    result["score"] = state["score"] = calculate_score(result)
    result["rank"], result["title"] = get_rank(result["score"], success)
    state["result"] = result
    update_history(state, result)
    return result
