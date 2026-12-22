import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import numpy as np
import pygame
import pytest
from pygame._sdl2.video import Renderer

import fruit
import letters
import tree


@pytest.fixture(scope="module")
def make():
    """造一棵树。窗口留着复用，关掉再开很慢。"""
    pygame.init()
    kept = {}

    def new(size=(960, 720), words=()):
        if size not in kept:
            window = pygame.Window("test", size)
            kept[size] = window, tree.Tree(Renderer(window, target_texture=True), size)
        k = kept[size][1]
        k.tags, k.gone, k.ripe, k.open, k.card, k.hover = [], 0, {}, 0.0, None, None
        for w in words:
            k.hang(w, 0)
        k.settle()
        return k
    return new


def photo(k, t=5.0):
    k.r.draw_color = (0, 0, 0, 255)
    k.r.clear()
    k.draw(t, dt=1.0)
    return pygame.surfarray.array3d(k.r.to_surface()).astype(float)


def test_each_word_grows_the_tree_seven_years_and_fruit_ripens_in_its_year(make):
    seen = []
    for n in range(7):
        k = make(words=["Rex"] * n)
        photo(k)
        seen.append((round(k.year), len(k.spots)))
    assert seen == [(1991, 0), (1998, 0), (2005, 3), (2012, 4), (2019, 6), (2026, 8), (2026, 8)]


def test_growing_only_goes_up_and_does_not_wait_when_words_come_fast(make):
    k, years = make(), []
    for t in np.arange(1.0, 10.0, .1):
        if round(t, 1) in (1.0, 1.7, 2.4, 3.1, 3.8):                         # 不到一秒就挂一样
            k.hang("Rex", t)
        k.draw(t, dt=.1)
        years.append(k.year)
    step = np.diff(years)
    assert years[0] == 1991 and years[-1] == 2026 and (step >= 0).all()
    assert (step[15:40] > .3).all()                                         # 挂的时候一直在长，没有停


def test_the_bare_stick_only_knows_python(make):
    k = make()
    assert [n[0] for n in k.names if n[1] <= 1991] == ["Python 0.9.0"]
    green = lambda a: (a[..., 1] - a[..., 0] > 30).sum()
    assert green(photo(make(words="abcde"))) > 100 * (green(photo(make())) + 1)


def test_every_fruit_can_be_clicked_wherever_the_tree_sways(make):
    k = make(words="abcde")
    for turn in (-.30, -.15, 0, .15, .30):
        k.draw(5.0, turn)
        assert sorted(k.spots) == list(range(8)), turn
        for n, (x, y, r) in k.spots.items():
            assert 0 < x < k.W and 0 < y < k.H and k.under(x, y) == n, (turn, n)


def test_every_leaf_a_fruit_grew_from_is_on_the_front_of_the_tree(make):
    k = make()
    for f in fruit.FRUIT:
        for leaf in f["leaf"]:
            n = k.names[k.at[leaf]]
            assert np.sin(n[5]) > 0, (f["title"], leaf)
            assert n[1] <= f["when"], (f["title"], leaf, "果子熟的时候，这片叶子还没长出来")


def test_words_and_fruit_do_not_cover_each_other():
    where = tree.FRUIT_AT + tree.TAG_AT
    assert len(set(where)) == len(where)
    for n in range(1, 6):
        year = tree.BORN + tree.STEP * n
        show = [b for b, f in zip(tree.FRUIT_AT, fruit.FRUIT) if int(f["when"]) <= year]
        boxes = []
        for b, w, h in [(b, 56, 147) for b in show] + [(b, 80, 92) for b in tree.TAG_AT[:n]]:
            x, y, z = tree.rest(tree.BY[b], tree.BA[b], tree.reach(tree.BY[b], year) * tree.BK[b] * .97)
            boxes.append((x - w, y - h, x + w, y))
        for i, a in enumerate(boxes):
            for b in boxes[:i]:
                wide, high = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
                assert wide < 12 or high < 12, (year, a, b)


def test_leaves_are_unique_and_years_make_sense():
    lines = tree.LEAVES.read_text("utf-8").splitlines()
    names = [n.lower() for line in lines for n in line.split()[1:]]
    years = [int(line.split()[0]) for line in lines]
    assert len(names) == len(set(names)) > 500
    assert years == sorted(years) and tree.BORN < years[0] and years[-1] <= tree.NOW


def test_every_card_fits_its_own_words(make):
    for i, f in enumerate(fruit.FRUIT):
        im, link = fruit.card(f, .6)
        assert im.get_height() == round(fruit.height(f) * .6)
        assert link.bottom < fruit.height(f) - 20 and link.right <= fruit.W - fruit.P
        for lines, size, kind in zip(fruit.lines(f), (42, 21, 29), ("汉粗", "中", "汉")):
            assert all(letters.wide(line, size, kind) <= fruit.W - 2 * fruit.P + size for line in lines), f["title"]
        assert f["url"].startswith("https://")
        k = make(words="abcde")
        k.card, k.open = i, 1.0
        photo(k)
        assert k.sheet.contains(k.link)


def test_odd_input_is_harmless(make):
    k = make(size=(480, 400))
    for word in ("", "   ", "\ufe0f", "\u200d", "\u0000", "x" * 200, "🎁👨‍👩‍👧🇨🇳❤️👍🏽", "恭喜发财万事如意啦啦", "ا"):
        k.hang(word, 0)
    assert [w for w, _ in k.tags] == ["x" * 10, "🎁👨‍👩‍👧🇨🇳❤️👍🏽", "恭喜发财万事如意啦啦", "ا"]             # 看不见的不算挂了一样
    photo(k)
    for n in range(310):
        k.hang(str(n), 0)
        k.tag(str(n))
    k.settle()
    photo(k)
    assert k.year == 2026 and [w for w, _ in k.tags] == [str(n) for n in range(286, 310)]
    assert len(k.words) < 310                                    # 挂得再多，也不会一直占着显存


