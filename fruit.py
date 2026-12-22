"""树上的果子：拿这些工具干成的事。每颗是个玻璃球，点开是一张圣诞卡片。"""
from pathlib import Path

import numpy as np
import pygame

from letters import wide, write
from scenes import grid, scene, surf, tint

FRUIT = [
    dict(k="星战", when=2002.37, date="2002.05.16", title="《星球大战前传 2》上映", raw="“Python plays a key role in our production pipeline.”", src="python.org",
         url="https://www.python.org/about/quotes/", did="做特效的工业光魔说，没有 Python，这么大的片子很难做出来。从成群的人物到最后合成，都靠它串着。",
         leaf=("Python 0.9.0",), glow=(70, 120, 255)),
    dict(k="星舰", when=2003.35, date="2003.05.06", title="太空网游 EVE 开服", raw="The Move to Python 3 Begins!", src="EVE Online",
         url="https://www.eveonline.com/news/view/the-move-to-python-3-begins", did="一台服务器要同时管几千个飞行员，靠的是改装过的 Python，叫 Stackless。到今年，游戏里还有 240 万行 Python。",
         leaf=("Stackless",), glow=(60, 170, 230)),
    dict(k="文明", when=2005.82, date="2005.10.25", title="《文明 4》发售", raw="“…including all in-game screens and the main interface.”", src="python.org",
         url="https://www.python.org/about/quotes/", did="主设计师说，游戏里所有的界面都是拿 Python 写的，写得比 C++ 快，玩家也能自己动手改。",
         leaf=("Python 0.9.0",), glow=(140, 190, 80)),
    dict(k="照片", when=2012.27, date="2012.04.09", title="13 个人的 Instagram，卖了 10 亿美元", raw="The Instagram Architecture Facebook Bought for a Cool Billion Dollars", src="High Scalability",
         url="https://highscalability.com/the-instagram-architecture-facebook-bought-for-a-cool-billio/", did="网站是拿 Python 的 Django 搭的。用户涨到 1400 万的时候，工程师才 3 个。",
         leaf=("Django",), glow=(255, 110, 130)),
    dict(k="引力波", when=2016.11, date="2016.02.11", title="LIGO 宣布，人类第一次测到引力波", raw="Gravitational Waves Detected 100 Years After Einstein's Prediction", src="LIGO",
         url="https://www.ligo.caltech.edu/news/ligo20160211", did="两个黑洞撞到一起，传到地球只剩一丝丝抖动。分析这些数据的软件 GWpy 和 PyCBC，底下用的都是 NumPy。",
         leaf=("numpy", "astropy"), glow=(80, 160, 255)),
    dict(k="黑洞", when=2019.27, date="2019.04.10", title="人类第一张黑洞照片公布", raw="Astronomers Capture First Image of a Black Hole", src="欧洲南方天文台",
         url="https://www.eso.org/public/news/eso1907/", did="八台望远镜凑成一台地球那么大的，拍回来的数据用 NumPy、SciPy、Pandas 处理。最后那张照片，是 Matplotlib 画出来的。",
         leaf=("numpy", "scipy", "pandas", "matplotlib"), glow=(255, 130, 30),
         photo="black-hole.jpg", middle=(.495, .46), credit="EHT Collaboration"),
    dict(k="蛋白质", when=2024.77, date="2024.10.09", title="AI 算出蛋白质的形状，拿了诺贝尔化学奖", raw="They cracked the code for proteins’ amazing structures", src="诺贝尔奖官网",
         url="https://www.nobelprize.org/prizes/chemistry/2024/press-release/", did="这个 AI 叫 AlphaFold2。已知的两亿种蛋白质，几乎都算出了形状。它公开的代码，九成七是 Python。",
         leaf=("jax", "numpy", "biopython"), glow=(70, 210, 180)),
    dict(k="模型", when=2025.05, date="2025.01.20", title="DeepSeek-R1 发布，直接开源", raw="DeepSeek-R1 Release", src="DeepSeek",
         url="https://api-docs.deepseek.com/news/news250120", did="谁都能下载回家自己跑。它打底用的 V3，官方放出来的运行代码全是 Python，底下是 PyTorch。",
         leaf=("torch", "transformers"), glow=(130, 120, 255)),
]


