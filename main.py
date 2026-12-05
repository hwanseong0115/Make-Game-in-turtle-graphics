"""
Turtle Pit - 터틀 핏 (CloverPit 방식 슬롯머신 게임)

배경: 슬롯머신 하나가 있는 방에 갇혔다. 단계마다 정해진 빚을 갚아야 다음 단계로 갈 수 있고,
      5단계 빚을 모두 갚으면 탈출 성공! 하나라도 못 갚으면 게임오버.

규칙
  - 한 단계 = 3라운드, 한 라운드 = 최대 3스핀 (한 단계에 스핀 9번)
  - 스핀할 때마다 지갑에서 스핀 비용이 빠짐
  - 5x3 판에서 같은 그림이 패턴(가로/세로/대각선/지그재그/잭팟)을 이루면 당첨
  - 지갑 코인을 ATM에 넣으면 라운드마다 10% 이자, 666이 나와도 안전
  - ATM 코인은 출금해야 스핀에 쓸 수 있음 (출금 수수료 10%)
  - 666(2단계부터 등장)이 나오면 지갑 코인 전부 몰수! (ATM 코인은 안전)
  - 3라운드가 끝나면 ATM + 지갑으로 빚을 갚고, 남은 코인은 지갑으로 정산

조작
  SPACE : 게임 시작 / 스핀 / 다음 단계로
  B     : 지갑 코인 전부 ATM에 넣기
  W     : ATM 코인 전부 지갑으로 출금 (수수료 10%)
  N     : 이번 라운드 끝내기 (남은 스핀 포기)
  M     : 효과음 켜기/끄기
  ESC   : 언제든 즉시 종료

※ 실제 돈이 아닌 가상 코인만 사용하는 게임입니다.
"""
import turtle
import random
import math
import os
import struct
import wave

try:
    import winsound          # Windows 기본 내장 모듈 (설치 필요 없음)
except ImportError:
    winsound = None          # Windows가 아니면 소리 없이 실행

# =====================================================================
# 1. 설정값 (상수)
# =====================================================================
WIDTH, HEIGHT = 800, 600
FONT = "Malgun Gothic"          # Windows 기본 한글 폰트(맑은 고딕)

# 단계(빚) 설정 - 시뮬레이션으로 조정한 값
START_WALLET = 200                       # 시작 지갑 코인
DEBTS = [150, 230, 400, 700, 1200]       # 단계별 갚아야 할 빚
STAGE_MULT = [1, 2, 3, 5, 8]             # 단계별 배율 (스핀 비용, 당첨금에 곱함)
BASE_SPIN_COST = 10                      # 1배율일 때 스핀 1회 비용
ROUNDS_PER_STAGE = 3
SPINS_PER_ROUND = 3
INTEREST_RATE = 0.10                     # 라운드가 끝날 때 ATM 이자
CHANCE_666 = 0.02                        # 666이 나올 확률 (2%)
SIX_FROM_STAGE = 2                       # 666은 이 단계부터 등장 (1단계는 연습)
WITHDRAW_FEE = 0.10                      # ATM 출금 수수료 (이자와 같게 해서 넣었다 뺐다 이득 방지)
RECORD_FILE = "best_record.txt"          # 최고 도달 단계 저장
SOUND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")

# 판 크기
COLS, ROWS = 5, 3
CELL_X = [-180, -90, 0, 90, 180]         # 열의 x 중심 좌표
CELL_Y = [120, 40, -40]                  # 행의 y 중심 좌표 (위 → 아래)
CELL_W, CELL_H = 80, 72

# 스핀 애니메이션
SPIN_DELAY = 45
COL_STOP_TICKS = [10, 14, 18, 22, 26]    # 열 1~5가 멈추는 프레임 (순차 정지)
NEAR_MISS_EXTRA = 12                     # 두근두근 연출 때 마지막 열이 더 도는 프레임

# 색상
BG_COLOR = "#14141f"
MACHINE_COLOR = "#2d6a4f"                # 클로버 느낌의 초록
BORDER_COLOR = "gold"
CELL_COLOR = "white"
PANEL_COLOR = "#1f1f2e"

