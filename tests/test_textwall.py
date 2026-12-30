"""The text wall's layout: windows must not cover each other, and each string's arguments must match its codes."""
import textwall


def test_arguments_follow_the_codes():
    assert textwall.spec(b"\x14 yr \x13\x02\x00") == "sd"
    assert textwall.spec(b"\x07\x14\x08\x13plain\x00") == "-"  # 14 and 13 are the arguments of 07 and 08 here
    assert textwall.spec("\u4f5c".encode("cp932") + b"\x14\x00") == "s"


def test_a_window_holds_the_text():
    word = textwall.vwf.width("Swords")
    assert textwall.extent(b"\x06Swords\x00") == (16 + word, 1)
    assert textwall.extent(b"\x07\x0fSwords\rBows\x00") == (60 + word, 2)
    assert textwall.extent(b"\x08\x20\x14\x00") == (textwall.INSERT, 3)
    assert textwall.extent(b"one\x0a\x82\xa0\x00")[1] == 1  # the screen is cleared in between
    assert textwall.vwf.width("Yoshimitsu") <= textwall.INSERT


def test_windows_stay_apart_and_on_the_screen():
    entries = [(f"T_{n:06X}", n, b"%d" % n, "list", 40 + n * 37 % 250, 16 + n % 5 * 16) for n in range(300)]
    seen = set()
    laid = textwall.screens(entries, seen)
    assert sorted(item[0] for screen in laid for item in screen) == [e[0] for e in entries]
    for screen in laid:
        for i, (_, x, y, w, h, *_) in enumerate(screen):
            assert x >= textwall.LEFT and x + w <= textwall.RIGHT and y + h <= textwall.BOTTOM
            for _, x2, y2, w2, h2, *_ in screen[:i]:
                assert x >= x2 + w2 + 8 or x2 >= x + w + 8 or y >= y2 + h2 + 8 or y2 >= y + h + 8


def test_a_text_is_pictured_once():
    seen = set()
    first = textwall.screens([("A_1", 1, b"same", "list", 80, 16), ("A_2", 2, b"same", "list", 80, 16)], seen)
    again = textwall.screens([("B_1", 3, b"same", "list", 80, 16)], seen)
    assert [item[6] for screen in first + again for item in screen] == [1, 0, 0]
