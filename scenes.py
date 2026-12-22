"""果子里的小画面，全用算式画。scene(名字, 宽, 高) 返回一张 pygame 图。"""
import math

import numpy as np
import pygame


def grid(w, h):
    x, y = np.meshgrid(np.arange(w) + .5, np.arange(h) + .5, indexing="ij")
    s = min(w, h) / 2
    return (x - w / 2) / s, (y - h / 2) / s


def surf(r, g, b):
    return pygame.surfarray.make_surface(np.clip(np.stack(np.broadcast_arrays(r, g, b), -1) * 255, 0, 255).astype(np.uint8))


def tint(im, alpha):
    """给一张图配上透明度，0 到 1。"""
    out = pygame.Surface(im.get_size(), pygame.SRCALPHA)
    pygame.surfarray.pixels3d(out)[:] = pygame.surfarray.array3d(im)
    pygame.surfarray.pixels_alpha(out)[:] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    return out


def cloud(x, y, seed, layers=5):
    """云雾：大块的随机加上小块的随机，一层层叠。"""
    r, total, force = np.random.default_rng(seed), 0, .5
    for k in range(layers):
        t = r.random((64, 64))
        u, v = x * 1.3 * 2 ** k + 20.3 * k + 31, y * 1.3 * 2 ** k + 9.7 * k + 31
        i, j = np.floor(u).astype(int), np.floor(v).astype(int)
        a, b = u - i, v - j
        a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b)
        n = (t[i % 64, j % 64] * (1 - a) + t[(i + 1) % 64, j % 64] * a) * (1 - b) + (t[i % 64, (j + 1) % 64] * (1 - a) + t[(i + 1) % 64, (j + 1) % 64] * a) * b
        total, force = total + n * force, force / 2
    return total


def add(im, other):
    im.blit(other, (0, 0), special_flags=pygame.BLEND_RGB_ADD)


def blur(im, r):
    """抹开。先缩小再抹再放大，快很多，看起来一样。"""
    w, h = im.get_size()
    k = max(1, r / 3)
    small = pygame.transform.smoothscale(im, (max(1, int(w / k)), max(1, int(h / k))))
    return pygame.transform.smoothscale(pygame.transform.gaussian_blur(small, max(1, round(r / k))), (w, h))


def shine(im, r, k=1.0):
    """让亮的地方晕开。"""
    g = blur(im, r)
    g.fill([int(min(1, k) * 255)] * 3, special_flags=pygame.BLEND_RGB_MULT)
    add(im, g)


def stars(im, n, seed):
    r = np.random.default_rng(seed)
    w, h = im.get_size()
    for x, y, z in r.random((n, 3)):
        v = int(70 + 185 * z ** 3)
        pygame.draw.circle(im, (v, v, min(255, v + 18)), (x * w, y * h), max(1, h / 500 * (.6 + 2.2 * z ** 6)))