# 심볼 (텍스트 + 색, weight = 출현 가중치, value = 기본 가치)
SYMBOLS = [
    {"name": "레몬",   "text": "●",  "color": "#f1c40f", "value": 30,  "weight": 13},
    {"name": "체리",   "text": "♥",  "color": "#e74c3c", "value": 30,  "weight": 13},
    {"name": "클로버", "text": "♣",  "color": "#27ae60", "value": 40,  "weight": 10},
    {"name": "종",     "text": "♪",  "color": "#e67e22", "value": 40,  "weight": 10},
    {"name": "다이아", "text": "◆",  "color": "#2980b9", "value": 70,  "weight": 8},
    {"name": "보물",   "text": "▣",  "color": "#8e44ad", "value": 70,  "weight": 8},
    {"name": "세븐",   "text": "7",  "color": "#c0392b", "value": 100, "weight": 5},
]
SIX = len(SYMBOLS)                       # 666 전용 심볼 번호 (일반 확률표에는 없음)
SIX_SYMBOL = {"name": "6", "text": "6", "color": "#8b0000"}

# 패턴 이름 → 배율
PATTERNS = [
    ("가로 3", 1),
    ("가로 4", 2),
    ("가로 5", 3),
    ("세로", 2),
    ("대각선", 2),
    ("지그재그", 4),
    ("잭팟", 10),
]
PATTERN_MULT = {}
for pname, pmult in PATTERNS:
    PATTERN_MULT[pname] = pmult

# 게임 상태 이름
TITLE = "TITLE"
READY = "READY"           # 스핀 / 예치 / 라운드 종료 가능
SPINNING = "SPINNING"     # 회전 중 (ESC 외 입력 무시)
COUNTING = "COUNTING"     # 코인 올라가는 연출 중 (입력 무시)
STAGE_CLEAR = "STAGE_CLEAR"
ESCAPE = "ESCAPE"         # 5단계까지 모두 클리어
GAMEOVER = "GAMEOVER"

# =====================================================================
# 2. 게임 상태
# =====================================================================
state = {
    "phase": TITLE,
    "stage": 0,               # 0 ~ 4
    "round": 1,               # 1 ~ 3
    "spins_left": SPINS_PER_ROUND,
    "wallet": START_WALLET,
    "shown_wallet": START_WALLET,
    "bank": 0,
    "grid": [[0] * COLS for _ in range(ROWS)],    # 현재 화면의 심볼
    "result": [[0] * COLS for _ in range(ROWS)],  # 이번 스핀의 최종 결과
    "stops": COL_STOP_TICKS[:],
    "tick": 0,
    "is_666": False,
    "near_miss": False,
    "win": 0,
    "best": 0,
    "message": "",
    "sub_message": "",
}


def mult():
    return STAGE_MULT[state["stage"]]


def spin_cost():
    return BASE_SPIN_COST * mult()


def symbol_of(index):
    if index == SIX:
        return SIX_SYMBOL
    return SYMBOLS[index]


# =====================================================================
# 3. 최고 기록 파일 (파일 입출력 + 예외 처리)
# =====================================================================
def load_best():
    try:
        with open(RECORD_FILE, "r") as f:
            return int(f.read())
    except FileNotFoundError:
        return 0
    except ValueError:
        return 0


def save_best(cleared):
    with open(RECORD_FILE, "w") as f:
        f.write(str(cleared))


# =====================================================================
# 3-1. 효과음 (wave 모듈로 .wav 파일을 직접 만들고 winsound로 재생)
# =====================================================================
SAMPLE_RATE = 22050

# 효과음 이름 → 음표 목록 [(주파수 Hz, 길이 ms), ...]  주파수 0 = 쉼표
SOUNDS = {
    "win":      [(523, 70), (659, 70), (784, 70), (1047, 180)],           # 당첨 (도미솔도)
    "big_win":  [(523, 60), (659, 60), (784, 60), (1047, 60),
                 (784, 60), (1047, 60), (1319, 250)],                     # 패턴 3개 이상
    "jackpot":  [(784, 70), (988, 70), (1175, 70), (1568, 140), (0, 40),
                 (1175, 70), (1568, 70), (1976, 400)],                    # 잭팟 / 탈출
    "bad":      [(311, 160), (233, 160), (156, 160), (104, 420)],         # 666
    "bank":     [(1319, 50), (1760, 140)],                                # ATM 예치 '찰칵'
    "withdraw": [(1760, 50), (1319, 140)],                                # ATM 출금
    "clear":    [(392, 100), (523, 100), (659, 100), (784, 300)],         # 단계 클리어
    "gameover": [(392, 200), (330, 200), (262, 200), (196, 500)],         # 게임오버
}
sound_on = True