@pytest.mark.parametrize("step", [1, 3, 35])
def test_changing_step_as_the_readme_suggests(make, monkeypatch, step):
    monkeypatch.setattr(tree, "STEP", step)
    k = make()
    k.plan()
    k.fit((960, 720))
    seen = []
    k.shine = lambda x, y, *a: None
    k.put = lambda tex, x, y, *a, **q: seen.append((round(x), round(y))) if tex in tags else None
    for n in range(5):
        k.hang(str(n), 0)
        k.settle()
        assert k.year == min(2026, 1991 + step * (n + 1))
        tags = [k.tag(str(m)) for m in range(n + 1)]
        seen.clear()
        photo(k)
        assert all(abs(a[0] - b[0]) > 8 or abs(a[1] - b[1]) > 8 for i, a in enumerate(seen) for b in seen[:i]), seen     # 没有哪两块完全叠在一起
        assert len(seen) == n + 1
    del k.shine, k.put


def test_a_joined_emoji_counts_as_one_letter():
    assert letters.pieces("我👨‍👩‍👧🇨🇳❤️👍🏽1️⃣a") == ["我", "👨‍👩‍👧", "🇨🇳", "❤️", "👍🏽", "1️⃣", "a"]
    typed = ""
    for c in "九个字九个字九个字👨‍👩‍👧":                                   # 有的系统把一个表情拆成几次送来
        typed = "".join(letters.pieces(typed + c)[:10])
    assert typed.endswith("👨‍👩‍👧")


def test_a_broken_font_file_is_skipped(monkeypatch):
    monkeypatch.setattr(letters, "loaded", {})
    monkeypatch.setattr(letters, "PLACES", ("",))
    monkeypatch.setattr(pygame.font, "match_font", lambda *a, **k: __file__)      # 找到的不是字体
    for text in ("圣诞A", "🎁"):
        assert letters.write(text, 30).get_width() > 10


def test_fruit_ripens_when_the_top_shows_its_year(make):
    k = make()
    for n in range(5):
        k.hang("Rex", 0)
    for t in np.arange(1.0, 9.0, .1):
        k.draw(t, dt=.1)
        assert sorted(k.ripe) == [i for i, f in enumerate(fruit.FRUIT) if int(f["when"]) <= round(k.year)]


def test_the_fruit_in_front_is_the_one_you_click(make):
    k = make()
    k.spots = {3: (100, 100, 20), 5: (110, 100, 20)}             # 后画的在前面
    assert k.under(105, 100) == 5 and k.under(82, 100) == 3 and k.under(300, 300) is None


def test_a_missing_letter_falls_back_instead_of_crashing():
    im = letters.write("圣🎄A", 40)
    assert im.get_width() > 40 and pygame.surfarray.array_alpha(im).max() > 60


def test_playing_with_the_real_window(monkeypatch):
    """替人玩一遍：打字、删字、回车、长树、点果子、看原文、点旁边关掉、退出。"""
    opened, trees, log = [], [], []
    monkeypatch.setattr(tree, "WINDOW", (640, 420))              # 小一点，没显卡的机器也画得快
    monkeypatch.setattr(tree.webbrowser, "open", opened.append)
    plain = tree.Tree.__init__
    monkeypatch.setattr(tree.Tree, "__init__", lambda self, *a: (trees.append(self), plain(self, *a))[1])

    class Clock:
        def tick(self, _):
            return 100
    monkeypatch.setattr(pygame.time, "Clock", Clock)
    key = lambda k: pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=k))
    text = lambda s: pygame.event.post(pygame.event.Event(pygame.TEXTINPUT, text=s))
    half = lambda s: pygame.event.post(pygame.event.Event(pygame.TEXTEDITING, text=s, start=0, length=0))

    def click(x, y, twice=1):
        for _ in range(twice):
            for kind in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
                pygame.event.post(pygame.event.Event(kind, pos=(x, y), button=1))

    def play():
        text("Re"), text("xy"), key(pygame.K_BACKSPACE), key(pygame.K_RETURN), key(pygame.K_RETURN)
        yield 5
        half("sheng"), key(pygame.K_RETURN), key(pygame.K_ESCAPE)      # 输入法还在选字，回车不算挂，Esc 也不算退出
        yield 3
        half(""), text("圣诞"), key(pygame.K_RETURN), text("a"), key(pygame.K_RETURN), text("b"), key(pygame.K_RETURN), text("c"), key(pygame.K_RETURN)
        yield 50
        k = trees[0]
        log.append(([w for w, _ in k.tags], round(k.year), len(k.spots)))
        half("xin")                                              # 拼音打到一半去点果子，后面 Esc 也得好使
        click(*k.spots[5][:2], twice=2)                          # 手快点了两下，卡片也得留着
        yield 25
        log.append((k.card, round(k.open, 1)))
        text("打不进去"), click(*k.link.center)
        yield 2
        click(5, 5)
        yield 40
        log.append((k.card, k.open, len(k.tags)))
        key(pygame.K_ESCAPE)
        yield 1
        raise AssertionError("按了 Esc 没退出")
    steps, wait = play(), [1]

    class Screen(tree.Renderer):
        def present(self):
            super().present()
            wait[0] -= 1
            if not wait[0]:
                wait[0] = next(steps)
    monkeypatch.setattr(tree, "Renderer", Screen)
    tree.main([])
    assert log == [(["Rex", "圣诞", "a", "b", "c"], 2026, 8), (5, 1.0), (None, 0.0, 5)]
    assert opened == ["https://www.eso.org/public/news/eso1907/"]
