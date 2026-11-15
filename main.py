"""
Turtle Jackpot - 터틀 잭팟 슬롯머신 게임
[1주차] 슬롯머신 화면 구성 + 게임 상태 구조 + 베팅 조절

조작
  ↑ / ↓   : 베팅 금액 변경 (대기 상태에서만)
  SPACE   : 스핀 (2주차 구현 예정)
  ESC     : 언제든 즉시 게임 종료

※ 실제 돈이 아닌 가상 코인만 사용하는 게임입니다.
"""
import turtle

# =====================================================================
# 1. 설정값 (상수) - 레이아웃/밸런스는 여기 숫자만 바꾸면 됨
# =====================================================================
WIDTH, HEIGHT = 800, 600
FONT = "Malgun Gothic"          # Windows 기본 한글 폰트(맑은 고딕)

# 게임 규칙
START_COINS = 100               # 시작 코인
GOAL = 1000                     # 1단계 클리어 목표 코인
BET_STEPS = [10, 20, 50, 100]   # 선택 가능한 베팅 금액

# 기계 외형 (중심 좌표 기준)
MACHINE_X, MACHINE_Y = 0, 20
MACHINE_W, MACHINE_H = 520, 380

# 릴(돌아가는 칸) 3개
REEL_X = [-150, 0, 150]         # 릴 3개의 x 중심 좌표
REEL_Y = 60                     # 릴 y 중심 좌표
REEL_W, REEL_H = 130, 150       # 릴 칸 크기

# 색상
BG_COLOR = "#1b1b2f"
MACHINE_COLOR = "#b3122e"
BORDER_COLOR = "gold"
REEL_COLOR = "white"
PANEL_COLOR = "#2b2b2b"

# 심볼 데이터 (텍스트 + 색으로 표현 → Windows에서 이모지 깨짐 방지)
# payout(배당)과 weight(출현 가중치)는 3주차 당첨 판정에서 사용 예정
SYMBOLS = [
    {"name": "HEART",   "text": "♥",   "color": "#e84393", "payout": 2,  "weight": 40},
    {"name": "DIAMOND", "text": "◆",   "color": "#0984e3", "payout": 3,  "weight": 25},
    {"name": "BAR",     "text": "BAR", "color": "#2d3436", "payout": 5,  "weight": 18},
    {"name": "STAR",    "text": "★",   "color": "#f39c12", "payout": 10, "weight": 12},
    {"name": "SEVEN",   "text": "7",   "color": "#d63031", "payout": 50, "weight": 5},
]

# 게임 상태 이름
READY = "READY"         # 입력 대기 (베팅 변경, 스핀 가능)
SPINNING = "SPINNING"   # 릴 회전 중 (ESC 외 모든 입력 무시)
RESULT = "RESULT"       # 결과 표시 중 (3주차~)

# =====================================================================
# 2. 게임 상태 - 게임에서 변하는 값은 전부 이 dict 하나에서 관리
# =====================================================================
state = {
    "phase": READY,
    "coins": START_COINS,
    "bet_index": 0,                 # BET_STEPS 중 몇 번째 금액인지
    "reels": [0, 1, 2],             # 각 릴에 현재 보이는 심볼 번호(SYMBOLS 인덱스)
    "message": "↑↓ 로 베팅 금액을 고르세요",
}


def current_bet():
    return BET_STEPS[state["bet_index"]]


# =====================================================================
# 3. 화면 & 펜(turtle) 준비
#    - bg_pen  : 고정 화면(기계 외형) → 처음 한 번만 그림
#    - 나머지   : 바뀌는 화면 → clear() 후 다시 씀 (글자 겹침 방지)
# =====================================================================
screen = turtle.Screen()
screen.title("Turtle Jackpot")
screen.setup(WIDTH, HEIGHT)
screen.bgcolor(BG_COLOR)
screen.tracer(0)    # 자동 갱신 OFF → 다 그린 뒤 screen.update()로 한 번에 표시


def make_pen():
    pen = turtle.Turtle()
    pen.hideturtle()
    pen.penup()
    pen.speed(0)
    return pen


bg_pen = make_pen()       # 기계 외형 (고정)
reel_pen = make_pen()     # 릴 심볼
info_pen = make_pen()     # 코인 / 베팅 / 목표
msg_pen = make_pen()      # 안내 메시지


# =====================================================================
# 4. 그리기 함수
# =====================================================================
def draw_rect(pen, cx, cy, w, h, fill, border=None, border_size=3):
    """(cx, cy)를 중심으로 하는 사각형"""
    pen.goto(cx - w / 2, cy + h / 2)
    pen.color(border or fill, fill)
    pen.pensize(border_size)
    pen.setheading(0)
    pen.pendown()
    pen.begin_fill()
    for length in (w, h, w, h):
        pen.forward(length)
        pen.right(90)
    pen.end_fill()
    pen.penup()