def make_wav(path, notes, volume=0.25):
    """음표 목록을 사각파(옛날 게임기 소리)로 만들어 .wav 파일로 저장"""
    frames = bytearray()
    for freq, ms in notes:
        count = int(SAMPLE_RATE * ms / 1000)
        fade = min(200, count // 4)              # 앞뒤를 살짝 줄여서 '틱' 잡음 방지
        for i in range(count):
            if freq == 0:
                value = 0
            else:
                phase = (i * freq / SAMPLE_RATE) % 1.0
                value = 1 if phase < 0.5 else -1
                if i < fade:
                    value *= i / fade
                elif i > count - fade:
                    value *= (count - i) / fade
            frames += struct.pack("<h", int(value * volume * 32767))
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SAMPLE_RATE)
        f.writeframes(bytes(frames))


def spin_notes(near_miss):
    """스핀 애니메이션 타이밍(spin_step과 같은 계산)에 맞춘 소리 한 개를 만듦
       - 릴이 도는 동안: 프레임마다 '따다닥' 작은 소리
       - 열이 멈추는 순간: 높은 '딱' 소리
       winsound는 한 번에 소리 하나만 낼 수 있어서, 스핀 전체를 한 파일로 만들어야 끊기지 않음"""
    stops = COL_STOP_TICKS[:]
    if near_miss:
        stops[4] += NEAR_MISS_EXTRA
    notes = []
    for tick in range(1, stops[4] + 1):
        # 이번 프레임이 다음 프레임까지 걸리는 시간 (spin_step의 delay 계산과 동일)
        if tick >= stops[4]:
            delay = 120
        else:
            remaining = stops[4] - tick
            delay = SPIN_DELAY
            if remaining < 6:
                delay = SPIN_DELAY + (6 - remaining) * 30
            if near_miss and tick > stops[3]:
                delay += 40
        if tick in stops:
            notes.append((1175, 45))                    # 열 정지 '딱'
            notes.append((0, delay - 45))
        else:
            freq = 330 if tick % 2 == 0 else 392        # 도는 소리 '따다닥'
            notes.append((freq, 14))
            notes.append((0, delay - 14))
    return notes


def prepare_sounds():
    """sounds 폴더에 효과음 파일을 만듦 (실행할 때마다 새로 만들어서 설정값 변경이 바로 반영됨)
       실패해도 게임은 소리 없이 진행"""
    if winsound is None:
        return
    all_sounds = dict(SOUNDS)
    all_sounds["spin"] = spin_notes(False)
    all_sounds["spin_tension"] = spin_notes(True)       # 두근두근(마지막 열이 늦게 멈춤)용
    try:
        os.makedirs(SOUND_DIR, exist_ok=True)
        for name, notes in all_sounds.items():
            make_wav(os.path.join(SOUND_DIR, name + ".wav"), notes)
    except OSError:
        pass


def play_sound(name):
    """비동기 재생 - 소리가 나는 동안에도 게임이 멈추지 않음 (새 소리가 이전 소리를 끊음)"""
    if winsound is None or not sound_on:
        return
    path = os.path.join(SOUND_DIR, name + ".wav")
    try:
        winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    except RuntimeError:
        pass


def toggle_sound():
    global sound_on
    sound_on = not sound_on
    if not sound_on and winsound is not None:
        winsound.PlaySound(None, winsound.SND_PURGE)     # 지금 나는 소리도 멈춤
    if state["phase"] == READY:
        state["message"] = "효과음 켬" if sound_on else "효과음 끔"
        state["sub_message"] = "M: 효과음 켜기/끄기"
        render()


# =====================================================================
# 4. 화면 & 펜 준비
# =====================================================================
screen = turtle.Screen()
screen.title("Turtle Pit")
screen.setup(WIDTH, HEIGHT)
screen.bgcolor(BG_COLOR)
screen.tracer(0)


def make_pen():
    pen = turtle.Turtle()
    pen.hideturtle()
    pen.penup()
    pen.speed(0)
    return pen


bg_pen = make_pen()         # 고정 화면 (기계, 심볼표, 패턴표)
highlight_pen = make_pen()  # 당첨 칸 강조
grid_pen = make_pen()       # 판 심볼
info_pen = make_pen()       # 단계 / 지갑 / ATM / 빚
msg_pen = make_pen()        # 메시지
overlay_pen = make_pen()    # 시작 / 단계 클리어 / 탈출 / 게임오버 안내판


