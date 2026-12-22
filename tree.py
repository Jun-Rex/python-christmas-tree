# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pygame-ce"]
# ///
"""一棵用 Python 工具的名字长成的圣诞树。

    pip install -U numpy pygame-ce
    python tree.py                 先是一根光杆，1991 年的 Python。打几个字按回车，挂上去，树就长七年
    python tree.py 小川 圣诞快乐      也可以一开始就挂好

树上的果子能点。鼠标拖着能转，F11 全屏，Esc 退出。
"""
import math
import os
import sys
import unicodedata
import webbrowser
from pathlib import Path

import numpy as np
import pygame

if not hasattr(pygame, "Window"):
    sys.exit("装的 pygame 不对，要用新一点的 pygame-ce。先后输入这两行：\n"
             "{0} -m pip uninstall -y pygame pygame-ce\n{0} -m pip install pygame-ce".format("python" if os.name == "nt" else "python3"))
os.environ["SDL_RENDER_SCALE_QUALITY"] = "1"                               # 图缩放时抹平，字边上才不起锯齿
from pygame._sdl2.video import Renderer, Texture

import fruit
from letters import pieces, wide, write
from scenes import blur, cloud, grid, surf, tint

BORN, NOW = 1991, 2026                      # 从 Python 发布那年，长到今年
STEP = 7                                    # 挂一样，长几年
WINDOW = 1280, 800                          # 窗口刚打开多大
LEAVES = Path(__file__).parent / "leaves.txt"                              # 一行一年，那年有了哪些工具
# 写得大一点的那些，越靠前越先挑地方
BIG = ("numeric numpy scipy pandas matplotlib torch transformers jax django stackless astropy biopython "
       "openai anthropic tensorflow scikit-learn requests pygame flask pillow ipython pytest langchain vllm fastapi uv "
       "keras sympy nltk cython numba xgboost onnx").split()

rnd = np.random.default_rng(1989)