def picture(f, w, h):
    """果子里的画面。有真照片就用照片，没有就画。"""
    if "photo" not in f:
        return scene(f["k"], w, h)
    im = pygame.image.load(Path(__file__).parent / f["photo"])
    W, H = im.get_size()
    k = min(W / w, H / h) * (.80 if w == h else 1)              # 球里地方小，裁得紧一点
    x, y = f["middle"]
    box = pygame.Rect(0, 0, round(w * k), round(h * k))
    box.center = round(x * W), round(y * H)
    return pygame.transform.smoothscale(im.subsurface(box.clamp(im.get_rect())), (w, h))


def ball(f, R):
    """玻璃球，带绳子和金色挂头。球心在 (宽/2, 高-R)，绳子头在最上面正中。"""
    z = 3
    r = max(8, int(R * z))
    D = 2 * r
    a = pygame.surfarray.array3d(picture(f, D, D)).astype(float) / 255
    X, Y = grid(D, D)
    d = np.hypot(X, Y)
    a *= (1.08 - .74 * np.clip(d, 0, 1) ** 4)[..., None]                                         # 边上暗，才圆
    a += (np.exp(-(((X + .34) / .34) ** 2 + ((Y + .56) / .16) ** 2) * 1.7) * .62)[..., None]      # 窗户的反光
    a += (np.exp(-(((X - .52) / .10) ** 2 + ((Y - .56) / .07) ** 2)) * .28)[..., None]
    a += (np.exp(-((d - .955) / .030) ** 2) * (.30 + .60 * np.clip(-(X + Y), -.2, 1)))[..., None] * np.array([1, .86, .60])
    a += (np.exp(-((d - .88) / .08) ** 2) * np.clip(X + Y - .4, 0, 1))[..., None] * np.array(f["glow"]) / 255 * .9
    glass = tint(surf(a[..., 0], a[..., 1], a[..., 2]), np.clip((1 - d) * r / 1.6, 0, 1))
    rope, cap = int(.62 * r), int(.20 * r)
    im = pygame.Surface((D, D + rope), pygame.SRCALPHA)
    im.fill((190, 150, 80, 0))
    pygame.draw.line(im, (222, 184, 110), (r, 0), (r, rope - .2 * r), max(1, int(.026 * r)))
    im.blit(glass, (0, rope))
    pygame.draw.circle(im, (240, 204, 126), (r, rope - .20 * r), .085 * r, max(1, int(.032 * r)))
    for i in range(cap * 2):                                                                     # 挂头，中间亮两边暗
        k = 1 - abs(i / cap - .72) * .62
        pygame.draw.line(im, (int(255 * k), int(206 * k), int(112 * k)), (r - cap + i, rope - .13 * r), (r - cap + i, rope + .075 * r))
    for i in range(6):
        x = r - cap + cap * 2 * (i + .5) / 6
        pygame.draw.line(im, (138, 96, 34), (x, rope - .10 * r), (x, rope + .07 * r), max(1, int(.012 * r)))
    return pygame.transform.smoothscale(im, (im.get_width() // z, im.get_height() // z))


def wrap(text, size, width, kind="汉"):
    """一行放不下就换行。英文单词不拆开，标点不放在行首。"""
    lines, cur = [], ""
    words, buf = [], ""
    for c in text:                          # 英文和数字连着的算一个词，汉字一个一个算
        if c.isascii() and c != " ":
            buf += c
        else:
            words += [buf] if buf else []
            words.append(c)
            buf = ""
    for w in words + ([buf] if buf else []):
        if cur and wide(cur + w, size, kind) > width and w not in "，。、：；！？》”":
            lines.append(cur.rstrip())
            cur = "" if w == " " else w
        else:
            cur += w
    return lines + [cur]


W, P = 760, 40                              # 卡片宽多少、留多宽的边


def lines(f):
    return wrap(f["title"], 42, W - 2 * P - 180, "汉粗"), wrap(f["raw"], 21, W - 2 * P, "中"), wrap(f["did"], 29, W - 2 * P)


def height(f):
    title, raw, did = lines(f)
    return P + 452 + max(100, len(title) * 57 + 14) + len(raw) * 28 + 40 + len(did) * 47 + 26 + 46 + 40 + 50 + P


def card(f, u):
    """圣诞卡片。u 是一个单位多少像素，返回图和“看原文”按钮的位置（按单位算）。"""
    (title, raw, did), H, top = lines(f), height(f), P + 452
    px = lambda v: int(round(v * u))
    w, h = px(W), px(H)
    x, y = np.meshgrid(np.arange(w) / u, np.arange(h) / u, indexing="ij")
    grain = np.random.default_rng(3).normal(0, .010, (w, h))
    edge = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y))
    stripe = np.floor((x + y) / 17) % 4                                                          # 红白绿白的斜条，像航空信封
    side = np.where((stripe == 0)[..., None], [.76, .15, .14], np.where((stripe == 2)[..., None], [.10, .40, .26], [.99, .96, .90]))
    paper = np.array([.985, .955, .895]) - (np.hypot(x - W / 2, y - H / 2) / 1500 * .10)[..., None]
    c = np.where((edge < 15)[..., None], side, paper) + grain[..., None]
    q = np.minimum(np.minimum(x, W - x), 18), np.minimum(np.minimum(y, H - y), 18)               # 圆角
    corner = np.clip((18 - np.hypot(18 - q[0], 18 - q[1])) * u - 1, 0, 1)
    im = tint(surf(c[..., 0], c[..., 1], c[..., 2]), corner)

    def put(s, x, y):
        im.blit(s, (px(x), px(y)))

    pw, ph = px(W - 2 * P), px(420)
    im.blit(picture(f, pw, ph), (px(P), px(P)))
    if "credit" in f:
        put(write(f["credit"], 17 * u, (214, 206, 196), "中"), P + 14, P + 420 - 34)
    ink = (150, 30, 26)
    s = pygame.Surface((400, 400), pygame.SRCALPHA)                                               # 邮戳
    s.fill((*ink, 0))
    pygame.draw.circle(s, (251, 244, 229, 240), (200, 200), 196)
    pygame.draw.circle(s, ink, (200, 200), 196, 9)
    pygame.draw.circle(s, ink, (200, 200), 170, 4)
    for t, size, mid in ((f["date"][:4], 112, 168), (f["date"][5:], 60, 268)):
        g = write(t, size, ink, "粗")
        s.blit(g, (200 - g.get_width() / 2, mid - g.get_height() / 2))
    s = pygame.transform.rotozoom(s, 11, 166 * u / 400)
    im.blit(s, (px(W - P - 176), px(P + 420 - 96)))
    y = top
    for line in title:
        put(write(line, 42 * u, (40, 28, 20)), P, y)
        y += 57
    y = max(top + 100, y + 14)
    for line in raw:
        put(write(line, 21 * u, (132, 110, 86), "中"), P, y)
        y += 28
    y += 16
    pygame.draw.line(im, (218, 202, 174), (px(P), px(y)), (px(W - P), px(y)), max(1, px(2)))
    y += 24
    for line in did:
        put(write(line, 29 * u, (58, 44, 34), "汉"), P, y)
        y += 47
    y, x = y + 22, P
    for n in f["leaf"]:                                                                          # 用到了哪几片叶子
        n = n.split()[0]
        s = write(n, 25 * u, (255, 238, 186), "粗")
        k = s.get_width() / u + 36
        pygame.draw.rect(im, (26, 92, 60), (px(x), px(y), px(k), px(46)), border_radius=px(23))
        im.blit(s, (px(x + 18), px(y + 23) - s.get_height() // 2))
        x += k + 12
    y = H - P - 50
    s = write(f["src"], 23 * u, (132, 110, 86), "汉")
    im.blit(s, (px(P), px(y + 25) - s.get_height() // 2))
    s = write("看原文", 26 * u, (255, 245, 228))
    k = s.get_width() / u + 56
    pygame.draw.rect(im, (188, 38, 34), (px(W - P - k), px(y), px(k), px(50)), border_radius=px(25))
    im.blit(s, (px(W - P - k + 28), px(y + 25) - s.get_height() // 2))
    return im, pygame.Rect(W - P - k, y, k, 50)