# =====================================================================
# 5. 그리기 함수
# =====================================================================
def draw_rect(pen, cx, cy, w, h, fill, border=None, border_size=3):
    """(cx, cy)를 중심으로 하는 사각형. fill이 None이면 테두리만"""
    pen.goto(cx - w / 2, cy + h / 2)
    pen.color(border or fill, fill or "black")
    pen.pensize(border_size)
    pen.setheading(0)
    pen.pendown()
    if fill:
        pen.begin_fill()
    for length in (w, h, w, h):
        pen.forward(length)
        pen.right(90)
    if fill:
        pen.end_fill()
    pen.penup()


def draw_text(pen, x, y, text, size, color="white", bold=False, align="center"):
    pen.goto(x, y)
    pen.color(color)
    pen.write(text, align=align, font=(FONT, size, "bold" if bold else "normal"))


def draw_machine():
    """고정 화면: 프로그램 시작 시 한 번만"""
    draw_text(bg_pen, 0, 245, "TURTLE PIT", 28, BORDER_COLOR, bold=True)

    # 기계 본체 + 15칸
    draw_rect(bg_pen, 0, 40, 480, 270, MACHINE_COLOR, BORDER_COLOR, 6)
    for r in range(ROWS):
        for c in range(COLS):
            draw_rect(bg_pen, CELL_X[c], CELL_Y[r], CELL_W, CELL_H, CELL_COLOR, "#1b4332", 2)

    # 하단 정보 패널
    draw_rect(bg_pen, 0, -138, 480, 50, PANEL_COLOR, BORDER_COLOR, 2)

    # 왼쪽: 심볼 가치표
    draw_text(bg_pen, -322, 160, "심볼 가치", 12, BORDER_COLOR, bold=True)
    y = 130
    for sym in SYMBOLS:
        draw_text(bg_pen, -350, y, sym["text"], 14, sym["color"], bold=True)
        draw_text(bg_pen, -300, y + 2, str(sym["value"]), 12, "white")
        y -= 28
    draw_text(bg_pen, -322, y - 4, "x 단계 배율", 10, "gray")

    # 오른쪽: 패턴 배율표
    draw_text(bg_pen, 322, 160, "패턴 배율", 12, BORDER_COLOR, bold=True)
    y = 130
    for pname, pmult in PATTERNS:
        draw_text(bg_pen, 300, y + 2, pname, 11, "white")
        draw_text(bg_pen, 355, y + 2, "x" + str(pmult), 11, "#55efc4", bold=True)
        y -= 28
    draw_text(bg_pen, 322, y, "666", 14, "#ff4757", bold=True)
    draw_text(bg_pen, 322, y - 22, "지갑 몰수!", 10, "#ff4757")

    # 조작 안내
    draw_text(bg_pen, 0, -290,
              "SPACE 스핀   B 예치   W 출금(-10%)   N 라운드 끝   M 소리   ESC 종료", 11, "gray")


def draw_grid():
    grid_pen.clear()
    for r in range(ROWS):
        for c in range(COLS):
            sym = symbol_of(state["grid"][r][c])
            size = 34
            draw_text(grid_pen, CELL_X[c], CELL_Y[r] - size * 0.75, sym["text"], size,
                      sym["color"], bold=True)


def draw_info():
    info_pen.clear()
    status = ("STAGE " + str(state["stage"] + 1) + "/" + str(len(DEBTS))
              + "     ROUND " + str(state["round"]) + "/" + str(ROUNDS_PER_STAGE)
              + "     남은 스핀 " + str(state["spins_left"])
              + "     스핀 비용 " + str(spin_cost())
              + "     배율 x" + str(mult()))
    draw_text(info_pen, 0, 200, status, 12, "lightgray")

    debt = DEBTS[state["stage"]]
    draw_text(info_pen, -160, -152, "지갑 " + str(state["shown_wallet"]), 15, "white", bold=True)
    draw_text(info_pen, 0, -152, "ATM " + str(state["bank"]), 15, "#55efc4", bold=True)
    if state["bank"] + state["wallet"] >= debt:
        debt_color = "#55efc4"      # 지금 갚을 수 있으면 초록
    else:
        debt_color = "#ff7675"
    draw_text(info_pen, 160, -152, "빚 " + str(debt), 15, debt_color, bold=True)


def draw_message():
    msg_pen.clear()
    draw_text(msg_pen, 0, -200, state["message"], 16, "white", bold=True)
    draw_text(msg_pen, 0, -232, state["sub_message"], 12, "lightgray")