def soft(a, b, x):
    """x 从 a 走到 b，慢慢地从 0 变到 1。"""
    k = np.clip((x - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def spring(t):
    """弹一下再停住。"""
    return 1 - math.exp(-5 * t) * math.cos(9 * t) if t > 0 else 0.0


# ---------- 一、树怎么长 ----------
def tall(year):
    """这一年树有多高。"""
    return 330 + (np.asarray(year, float) - BORN) * 23.6


def reach(y, year):
    """这一年，高度 y 的树枝伸出去多长。"""
    return 1.17 * np.maximum(tall(year) - y - 8, 0) ** .86


def year_at(y, d):
    """离树干 d 远、高 y 的地方，是哪年长出来的。"""
    return BORN + (y + 8 + (np.maximum(d, 1) / 1.17) ** (1 / .86) - 330) / 23.6


def limb(y, a, d):
    """树枝上离树干 d 远的一点在哪。枝条先往上翘，再被自己压弯。"""
    return d * np.cos(a), y - d * d / 1650 + d * .30 * (y / 1150) ** 2, d * np.sin(a)


N = 128
BY = 128 + (np.arange(N) + .5) / N * 1000 + rnd.normal(0, 4, N)            # 每根枝长在多高
BA = np.arange(N) * 2.39996 + rnd.normal(0, .10, N)                        # 朝哪边
BK = rnd.uniform(.86, 1.06, N)                                             # 有长有短


def make_twigs():
    """小枝。每根记着：长在哪根大枝上、离树干多远、往哪边岔、多大、第几张图、哪年长的、在大枝的几成处。"""
    rows = []
    for i in range(N):
        full = reach(BY[i], NOW) * BK[i]
        for d in np.arange(6, full, 25):
            for side in (-1, 1):
                dd = min(full * .99, d + rnd.uniform(-9, 9))
                born = max(year_at(BY[i], dd / BK[i]) + rnd.uniform(0, 2.5), 1994 + 10 * rnd.random())
                size = rnd.uniform(.72, 1.1) * (.72 + .28 * dd / full)
                rows.append((i, dd, side * rnd.uniform(.35, 1.05), size, rnd.integers(0, 14), min(born, NOW), dd / full))
    return np.array(rows).T


TWIG = make_twigs()


def rest(y, a, d):
    """树不转的时候，这一点在画面上的位置（单位，往上是正）。"""
    x, up, z = limb(y, a, d)
    k = 1 + z / 2600
    return x * k, up * k - z * .17, z


FRONT = math.pi / 2
FRUIT_AT = [17, 8, 56, 63, 90, 53, 111, 92]                                # 果子和牌子各挂在哪根枝上，挑过，每一年都不打架
TAG_AT = [29, 30, 42, 69, 71, 14, 105, 21, 43, 16, 40, 61]


# ---------- 二、窗口里的一切 ----------
class Tree:
    def __init__(self, renderer, size):
        self.r = renderer
        self.tags: list = []                # 挂上去的字：什么字、哪一秒挂的。前面 12 样，背面 12 样
        self.gone = 0                       # 再早的就摘掉了，一共摘了几样
        self.ripe: dict = {}                # 熟了的果子：第几颗、哪一秒熟的
        self.year, self.speed = float(BORN), 0.0          # 长到哪年了，这会儿一秒长几年
        self.open, self.card = 0.0, None    # 卡片打开了几成，开的是哪一颗
        self.hover = None
        self.spots: dict = {}               # 每颗果子现在在画面上哪儿
        self.link = self.sheet = pygame.Rect(0, 0, 0, 0)
        self.plan()
        self.fit(size)

    # ----- 名字摆在哪：大的先挑地方，小的见缝插针，都不压果子和牌子 -----
    def plan(self, seed=2):
        r = np.random.default_rng(seed)
        names = [(n, int(line.split()[0])) for line in LEAVES.read_text("utf-8").splitlines() for n in line.split()[1:]]
        names.sort(key=lambda t: BIG.index(t[0].lower()) if t[0].lower() in BIG else 99)
        steps = range(BORN + 7, NOW + 1, 7)                           # 挑这几年来看挤不挤
        taken: dict = {q: [] for q in steps}                          # 到那年，哪些地方已经占了

        def spread(y, a, d, w, h, since):
            """这样东西在那几年各占哪块地方。"""
            for q in steps:
                if since <= q:
                    x, sy, _ = rest(y, a, min(d, float(reach(y, q + 1)) + 4))
                    yield q, (x - w, sy - h, x + w, sy + h)

        def clash(q, b):
            return any(b[2] >= c[0] and b[0] <= c[2] and b[3] >= c[1] and b[1] <= c[3] for c in taken[q])

        for n, b in enumerate(FRUIT_AT + TAG_AT[:5]):
            since, w, h = (int(fruit.FRUIT[n]["when"]), 60, 152) if n < 8 else (steps[n - 8], 76, 100)
            for q in steps:
                if since <= q:
                    x, y, z = rest(BY[b], BA[b], reach(BY[b], q) * BK[b] * .97)
                    k = 1 + z / 2600
                    taken[q].append((x - w * k, y - h * k, x + w * k, y + 6))
        self.names = []
        for n, year in [("Python 0.9.0", 1991)] + names:
            big = n.lower() in BIG or year == 1991
            size = 29 if big else float(r.uniform(14, 18))
            w = wide(n, size, "粗" if big else "中") / 2 + (18 if big and year > 1991 else 0) + 6
            inner = np.clip((year - 1996) / 24, 0, 1)                  # 老的靠里，新的靠外
            spot, least = (200, FRONT, 4) if year == 1991 else None, 99
            for k in range(0 if spot else 900 if big else 40):
                y = r.uniform(140, min(1120, float(tall(year + 2)) - 40))
                if r.random() > (float(reach(y, NOW)) + 50) / 420:
                    continue
                a = FRONT + r.uniform(-1.5, 1.5)
                d = float(reach(y, NOW)) * r.uniform(.28 + .30 * inner, .72 + .28 * inner)
                x, sy, z = rest(y, a, d)
                if big and z < d * .30 or sy < 74 and abs(x) < 190 + w:
                    continue
                boxes = list(spread(y, a, d, w, size * .52, year))
                if clash(*boxes[-1]):                                    # 长成以后一定不能挤
                    continue
                bad = sum(clash(*b) * weight for b, weight in zip(boxes[-2::-1], (4, 3, 2, 1))) if big else 0
                if bad < least:                                          # 中间几年也尽量不挤
                    spot, least = (y, a, d), bad
                if not least:
                    break
            if spot is None:                # 前面没地方了，去树的背面
                y = r.uniform(140, min(1120, float(tall(year + 2)) - 40))
                spot = (y, -FRONT + r.uniform(-1.4, 1.4), float(reach(y, NOW)) * r.uniform(.6, 1))
            else:
                for q, box in spread(*spot, w, size * .52, year):
                    taken[q].append(box)
            self.names.append((n, year, big, size, *spot))
        self.at = {n[0]: i for i, n in enumerate(self.names)}
        self.NY, self.NA, self.ND, self.NB = [np.array([n[k] for n in self.names], float) for k in (4, 5, 6, 1)]
        self.seen = np.zeros(len(self.names))

    # ----- 窗口多大，就把所有的图按那个大小备好 -----
    def tex(self, im, add=False):
        t = Texture.from_surface(self.r, im)
        t.blend_mode = pygame.BLENDMODE_ADD if add else pygame.BLENDMODE_BLEND
        return t

    def fit(self, size):
        self.W, self.H = size
        self.u = u = self.scale()
        self.words: dict = {}
        self.cards: dict = {}
        self.back = self.tex(self.make_back(int(self.W * 1.4), int(self.H * 1.25), self.W * .7, self.ground()))
        self.stump = self.tex(self.make_stump())
        self.twigs = [[self.tex(self.make_twig(i, flip)) for i in range(14)] for flip in (False, True)]
        X, Y = grid(128, 128)
        self.dot = self.tex(tint(surf(np.ones((128, 128)), 1, 1), np.clip(np.exp(-(X * X + Y * Y) * 5) - .007, 0, 1)), True)
        self.flake = self.tex(tint(surf(np.ones((64, 64)), 1, 1), np.clip((1 - np.hypot(*grid(64, 64))) * 3, 0, 1)))
        X, Y = grid(64, 64)
        self.bark = self.tex(tint(surf(*[np.clip(1.0 - .62 * np.abs(Y + .25), .25, 1) * (.8 + .4 * cloud(X * .6, Y * 2.5, 4))] * 3), np.clip((1 - np.abs(Y)) * 6, 0, 1)))
        self.leaf = []
        for n, year, big, s, *_ in self.names:
            t = write(n, s * u, kind="粗" if big else "中")
            if big and year > 1991:
                y = write(str(year), s * u * .56, kind="中")
                both = pygame.Surface((t.get_width() + y.get_width() + int(6 * u), t.get_height()), pygame.SRCALPHA)
                both.fill((255, 255, 255, 0))
                both.blit(t, (0, 0), special_flags=pygame.BLEND_RGBA_MAX)
                y.fill((255, 255, 255, 165), special_flags=pygame.BLEND_RGBA_MULT)
                both.blit(y, (t.get_width() + int(5 * u), int(t.get_height() * .40)), special_flags=pygame.BLEND_RGBA_MAX)
                t = both
            self.leaf.append(self.tex(t))
        self.balls = [self.tex(fruit.ball(f, 56 * u)) for f in fruit.FRUIT]
        self.star = self.tex(self.make_star())
        self.levels = []
        for k in (4, 8, 16, 32, 64):
            t = Texture(self.r, (max(1, self.W // k), max(1, self.H // k)), target=True, scale_quality=1)
            t.blend_mode = pygame.BLENDMODE_ADD
            self.levels.append(t)

    def make_back(self, W, H, cx, by):
        """夜色和雪地。cx、by 是树根的位置。"""
        w, h = W // 2, H // 2
        x, y = np.meshgrid((np.arange(w) * 2 - cx) / self.u, (np.arange(h) * 2 - by) / self.u, indexing="ij")
        d = np.hypot(x / 700, (y + 480) / 760)
        g = np.exp(-d ** 2 * 1.4)[..., None]
        c = np.array([.022, .032, .052]) + g * [.105, .108, .088] + (np.exp(-(np.clip(-y - 10, 0, 9e9) / 260) ** 1.3) * (cloud(x / 420, y / 170, 5) + .35))[..., None] * [.030, .042, .066]
        floor = np.clip(y + 60, 0, 1e9)
        snow = soft(-60, 30, y) * np.exp(-floor / 900)
        n = cloud(x / 260, y / 60, 12) * .5 + .5
        pool = np.exp(-((x / 430) ** 2 + ((y - 60) / 92) ** 2)) + .35 * np.exp(-((x / 900) ** 2 + ((y - 60) / 190) ** 2))
        c = c + (snow * n)[..., None] * [.085, .110, .160] + (pool * snow * (.55 + .45 * n))[..., None] * [.85, .55, .24]
        c = c * (1 - .35 * np.clip(np.hypot(x / 1500, (y + 500) / 1300), 0, 1) ** 2)[..., None]
        c += np.random.default_rng(4).normal(0, .0045, (w, h, 1))
        return surf(c[..., 0], c[..., 1], c[..., 2])            # 只有一半大，画的时候再放大，本来就是糊的

    def make_stump(self):
        """ABC 的树桩：上面是年轮，边上是树皮。"""
        u = self.u
        w, h = int(340 * u), int(190 * u)
        x, y = np.meshgrid((np.arange(w) - w / 2) / u, np.arange(h) / u - 44, indexing="ij")
        rx, ry = 124, 32
        v = np.zeros_like(x)
        for _ in range(4):
            half = rx + 26 * np.clip(v, 0, 1) ** 2
            v = (y - ry * np.sqrt(np.clip(1 - (x / half) ** 2, 0, 1))) / 92
        side = (np.abs(x) < half) & (v > -.02) & (v < 1) | (np.hypot(x / rx, y / ry) < 1)
        th = np.arcsin(np.clip(x / half, -1, 1))
        rough = cloud(th * 5, v * .55, 31) * .7 + .3 * cloud(th * 14, v * 1.2, 32)
        groove = np.clip((np.abs(np.sin(th * 13 + 3.2 * cloud(th * 2.5, v * .8, 33))) - .05) * 3, 0, 1)
        light = (.40 + .60 * np.cos(th * .95 - .1)) * (1.25 - .55 * v)
        c = (np.array([.47, .30, .18]) * ((.60 + .62 * rough) * (.66 + .34 * groove) * light)[..., None])
        r = np.hypot(x / rx, y / ry)
        wob = r + .030 * cloud(x / 60, y / 16, 35) - .015
        ring = .5 + .5 * np.sin(wob * 62)
        top = np.array([.78, .54, .30]) * (.70 + .22 * ring + .18 * cloud(x / 40, y / 10, 36) - .22 * r ** 3)[..., None]
        top = np.where((r > .93)[..., None], np.array([.40, .25, .15]) * (.8 + .4 * rough)[..., None], top)
        c = np.where((r < 1)[..., None], top, c)
        im = tint(surf(c[..., 0], c[..., 1], c[..., 2]), blur_mask(side))
        for dy, col in ((2, (120, 74, 40)), (-1.6, (40, 20, 9)), (0, (255, 214, 146))):       # 刻上去的字：下边一道亮，上边一道暗
            t = write("ABC", 50 * u, col, "粗")
            im.blit(t, (w / 2 - t.get_width() / 2, (44 + 82 + dy) * u - t.get_height() / 2))
        return im

    def make_twig(self, i, flip):
        """一根小枝。上面的针叶，每一根都是一个工具的名字。"""
        u, r = self.u, np.random.default_rng(100 + i)
        w, h = int(150 * u), int(96 * u)
        sheet = pygame.Surface((w, h), pygame.SRCALPHA)
        sheet.fill((255, 255, 255, 0))
        for k in range(46):
            s = k / 45
            n = self.names[int(r.integers(1, len(self.names)))][0]
            t = write(n, r.uniform(8.5, 11) * u, (255, 255, 255), "中")
            side = 1 if k % 2 else -1
            ang = (r.uniform(20, 46) * (1 - .45 * s)) * side
            L = t.get_width()
            x, y = (4 + s * 100) * u + math.cos(math.radians(ang)) * L / 2, h / 2 + math.sin(math.radians(ang)) * L / 2
            if flip:
                x, ang = w - x, -ang
            t.fill((255, 255, 255, int(255 * r.uniform(.45, 1))), special_flags=pygame.BLEND_RGBA_MULT)
            t = pygame.transform.rotozoom(t, -ang, 1)
            sheet.blit(t, (x - t.get_width() / 2, y - t.get_height() / 2), special_flags=pygame.BLEND_RGBA_MAX)
        a = pygame.surfarray.array_alpha(sheet).astype(float) / 255
        x = np.linspace(0, 1, w)[:, None]
        x = 1 - x if flip else x
        g = .50 + .62 * x
        return tint(surf(g * np.ones((w, h)), g, g), np.clip(a * 1.25, 0, 1))

    def make_star(self):
        n = int(110 * self.u) * 2
        X, Y = grid(n, n)
        a, r = np.arctan2(X, -Y), np.hypot(X, Y)
        turn, far, near = np.abs((a / math.tau * 5 + .5) % 1 - .5) * math.tau / 5, .92, .37     # 离最近的尖转了多少，尖和凹各离中心多远
        edge = far * near * math.sin(math.pi / 5) / (near * np.sin(math.pi / 5 - turn) + far * np.sin(turn))
        q = np.floor((a / math.tau * 10) % 2)
        lit = np.where(q > 0, 1.0, .86)                          # 一半亮一半暗，才有棱
        im = tint(surf(lit ** .2, .95 * lit, .74 * lit ** 2.4), np.clip((edge - r) * n / 2, 0, 1))
        return pygame.transform.smoothscale(im, (n // 2, n // 2))

    def word(self, text, size, kind="汉粗"):
        return self.once((text, round(size), kind), lambda: write(text, size, kind=kind))

    def once(self, key, make):
        """同样的字只画一次，图留着下回用。太多了就清空重来，不然显存一直涨。"""
        if key not in self.words:
            if len(self.words) > 300:
                self.words.clear()
            self.words[key] = self.tex(make())
        return self.words[key]

    # ----- 挂东西 -----
    def hang(self, word, t):
        word = "".join(pieces(str(word).strip())[:10])
        if any(c.isprintable() and unicodedata.category(c) != "Mn" for c in word):                    # 看不见的字不算
            self.tags.append((word, t))
            if len(self.tags) > 2 * len(TAG_AT):
                self.tags.pop(0)
                self.gone += 1

    def goal(self, t):
        """已经挂稳的有几样，树就该长到哪年。字从底下飞上去要 .9 秒。"""
        return float(min(NOW, BORN + STEP * (self.gone + sum(t - when > .9 for _, when in self.tags))))

    def grow(self, t, dt):
        """往该到的那年长，先慢后快再慢。中间又挂上一样，就接着往上长，不停下来重来。"""
        goal, k = self.goal(t), 2.2
        off, kick = self.year - goal, self.speed + k * (self.year - goal)
        fade = math.exp(-k * dt)
        self.year, self.speed = goal + (off + kick * dt) * fade, (self.speed - k * kick * dt) * fade
        if goal - self.year < .02:
            self.year, self.speed = goal, 0.0

    def settle(self):
        """马上长到位，不看过程。"""
        self.tags = [(w, -99.0) for w, _ in self.tags]
        self.year, self.speed = self.goal(0), 0.0
        self.ripe = {i: -99.0 for i, f in enumerate(fruit.FRUIT) if int(f["when"]) <= round(self.year)}
        self.seen[:] = -1

    def scale(self):
        """一个单位是多少像素。"""
        return min(self.H / 1600, self.W / 1150)

    def ground(self):
        """树根在画面多高的地方。窗口又高又窄时，上下匀着留空。"""
        return self.H - 218 * self.u - (self.H - 1600 * self.u) / 2

    def aim(self, o):
        """卡片打开时，横的窗口把树挪到左边，竖的窗口把树往上提。"""
        side = self.W > self.H * 1.15
        self.cx = self.W * (.5 - .19 * o * side)
        self.by = self.ground() - self.H * .24 * o * (not side)

    def lit(self, y, t):
        """高度 y 的地方有多亮。每挂一样，就有一道光从树根跑到树顶。"""
        y = np.asarray(y, float)
        light = np.ones_like(y)
        for _, when in self.tags[-4:]:
            run = (t - when - .9) / 2.6
            if 0 < run < 1.2:
                light = light + .9 * np.exp(-((y - run * 1300) / 110) ** 2)
        return light

    # ----- 贴一张图 -----
    def put(self, tex, x, y, w, h, color=(255, 255, 255), alpha=1.0, angle=0.0, pin=None, glow=None):
        """以 pin（默认正中）为准贴到 x,y。glow 是同时往光里加多少。"""
        if alpha <= .004 or w < 1 or h < 1:
            return
        px, py = pin or (w / 2, h / 2)
        self.sharp.append((tex, x - px, y - py, w, h, color, alpha, angle, px, py))
        if glow:
            self.light.append((tex, x - px, y - py, w, h, glow, alpha, angle, px, py))

    def shine(self, x, y, r, color, alpha=1.0):
        self.light.append((self.dot, x - r, y - r, r * 2, r * 2, color, alpha, 0, r, r))

    def flush(self):
        """把攒着的清楚的图贴上去。"""
        for tex, x, y, w, h, color, alpha, angle, px, py in self.sharp:
            tex.color, tex.alpha = color, int(min(1.0, alpha) * 255)
            tex.draw(None, (x, y, w, h), angle, (px, py))
        self.sharp = []

    def bloom(self):
        """光晕：把发光的东西画到一张小图上，越缩越小，再一层层放大叠回来。"""
        r = self.r
        for t in self.levels:
            r.target = t
            r.draw_color = (0, 0, 0, 255)
            r.clear()
        r.target = self.levels[0]
        for tex, x, y, w, h, color, alpha, angle, px, py in self.light:
            tex.color, tex.alpha = [int(min(255, max(0, c))) for c in color], int(min(1.0, alpha) * 255)
            tex.draw(None, (x / 4, y / 4, w / 4, h / 4), angle, (px / 4, py / 4))
        for a, b in zip(self.levels, self.levels[1:]):
            r.target, a.color, a.alpha = b, (255, 255, 255), 255
            a.draw()
        for a, b, k in ((4, 3, 1.0), (3, 2, .85), (2, 1, .75), (1, 0, .55)):
            r.target, self.levels[a].alpha = self.levels[b], int(255 * k)
            self.levels[a].draw()
        r.target = None
        self.levels[0].alpha = 210
        self.levels[0].draw(None, (0, 0, self.W, self.H))          # 窗口还在拉的时候也和树对得上

    # ---------- 三、画一帧 ----------
    def see(self, y, a, d, turn):
        x, y, z = limb(y, a + turn, d)
        k = 1 + z / 2600
        return self.cx + x * k * self.u, self.by - y * k * self.u + z * .17 * self.u, z, k

    def under(self, x, y):
        """鼠标底下是第几颗果子。"""
        return next((n for n, (a, b, q) in reversed(self.spots.items()) if math.hypot(x - a, y - b) < q * 1.1), None)

    def draw(self, t, turn=0.0, dt=1 / 60, typed="", loud=True):
        u, r = self.u, self.r
        self.light: list = []
        self.sharp: list = []
        self.grow(t, dt)
        year = self.year
        for i, f in enumerate(fruit.FRUIT):
            if int(f["when"]) <= round(year) and i not in self.ripe:
                self.ripe[i] = t
        o = self.open
        self.aim(o)
        self.floor(t)
        dim = 1 - .80 * o

        # 树枝和小枝，从后往前画
        L = reach(BY, year) * BK
        i = TWIG[0].astype(int)
        on = (TWIG[5] <= year + .01) & (TWIG[1] < L[i])
        T = TWIG[:, on]
        i = T[0].astype(int)
        size = T[3] * soft(0, 1.4, year - T[5] + .5) * (.80 + .20 * soft(BORN, 2012, year))
        x, y, z, k = self.see(BY[i], BA[i], T[1], turn)
        size = size * (1 - soft(200, 150, np.abs(x - self.cx) / u) * soft(105, 60, (self.by - y) / u))   # 别挡着树桩
        go = BA[i] + turn + T[2]                                        # 小枝朝哪边岔出去
        x2, y2 = x + np.cos(go) * 100 * u, y + (24 + 30 * T[6] + np.sin(go) * 17) * u
        ang = np.degrees(np.arctan2(y2 - y, x2 - x))
        run = np.hypot(x2 - x, y2 - y) / (100 * u)
        left = np.abs(ang) > 90
        front = soft(-420, 420, z)
        old = np.clip((T[5] - year + 26) / 26, 0, 1)[:, None]                # 新长的嫩，老的深
        base = np.array([96, 142, 70]) * (1 - old) + np.array([72, 206, 122]) * old
        c = base * ((.12 + .98 * front ** 1.5) * (.48 + .64 * T[1] / np.maximum(L[i], 30)) * self.lit(limb(BY[i], 0, T[1])[1], t))[:, None]
        c = np.clip(c, 0, 255).astype(int)
        w, h = 150 * u, 96 * u
        jobs = []
        for q in np.argsort(z):
            l = bool(left[q])
            long = w * size[q] * (.40 + .60 * min(1, run[q])) * k[q]                 # 冲着你的那些，看着短
            jobs.append((z[q], self.twigs[l][int(T[4][q])], x[q], y[q], long, h * size[q] * k[q], tuple(c[q]), ang[q] - 180 if l else ang[q], l))
        limbs = sorted((math.sin(BA[n] + turn) * L[n], n) for n in range(N) if L[n] > 4)
        self.trunk_done = False
        j = 0
        for z0, n in limbs + [(1e9, None)]:
            while j < len(jobs) and jobs[j][0] < z0 * .5 - 4:
                self.twig(jobs[j])
                j += 1
                if not self.trunk_done and jobs[j - 1][0] > -20:
                    self.trunk(year, t)
            if n is not None:
                if not self.trunk_done and z0 > 0:
                    self.trunk(year, t)
                self.branch(n, L[n], turn, float(self.lit(BY[n], t)))
        self.top(t, year)

        # 牌子和果子的位置先算好，名字让着它们
        hung, keep = [], []
        for n, (word, when) in enumerate(self.tags, self.gone):
            b = TAG_AT[n % len(TAG_AT)]
            back = (self.gone + len(self.tags) - 1 - n) // len(TAG_AT)      # 前面挂满了，老的转到背面
            new, top = (.95 + n * .618) % 1, float(tall(year)) - 30
            low = 140 + (top - 140) * new                                   # 该挂的那根枝还没长出来，先在矮的地方找个空
            grown = float(soft(0, 60, top - BY[b]))
            high, far = low + (BY[b] - low) * grown, float(reach(low, year)) * .6 * (1 - grown) + L[b] * .97 * grown
            x, y, z, k = self.see(high, BA[b] + math.pi * (back % 2), far, turn)
            hung.append((z, "牌", n, x, y, k, word, t - when))
            if z > -200 and t - when > .8:
                w = self.tag(word).width * k / 2 + 5 * u
                keep.append((x - w, y - 4 * u, x + w, y + 98 * k * u))
        for n, when in self.ripe.items():
            b = FRUIT_AT[n]
            x, y, z, k = self.see(BY[b], BA[b], L[b] * .97, turn)
            hung.append((z, "果", n, x, y, k, None, t - when))
            if z > -200:
                keep.append((x - 60 * k * u, y - 4 * u, x + 60 * k * u, y + 152 * k * u))
        self.write_names(turn, year, keep, dt, t)
        self.spots = {}
        for item in sorted(hung):
            self.hang_one(item, t)

        if o > .003:
            r.draw_color, r.draw_blend_mode = (3, 5, 9, int(255 * .74 * o)), pygame.BLENDMODE_BLEND
            r.fill_rect((0, 0, self.W, self.H))
            self.light = [(*q[:6], q[6] * (1 - .86 * o), *q[7:]) for q in self.light]
            self.sharp = [(*q[:6], q[6] * (1 - .80 * o), *q[7:]) for q in self.sharp]
            self.feed(t, turn, o)
        self.snow(t, 1, dim)
        self.bloom()
        self.flush()
        if o > .003:
            self.show_card(t, o)
            self.flush()
        if typed.strip():
            s = self.word(typed, (46 if loud else 34) * u)
            self.put(s, self.W / 2, self.by + (172 if self.H < 1700 * u else 230) * u, s.width, s.height, (255, 226, 170) if loud else (150, 156, 170))
            self.flush()

    def floor(self, t):
        """夜色、远处的雪、树桩。"""
        self.back.draw(None, (self.cx - self.W * .7, self.by - self.ground(), self.W * 1.4, self.H * 1.25))
        self.snow(t, 0, 1 - .80 * self.open)
        w, h = self.stump.width, self.stump.height
        self.put(self.stump, self.cx, self.by, w, h, pin=(w / 2, 44 * self.u))
        self.flush()

    def twig(self, job):
        _, tex, x, y, w, h, color, ang, left = job
        if w > 2:
            tex.color, tex.alpha = color, 255
            tex.draw(None, (x - (w if left else 0), y - h / 2, w, h), ang, (w if left else 0, h / 2))

    def trunk(self, year, t, foot=0.0):
        self.trunk_done = True
        top, n = float(tall(year)) + 26, 48
        s = foot / top + (1 - foot / top) * np.linspace(0, 1, n + 1) ** 2
        x, y, _, k = self.see(s * top - 5, 0, np.zeros(n + 1), 0)
        light = self.lit(s * top, t)
        for q in range(n):
            a = (s[q] + s[q + 1]) / 2
            w = ((7 + 20 * (year - BORN) / 35) * (1 - a) ** .8 * self.u + 1.5) * (1 + .9 * math.exp(-a * top / 26)) * 2 * k[q]
            h = y[q] - y[q + 1]
            self.bark.color, self.bark.alpha = [int(min(255, v * light[q])) for v in (158, 106, 64)], 255
            self.bark.draw(None, (x[q] - h / 2 - 1, (y[q] + y[q + 1]) / 2 - w / 2, h + 3, w), 90)

    def branch(self, n, L, turn, light):
        x, y, z, k = self.see(np.full(6, BY[n]), np.full(6, BA[n]), np.linspace(0, L * .97, 6), turn)
        f = .5 + .5 * math.sin(BA[n] + turn)
        c = [int(min(255, v * light)) for v in (56 + 92 * f, 39 + 60 * f, 24 + 36 * f)]
        for q in range(5):
            w = max(1.6, (2.2 + L / 62) * (1 - q / 5.4) * self.u * 2) * k[q]
            dx, dy = x[q + 1] - x[q], y[q + 1] - y[q]
            s = math.hypot(dx, dy)
            self.bark.color, self.bark.alpha = c, 255
            self.bark.draw(None, (x[q] - 1, y[q] - w / 2, s + 2, w), math.degrees(math.atan2(dy, dx)), (1, w / 2))

    def top(self, t, year):
        """树尖上写着今年是哪年。长到今天，星星才亮。"""
        u, high = self.u, float(tall(year)) + 26
        (x,), (y,), _, (k,) = self.see(np.array([high]), 0, np.zeros(1), 0)
        light = float(self.lit(high, t))
        on = float(soft(2025.5, 2026, year))
        if on:
            w = self.star.width * (.6 + .4 * on) * k
            self.put(self.star, x, y - 18 * u * k, w, w, alpha=on * min(1, light), glow=(255, 190, 90))
            self.shine(x, y - 18 * u * k, 210 * u * k, (255, 170, 80), .55 * on * (.9 + .1 * math.sin(t * 2)) * light)
        s = self.word(str(round(year)), 62 * u, "粗")
        self.put(s, x, y - (46 + 62 * on) * u * k, s.width * k, s.height * k, (255, 226, 164), min(1, light), glow=(210, 130, 50))

    def write_names(self, turn, year, keep, dt, t):
        D = np.minimum(self.ND, reach(self.NY, year + 1) + 4)
        x, y, z, k = self.see(self.NY, self.NA, D, turn)
        front = np.where(self.ND < 10, 1.0, z / np.maximum(D, 60))
        age = year - self.NB
        cand = [i for i in range(len(self.names)) if front[i] > -.12 and age[i] >= -.01]
        boxes = np.zeros((len(cand) + len(keep), 4))
        if keep:
            boxes[:len(keep)] = keep
        n = len(keep)
        want = np.zeros(len(self.names))
        for i in cand:                                                # 大的在前，先占地方；挡着的先让开
            w, h = self.leaf[i].width * k[i] / 2 + 3, self.names[i][3] * self.u * .50
            b = x[i] - w, y[i] - h, x[i] + w, y[i] + h
            q = boxes[:n]
            if not ((b[2] > q[:, 0]) & (b[0] < q[:, 2]) & (b[3] > q[:, 1]) & (b[1] < q[:, 3])).any():
                boxes[n] = b
                n += 1
                want[i] = 1
        self.seen = np.where(self.seen < 0, want, self.seen + (want - self.seen) * min(1, dt * 7))
        self.name_at = x, y, k
        light = self.lit(self.NY, t)
        for i in np.argsort(z):
            if front[i] <= -.12 or age[i] < -.01 or self.seen[i] < .01:
                continue
            _, born, big, s, *_ = self.names[i]
            f = float(soft(-.12, .75, front[i])) * self.seen[i] * float(soft(-.6, 0, age[i])) * min(1, light[i])
            fresh = math.exp(-max(0, age[i]) * .9) * (year < NOW - .01)            # 刚长出来的亮一下
            old = min(1.0, max(0.0, (born - 1996) / 28))
            tex = self.leaf[i]
            tilt = -math.cos(self.NA[i] + turn) * -9 * min(1, self.ND[i] / 200)
            if big:
                c = 255, int(212 + 32 * old), int(136 + 82 * old)
                g = tuple(v * (.62 + fresh) for v in (190, 122, 46))
            else:
                c = tuple(int(p + (q - p) * old) for p, q in ((250, 168), (206, 250), (130, 178)))
                g = tuple(v * (.20 + fresh) for v in (90, 130, 60))
            self.put(tex, x[i], y[i], tex.width * k[i], tex.height * k[i], c, f * (1 if big else .92), tilt, glow=g if big or fresh > .05 else None)

    def tag(self, word):
        return self.once(("牌", word), lambda: self.make_tag(word))

    def make_tag(self, word):
        """一块牌子，带绳子。"""
        z, u = 2, self.u
        kind = "汉粗" if any(ord(c) > 255 for c in word) else "粗"
        t = write(word, min(40, 40 * 230 / wide(word, 40, kind)) * u * z, (66, 30, 8), kind)     # 字多就写小一点
        w, h, rope = t.get_width() + int(40 * u * z), int(62 * u * z), int(30 * u * z)
        full = pygame.Surface((w + 8, h + rope + 4), pygame.SRCALPHA)
        full.fill((255, 226, 170, 0))
        im = full.subsurface((4, 0, w, h + rope))
        im.fill((255, 208, 124, 0))
        pygame.draw.line(im, (240, 208, 140), (w / 2, 0), (w / 2, rope + 4), max(2, int(2.4 * u * z)))
        pygame.draw.rect(im, (255, 240, 204), (0, rope, w, h), border_radius=int(13 * u * z))
        e = max(2, int(3 * u * z))
        for q in range(h - 2 * e):
            k = q / h
            a = pygame.Surface((w - 2 * e, 1))
            a.fill((255, int(222 - 34 * k), int(146 - 50 * k)))
            m = int(11 * u * z)
            inset = int(m - math.sqrt(max(0, m * m - max(0, m - min(q, h - 2 * e - 1 - q)) ** 2)))
            im.blit(a, (e + inset, rope + e + q), (0, 0, w - 2 * e - 2 * inset, 1))
        im.blit(t, (w / 2 - t.get_width() / 2, rope + h / 2 - t.get_height() / 2))
        return pygame.transform.smoothscale(full, (full.get_width() // z, full.get_height() // z))

    def hang_one(self, item, t):
        z, kind, n, x, y, k, word, age = item
        light = min(1, float(self.lit(BY[(TAG_AT if kind == "牌" else FRUIT_AT)[n % 12]], t)))
        c, f = [int(255 * light)] * 3, float(soft(-260, -140, z))
        if kind == "牌":
            tex = self.tag(word)
            fly = float(soft(0, 1.0, age))
            sx, sy = self.W / 2, self.H - 60 * self.u
            px = sx + (x - sx) * fly + math.sin(fly * math.pi) * 150 * self.u * (1 if n % 2 else -1)
            py = sy + (y - sy) * fly - math.sin(fly * math.pi) * 60 * self.u
            sway = 22 * math.exp(-max(0, age - .9) * 1.5) * math.sin((age - .9) * 6) * (age > .9) + 1.6 * math.sin(t * 1.3 + n * 2)
            flash = 1 + 1.6 * math.exp(-max(0, age - 1) * 3) * (age > .9)
            w, h = tex.width * k, tex.height * k
            self.put(tex, px, py, w, h, c, f * min(1, age * 4), angle=sway, pin=(w / 2, 0), glow=[v * flash * light for v in (120, 74, 26)])
            self.shine(px, py + h * .65, 120 * self.u, (255, 140, 50), .42 * f * flash * light)
        else:
            tex, fr = self.balls[n], fruit.FRUIT[n]
            big = max(0.0, spring(age)) * k * (1.10 if self.hover == n and self.card is None else 1)
            w = 112 * self.u * big
            h = w * tex.height / tex.width
            sway = 14 * math.exp(-age * 1.2) * math.sin(age * 5) + 1.8 * math.sin(t * 1.1 + n * 1.7)
            flash = 1 + 3 * math.exp(-age * 2)
            self.put(tex, x, y, w, h, c, f, sway, (w / 2, 0), [70 * light] * 3)
            self.shine(x, y + h - w / 2, w * 1.25, fr["glow"], min(1, .40 * f * flash) * light)
            if z > -200 and age > .2:
                self.spots[n] = x, y + h - w / 2, w / 2

    def feed(self, t, turn, o):
        """点开果子：养出它的那几片叶子亮起来，光沿着线流过去。"""
        n = self.card
        f = fruit.FRUIT[n]
        b = FRUIT_AT[n]
        x, y, z, k = self.see(BY[b], BA[b], float(reach(BY[b], self.year)) * BK[b] * .97, turn)
        tex = self.balls[n]
        w = 112 * self.u * k * (1 + .22 * o)
        h = w * tex.height / tex.width
        fx, fy = x, y + h - w / 2
        X, Y, K = self.name_at
        for m, name in enumerate(f["leaf"]):
            i = self.at.get(name)
            if i is None:
                continue
            lx, ly = X[i], Y[i]
            bend = .30 if lx < fx else -.30
            mx, my = (lx + fx) / 2 + (ly - fy) * bend, (ly + fy) / 2 + (fx - lx) * bend + 40 * self.u
            count = int(math.hypot(fx - lx, fy - ly) / (5 * self.u)) + 8
            for q in range(count):
                s = q / count
                if s > o * 1.15:
                    break
                px, py = (1 - s) ** 2 * lx + 2 * s * (1 - s) * mx + s * s * fx, (1 - s) ** 2 * ly + 2 * s * (1 - s) * my + s * s * fy
                flow = max(0.0, math.sin((s * 3.2 - t * .8 + m * .3) * math.tau)) ** 6
                e = (3.0 + 7 * flow) * self.u
                self.put(self.dot, px, py, e * 2, e * 2, (255, 214, 130), (.60 + .4 * flow) * o)
                if q % 2 == 0:
                    self.shine(px, py, (9 + 20 * flow) * self.u, (255, 160, 60), .5 * o)
        self.shine(fx, fy, w * 1.5, f["glow"], .75 * o)
        self.put(tex, x, y, w, h, alpha=o, pin=(w / 2, 0), angle=1.5 * math.sin(t), glow=(90, 90, 90))
        for name in f["leaf"]:
            i = self.at.get(name)
            if i is not None:
                lx, ly = X[i], Y[i]
                tx = self.leaf[i]
                s = K[i] * (1 + .22 * o)
                self.shine(lx, ly, 95 * self.u, (255, 160, 60), .55 * o)
                self.put(tx, lx, ly, tx.width * s, tx.height * s, (255, 244, 210), o, glow=(255, 176, 76))
        self.fruit_xy = fx, fy

    def show_card(self, t, o):
        n = self.card
        side = self.W > self.H * 1.15
        if n not in self.cards:
            v = min(self.H * (.84 if side else .56) / fruit.height(fruit.FRUIT[n]), self.W * (.42 if side else .84) / fruit.W)
            im, link = fruit.card(fruit.FRUIT[n], v)
            self.cards[n] = self.tex(im), link, v
        tex, link, v = self.cards[n]
        k = .16 + .84 * o
        x1, y1 = (self.W * .725, self.H * .5) if side else (self.W / 2, self.H * .695)
        x, y = self.fruit_xy[0] + (x1 - self.fruit_xy[0]) * o, self.fruit_xy[1] + (y1 - self.fruit_xy[1]) * o
        w, h = tex.width * k, tex.height * k
        ang = -14 * (1 - o) + 1.2
        self.put(tex, x, y, w, h, alpha=min(1, o * 1.6), angle=ang)
        self.link = pygame.Rect(x - w / 2 + link.x * v * k, y - h / 2 + link.y * v * k, link.w * v * k, link.h * v * k)
        self.sheet = pygame.Rect(x - w / 2, y - h / 2, w, h)

    storm = 0.0                             # 雪下得多大，0 是平常

    def snow(self, t, near, dim):
        """near 是 0 画远处的雪，1 画眼前的。"""
        r = np.random.default_rng(77 + near)
        n = int((46 if near else 170) * (1 + 3 * self.storm))
        a, b, c, d = r.random((n, 4)).T
        s = (3.2 + 5 * c) if near else (1.1 + 1.7 * c)
        x = (a * 1.2 - .1 + .012 * np.sin(t * (.5 + d) + b * 9)) * self.W
        y = ((b + t * (.050 + .035 * d) * (1.7 if near else .8)) % 1.1 - .05) * self.H
        for i in range(n):
            e = s[i] * self.u * 2
            self.put(self.flake, x[i], y[i], e, e, (226, 232, 246), (.20 + .16 * d[i] if near else .22 + .34 * d[i]) * (.4 + .6 * dim))


def blur_mask(m):
    s = surf(*[m.astype(float)] * 3)
    return pygame.surfarray.array3d(blur(s, 1))[..., 0] / 255


# ---------- 四、跑起来 ----------
def main(words):
    os.environ["SDL_IME_SHOW_UI"] = "1"                         # Windows 上少了这句，打拼音看不到候选字
    pygame.init()
    window = pygame.Window("圣诞树", WINDOW, resizable=True, allow_high_dpi=True)
    window.minimum_size = 480, 400
    r = Renderer(window, vsync=True, target_texture=True)
    tree = Tree(r, r.get_viewport().size)
    for w in words:
        tree.hang(w, 0)
    tree.settle()
    pygame.key.start_text_input()
    typing = True
    clock, t, still = pygame.time.Clock(), 0.0, 0.0
    typed, half = "", ""                                        # 打好的字，和输入法里还没选定的字
    turn, push, goal, down = 0.0, 0.0, 0.0, None                # 拖着转了多少、惯性、卡片要不要开、鼠标在哪按下的
    size, full = (tree.W, tree.H), False
    while True:
        dt = min(.1, clock.tick(60) / 1000)
        t += dt
        now = r.get_viewport().size
        shown = min(now) > 63                                   # 最小化了就没有地方可画
        if shown:
            still = 0.0 if now != size else still + dt          # 窗口还在拉，先别急着重新备图
            size = now
        if size != (tree.W, tree.H) and still > .15:
            tree.fit(size)
        big = size[0] / window.size[0]
        for e in pygame.event.get():
            if e.type in (pygame.QUIT, pygame.WINDOWCLOSE):
                return
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                if half:                                        # 拼音打到一半，这一下是给输入法的
                    continue
                if not goal:
                    return
                goal = 0.0
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                full = not full
                window.set_fullscreen(True) if full else window.set_windowed()
            elif e.type == pygame.RENDER_DEVICE_RESET:          # 显卡重启过，图都没了，重新备一遍
                tree.fit(size)
            elif e.type == pygame.TEXTINPUT and not goal:
                typed, half = "".join(pieces(typed + e.text)[:10]), ""
            elif e.type == pygame.TEXTEDITING:
                half = "" if goal else e.text
            elif e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and not half and not goal:
                tree.hang(typed, t)
                typed = ""
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_BACKSPACE and not half and not goal:
                typed = "".join(pieces(typed)[:-1])
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                down = e.pos if not .03 < tree.open < .95 else None        # 卡片正在开合，这一下不算
            elif e.type == pygame.MOUSEMOTION:
                x, y = e.pos[0] * big, e.pos[1] * big
                tree.hover = tree.under(x, y)
                hand = tree.hover is not None if not goal else tree.link.collidepoint(x, y)
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if hand else pygame.SYSTEM_CURSOR_ARROW)
                if e.buttons[0] and not goal:
                    push = -e.rel[0] * .005
                    turn += push
            elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and down and math.dist(down, e.pos) < 6:
                x, y = e.pos[0] * big, e.pos[1] * big
                pick = tree.under(x, y)
                if tree.card is None and pick is not None:
                    tree.card, goal, half = pick, 1.0, ""
                elif goal and tree.open > .95:
                    if tree.link.collidepoint(x, y):
                        webbrowser.open(fruit.FRUIT[tree.card]["url"])
                    elif not tree.sheet.collidepoint(x, y):
                        goal = 0.0
        if typing == bool(goal):                                # 看卡片的时候不接打字，输入法也一起停
            typing = not goal
            pygame.key.start_text_input() if typing else pygame.key.stop_text_input()
        tree.open += (goal - tree.open) * min(1, dt * 7)
        if not goal and tree.open < .03:
            tree.open, tree.card = 0.0, None
        if not pygame.mouse.get_pressed()[0]:                   # 松手以后顺着惯性转一会儿，再慢慢转回来
            turn, push = (turn + push) * math.exp(-dt * .25), push * .94
        line = typed + half + ("▏" if t % 1 < .6 else " ") if typed or half else "" if tree.tags else "打几个字，按回车挂上去"
        pygame.key.set_text_input_rect((window.size[0] // 2, window.size[1] - 40, 200, 30))      # 输入法的候选框跟着字走
        if shown:
            r.draw_color = (6, 8, 13, 255)
            r.clear()
            tree.draw(t, turn + .30 * math.sin(t * .24), dt, "" if goal else line, bool(typed or half))
            r.present()


if __name__ == "__main__":
    main(sys.argv[1:])
