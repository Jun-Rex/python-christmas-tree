# /// script
# requires-python = ">=3.10"
# dependencies = ["numpy", "pygame-ce"]
# ///
"""一棵用光点堆出来的圣诞树，谁都能往上挂东西。

    pip install numpy pygame-ce
    python tree.py                 先是一棵没亮灯的树。打几个字，按回车，字就变成光飞上去
    python tree.py 小川 圣诞快乐      也可以一开始就挂好

每挂一样，树就多亮一圈。鼠标拖着能转，F11 全屏，Esc 退出。
"""
import math
import sys

import numpy as np
import pygame

TURNS = 7               # 灯带绕树几圈，也就是挂几样东西能全亮
SPIN = 0.32             # 树转得多快
TALL = 1.95             # 树有多高
rnd = np.random.default_rng(1225)

ornaments: list = []    # 树上挂的东西，都在这个列表里


# ---------- 一、撒点：每样东西都是一大把点，每个点记着自己在哪、什么颜色 ----------
def reach(h):
    """树在高度 h（0 底 1 顶）的地方有多宽。"""
    return 0.90 * (1 - h) ** 0.86 + 0.02


def make_needles(n=52000):
    """松针。先长出一层层树枝，再把点撒在树枝周围。"""
    floors = 19
    level = np.floor(floors * (1 - np.sqrt(rnd.random(n))))             # 越往下枝条越多
    h = (level + rnd.normal(0, 0.10, n)) / floors
    h = np.clip(h, 0, 0.985)
    count = np.maximum(5, (17 * (1 - level / floors)).astype(int))      # 这一层有几根枝
    branch = np.floor(rnd.random(n) * count)
    along = rnd.random(n) ** 0.62                                       # 离树干多远，0 到 1
    angle = (branch + level * 0.38) / count * math.tau + rnd.normal(0, 0.055, n) / (along + 0.25)
    r = reach(h) * along
    y = h * TALL - 0.30 * reach(h) * along ** 1.6 + 0.10 * reach(h) * along ** 5
    fuzz = 0.020 * (1.25 - along)
    p = np.stack([r * np.cos(angle), y, r * np.sin(angle)], 1) + rnd.normal(0, 1, (n, 3)) * fuzz[:, None]
    deep, tip = np.array([0.010, 0.120, 0.070]), np.array([0.100, 0.620, 0.300])
    color = deep + (tip - deep) * (along ** 2.4)[:, None]
    color *= rnd.uniform(0.45, 1.35, (n, 1))
    return p, color, h, along


def make_ground(n=26000):
    """地面。一圈圈向外的光点，像结了冰的湖。"""
    r = 0.10 + 3.1 * np.sqrt(np.arange(n) / n)
    a = np.arange(n) * 2.39996
    return np.stack([r * np.cos(a), np.zeros(n), r * np.sin(a)], 1), r


def make_star(n=3600):
    """树顶的五角星。"""
    a = rnd.random(n) * math.tau
    edge = np.abs((a / math.tau * 5) % 1 - 0.5) * 2                     # 1 是尖，0 是凹进去的地方
    r = (0.055 + 0.085 * edge ** 1.5) * np.sqrt(rnd.random(n))
    return np.stack([r * np.sin(a), r * np.cos(a), rnd.normal(0, 0.010, n) * (1 - r * 6)], 1)


NEEDLE, GREEN, NEEDLE_H, ALONG = make_needles()
GROUND, GROUND_R = make_ground()
STAR = make_star()
RIBBON_U = rnd.random(17000)                                            # 灯带上的点，记着自己走到哪了
RIBBON_J = rnd.normal(0, 1, (17000, 3)) * 0.011
BULB_U = (np.arange(TURNS * 24) + 0.5) / (TURNS * 24)
BULB_C = np.array([[1, .50, .12], [1, .12, .10], [1, .78, .42], [.16, .52, 1], [1, .22, .50]])[np.arange(len(BULB_U)) % 5]
SNOW = rnd.random((4200, 3)) * [7.0, 3.9, 6.4] - [3.5, 0.3, 3.0]
SNOW_V = rnd.uniform(0.10, 0.26, 4200)
DUST = np.stack([rnd.random(2600) * math.tau, rnd.random(2600), 0.25 + 1.25 * rnd.random(2600) ** 0.7], 1)
TWINKLE = rnd.random(len(NEEDLE)) * math.tau