def render():
    draw_grid()
    draw_info()
    draw_message()
    screen.update()


def show_overlay(title, title_color, lines):
    overlay_pen.clear()
    # 위쪽 상태줄(y=200)을 가리지 않도록 높이를 줄이고, 긴 안내문이 테두리에 닿지 않게 폭을 넓힘
    draw_rect(overlay_pen, 0, 35, 520, 310, "#0d0d16", BORDER_COLOR, 5)
    draw_text(overlay_pen, 0, 125, title, 34, title_color, bold=True)
    y = 70
    for line in lines:
        draw_text(overlay_pen, 0, y, line, 13, "white")
        y -= 32
    screen.update()


def hide_overlay():
    overlay_pen.clear()


def highlight_cells(cells, color):
    for r, c in cells:
        draw_rect(highlight_pen, CELL_X[c], CELL_Y[r], CELL_W - 6, CELL_H - 6, None, color, 5)


def flash_background(count, color1, color2):
    if count <= 0:
        screen.bgcolor(BG_COLOR)
        screen.update()
        return
    if count % 2 == 0:
        screen.bgcolor(color1)
    else:
        screen.bgcolor(color2)
    screen.update()
    screen.ontimer(lambda: flash_background(count - 1, color1, color2), 110)


# =====================================================================
# 6. 판정 (패턴 찾기)
# =====================================================================
def find_patterns(g):
    """판 g에서 당첨 패턴 목록을 찾음. 각 항목 = (패턴 이름, 심볼 번호, 칸 목록)"""
    wins = []

    # 잭팟: 15칸이 모두 같으면 잭팟 하나로 처리
    first = g[0][0]
    all_same = True
    for r in range(ROWS):
        for c in range(COLS):
            if g[r][c] != first:
                all_same = False
    if all_same:
        cells = [(r, c) for r in range(ROWS) for c in range(COLS)]
        return [("잭팟", first, cells)]

    # 가로: 한 줄에서 같은 그림이 3개 이상 연속 (가장 긴 것만)
    for r in range(ROWS):
        c = 0
        while c < COLS:
            end = c
            while end + 1 < COLS and g[r][end + 1] == g[r][c]:
                end += 1
            length = end - c + 1
            if length >= 3:
                cells = [(r, k) for k in range(c, end + 1)]
                wins.append(("가로 " + str(length), g[r][c], cells))
            c = end + 1

    # 세로: 한 열 3칸이 모두 같음
    for c in range(COLS):
        if g[0][c] == g[1][c] == g[2][c]:
            wins.append(("세로", g[0][c], [(0, c), (1, c), (2, c)]))

    # 대각선: ↘ 와 ↗ 방향 3칸
    for c in range(COLS - 2):
        if g[0][c] == g[1][c + 1] == g[2][c + 2]:
            wins.append(("대각선", g[0][c], [(0, c), (1, c + 1), (2, c + 2)]))
        if g[2][c] == g[1][c + 1] == g[0][c + 2]:
            wins.append(("대각선", g[2][c], [(2, c), (1, c + 1), (0, c + 2)]))

    # 지그재그: V 모양 / ^ 모양 5칸
    for rows in ([0, 1, 2, 1, 0], [2, 1, 0, 1, 2]):
        s = g[rows[0]][0]
        same = True
        for c in range(COLS):
            if g[rows[c]][c] != s:
                same = False
        if same:
            wins.append(("지그재그", s, [(rows[c], c) for c in range(COLS)]))

    return wins


def pattern_payout(pname, symbol_index):
    return SYMBOLS[symbol_index]["value"] * PATTERN_MULT[pname] * mult()


# =====================================================================
# 7. 게임 흐름
# =====================================================================
def pick_symbol():
    weights = [s["weight"] for s in SYMBOLS]
    return random.choices(range(len(SYMBOLS)), weights=weights)[0]


def random_grid():
    return [[pick_symbol() for c in range(COLS)] for r in range(ROWS)]