def draw_text(pen, x, y, text, size, color="white", bold=False, align="center"):
    pen.goto(x, y)
    pen.color(color)
    pen.write(text, align=align, font=(FONT, size, "bold" if bold else "normal"))


def draw_machine():
    """고정 화면: 프로그램 시작 시 한 번만 호출"""
    # 타이틀
    draw_text(bg_pen, 0, 235, "TURTLE JACKPOT", 32, BORDER_COLOR, bold=True)

    # 기계 본체
    draw_rect(bg_pen, MACHINE_X, MACHINE_Y, MACHINE_W, MACHINE_H,
              MACHINE_COLOR, BORDER_COLOR, 6)

    # 릴 창 3개
    for x in REEL_X:
        draw_rect(bg_pen, x, REEL_Y, REEL_W, REEL_H, REEL_COLOR, BORDER_COLOR, 4)

    # 하단 정보 패널
    draw_rect(bg_pen, 0, -95, 460, 70, PANEL_COLOR, BORDER_COLOR, 2)

    # 레버 (기계 오른쪽)
    lever_x = MACHINE_X + MACHINE_W / 2 + 25
    bg_pen.goto(lever_x, REEL_Y - 40)
    bg_pen.color("silver")
    bg_pen.pensize(8)
    bg_pen.pendown()
    bg_pen.goto(lever_x, REEL_Y + 70)
    bg_pen.penup()
    bg_pen.goto(lever_x, REEL_Y + 70)
    bg_pen.dot(30, "red")

    # 조작 안내
    draw_text(bg_pen, 0, -270, "↑↓ 베팅 변경    SPACE 스핀    ESC 종료", 13, "lightgray")


def draw_reels():
    reel_pen.clear()
    for x, symbol_index in zip(REEL_X, state["reels"]):
        sym = SYMBOLS[symbol_index]
        size = 36 if len(sym["text"]) > 1 else 64     # "BAR"처럼 긴 글자는 작게
        # write()는 글자 아래쪽 기준이라 세로 중앙을 맞추려고 y를 내려줌
        draw_text(reel_pen, x, REEL_Y - size * 0.75, sym["text"], size,
                  sym["color"], bold=True)


def draw_info():
    info_pen.clear()
    draw_text(info_pen, -150, -112, f"COIN  {state['coins']}", 18, "white", bold=True)
    draw_text(info_pen, 0, -112, f"BET  {current_bet()}", 18, BORDER_COLOR, bold=True)
    draw_text(info_pen, 150, -112, f"GOAL  {GOAL}", 18, "#55efc4", bold=True)


def draw_message():
    msg_pen.clear()
    draw_text(msg_pen, 0, -215, state["message"], 16, "white")


def render():
    """바뀌는 화면 전체를 다시 그리고 한 번에 화면에 반영"""
    draw_reels()
    draw_info()
    draw_message()
    screen.update()


# =====================================================================
# 5. 입력 처리
#    - READY 상태가 아니면(스핀 중 등) 입력 무시
#    - ESC는 상태와 상관없이 항상 동작
# =====================================================================
def change_bet(step):
    if state["phase"] != READY:
        return
    new_index = state["bet_index"] + step
    if not 0 <= new_index < len(BET_STEPS):
        return                                  # 최소/최대 베팅이면 무시
    if BET_STEPS[new_index] > state["coins"]:
        state["message"] = "보유 코인보다 많이 걸 수 없어요"
    else:
        state["bet_index"] = new_index
        state["message"] = f"베팅 금액: {current_bet()} 코인"
    render()


def on_up():
    change_bet(+1)


def on_down():
    change_bet(-1)


def on_space():
    if state["phase"] != READY:
        return
    state["message"] = "스핀 기능은 2주차에 추가됩니다"
    render()


def on_escape():
    """어떤 상태에서든 즉시 종료"""
    screen.bye()


screen.onkeypress(on_up, "Up")
screen.onkeypress(on_down, "Down")
screen.onkeypress(on_space, "space")
screen.onkeypress(on_escape, "Escape")
screen.listen()


# =====================================================================
# 6. 실행
# =====================================================================
def main():
    draw_machine()
    render()
    screen.mainloop()


if __name__ == "__main__":
    try:
        main()
    except turtle.Terminator:
        # ESC로 창을 닫은 직후 남은 그리기 호출이 있으면 발생 → 정상 종료로 처리
        pass
