import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import numpy as np
import pygame
import pytest

import tree


@pytest.fixture(autouse=True)
def bare():
    pygame.init()
    tree.loaded.clear()
    tree.ornaments.clear()
    yield
    tree.ornaments.clear()


def light(t, size=(480, 640)):
    return pygame.surfarray.array3d(tree.frame(t, *size)).astype(float).mean()


def test_every_ornament_makes_the_tree_brighter():
    seen = [light(9)]
    for word in ("Rex", "Python", "hello", "2026"):
        tree.hang(word)
        seen.append(light(9))
    assert seen == sorted(seen) and seen[-1] > seen[0] * 1.5


def test_brightness_does_not_depend_on_window_size():
    tree.hang("Rex")
    small, large = light(9, (480, 640)), light(9, (960, 1280))
    assert abs(small - large) / large < 0.2


def test_a_word_flies_in_and_settles_facing_you():
    tree.hang("Rex", when=1.0, facing=np.pi / 2 - 2.5 * tree.SPIN)
    before = pygame.surfarray.array3d(tree.frame(0.9, 480, 640)).astype(float)
    after = pygame.surfarray.array3d(tree.frame(3.2, 480, 640)).astype(float)
    middle = slice(180, 300), slice(330, 480)
    assert after[middle].max() > before[middle].max() + 40


def test_odd_input_is_harmless():
    for word in ("", "   ", "\ufe0f", "x" * 200):
        tree.hang(word)
    assert [o["word"] for o in tree.ornaments] == ["x" * 10]
    tree.frame(3, 320, 240)


def test_window_types_deletes_hangs_and_quits():
    key = lambda k: pygame.event.Event(pygame.KEYDOWN, key=k)
    text = lambda s: pygame.event.Event(pygame.TEXTINPUT, text=s)
    for event in (text("Re"), text("xy"), key(pygame.K_BACKSPACE), key(pygame.K_RETURN), key(pygame.K_RETURN), key(pygame.K_ESCAPE)):
        pygame.event.post(event)
    tree.show()
    assert [o["word"] for o in tree.ornaments] == ["Rex"]