def show_title():
    state["phase"] = TITLE
    state["best"] = load_best()
    state["grid"] = random_grid()
    state["message"] = ""
    state["sub_message"] = ""
    render()
    if state["best"] > 0:
        record = "최고 기록: " + str(state["best"]) + "단계 클리어"
    else:
        record = "최고 기록: 아직 없음"
    show_overlay("TURTLE PIT", BORDER_COLOR, [
        "슬롯머신 방에 갇혔다. 빚 5개를 모두 갚으면 탈출!",
        "단계마다 " + str(ROUNDS_PER_STAGE) + "라운드 x " + str(SPINS_PER_ROUND) + "스핀, 같은 그림으로 패턴을 만들자",
        "2단계부터 666 등장! 지갑 몰수를 피하려면 B로 ATM 예치",
        record,
        "SPACE 를 눌러 시작",
    ])


def new_game():
    state["stage"] = 0
    state["wallet"] = START_WALLET
    state["shown_wallet"] = START_WALLET
    state["bank"] = 0
    start_stage()


def start_stage():
    state["round"] = 1
    state["spins_left"] = SPINS_PER_ROUND
    state["phase"] = READY
    state["message"] = str(state["stage"] + 1) + "단계 시작! 3라운드 안에 빚 " + str(DEBTS[state["stage"]]) + " 갚기"
    if state["stage"] + 1 < SIX_FROM_STAGE:
        state["sub_message"] = "SPACE: 스핀     (666은 " + str(SIX_FROM_STAGE) + "단계부터 등장)"
    elif state["stage"] + 1 == SIX_FROM_STAGE:
        state["sub_message"] = "이제부터 666 등장!  번 돈은 B로 ATM에 지키고, 필요하면 W로 출금"
    else:
        state["sub_message"] = "SPACE: 스핀   B: 예치   W: 출금(수수료 10%)   N: 라운드 끝"
    hide_overlay()
    highlight_pen.clear()
    render()


def no_money_hint():
    """지갑이 부족할 때 할 수 있는 행동 안내"""
    if state["bank"] > 0:
        return "W: ATM 출금(수수료 10%) 해서 계속 돌리기  /  N: 라운드 끝내기"
    return "N: 라운드 끝내기"


def start_spin():
    cost = spin_cost()
    if state["spins_left"] <= 0:
        state["message"] = "이번 라운드 스핀을 다 썼어요"
        state["sub_message"] = "B: 예치하면 라운드 끝 이자 10%  /  N: 라운드 끝내기"
        render()
        return
    if state["wallet"] < cost:
        state["message"] = "지갑 코인이 부족해요!"
        state["sub_message"] = no_money_hint()
        render()
        return

    state["wallet"] -= cost
    state["shown_wallet"] = state["wallet"]
    state["spins_left"] -= 1
    state["win"] = 0
    state["result"] = random_grid()

    # 666: 가운데 줄 2~4번째 칸을 6으로 덮어씀 (다른 결과보다 우선)
    state["is_666"] = (state["stage"] + 1 >= SIX_FROM_STAGE) and random.random() < CHANCE_666
    if state["is_666"]:
        for c in range(1, 4):
            state["result"][1][c] = SIX

    state["stops"] = COL_STOP_TICKS[:]
    state["tick"] = 0

    # 두근두근: 앞 4열만으로 어떤 줄이 4칸 연속 같으면 마지막 열을 더 천천히
    state["near_miss"] = False
    for r in range(ROWS):
        row = state["result"][r]
        if row[0] == row[1] == row[2] == row[3] and row[0] != SIX:
            state["near_miss"] = True
    if state["near_miss"]:
        state["stops"][4] += NEAR_MISS_EXTRA

    state["phase"] = SPINNING
    state["message"] = "돌아가는 중..."
    state["sub_message"] = ""
    highlight_pen.clear()
    if state["near_miss"]:
        play_sound("spin_tension")
    else:
        play_sound("spin")
    spin_step()


def spin_step():
    state["tick"] += 1
    tick = state["tick"]
    stops = state["stops"]

    for c in range(COLS):
        for r in range(ROWS):
            if tick < stops[c]:
                state["grid"][r][c] = pick_symbol()     # 아직 도는 열: 무작위 그림
            elif tick == stops[c]:
                state["grid"][r][c] = state["result"][r][c]

    if state["near_miss"] and tick > stops[3]:
        state["message"] = "두근두근... 다섯 번째 칸!"

    render()

    if tick >= stops[4]:
        finish_spin()
        return

    remaining = stops[4] - tick
    delay = SPIN_DELAY
    if remaining < 6:
        delay = SPIN_DELAY + (6 - remaining) * 30
    if state["near_miss"] and tick > stops[3]:
        delay += 40
    screen.ontimer(spin_step, delay)