def scene(name, w, h):
    s = min(w, h) / 2
    X, Y = grid(w, h)
    R = np.hypot(X, Y)
    at = lambda x, y: (w / 2 + x * s, h / 2 + y * s)

    if name == "引力波":
        y = Y * 1.9 + .12
        r, t = np.hypot(X, y), np.arctan2(y, X)
        v = np.sin(r * 13 - 2 * t + .6) * np.exp(-r * .42) * np.clip(r * 2.6 - .35, 0, 1)
        slope = np.cos(r * 13 - 2 * t + .6 + .9) * np.exp(-r * .42) * np.clip(r * 2.6 - .35, 0, 1)
        fade = np.exp(-np.clip(-Y - .15, 0, 9) * 1.7) * np.exp(-(X / 2.6) ** 2)
        g = np.clip(slope, 0, 1) ** 1.6
        im = surf((.02 + .05 * (v + 1) + .55 * g) * fade + .010, (.05 + .16 * (v + 1) + .80 * g) * fade + .015, (.13 + .33 * (v + 1) + .75 * g) * fade + .04)
        star = pygame.Surface((w, h))
        stars(star, int(90 * w / h), 5)
        star.blit(surf(*[1 - np.clip(fade * 1.5, 0, 1)] * 3), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        add(im, star)
        glow = pygame.Surface((w, h))
        for k in (-1, 1):
            pygame.draw.circle(glow, (120, 180, 255), at(.17 * k, -.10 + .03 * k), s * .155)
        add(im, blur(glow, s * .05))
        for k in (-1, 1):
            c = at(.17 * k, -.10 + .03 * k)
            pygame.draw.circle(im, (226, 240, 255), c, s * .122)
            pygame.draw.circle(im, (3, 5, 14), c, s * .108)
        return im

    if name == "蛋白质":
        glow = np.exp(-R * 1.1)
        im = surf(.02 + .05 * glow, .07 + .13 * glow, .10 + .16 * glow)
        P = []                                              # 链子走的路：几段螺旋，中间弯过去
        ax = [((-.72, .30), (-.42, -.55)), ((-.20, -.52), (.02, .42)), ((.26, .46), (.36, -.42)), ((.62, -.40), (.70, .34))]
        for i, (a, b) in enumerate(ax):
            a, b = np.array(a), np.array(b)
            side = np.array([b[1] - a[1], a[0] - b[0]]) / np.hypot(*(b - a))
            for u in np.linspace(0, 1, 190):
                c = u * math.tau * 3.6
                P.append((*(a + (b - a) * u + side * .135 * math.sin(c)), .16 * math.cos(c) + .12 * (-1) ** i))
            if i < 3:
                n = np.array(ax[i + 1][0])
                for u in np.linspace(0, 1, 46):
                    z = P[-1][2]
                    q = b * (1 - u) + n * u + np.array([0, (-.20 if i % 2 == 0 else .20) * math.sin(u * math.pi)])
                    P.append((*q, z * .97, .55))
        col = np.array([[52, 104, 226], [56, 190, 226], [120, 214, 120], [252, 214, 74], [250, 128, 56]])
        N = len(P)
        for z, i in sorted((p[2], i) for i, p in enumerate(P)):
            f = i / (N - 1) * 4
            j = min(3, int(f))
            c = (col[j] * (1 - f + j) + col[j + 1] * (f - j)) * (.52 + 1.7 * (z + .30))
            thin = P[i][3] if len(P[i]) > 3 else 1
            x, y = at(P[i][0], P[i][1])
            q = s * .062 * thin * (1 + z * .8)
            pygame.draw.circle(im, np.clip(c * .72, 0, 255).astype(int), (x, y), q)
            pygame.draw.circle(im, np.clip(c, 0, 255).astype(int), (x - q * .18, y - q * .22), q * .74)
        shine(im, s * .06, .35)
        return im

    if name == "模型":
        glow = np.exp(-R * 1.0)
        im = surf(.05 + .11 * glow, .05 + .08 * glow, .16 + .30 * glow)
        r = np.random.default_rng(6)
        rows = [5, 7, 7, 7, 4]
        node = [[(-.92 + .46 * i, (j - (n - 1) / 2) * .235) for j in range(n)] for i, n in enumerate(rows)]
        hot = [set(r.choice(n, max(1, n // 2), replace=False).tolist()) for n in rows]
        web = pygame.Surface((w, h))
        for i in range(4):
            for a, p in enumerate(node[i]):
                for b, q in enumerate(node[i + 1]):
                    on = a in hot[i] and b in hot[i + 1]
                    pygame.draw.line(web, (150, 140, 255) if on else (44, 42, 96), at(*p), at(*q), max(1, round(s * (.013 if on else .006))))
        add(im, web)
        for i, line in enumerate(node):
            for j, p in enumerate(line):
                pygame.draw.circle(im, (240, 238, 255) if j in hot[i] else (112, 100, 214), at(*p), s * (.062 if j in hot[i] else .046))
        shine(im, s * .07, .9)
        shine(im, s * .02, .35)
        return im

    if name == "星舰":
        n, m = cloud(X * .8, Y * .8, 3), cloud(X * .6 + 5, Y * .6, 9)
        n, m = np.clip((n - .40) * 2.6, 0, 1), np.clip((m - .42) * 2.6, 0, 1)
        d = np.hypot(X - .95, Y - 1.25)                     # 右下角一颗大行星，只露个边
        land, lit = d < 1.0, np.clip(1 - np.hypot(X - .55, Y - .55) * .9, 0, 1)
        air = np.exp(-np.clip(d - 1.0, 0, 9) * 9) * np.clip(.9 - X * .25 - Y * .1, .1, 1)
        tex = cloud(X * 1.5 + 2, Y * 3.4, 21)
        r = np.where(land, (.10 + .30 * tex) * lit * 1.3, .02 + .55 * m * n + .10 * n + .25 * air)
        g = np.where(land, (.20 + .34 * tex) * lit * 1.3, .03 + .13 * m * n + .26 * n + .62 * air)
        b = np.where(land, (.32 + .42 * tex) * lit * 1.3, .07 + .30 * m * n + .42 * n + 1.0 * air)
        im = surf(r, g, b)
        star = pygame.Surface((w, h))
        stars(star, int(120 * w / h), 3)
        star.blit(surf(*[(~land).astype(float)] * 3), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
        add(im, star)
        trail, hull = pygame.Surface((w, h)), []
        for x, y, z in ((-.50, -.44, .34), (-.86, -.12, .26), (.06, -.62, .24), (.30, -.28, .30), (-.20, .02, 1.0)):
            f = lambda *p: [at(x + (u * .86 + v * .50) * z, y + (v * .62 - u * .50) * z) for u, v in p]    # 斜着飞
            for e in (-.10, .10):
                pygame.draw.polygon(trail, (50, 150, 255), f((-.30, e - .035), (-.30, e + .035), (-1.35, e)))
                pygame.draw.circle(trail, (170, 230, 255), f((-.32, e))[0], s * .04 * z)
            hull.append((f((.62, 0), (.10, .10), (-.18, .40), (-.30, .16), (-.30, 0)), f((.62, 0), (.10, -.10), (-.18, -.40), (-.30, -.16), (-.30, 0)), f((.30, 0), (.06, .045), (-.04, 0), (.06, -.045))))
        add(im, blur(trail, s * .035))
        add(im, trail)
        for low, up, eye in hull:
            pygame.draw.polygon(im, (92, 108, 130), low)
            pygame.draw.polygon(im, (206, 218, 232), up)
            pygame.draw.polygon(im, (60, 200, 255), eye)
        shine(im, s * .05, .22)
        return im

    if name == "星战":
        n = np.clip((cloud(X * .7 + 3, Y * .7, 14) - .42) * 2.4, 0, 1)
        im = surf(.02 + .10 * n, .02 + .07 * n, .05 + .20 * n)
        stars(im, int(150 * w / h), 8)
        beam, core = pygame.Surface((w, h)), []
        for k, c in ((1, (40, 110, 255)), (-1, (50, 235, 80))):
            a, b = at(-.40 * k, .40), at(.52 * k, -.70)
            pygame.draw.line(beam, c, a, b, max(1, int(s * .115)))
            pygame.draw.circle(beam, c, b, s * .057)
            core.append((a, b, at(-.60 * k, .64), k))
        for q in (.16, .06, .025):
            add(im, blur(beam, s * q))
        for a, b, e, k in core:
            pygame.draw.line(im, (250, 254, 255), a, b, max(1, int(s * .058)))
            pygame.draw.circle(im, (250, 254, 255), b, s * .029)
            for u, v, thick, c in ((0, 1, .100, (120, 124, 134)), (.0, .16, .118, (196, 200, 210)), (.30, .74, .108, (44, 46, 54)), (.82, 1, .118, (180, 184, 194))):
                p, q = [(a[0] + (e[0] - a[0]) * z, a[1] + (e[1] - a[1]) * z) for z in (u, v)]
                n = (q[1] - p[1]) / math.dist(p, q) * s * thick / 2, (p[0] - q[0]) / math.dist(p, q) * s * thick / 2
                pygame.draw.polygon(im, c, [(p[0] + n[0], p[1] + n[1]), (q[0] + n[0], q[1] + n[1]), (q[0] - n[0], q[1] - n[1]), (p[0] - n[0], p[1] - n[1])])
        hit = np.exp(-np.hypot(X - .03, Y + .13) * 9)       # 两把剑碰上的那一点
        add(im, surf(hit, hit, hit * .95))
        return im

    if name == "文明":
        im = surf(.40 + .24 * np.clip(Y + 1, 0, 1), .62 + .16 * np.clip(Y + 1, 0, 1), .84 + .02 * Y)
        r = np.random.default_rng(11)
        u, N = .235, 9
        shade = lambda c, k: [int(np.clip(v * k, 0, 255)) for v in c]
        for a in range(-N, N + 1):
            for b in range(-N, N + 1):
                x, y = (a - b) * u, (a + b) * u * .5 + .20
                if y < -.50 or abs(x) > w / s:
                    continue
                far, k = np.clip((y + .5) / 1.4, 0, 1), r.uniform(.94, 1.06)
                sea = (a - b) > 3 + r.integers(0, 2) or (a - b) < -6 + r.integers(0, 2)
                c = (58, 134, 196) if sea else (220, 192, 124) if abs(a) + abs(b) < 3 else (98, 156, 66) if r.random() < .62 else (128, 172, 78)
                c = [v * (.62 + .38 * far) + 172 * .38 * (1 - far) for v in c]
                pygame.draw.polygon(im, shade(c, k), [at(x, y - u * .5), at(x + u, y), at(x, y + u * .5), at(x - u, y)])
                pygame.draw.lines(im, shade(c, k * .90), True, [at(x, y - u * .5), at(x + u, y), at(x, y + u * .5), at(x - u, y)], max(1, int(s * .006)))
                if not sea and abs(a) + abs(b) >= 3 and r.random() < .34:
                    for _ in range(3):
                        p, q = x + r.uniform(-.10, .10), y + r.uniform(-.04, .05)
                        z = r.uniform(.8, 1.2)
                        pygame.draw.ellipse(im, shade(c, .74), (*at(p - .02, q - .018), s * .11 * z, s * .035))
                        pygame.draw.polygon(im, (34, 92, 48), [at(p, q - .17 * z), at(p - .062 * z, q), at(p, q + .018)])
                        pygame.draw.polygon(im, (58, 126, 62), [at(p, q - .17 * z), at(p + .062 * z, q), at(p, q + .018)])
        pygame.draw.polygon(im, (168, 140, 86), [at(0, .46), at(.48, .22), at(.92, .36), at(.30, .56)])     # 金字塔的影子
        top, left, front, right = (0, -.60), (-.50, .22), (0, .46), (.50, .22)
        pygame.draw.polygon(im, (246, 216, 142), [at(*top), at(*left), at(*front)])
        pygame.draw.polygon(im, (186, 146, 80), [at(*top), at(*right), at(*front)])
        for i in range(1, 11):
            z = i / 11
            mix = lambda p: at(top[0] + (p[0] - top[0]) * z, top[1] + (p[1] - top[1]) * z)
            pygame.draw.line(im, (214, 178, 106), mix(left), mix(front), max(1, int(s * .009)))
            pygame.draw.line(im, (154, 118, 62), mix(front), mix(right), max(1, int(s * .009)))
        pygame.draw.polygon(im, (255, 240, 190), [at(0, -.60), at(-.092, -.45), at(0, -.405)])
        pygame.draw.polygon(im, (222, 184, 112), [at(0, -.60), at(.092, -.45), at(0, -.405)])
        shine(im, s * .10, .10)
        return im

    # 照片：一张拍立得，背后是夕阳色
    k = cloud(X * .5, Y * .5, 8) * .22
    im = surf(.90 - .10 * (X + Y) + k * .3, .36 + .20 * Y + k, .46 - .26 * Y + .12 * X + k)
    pw, ph = int(s * 1.10), int(s * 1.30)
    a, side = int(s * .075), int(s * 1.10) - 2 * int(s * .075)
    p = pygame.Surface((pw, ph), pygame.SRCALPHA)
    p.fill((253, 250, 243, 255))
    x, y = np.meshgrid(np.linspace(0, 1, side), np.linspace(0, 1, side), indexing="ij")
    sun = np.hypot(x - .66, y - .40)
    c = np.stack([.99 - .35 * y ** 2, .62 - .34 * y + .10 * np.exp(-sun * 4), .42 + .22 * y], -1) + (np.exp(-sun * 6) * .5)[..., None] * [1, .8, .4]
    c = np.where((sun < .105)[..., None], [1, .96, .80], c)
    for base, high, freq, col in ((.62, .16, 5, (.56, .34, .46)), (.72, .14, 8, (.36, .22, .38)), (.84, .08, 12, (.20, .13, .26))):
        edge = base - high * (np.abs(np.sin(x * freq + base * 9)) ** 1.4)
        c = np.where((y > edge)[..., None], col, c)
    p.blit(pygame.surfarray.make_surface(np.clip(c * 255, 0, 255).astype(np.uint8)), (a, a))
    q, cx, cy = s * .055, a + s * .09, a + side + s * .115
    for e in (-.5, .5):
        pygame.draw.circle(p, (236, 58, 84), (cx + e * q, cy - q * .35), q * .58)
    pygame.draw.polygon(p, (236, 58, 84), [(cx - q * 1.03, cy - q * .10), (cx + q * 1.03, cy - q * .10), (cx, cy + q * 1.05)])
    p = pygame.transform.rotozoom(p, 8, 1)
    dark = pygame.Surface((w, h), pygame.SRCALPHA)
    ghost = p.copy()
    ghost.fill((40, 6, 30, 110), special_flags=pygame.BLEND_RGBA_MULT)
    dark.blit(ghost, (w / 2 - p.get_width() / 2 + s * .03, h / 2 - p.get_height() / 2 + s * .07))
    im.blit(blur(dark, s * .035), (0, 0))
    im.blit(p, (w / 2 - p.get_width() / 2, h / 2 - p.get_height() / 2))
    return im
