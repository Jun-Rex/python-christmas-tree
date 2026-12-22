import re
import unicodedata

import tree


def width(line):
    line = re.sub(r"\033\[[\d;]*m", "", line)
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in line)


def fresh(*things):
    tree.ornaments.clear()
    tree.typed.clear()
    tree.now = 0
    for thing in things:
        tree.hang(thing)


def names():
    return [thing(0) for thing, _ in tree.ornaments]


def test_every_line_fits_the_screen():
    fresh("🐟", "小川", "圣诞快乐", "❤️", "a very long name here")
    for cols, rows in ((40, 14), (80, 24), (110, 52)):
        for t in range(0, 40):
            lines = tree.draw(t / 2, cols, rows).split("\n")
            assert len(lines) == rows
            assert {width(line) for line in lines} == {cols}


def test_colors_stay_in_range():
    tree.TRUE_COLOR = True
    fresh(*"abcdefgh")
    for t in range(20):
        numbers = re.findall(r"8;2;(-?\d+);(-?\d+);(-?\d+)m", tree.draw(t / 3))
        assert all(0 <= int(n) <= 255 for color in numbers for n in color)


def test_bare_tree_has_no_star_until_something_hangs():
    tree.TRUE_COLOR = True
    fresh()
    bare = tree.draw(0)
    tree.hang("🐟")
    assert bare != tree.draw(0)


def test_typing_hangs_a_word():
    fresh()
    for key in "小川x\x7f\r":
        tree.press(key)
    assert names() == ["小川"] and tree.typed == []
    for key in ("\ud83d", "\udc1f", "\r", "\r"):    # Windows 把一个表情拆成两半送过来
        tree.press(key)
    assert names() == ["小川", "🐟"]


def test_an_ornament_can_move():
    fresh()

    @tree.hang
    def heart(t):
        return "A" if t < 1 else "B"

    assert tree.ornaments[0][0](0) == "A" and tree.ornaments[0][0](2) == "B"


def test_what_you_just_hung_faces_you():
    for t in (0.5, 3, 4.4, 7.9, 12):
        fresh()
        tree.draw(t)
        tree.hang("鱼")
        assert "鱼" in tree.draw(t)