def finish_spin():
    # 666이면 당첨 판정 없이 지갑 몰수
    if state["is_666"]:
        lost = state["wallet"]
        state["wallet"] = 0
        state["shown_wallet"] = 0
        highlight_cells([(1, 1), (1, 2), (1, 3)], "#ff0000")
        flash_background(8, "#8b0000", "black")
        play_sound("bad")
        state["message"] = "666 !!! 지갑의 " + str(lost) + "코인을 빼앗겼다"
        state["sub_message"] = "ATM에 넣어둔 " + str(state["bank"]) + "코인은 안전  /  지갑이 비었으면 N: 라운드 끝내기"
        render()
        after_spin()
        return

    wins = find_patterns(state["result"])
    if len(wins) == 0:
        state["message"] = "꽝!"
        state["sub_message"] = ""
        after_spin()
        return

    total = 0
    names = []
    for pname, sym_index, cells in wins:
        total += pattern_payout(pname, sym_index)
        names.append(pname + " " + SYMBOLS[sym_index]["text"])
        if pname == "잭팟":
            highlight_cells(cells, "#ff4757")
        else:
            highlight_cells(cells, "#ffd32a")

    state["win"] = total
    if wins[0][0] == "잭팟":
        state["message"] = "JACKPOT !!!  +" + str(total)
        flash_background(12, "gold", "#ff4757")
        play_sound("jackpot")
    elif len(wins) >= 3:
        state["message"] = "패턴 " + str(len(wins)) + "개 동시!  +" + str(total)
        play_sound("big_win")
    else:
        state["message"] = "+" + str(total) + " 코인!"
        play_sound("win")

    # 패턴 이름은 최대 4개까지만 표시
    shown = names[:4]
    if len(names) > 4:
        shown.append("...")
    state["sub_message"] = "   ".join(shown)

    state["wallet"] += total
    state["phase"] = COUNTING
    count_up()


