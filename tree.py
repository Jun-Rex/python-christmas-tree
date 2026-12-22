"""一棵谁都能往上挂东西的圣诞树。只要装了 Python 就能跑，不用装别的。

    python3 tree.py          先是一棵光秃秃的树。打几个字，按回车，就挂上去了
    python3 tree.py 🐟 小川   也可以一开始就挂好

每多挂一样，树就多亮一圈。按 Ctrl+C 停。
想让挂件自己动，翻到文件最下面，写在那里。
"""
import _thread
import math
import os
import random
import shutil
import sys
import threading
import time
import unicodedata

ornaments: list = []    # 树上挂的东西，都在这个列表里
SPIN = 0.7              # 树转得多快
now = 0                 # 树已经转了几秒


def hang(thing):
    """往树上挂一样东西。文字、表情都行，也可以是一个函数，t 是过了几秒。"""
    front = math.pi / 2 - now * SPIN                # 树在转的时候挂，就挂在正对着你的这一面
    angle = front if now else len(ornaments) * 2.4
    ornaments.append((thing if callable(thing) else lambda t: str(thing), angle))
    return thing


# ---------- 树长什么样 ----------
random.seed(1225)
NEEDLES = []            # 每根松针记四个数：多高、离树干多远、朝哪边、在这一层的哪儿
for _ in range(5200):
    high = 1 - random.random() ** 0.62              # 0 是树底，1 是树顶，底下多一些
    layer = 1 - (high * 5) % 1                      # 一共五层，每层下宽上窄
    wide = (1 - high * 0.97) * (0.50 + 0.50 * layer)
    NEEDLES.append((high, wide * random.uniform(0.70, 1), random.uniform(0, math.tau), layer))
SNOW = [(random.random(), random.random(), random.uniform(0.05, 0.14)) for _ in range(70)]
BULBS = [(255, 60, 60), (255, 190, 40), (70, 180, 255), (255, 100, 210), (255, 250, 225)]


def spiral(k):
    """k 从 0 到 1，沿着树从下往上绕五圈，彩带、灯和挂件都排在这条线上。"""
    high = 0.05 + 0.84 * k
    return high, (1 - high * 0.97) * (0.60 + 0.42 * (1 - (high * 5) % 1)), k * 5 * math.tau


def draw(t, cols=80, rows=36):
    """画出第 t 秒的样子，返回一整屏文字。一个字符格上下各算一个点。"""
    global now
    now = t
    tall = rows * 2
    size = min(tall * 0.80, cols * 1.05)            # 树有多高
    middle, floor = cols / 2, tall * 0.93
    dots, near = {}, {}                             # 每个点的颜色，和它离我们多近

    def put(x, y, color, depth):
        spot = int(x), int(y)
        if 0 <= spot[0] < cols and 0 <= spot[1] < tall and depth > near.get(spot, -9):
            dots[spot], near[spot] = color, depth

    def shine(x, y, color, power):
        """让灯把周围也照亮一点。"""
        for a, b, far in ((0, 0, 1), (1, 0, .5), (-1, 0, .5), (0, 1, .5), (0, -1, .5), (1, 1, .22), (-1, 1, .22), (1, -1, .22), (-1, -1, .22)):
            spot = int(x) + a, int(y) + b
            if spot in dots:
                dots[spot] = tuple(min(255, int(old + new * power * far)) for old, new in zip(dots[spot], color))

    def place(high, wide, angle):
        """把树上的一个位置换成屏幕上的位置。整棵树一直在慢慢转。"""
        angle += t * SPIN
        depth = math.sin(angle) * wide              # 大于 0 就是朝着我们这一面
        return middle + math.cos(angle) * wide * size * 0.42, floor - size * 0.09 - high * size * 0.86 + depth * size * 0.05, depth

    for x, y, speed in SNOW:                        # 雪在最后面
        put((x + 0.02 * math.sin(t + y * 9)) * cols, (y + t * speed) % 1 * floor, (150, 165, 190), -5)
    for x in range(cols):                           # 地上的积雪
        for y in range(int(floor + 1.2 * math.sin(x * 0.13)), tall):
            put(x, y, (205, 216, 235), -4)
    for y in range(int(size * 0.13)):               # 树干
        for x in range(-int(size * 0.035), int(size * 0.035) + 1):
            put(middle + x, floor - y, (105, 68, 42), -3)
    for high, wide, angle, layer in NEEDLES:
        x, y, depth = place(high, wide, angle)
        light = max(0.10, 0.24 + 0.34 * depth + 0.62 * layer ** 2 + 0.12 * math.sin(angle * 37))
        snow = 90 * max(0, layer - 0.90) * 10 * (0.5 + 0.5 * math.sin(angle * 53))
        put(x, y, tuple(min(255, int(c * light + snow)) for c in (24, 150, 70)), depth)

    lamps = min(len(ornaments) * 15, 90)            # 每挂一样东西，就多亮十五盏灯
    for n in range(600 if ornaments else 0):        # 再绕一条金色彩带
        x, y, depth = place(*spiral(n / 600))
        if depth > 0:
            put(x, y, (150, 112, 44), depth + 0.5)
    for n in range(lamps):
        x, y, depth = place(*spiral((n + 0.5) / lamps))
        if depth > 0:
            shine(x, y, BULBS[n % len(BULBS)], 0.75 + 0.35 * math.sin(t * 3 + n * 1.7))
    if ornaments:                                   # 树上有东西了，星星才亮
        top, beat = floor - size * 0.97, 0.88 + 0.12 * math.sin(t * 4)
        for a in range(-3, 4):
            for b in range(-3, 4):
                if abs(a) * abs(b) < 1 or abs(a) == abs(b) == 1:
                    put(middle + a, top + b, (int(255 * beat), int(222 * beat), int(90 * beat)), 3)

    words = {}                                      # 挂件是文字，盖在点的上面
    for n, (thing, angle) in enumerate(ornaments):
        high, wide, _ = spiral((n * 0.618 + 0.22) % 1)
        x, y, depth = place(high, wide, angle)
        if depth > 0:                               # 转到背面就看不见了
            label = " %s " % thing(t)
            left, row = int(x) - len(label) // 2, int(y) // 2
            for letter in label:
                if letter in "\ufe0f\u200d":        # 表情里看不见的连接符，不占地方
                    continue
                if left < cols - 2 and 0 <= row < rows:
                    words[left, row] = letter
                left += 2 if unicodedata.east_asian_width(letter) in "WF" else 1

    screen = []
    for row in range(rows):
        line, col = "", 0
        while col < cols:
            up, down = dots.get((col, row * 2), (8, 12, 28)), dots.get((col, row * 2 + 1), (8, 12, 28))
            letter = words.get((col, row), "▀")
            if letter == "▀":                       # 上半格一个颜色，下半格一个颜色
                line += paint(38, up) + paint(48, down) + letter
            else:                                   # 挂件写在一块红牌子上
                line += paint(38, (255, 246, 220)) + paint(48, (150, 26, 38)) + letter
            col += 2 if unicodedata.east_asian_width(letter) in "WF" else 1
        screen.append(line + "\033[0m")
    return "\n".join(screen)


