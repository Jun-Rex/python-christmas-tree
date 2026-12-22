"""写字：字体在哪、怎么把一行字变成一张图。"""
import os
import re

import pygame
import pygame.freetype

PLACES = ("/System/Library/Fonts/", "/System/Library/Fonts/Supplemental/", "C:/Windows/Fonts/")
FACES = {                                   # 每种字体按顺序找，苹果、Windows、Linux 各有各的
    "粗": [("Avenir Next.ttc", 0), ("seguisb.ttf", 0), ("dejavusans,notosans,ubuntu,liberationsans", True)],
    "中": [("Avenir Next.ttc", 5), ("segoeui.ttf", 0), ("dejavusans,notosans,ubuntu,liberationsans", False)],
    "汉粗": [("Hiragino Sans GB.ttc", 2), ("msyhbd.ttc", 0), ("notosanscjksc,sourcehansanssc,wenquanyizenhei,notosanscjkjp", True)],
    "汉": [("Hiragino Sans GB.ttc", 0), ("msyh.ttc", 0), ("notosanscjksc,sourcehansanssc,wenquanyizenhei,notosanscjkjp", False)],
}
loaded: dict = {}


def pieces(text):
    """拆成一个个字。国旗、一家三口这种，好几个编号拼成一个表情，不能拆开。"""
    return re.findall(r"[\U0001F1E6-\U0001F1FF]{2}|.(?:[\ufe0f\u20e3\U0001F3FB-\U0001F3FF]|\u200d.?)*", text, re.S)


def face(kind):
    if kind not in loaded:
        pygame.freetype.init()
        loaded[kind] = pygame.freetype.Font(None)
        for name, i in FACES[kind]:
            if "." in name:
                found = next((p + name for p in PLACES if os.path.exists(p + name)), None)
            else:
                found, i = pygame.font.match_font(name, bold=bool(i)), 0
            try:
                if found:
                    loaded[kind] = pygame.freetype.Font(found, font_index=i)
                    break
            except (OSError, RuntimeError, pygame.error):       # 找到了却打不开，换下一个
                continue
    return loaded[kind]


def emoji(c, size, color):
    if "表情" not in loaded:
        for found in (pygame.font.match_font("applecoloremoji,segoeuiemoji,notocoloremoji"), None):
            try:
                loaded["表情"] = pygame.font.Font(found, 96)
                loaded["表情"].render("🎁", True, color)         # 打得开，还得画得出来
                break
            except (OSError, RuntimeError, pygame.error):
                continue
    try:
        p = loaded["表情"].render(c, True, color)
    except pygame.error:                                        # 没有宽度的字，画不出来
        p = pygame.Surface((1, 96), pygame.SRCALPHA)
    return pygame.transform.smoothscale(p, (max(1, round(size * 1.15 * p.get_width() / p.get_height())), round(size * 1.15)))


def wide(text, size, kind="汉粗"):
    return sum(m[4] if len(c) == 1 and (m := face(kind).get_metrics(c, size=size)[0]) else size * 1.2 for c in pieces(text))


def write(text, size, color=(255, 255, 255), kind="汉粗"):
    """写一行字。字体里没有的（比如表情），去表情字体里找。"""
    f = face(kind)
    f.pad = True
    if all(f.get_metrics(text, size=size)):
        im, _ = f.render(text, color, size=size)
    else:
        parts = []
        for c in pieces(text):
            plain = len(c) == 1 and f.get_metrics(c, size=size)[0]
            parts.append(f.render(c, color, size=size)[0] if plain else emoji(c, size, color))
        im = pygame.Surface((max(1, sum(p.get_width() for p in parts)), max([p.get_height() for p in parts] or [1])), pygame.SRCALPHA)
        im.fill((*color[:3], 0))
        x = 0
        for p in parts:
            im.blit(p, (x, (im.get_height() - p.get_height()) // 2))
            x += p.get_width()
        return im
    a = pygame.surfarray.pixels_alpha(im).copy()          # 透明的地方也填上同样的颜色，缩放时边上才不发黑
    im.fill((*color[:3], 255))
    pygame.surfarray.pixels_alpha(im)[:] = a
    return im