def count_up():
    gap = state["wallet"] - state["shown_wallet"]
    if gap > 0:
        state["shown_wallet"] += max(1, gap // 8)
        render()
        screen.ontimer(count_up, 30)
        return
    state["shown_wallet"] = state["wallet"]
    after_spin()


def after_spin():
    """스핀 한 번이 끝난 뒤: 라운드가 끝났는지 확인"""
    # 스핀을 다 써도 바로 끝내지 않음 → 라운드가 끝나기 전에 B로 예치해서 이자를 받을 기회
    if state["spins_left"] <= 0:
        state["sub_message"] = "스핀 끝!  B: 예치(라운드 끝 이자 10%)  /  N: 라운드 끝내기"
    elif state["wallet"] < spin_cost() and not state["is_666"]:
        state["sub_message"] = "지갑 코인 부족 → " + no_money_hint()
    state["phase"] = READY
    render()


def deposit():
    amount = state["wallet"]
    if amount <= 0:
        state["message"] = "지갑에 넣을 코인이 없어요"
        state["sub_message"] = ""
    else:
        state["bank"] += amount
        state["wallet"] = 0
        state["shown_wallet"] = 0
        state["message"] = "ATM에 " + str(amount) + "코인 예치!"
        play_sound("bank")
        state["sub_message"] = "666에서 안전 + 라운드 끝날 때 이자 10%  /  스핀하려면 W로 출금(수수료 10%)"
    render()


def withdraw():
    amount = state["bank"]
    if amount <= 0:
        state["message"] = "ATM에 출금할 코인이 없어요"
        state["sub_message"] = ""
    else:
        fee = math.ceil(amount * WITHDRAW_FEE)        # 수수료는 올림 (최소 1코인)
        state["bank"] = 0
        state["wallet"] += amount - fee
        state["shown_wallet"] = state["wallet"]
        state["message"] = "ATM에서 " + str(amount - fee) + "코인 출금  (수수료 -" + str(fee) + ")"
        state["sub_message"] = "출금한 코인은 다시 666 위험에 노출돼요"
        play_sound("withdraw")
    render()


def end_round():
    interest = int(state["bank"] * INTEREST_RATE)
    state["bank"] += interest

    if state["round"] < ROUNDS_PER_STAGE:
        state["round"] += 1
        state["spins_left"] = SPINS_PER_ROUND
        state["phase"] = READY
        state["message"] = "라운드 종료! ATM 이자 +" + str(interest) + "   →  ROUND " + str(state["round"])
        state["sub_message"] = "빚 " + str(DEBTS[state["stage"]]) + "까지 남은 라운드: " + str(ROUNDS_PER_STAGE - state["round"] + 1)
        highlight_pen.clear()
        render()
        return

    pay_debt(interest)


def pay_debt(interest):
    debt = DEBTS[state["stage"]]
    highlight_pen.clear()
    state["message"] = ""
    state["sub_message"] = ""

    # 빚 못 갚음 → 게임오버
    if state["bank"] + state["wallet"] < debt:
        state["phase"] = GAMEOVER
        render()
        play_sound("gameover")
        show_overlay("GAME OVER", "#ff4757", [
            str(state["stage"] + 1) + "단계 빚 " + str(debt) + "을 갚지 못했다...",
            "가진 코인: ATM " + str(state["bank"]) + " + 지갑 " + str(state["wallet"]),
            "클리어한 단계: " + str(state["stage"]),
            "SPACE: 다시 하기     ESC: 종료",
        ])
        return

    # ATM에서 먼저 갚고, 모자라면 지갑에서
    from_bank = min(state["bank"], debt)
    state["bank"] -= from_bank
    state["wallet"] -= debt - from_bank

    # 남은 ATM 코인은 지갑으로 정산 → 다음 단계에서 스핀 자금으로 쓸 수 있음
    # (정산하지 않으면 지갑이 0인 채로 다음 단계가 시작돼 스핀을 못 하고 게임오버가 확정됨)
    state["wallet"] += state["bank"]
    state["bank"] = 0
    state["shown_wallet"] = state["wallet"]

    cleared = state["stage"] + 1
    new_record = cleared > state["best"]
    if new_record:
        save_best(cleared)
        state["best"] = cleared

    # 마지막 단계까지 클리어 → 탈출
    if cleared == len(DEBTS):
        state["phase"] = ESCAPE
        render()
        flash_background(12, "gold", "#2d6a4f")
        play_sound("jackpot")
        show_overlay("ESCAPE !", "#55efc4", [
            "빚 " + str(len(DEBTS)) + "개를 모두 갚고 탈출에 성공했다!",
            "남은 코인: " + str(state["wallet"]),
            "SPACE: 다시 하기     ESC: 종료",
        ])
        return

    state["phase"] = STAGE_CLEAR
    state["stage"] += 1
    render()
    play_sound("clear")
    lines = [
        "빚 " + str(debt) + " 상환 완료!  (마지막 라운드 이자 +" + str(interest) + ")",
        "남은 코인 " + str(state["wallet"]) + " → 전부 지갑으로 정산 (ATM 0부터 다시)",
        "다음 빚: " + str(DEBTS[state["stage"]]) + "   (배율 x" + str(mult()) + ", 스핀 비용 " + str(spin_cost()) + ")",
    ]
    if new_record:
        lines.append("★ 최고 기록 갱신! ★")
    lines.append("SPACE: 다음 단계로")
    show_overlay("STAGE " + str(cleared) + " CLEAR!", "#55efc4", lines)


# =====================================================================
# 8. 입력 처리 - 상태별로 허용된 키만 동작, ESC는 항상 동작
# =====================================================================
def on_space():
    phase = state["phase"]
    if phase == TITLE or phase == GAMEOVER or phase == ESCAPE:
        new_game()
    elif phase == STAGE_CLEAR:
        start_stage()
    elif phase == READY:
        start_spin()


def on_bank():
    if state["phase"] == READY:
        deposit()


def on_withdraw():
    if state["phase"] == READY:
        withdraw()


def on_next_round():
    if state["phase"] == READY:
        end_round()


def on_escape():
    if winsound is not None:
        winsound.PlaySound(None, winsound.SND_PURGE)
    screen.bye()


screen.onkeypress(on_space, "space")
screen.onkeypress(on_bank, "b")
screen.onkeypress(on_bank, "B")
screen.onkeypress(on_withdraw, "w")
screen.onkeypress(on_withdraw, "W")
screen.onkeypress(on_next_round, "n")
screen.onkeypress(on_next_round, "N")
screen.onkeypress(toggle_sound, "m")
screen.onkeypress(toggle_sound, "M")
screen.onkeypress(on_escape, "Escape")
screen.listen()


# =====================================================================
# 9. 실행
# =====================================================================
def main():
    prepare_sounds()
    draw_machine()
    show_title()
    screen.mainloop()


if __name__ == "__main__":
    try:
        main()
    except turtle.Terminator:
        pass
