"""Streamlit 입력과 출력. 게임 규칙은 game_logic에서 처리한다."""

from base64 import b64encode
from functools import lru_cache
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from game import HISTORY_NOTICE, INSTRUCTIONS, REASONS, RESULT_LABELS, clock_text
from game_data import CARD, DIFFICULTIES, FAILURE_ENDING, ITEMS, PHOTO, PHOTO_TEXT, PROLOGUE, ROOMS, SUCCESS_ENDING, SYSTEM_MESSAGES
from game_logic import check_password, clue_text, finish_game, get_hint, inspect_object, next_level, restart_game, tick, use_item

ROOT = Path(__file__).resolve().parent
scene_component = components.declare_component("room_hotspots", path=str(ROOT / "hotspots"))
code_component = components.declare_component("escape_code", path=str(ROOT / "code_entry"))
st.set_page_config(page_title="노답탈출 · BACKROOMS", layout="wide")
st.markdown(f"<style>{(ROOT / 'style.css').read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)

session = st.session_state
for key, default in {
    "screen": "main", "game": None, "difficulty_choice": "NORMAL", "dialog_request": None,
    "effects": True, "markers": True, "message": "", "run_number": 0, "hotspot_seen": None,
    "code_seen": None, "inspected": set(),
}.items():
    session.setdefault(key, default)


def go(screen):
    """다음 화면 이름을 저장하고 앱 전체를 다시 실행한다."""
    session.screen = screen
    session.dialog_request = None
    st.rerun()


@lru_cache(maxsize=32)
def asset_uri(path):
    """로컬 이미지의 데이터 URL을 반환한다. 파일이 없으면 빈 문자열을 반환한다."""
    file = ROOT / "assets" / path
    if not file.is_file():
        return ""
    media = "png" if file.suffix == ".png" else "webp"
    return f"data:image/{media};base64,{b64encode(file.read_bytes()).decode('ascii')}"


def image(path, alt):
    """이미지를 표시하고 누락된 파일은 설명 패널로 대체한다."""
    file = ROOT / "assets" / path
    if file.is_file():
        st.image(str(file), caption=alt, width="stretch")
    else:
        st.markdown(f'<div class="scene-fallback">{alt}</div>', unsafe_allow_html=True)


def begin():
    """선택한 난이도의 탐색을 시작한다. 이 시점에 타이머가 시작된다."""
    session.game = restart_game(session.difficulty_choice, session.game)
    session.game["show_hotspots"] = session.markers
    session.game["effects_enabled"] = session.effects
    session.run_number += 1
    session.hotspot_seen = None
    session.code_seen = None
    session.inspected = set()
    session.message = ""
    go("play")


def settings():
    """화면 효과와 조사 지점 설정을 현재 판에도 적용한다."""
    # 위젯이 사라지는 화면에서도 선택을 유지하도록 설정 값을 별도 키에 저장한다.
    def save_setting(name):
        session[name] = session[f"widget_{name}"]

    st.toggle("조사 지점 표시", value=session.markers, key="widget_markers", on_change=save_setting, args=("markers",))
    st.toggle("화면 효과", value=session.effects, key="widget_effects", on_change=save_setting, args=("effects",))
    if session.game is not None:
        session.game["show_hotspots"] = session.markers
        session.game["effects_enabled"] = session.effects


def history():
    """세션의 최고 점수와 누적 전적을 표시한다."""
    state = session.game
    rows = state["play_history"] if state else []
    wins = sum(row["success"] for row in rows)
    st.write(f"최고 점수 **{state['high_score'] if state else 0}점** · {len(rows)}전 {wins}승 {len(rows) - wins}패")
    for row in reversed(rows):
        st.write(f"{row['difficulty']} · {REASONS[row['reason']]} · {row['rank']} · {row['score']}점")
    st.caption(HISTORY_NOTICE)
    if rows and st.button("기록 초기화", key=f"clear_{session.screen}"):
        session.dialog_request = ("confirm", "clear")
        st.rerun()


def reroute_finished():
    """판이 끝났으면 팝업을 닫고 엔딩으로 이동한다."""
    if not tick(session.game):
        go("ending")


@st.fragment(run_every=1.0)
def hud():
    """진행 중 실제 시계를 갱신하고 제한 시간이 끝나면 엔딩으로 이동한다."""
    state = session.game
    reroute_finished()
    remaining = state["remaining_time"]
    level = state["current_level"]
    danger = " danger" if remaining <= 60 else ""
    st.markdown(
        f'<div class="hud"><div><span class="mono">LEVEL {level:02} / {state["difficulty"]}</span>'
        f'<h2>{ROOMS[level]["title"]}</h2></div>'
        f'<span class="timer{danger}">{clock_text(remaining)}</span></div>',
        unsafe_allow_html=True,
    )
    st.progress(state["escaped_rooms"] / len(ROOMS), text=f"탈출 공간 {state['escaped_rooms']} / {len(ROOMS)}")


def observe(object_id):
    """버튼과 이미지 클릭을 동일한 조사 함수에 연결한다."""
    result = inspect_object(session.game, object_id)
    reroute_finished()
    if result is not None:
        session.inspected.add(object_id)
        session.dialog_request = ("inspect", (object_id, result))
        st.rerun()


def clear_dialog_request():
    """상단 X로 팝업을 닫은 뒤 같은 팝업이 다시 열리지 않도록 한다."""
    session.dialog_request = None


def close_dialog():
    """팝업 요청을 소비하고 탐색 화면을 다시 그린다."""
    clear_dialog_request()
    st.rerun()


@st.dialog("현장 조사", width="medium", on_dismiss=clear_dialog_request)
def investigation(object_id, result):
    """획득 단서와 확대 이미지를 보여 주고 지정된 아이템 사용을 처리한다."""
    reroute_finished()
    state = session.game
    title, description, detail_image = result
    st.subheader(title)
    st.caption("✓ 조사 완료")
    if detail_image:
        image(detail_image, title)
    else:
        level = state["current_level"]
        changed = "_changed" if state["room_states"][level]["changed"] else ""
        obj = ROOMS[level]["objects"][object_id]
        # 확대 자산이 없는 대상은 배경에서 해당 조사 좌표 주변을 확대한다.
        from PIL import Image
        file = ROOT / "assets" / f"backgrounds/level_{level:02}{changed}.webp"
        if file.is_file():
            with Image.open(file) as scene:
                x, y = obj[3][0] * scene.width / 100, obj[3][1] * scene.height / 100
                half = min(scene.width, scene.height) / 5
                crop = scene.crop((max(0, x - half), max(0, y - half), min(scene.width, x + half), min(scene.height, y + half)))
                st.image(crop, caption=title)
        else:
            image("missing.webp", title)
    st.write(description)
    if object_id == "L01_FRAME" and PHOTO in state["used_items"]:
        st.write(PHOTO_TEXT)
    targets = {"L01_FRAME": PHOTO, "L02_DEVICE": CARD}
    item = targets.get(object_id)
    if item in state["inventory"] and st.button(f"{ITEMS[item]} 사용", type="primary"):
        _, session.message = use_item(state, item, object_id)
        close_dialog()


@st.dialog("사진 비교 자료", dismissible=False)
def photograph():
    """인벤토리에서 제거된 뒤에도 사진을 다시 표시한다."""
    reroute_finished()
    image("items/bedroom_photo.webp", "낡은 사진")
    st.write(PHOTO_TEXT)
    if st.button("닫기", key="photo_close"):
        close_dialog()


@st.dialog("확인", dismissible=False)
def confirm(action):
    """확인 버튼을 누른 행동만 실행한다."""
    state = session.game
    if session.screen == "play":
        reroute_finished()
    messages = {
        "hint": "힌트를 사용하면 남은 횟수가 1회 줄고 최종 점수에서 50점이 차감됩니다.",
        "abandon": "현재 플레이를 포기할까요?",
        "restart": "현재 판을 포기로 기록하고 같은 난이도로 다시 시작할까요?",
        "clear": "이 세션의 플레이 기록과 최고 점수를 초기화할까요?",
    }
    st.write(messages[action])
    yes, no = st.columns(2)
    if yes.button("확인", type="primary"):
        if action == "clear":
            state["play_history"].clear()
            state["high_score"] = 0
        elif action == "hint":
            _, session.message = get_hint(state, state["current_level"])
        else:
            result = finish_game(state, "abandon")
            if action == "restart" and result["reason"] == "abandon":
                session.difficulty_choice = state["difficulty"]
                go("prologue")
            go("ending")
        close_dialog()
    if no.button("취소"):
        close_dialog()


def request_dialog(kind, value=None):
    """다음 앱 실행에서 열 팝업을 지정한다."""
    reroute_finished()
    session.dialog_request = (kind, value)
    st.rerun()


def render_play():
    """HUD, 장면과 조사 UI, 인벤토리 및 암호 입력을 표시한다."""
    state = session.game
    hud()
    level = state["current_level"]
    room = ROOMS[level]
    visual = state["room_states"][level]
    suffix = "_changed" if visual["changed"] else ""
    objects = room["objects"]
    exit_bounds = {0: (53.3, 28.9, 11.7, 33), 1: (55.8, 29.8, 8.5, 32.2)}
    door = None
    if visual["unlocked"] and level in exit_bounds:
        x, y, width, height = exit_bounds[level]
        door = {"id": "exit", "name": "다음 공간으로 이동", "x": x, "y": y, "width": width, "height": height}
    # 반환 이벤트의 ID를 기억하여 팝업을 닫을 때 같은 클릭을 다시 처리하지 않는다.
    event = scene_component(
        source=asset_uri(f"backgrounds/level_{level:02}{suffix}.webp"),
        title=room["title"], variant=level,
        points=[{"id": key, "name": obj[0], "x": obj[3][0], "y": obj[3][1], "inspected": key in session.inspected}
                for key, obj in objects.items()],
        door=door,
        markers=state["show_hotspots"], effects=state["effects_enabled"],
        key=f"scene_{session.run_number}_{level}{suffix}", default=None,
    )
    if event and event.get("nonce") != session.hotspot_seen:
        session.hotspot_seen = event.get("nonce")
        if event.get("id") in objects:
            observe(event["id"])
        elif event.get("id") == "exit" and door:
            if next_level(state):
                session.message = ""
                go("play")
            reroute_finished()
    if visual["changed"]:
        st.info(room["change"])
    if session.message:
        st.info(session.message)
    st.subheader("조사")
    for column_start in range(0, len(objects), 3):
        for column, (key, obj) in zip(st.columns(3), list(objects.items())[column_start:column_start + 3]):
            label = f"{obj[0]} · ✓ 조사 완료" if key in session.inspected else obj[0]
            if column.button(label, key=key, width="stretch"):
                observe(key)
    with st.expander("조사 기록 · 단서 노트"):
        if not state["discovered_clues"]:
            st.caption("아직 발견한 단서가 없습니다.")
        for index, previous in enumerate(ROOMS):
            found = [(key, obj) for key, obj in previous["objects"].items() if key in state["discovered_clues"]]
            if found:
                st.write(f"**LEVEL {index:02} · {previous['title']}**")
                for key, obj in found:
                    st.write(f"{obj[0]} · {clue_text(state['difficulty'], key, obj[2])}")
    with st.expander("인벤토리", expanded=True):
        st.write(" · ".join(ITEMS[item] for item in state["inventory"]) or "소지품 없음")
        if CARD in state["inventory"]:
            card = ROOT / "assets/items/reality_card.png"
            if card.is_file():
                st.image(str(card), width=96)
        if PHOTO in state["inventory"] or PHOTO in state["used_items"]:
            if st.button("사진 비교 자료 보기"):
                request_dialog("photo")
        if state["used_items"]:
            st.caption("사용 이력 · " + " · ".join(ITEMS[item] for item in ITEMS if item in state["used_items"]))
    with st.expander(f"힌트 · 남은 횟수 {state['hints_remaining']}"):
        for hint_level, message in state["hint_history"]:
            st.write(f"LEVEL {hint_level:02} · {message}")
        used_here = sum(hint_level == level for hint_level, _ in state["hint_history"])
        if used_here == len(room["hints"]):
            st.caption("이 공간의 힌트는 위에서 무료로 다시 읽을 수 있습니다.")
        elif st.button("힌트 요청", disabled=state["hints_remaining"] == 0):
            request_dialog("confirm", "hint")
    if visual["changed"] and not visual["unlocked"]:
        entry = code_component(key=f"code_{session.run_number}_{level}", default=None)
        if entry and entry["nonce"] != session.code_seen:
            session.code_seen = entry["nonce"]
            _, session.message = check_password(state, entry["code"])
            reroute_finished()
            st.rerun()
    with st.expander("탐색 설정"):
        settings()
        abandon, restart = st.columns(2)
        if abandon.button("포기"):
            request_dialog("confirm", "abandon")
        if restart.button("재시작"):
            request_dialog("confirm", "restart")


def render_ending():
    """확정된 결과에 맞는 엔딩을 보여 준다."""
    result = session.game["result"]
    success = result["success"]
    lines = SUCCESS_ENDING if success else FAILURE_ENDING
    st.title(lines[0])
    image(f"endings/ending_{'success' if success else 'failure'}.webp", "현실에 돌아온 방" if success else "어두운 백룸")
    if success:
        for message in SYSTEM_MESSAGES:
            st.code(message)
    else:
        st.error(REASONS[result["reason"]])
    for line in lines[1:]:
        st.write(line)
    if st.button("결과 보기", type="primary"):
        go("result")


def render_result():
    """점수와 전적을 표시하고 재도전 또는 메인 이동을 제공한다."""
    state = session.game
    result = state["result"]
    st.title(f"{result['rank']} · {result['title']}")
    st.write(REASONS[result["reason"]])
    for key, label in RESULT_LABELS.items():
        st.write(f"**{label}** · {result[key]}")
    with st.expander("플레이 기록", expanded=True):
        history()
    retry, difficulty, main = st.columns(3)
    if retry.button("빠른 재도전", type="primary"):
        session.difficulty_choice = state["difficulty"]
        go("prologue")
    if difficulty.button("난이도 재선택"):
        go("difficulty")
    if main.button("메인 이동"):
        go("main")


if session.effects:
    st.markdown(f'<span class="st-key-effect-anchor transition-{session.screen}" aria-hidden="true"></span>', unsafe_allow_html=True)
if session.screen == "main":
    st.markdown('<div class="hero-title"><h1>노답탈출</h1><p>BACKROOMS</p></div>', unsafe_allow_html=True)
    st.code("SYSTEM ERROR: REALITY NOT FOUND")
    if st.button("게임 시작", type="primary"):
        go("difficulty")
    image("backgrounds/title.webp", "형광등이 켜진 빈 노란 방")
    with st.expander("조작 방법"):
        st.write(INSTRUCTIONS)
        st.write("이미지의 조사 지점을 클릭하거나 아래 버튼에 키보드로 이동해 조사할 수 있습니다.")
        settings()
    with st.expander("플레이 기록"):
        history()
elif session.screen == "difficulty":
    st.title("난이도 선택")
    labels = {key: f"{key} · 힌트 {value['hints']}회 · 오답 −{value['penalty']}초 · 성공 +{value['bonus']}점"
              for key, value in DIFFICULTIES.items()}
    selected = st.radio("난이도", tuple(DIFFICULTIES), index=list(DIFFICULTIES).index(session.difficulty_choice),
                        format_func=labels.get, key="difficulty_radio")
    if st.button("프롤로그", type="primary"):
        session.difficulty_choice = selected
        go("prologue")
    if st.button("메인으로"):
        go("main")
elif session.screen == "prologue":
    st.title("프롤로그")
    st.write(PROLOGUE[0])
    st.code("\n".join(PROLOGUE[1:3]))
    st.write(PROLOGUE[3])
    if st.button("탐색 시작", type="primary"):
        begin()
    if st.button("난이도 선택으로"):
        go("difficulty")
elif session.screen == "play":
    render_play()
elif session.screen == "ending":
    render_ending()
elif session.screen == "result":
    render_result()

if session.dialog_request:
    kind, payload = session.dialog_request
    if kind == "inspect":
        investigation(*payload)
    elif kind == "photo":
        photograph()
    else:
        confirm(payload)