def spiral(u, out=0.045):
    """灯带走的路：u 从 0 到 1，绕着树从下爬到上。"""
    a = u * TURNS * math.tau
    r = reach(u * 0.96) * 0.93 + out
    return np.stack([r * np.cos(a), u * TALL * 0.95 - 0.10 * (1 - u), r * np.sin(a)], -1)


# ---------- 二、挂东西：把字变成一把光点 ----------
FONTS = ("pingfangsc,hiraginosansgb,microsoftyahei,simhei,notosanscjksc,sourcehansanssc,arialunicode",
         "applecoloremoji,segoeuiemoji,notocoloremoji")
loaded: dict = {}


def font(size, kind=0):
    if (size, kind) not in loaded:
        loaded[size, kind] = pygame.font.Font(pygame.font.match_font(FONTS[kind]), size)
    return loaded[size, kind]


def look(letter, size):
    """这个字在普通字体里长什么样。"""
    if (letter, size) not in loaded:
        loaded[letter, size] = pygame.image.tobytes(font(size).render(letter, True, (255, 255, 255)), "RGBA")
    return loaded[letter, size]


def write(word, size, color):
    """把字画成一张图。普通字体里没有的，就去表情字体里找。"""
    parts = []
    for letter in word:
        if letter in "\ufe0f\u200d":
            continue
        known = look(letter, size) != look("\uffff", size) or letter == " "    # 没有的字，画出来都是同一个方框
        part = font(size, 0 if known else 1).render(letter, True, color)
        if not known:                                                   # 表情字体只有一种大小，自己缩
            part = pygame.transform.smoothscale(part, (round(size * 1.1 * part.get_width() / part.get_height()), round(size * 1.1)))
        parts.append(part)
    image = pygame.Surface((max(1, sum(p.get_width() for p in parts)), max([p.get_height() for p in parts] or [1])), pygame.SRCALPHA)
    x = 0
    for part in parts:
        image.blit(part, (x, (image.get_height() - part.get_height()) // 2))
        x += part.get_width()
    return image


def hang(word, when=-9.0, facing=None):
    """往树上挂几个字。when 是第几秒挂的，facing 是挂在哪一面。"""
    word = str(word).strip()[:10]
    if not word:
        return
    image = write(word, 72, (255, 255, 255))
    solid = pygame.surfarray.array_alpha(image)
    xs, ys = np.nonzero(solid > 110)
    if len(xs) == 0:
        return
    pick = rnd.choice(len(xs), min(len(xs), 900 * len(word)), replace=False)
    xs, ys = xs[pick], ys[pick]
    n = len(ornaments)
    ink = pygame.surfarray.array3d(image)[xs, ys] / 255.0
    light = np.array([[1, .70, .30], [1, .42, .52], [.48, .78, 1], [.62, 1, .72]][n % 4]) * 0.62 + 0.38
    ornaments.append({
        "word": word, "when": when, "h": [0.270, 0.585, 0.165, 0.690, 0.375, 0.060, 0.480, 0.795][n % 8],
        "facing": math.pi / 2 + n * 2.4 if facing is None else facing,
        "x": (xs - solid.shape[0] / 2) * 0.0030, "y": (solid.shape[1] / 2 - ys) * 0.0030,
        "late": rnd.random(len(xs)) * 0.7, "from": rnd.normal(0, 1, (len(xs), 3)) * [0.55, 0.10, 0.25],
        "color": np.where(ink.min(1, keepdims=True) > 0.97, light, ink ** 2.2 * 1.3),       # 白字染上灯光色，表情留着自己的颜色
    })


def soft(a, b, x):
    k = np.clip((x - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


# ---------- 三、画一帧 ----------
def frame(t, wide, high, turn=0.0):
    """算出第 t 秒的画面，返回一张图。"""
    view = min(high * 0.350, wide * 0.46)                               # 一个单位有多少像素
    spin = t * SPIN + turn
    lean, far = 0.13, 5.2                                               # 镜头低头多少，离树多远
    middle = high * 0.515 + view * TALL * 0.44
    fine: list = []                                                     # 这一帧所有的点
    words: list = []                                                    # 挂着的字
    glow: list = []                                                     # 要发出大片光晕的点

    def see(p, rotate=spin):
        """把立体的点投到屏幕上：先转，再低头看，最后近大远小。"""
        c, s = math.cos(rotate), math.sin(rotate)
        x, y, z = p[:, 0] * c - p[:, 2] * s, p[:, 1], p[:, 0] * s + p[:, 2] * c
        y, z = y * math.cos(lean) - z * math.sin(lean), y * math.sin(lean) + z * math.cos(lean)
        near = far / np.maximum(far - z, 0.35)
        return wide / 2 + x * near * view, middle - y * near * view, near, z

    def add(where, x, y, color):
        where.append((x, y, np.broadcast_to(color, (len(x), 3))))

    # 挂了几样，灯就亮到第几圈。刚挂上去的那圈是慢慢爬上去的
    lit = float(sum(soft(0.9, 2.6, t - o["when"]) for o in ornaments[:TURNS])) / TURNS
    kick = float(sum(math.exp(-max(0.0, t - o["when"] - 1.0) * 2.2) for o in ornaments if t - o["when"] > 1.0))

    # 松针：灯爬到哪，哪里就被照暖
    x, y, near, z = see(NEEDLE)
    warm = soft(-0.02, 0.05, lit * 1.05 - NEEDLE_H) if lit else np.zeros(len(NEEDLE))
    front = 0.42 + 0.58 * soft(-0.8, 0.7, z)
    shine = (0.30 + 0.95 * warm + 0.5 * kick * warm) * front
    spark = np.maximum(0, np.sin(t * 2.6 + TWINKLE)) ** 24 * (ALONG > 0.72)
    color = GREEN * shine[:, None] + (warm * ALONG ** 3 * front * 0.16)[:, None] * [1, .52, .16]
    color += (spark * (0.10 + 1.3 * warm))[:, None] * [1, .86, .62]
    color += ((1 - warm) * ALONG ** 3 * 0.050 * front)[:, None] * [.45, .70, 1]
    add(fine, x, y, color * (near * near)[:, None])

    # 灯带：点沿着螺旋往上流，一段一段的亮光跟着跑
    if lit:
        u = (RIBBON_U + t * 0.012) % 1
        x, y, near, z = see(spiral(u) + RIBBON_J)
        run = np.exp(-((u * TURNS * 1.5 - t * 0.9) % 1) * 4.2)
        head = np.exp(-((u - lit) * 26) ** 2) * (lit < 0.995)
        power = soft(-0.004, 0.012, lit - u) * (0.16 + 1.05 * run) + head * 1.6
        color = power[:, None] * (np.array([1, .46, .10]) + (u * 0.9)[:, None] * [0, .16, .34])
        add(fine, x, y, color * ((0.26 + 0.74 * soft(-0.7, 0.5, z)) * near)[:, None] * 1.25)
        # 灯泡
        x, y, near, z = see(spiral(BULB_U, 0.075))
        beat = 0.45 + 0.55 * np.sin(t * 2.1 + np.arange(len(BULB_U)) * 2.4) ** 2
        power = soft(0, 0.02, lit - BULB_U) * beat * (0.22 + 0.78 * soft(-0.7, 0.4, z)) * (1 + kick)
        add(glow, x, y, BULB_C * (power * near)[:, None] * 20)
        for dx, dy in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)):
            add(fine, x + dx * view / 330, y + dy * view / 330, (BULB_C * 0.7 + 0.3) * (power * near)[:, None] * 3.2)

        # 光尘：一边转一边往上飘
        up = (DUST[:, 1] + t * 0.035 * (1.6 - DUST[:, 2] * 0.5)) % 1
        r = DUST[:, 2] * (1.12 - up * 0.75)
        a = DUST[:, 0] + up * 5
        x, y, near, z = see(np.stack([r * np.cos(a), up * TALL * 1.25 - 0.1, r * np.sin(a)], 1))
        power = lit * np.sin(up * math.pi) * (0.25 + 0.75 * np.sin(t * 3 + DUST[:, 0] * 9) ** 2)
        add(fine, x, y, (power * near * 0.75)[:, None] * [1, .62, .26])

    # 星星：没挂东西的时候是暗的
    on = float(soft(1.2, 2.2, t - ornaments[0]["when"])) if ornaments else 0.0
    top = np.array([[0, TALL + 0.055, 0]])
    x, y, near, z = see(np.concatenate([STAR + top, top]), 0.55 * math.sin(t * 0.8))
    pulse = 0.88 + 0.12 * math.sin(t * 3)
    add(fine, x[:-1], y[:-1], np.full((len(STAR), 3), [1, .74, .36]) * (0.045 + 0.62 * on * pulse))
    if on:
        add(glow, x[-1:], y[-1:], np.array([[1, .62, .24]]) * 30 * on * pulse)
        ray = np.linspace(-1, 1, 900)
        fall = (1 - np.abs(ray)) ** 3
        for angle, size in ((0, 0.62), (math.pi / 2, 0.44), (math.pi / 4, 0.17), (-math.pi / 4, 0.17)):
            a = angle + 0.05 * math.sin(t * 0.7)
            add(fine, x[-1] + ray * math.cos(a) * size * view, y[-1] + ray * math.sin(a) * size * view, fall[:, None] * [1, .76, .44] * 0.75 * on * pulse)

    # 地面和倒影
    p = GROUND.copy()
    wave = np.sin(GROUND_R * 9 - t * 1.6)
    ring = sum(np.exp(-((GROUND_R - (t - o["when"] - 0.9) * 1.7) * 7) ** 2) * math.exp(-(t - o["when"] - 0.9) * 1.1) for o in ornaments if 0.9 < t - o["when"] < 5)
    p[:, 1] = -0.16 + 0.012 * wave + 0.05 * ring
    x, y, near, z = see(p, spin * 0.35)
    fade = np.exp(-GROUND_R * 0.95)
    color = fade[:, None] * 1.7 * (np.array([.05, .10, .22]) + (0.10 + 0.22 * lit) * np.maximum(0, wave)[:, None] * [.35, .55, 1])
    color = color + (lit * np.exp(-GROUND_R * 1.7) * 0.42)[:, None] * [1, .46, .14] + np.asarray(ring * 0.9)[..., None] * [1, .62, .26]
    add(fine, x, y, color * (near * near)[:, None])
    p = NEEDLE[::4] * [1, -1, 1] + [0, -0.34, 0]
    x, y, near, z = see(p)
    mirror = np.exp(-NEEDLE_H[::4] * 3.4) * 0.34
    add(fine, x + np.sin(p[:, 1] * 60 + t * 2.4) * view * 0.010, y, (GREEN[::4] * (0.35 + 0.9 * warm[::4])[:, None] + (warm[::4] * 0.05)[:, None] * [1, .5, .15]) * mirror[:, None] * 2.4)

    # 挂上去的字：先从下面散着飞上来，再拼成字，跟着树转
    for o in ornaments:
        age = t - o["when"]
        r = reach(o["h"]) * 0.80 + 0.20
        angle = o["facing"] + spin                                      # 转到哪了，字始终正对着你
        goal = np.stack([o["x"] + r * math.cos(angle), o["h"] * TALL + o["y"], np.full(len(o["x"]), r * math.sin(angle))], 1)
        k = soft(0, 1.15, age - o["late"])[:, None]
        way = (o["from"] + [0, -0.42, 1.5]) * (1 - k) + goal * k
        swirl = np.sin(k[:, 0] * math.pi) * 0.34
        way += np.stack([swirl * np.cos(o["late"] * 40 + age * 3), swirl, swirl * np.sin(o["late"] * 40 + age * 3)], 1)
        x, y, near, z = see(way, 0)
        toward = math.sin(angle)                                        # 1 在最前面，-1 在树背后
        seen = 0.07 + 0.93 * float(soft(-0.25, 0.35, toward))
        born = float(np.clip(age * 5, 0, 1))
        flash = 1 + 2.2 * math.exp(-max(0.0, age - 1.5) * 2.4) * (age > 1.2)
        gleam = 0.72 + 0.55 * np.sin(t * 5 + o["late"] * 60) ** 2
        add(words if toward > 0 else fine, x, y, o["color"] * (gleam * 0.85 * seen * born * flash)[:, None])
        add(glow, x[::10], y[::10], o["color"][::10] * (seen * born * flash * 0.10))

    # 雪：远的是小点，近的是一大团虚光
    p = SNOW.copy()
    p[:, 1] = (p[:, 1] + 0.3 - t * SNOW_V) % 3.9 - 0.3
    p[:, 0] += 0.09 * np.sin(t * 0.7 + SNOW_V * 90)
    x, y, near, z = see(p, spin * 0.12)
    small = near < 1.75
    add(fine, x[small], y[small], np.array([.62, .76, 1]) * (0.42 * near[small] ** 2)[:, None])
    big = ~small
    add(glow, x[big], y[big], np.array([.34, .48, .80]) * (0.9 * np.minimum(near[big], 6) ** 1.3)[:, None])

    return develop(fine, words, glow, wide, high, view)


# ---------- 四、冲洗：把几十万个光点叠成一张照片 ----------
def pile(dots, wide, high, shrink=1):
    """把点按位置叠到一张表里，同一个地方点越多越亮。落在四个格子中间的，四个格子各分一点。"""
    w, h = max(1, wide // shrink), max(1, high // shrink)
    x = np.concatenate([d[0] for d in dots]).astype(np.float32) / shrink
    y = np.concatenate([d[1] for d in dots]).astype(np.float32) / shrink
    color = np.concatenate([d[2] for d in dots]).astype(np.float32)
    keep = (x > 0) & (y > 0) & (x < w - 1) & (y < h - 1) & (color.max(1) > 0.004)
    x, y, color = x[keep], y[keep], color[keep]
    x0, y0 = x.astype(np.int32), y.astype(np.int32)
    fx, fy = x - x0, y - y0
    spot = (x0 * h + y0) * 3
    where, much = [], []
    for step, part in ((0, (1 - fx) * (1 - fy)), (h * 3, fx * (1 - fy)), (3, (1 - fx) * fy), (h * 3 + 3, fx * fy)):
        for c in range(3):
            where.append(spot + step + c)
            much.append(color[:, c] * part)
    sheet = np.bincount(np.concatenate(where), np.concatenate(much), minlength=w * h * 3)
    return sheet[:w * h * 3].reshape(w, h, 3).astype(np.float32)


def blur(sheet, r):
    """把光晕开。来回抹三遍，边缘就圆了。"""
    for _ in range(3):
        for axis in (0, 1):
            total = np.cumsum(np.pad(sheet, [(r + 1, r) if i == axis else (0, 0) for i in range(3)], mode="edge"), axis, dtype=np.float32)
            n = total.shape[axis]
            sheet = (np.take(total, np.arange(2 * r + 1, n), axis) - np.take(total, np.arange(0, n - 2 * r - 1), axis)) / (2 * r + 1)
    return sheet


GRAIN = rnd.random((512, 512, 1)).astype(np.float32) * 0.98


def to_image(sheet):
    """亮度没有上限，屏幕有。这一步像胶片一样，把特别亮的慢慢压住。"""
    w, h = sheet.shape[:2]
    grain = np.tile(GRAIN, (w // 512 + 1, h // 512 + 1, 1))[:w, :h]     # 一点点颗粒，暗处才不会一道一道的
    return pygame.surfarray.make_surface((255 * (1 - np.exp(-sheet.astype(np.float32))) + grain).astype(np.uint8))


night: dict = {}


def sky(wide, high):
    """夜空的底色，只算一次。"""
    if (wide, high) not in night:
        night.clear()
        w, h = wide // 4 + 1, high // 4 + 1
        x, y = np.meshgrid(np.linspace(-1, 1, w), np.linspace(0, 1, h), indexing="ij")
        halo = np.exp(-(x * x * 1.6 + (y - 0.55) ** 2 * 5))[..., None]
        base = np.array([.006, .010, .030]) + halo * [.016, .030, .070] + (y[..., None] ** 3) * [.012, .010, .030]
        night[wide, high] = pygame.transform.smoothscale(to_image(base * 1.25), (wide, high))
    return night[wide, high]


def smaller(sheet, k):
    """缩小 k 倍：每 k 乘 k 个格子加成一个。"""
    w, h = sheet.shape[0] // k, sheet.shape[1] // k
    return sheet[:w * k, :h * k].reshape(w, k, h * k * 3).sum(1).reshape(w, h, k, 3).sum(2)


def develop(fine, words, glow, wide, high, view):
    """先印一张清楚的，再把同样的光缩小、抹开、放大盖回来，就有了光晕。"""
    zoom = view / 320                                                   # 画面越大点越稀，亮度要补回来，大小窗口才一个样
    picture = sky(wide, high).copy()
    sharp = pile(fine, wide, high)
    if words:                                                           # 字后面的光让一让，字才看得清
        k = max(2, round(7.5 * zoom))
        cover = np.clip(blur(pile(words, wide + k, high + k, k).sum(2, keepdims=True), 2) * 0.28 * (7.5 * zoom / k) ** 2, 0, 1)
        sharp *= 1 - 0.80 * cover.repeat(k, 0).repeat(k, 1)[:wide, :high]
        sharp += pile(words, wide, high)
    picture.blit(to_image(sharp * 1.75 * zoom ** 1.25), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    k = max(2, round(5 * zoom))
    same = (5 * zoom / k) ** 2
    light = smaller(sharp, k) * 0.035 * same
    halo = pile(glow, light.shape[0] * k, light.shape[1] * k, k)[:light.shape[0], :light.shape[1]] * same
    for shrink, spread, force, extra in ((1, 1, 0.80, 0.42), (3, 2, 0.17, 0.040), (4, 3, 0.020, 0.0030)):
        if shrink > 1:
            light, halo = smaller(light, shrink), smaller(halo, shrink)
        shine = to_image(blur(light * force + halo * extra, spread))
        picture.blit(pygame.transform.smoothscale(shine, (wide, high)), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    return picture


# ---------- 五、跑起来 ----------
def show():
    pygame.display.set_caption("圣诞树")
    screen = pygame.display.set_mode((1280, 720), pygame.RESIZABLE)
    pygame.key.start_text_input()
    typed, half = "", ""                                                # 打好的字，和输入法里还没选定的字
    turn, push, fine_scale = 0.0, 0.0, 1.0
    clock, t, slow = pygame.time.Clock(), 0.0, 0.0
    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                return
            if e.type == pygame.TEXTINPUT:
                typed, half = (typed + e.text)[:10], ""
            elif e.type == pygame.TEXTEDITING:
                half = e.text
            elif e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and not half:
                hang(typed, t, math.pi / 2 - (t + 1.5) * SPIN - turn)       # 飞到的时候正好对着你
                typed = ""
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_BACKSPACE and not half:
                typed = typed[:-1]
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                pygame.display.toggle_fullscreen()
            elif e.type == pygame.MOUSEMOTION and e.buttons[0]:
                push = -e.rel[0] * 0.006
                turn += push
        if not pygame.mouse.get_pressed()[0]:                           # 松手以后还会顺着惯性转一会儿
            turn, push = turn + push, push * 0.94
        wide, high = screen.get_size()
        shrink = min(1.0, 1280 / wide, 800 / high) * fine_scale         # 电脑跑不动就画小一点再放大
        picture = frame(t, max(320, int(wide * shrink)), max(240, int(high * shrink)), turn)
        screen.blit(pygame.transform.smoothscale(picture, (wide, high)), (0, 0))
        line = typed + half + ("▏" if t % 1 < 0.6 else " ") if typed or half else "" if ornaments else "打几个字，按回车挂上去"
        label = write(line or " ", 30 if typed or half else 20, (255, 226, 170) if typed or half else (120, 134, 165))
        screen.blit(label, ((wide - label.get_width()) // 2, high - 58))
        pygame.display.flip()
        gap = clock.tick(60) / 1000
        t += min(gap, 0.1)
        slow = slow * 0.95 + gap * 0.05
        if t > 2 and slow > 0.045 and fine_scale > 0.5:
            fine_scale, slow = fine_scale * 0.88, 0.03


if __name__ == "__main__":
    pygame.init()
    for word in sys.argv[1:]:
        hang(word)
    show()
    pygame.quit()