TRUE_COLOR = os.environ.get("COLORTERM") in ("truecolor", "24bit") or "WT_SESSION" in os.environ


def paint(kind, color):
    """告诉终端换个颜色。老一点的终端只认 256 种，就挑最接近的。"""
    if TRUE_COLOR:
        return "\033[%d;2;%d;%d;%dm" % (kind, *color)
    r, g, b = (round(c / 255 * 5) for c in color)
    return "\033[%d;5;%dm" % (kind, 16 + 36 * r + 6 * g + b)


typed: list = []        # 你正在打、还没按回车的字
before: list = []       # 终端原来的设置，退出时还给它


def keys():
    """一个键一个键地读。不这么做，终端会自己把字打到画面中间，把树挤歪。"""
    if os.name == "nt":                             # Windows
        import msvcrt
        while True:
            key = msvcrt.getwch()
            if key == "\x03":                       # Ctrl+C
                _thread.interrupt_main()
            yield key
    import termios                                  # Mac 和 Linux
    import tty
    before.append(termios.tcgetattr(sys.stdin))
    tty.setcbreak(sys.stdin)
    while True:
        yield sys.stdin.read(1)


def press(key):
    """按了一个键：回车就挂上去，退格就删掉，别的先记着。"""
    if key in ("\r", "\n"):
        word = "".join(typed).strip().encode("utf-16", "surrogatepass").decode("utf-16", "ignore")
        typed.clear()
        if word:
            hang(word[:12])
    elif key in ("\b", "\x7f"):
        del typed[-1:]
    elif key >= " ":
        typed.append(key)


def listen():
    for key in keys():
        press(key)


def show():
    """一直播放，直到按 Ctrl+C。"""
    os.system("")                                   # 让 Windows 的终端也认颜色
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.stdin.isatty():
        threading.Thread(target=listen, daemon=True).start()
    print("\033[2J\033[?25l", end="")
    start = time.time()
    try:
        while True:
            cols, rows = shutil.get_terminal_size()
            cols, rows = min(cols, 160), min(rows - 2, 60)
            line = "\n\033[K  打几个字，按回车挂上去：" + "".join(typed[-20:]).encode("utf-8", "ignore").decode() + "▏"
            print("\033[H" + draw(time.time() - start, cols, rows) + line, end="", flush=True)
            time.sleep(0.05)
    except KeyboardInterrupt:
        print("\033[0m\033[?25h\n  圣诞快乐！树上一共挂了 %d 样东西。" % len(ornaments), flush=True)
        if before:
            import termios
            termios.tcsetattr(sys.stdin, termios.TCSANOW, before[0])
        os._exit(0)


# ---------- 从这里开始挂，一行一个 ----------
# hang("🐟")
#
# 会动的也行，写成函数就可以。去掉下面三行前面的 # 试试：
# @hang
# def heart(t):
#     return "💗" if int(t * 2) % 2 else "🤍"


if __name__ == "__main__":
    for word in sys.argv[1:]:
        hang(word)
    show()
