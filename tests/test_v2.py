from threading import Event
from unittest.mock import patch

import numpy as np
import pytest
from PIL import Image, ImageDraw

from paopao.core import ROOT, Cancelled, Line
from paopao.fastmt import route
from paopao.layout import allocate, intersection
from paopao.lexicon import FIXED, KEEP, Lexicon
from paopao.pipeline import Pipeline
from paopao.regions import Frames
from paopao.render import Painter, render
from paopao.terms import needs_translation, restore_terms
from paopao.translate import Translator


def item(text, lang="en", box=(10, 10, 210, 42), score=0.99):
    return Line(box, text, lang, score)


@pytest.mark.parametrize("height", range(9, 21))
def test_label_drawn(height):
    src = Image.new("RGB", (161, 40), "white")
    p = Painter(src)
    p.add([(item("Save", box=(10, 2, 130, 2 + height)), "保存")])
    assert len(p.painted) == 1 and not p.skipped
    assert np.any(np.array(p.image)[2 : height + 2, :, 0] < 100)


def test_hover_only_is_not_counted():
    p = Painter(Image.new("RGB", (120, 50), "white"))
    pairs = [
        (item("A long phrase", box=(1, 7, 8, 15)), "这句话放不下"),
        (item("Exit", box=(35, 7, 95, 40)), "退出"),
    ]
    p.add(pairs[:1])
    p.add(pairs)
    p.add(pairs)
    assert len(p.painted) == len(p.skipped) == 1
    assert p.painted[0][1] == "退出"
    assert p.skipped[0][1] == "这句话放不下"


def test_overlapping_rows_and_columns():
    regions = [
        item("Save", box=(14, 2, 110, 22)),
        item("Cancel", box=(12, 16, 110, 38)),
        item("Close", box=(103, 18, 190, 41)),
        item("Save", box=(13, 2, 109, 21), score=0.78),
    ]
    out = allocate(regions)
    assert len(out) == 3
    for i, x in enumerate(out):
        assert all(min(intersection(x.box, y.box)) <= 0 for y in out[:i])
    for x in out:
        assert x.confidence > 0.9
    src = Image.new("RGB", (220, 60), "white")
    pairs = [(x, "译文") for x in out]
    together = render(src, pairs)
    for pair in pairs:
        box = pair[0].box
        assert together.crop(box).tobytes() == render(src, [pair]).crop(box).tobytes()


def test_untrusted_terms_are_literals():
    from paopao.terms import literal_pattern

    pat = literal_pattern(["X.Y", "C++", "剑心", "HTTP", "ID"])
    assert not needs_translation("x.y", "en", pat)
    assert needs_translation("XAY", "en", pat)
    assert needs_translation("RIDE", "en", pat)
    assert restore_terms("剑心とHTTP", "剑心和http", pat) == "剑心和HTTP"
    assert not restore_terms("Use C++", "使用 C", pat)


def test_lexicon_reload_and_removal():
    state = {KEEP: "HTTP\n# note", FIXED: "Save=存档\nSpeed=速度\nBroken line"}
    words = Lexicon()
    with patch.object(words, "_read", side_effect=lambda filename: state[filename]):
        assert words.refresh() and words.status
        assert not words.refresh()
        assert words.lookup("save") == "存档"
        assert words.lookup("Speed +5%") == "速度 +5%"
        assert words.lookup("speed up") is None
        assert not needs_translation("http", "en", words.pattern)
        state[KEEP] = "Save"
        assert words.refresh()
        assert words.lookup("SAVE") is None
        assert needs_translation("http", "en", words.pattern)
        state[KEEP] = ""
        state[FIXED] = "SAVE=保存"
        assert words.refresh() and words.lookup("Save") == "保存"
    with patch.object(words, "_read", side_effect=OSError()):
        assert not words.refresh() and words.lookup("Save") == "保存" and words.status


class RecordMT:
    def __init__(self, reply):
        self.reply = reply
        self.prompts = []

    def start(self, *args):
        pass

    def complete(self, prompt, *args):
        self.prompts.append(prompt)
        return self.reply


class RecordFast:
    def __init__(self, reply):
        self.reply = reply
        self.requests = []

    def translate(self, name, lines, cancel):
        self.requests.append((name, [x.text for x in lines]))
        return [self.reply] * len(lines)


def test_routes_and_cache():
    mt = RecordMT("不要退出")
    quick = RecordFast("前进")
    engine = Translator(mt, quick)
    lines = [item("Move forward"), item("Do not quit"), item("Move forward")]
    pairs, total = engine.translate(lines, "cpu", Event())
    assert [z for x, z in pairs] == ["前进", "不要退出", "前进"] and total == 3
    assert quick.requests == [("opus", ["Move forward"])]
    assert len(mt.prompts) == 1
    assert engine.translate(lines, "cpu", Event())[0] == pairs
    assert len(quick.requests) == 1 and len(mt.prompts) == 1
    assert route(item("セーブする", "ja")) == "m2m"
    assert route(item("Выход", "ru")) == "m2m"
    assert route(item("계속하기", "ko")) == "m2m"
    assert (
        route(
            item(
                "This is an extremely long technical sentence with several clauses that require context."
            )
        )
        is None
    )


def test_fast_failure_retry_and_rejection():
    t = Translator(RecordMT("奖励 +42"), RecordFast("奖励 24"))
    assert t.translate([item("Reward +42")], "cpu", Event())[0][0][1] == "奖励 +42"
    assert t.stats["retried"] == 1
    t = Translator(RecordMT("奖励 42"), RecordFast("奖励 +41"))
    assert t.translate([item("Reward +42")], "cpu", Event()) == ([], 1)


def test_large_failure_retry():
    t = Translator(RecordMT("bad"), RecordFast("不要退出"))
    p, n = t.translate([item("Do not quit")], "cpu", Event())
    assert n == 1 and p[0][1] == "不要退出" and t.stats["retried"] == 1


def test_fixed_and_keep_files_present():
    words = Lexicon(ROOT)
    words.refresh()
    assert words.lookup("Inventory") == "物品栏"
    assert words.lookup("SAVE") == "保存"
    assert words.lookup("Quantity: 25").endswith("25")
    assert not needs_translation("DNA HTTP TCP", "en", words.pattern)


def test_hot_edit_same_frame_clears_cached_translation(monkeypatch):
    p = Pipeline()
    content = {KEEP: "RAM", FIXED: ""}
    monkeypatch.setattr(p.words, "_read", lambda n: content[n])
    fake = RecordFast("打开门")
    monkeypatch.setattr(p.fast, "translate", fake.translate)
    monkeypatch.setattr(p.vision, "read", lambda *a: [item("Open gate")])
    screen = Image.new("RGB", (440, 250), "white")

    def run():
        return p.run(screen, "auto", "cpu", Event())

    try:
        assert run().pairs[0][1] == "打开门"
        assert run().stats["cache"] == 1
        content[FIXED] = "Open gate=开启大门"
        updated = run()
        assert updated.cached and updated.pairs[0][1] == "开启大门"
        content[FIXED] = "Open gate=打开城门"
        assert run().pairs[0][1] == "打开城门"
        content[KEEP] = "Open gate"
        assert not run().pairs
        content.update({KEEP: "", FIXED: ""})
        assert run().pairs[0][1] == "打开门" and len(fake.requests) == 2
    finally:
        p.close()


class PixelVision:
    def __init__(self):
        self.calls = []

    def read(self, rgb, lang, cancel, **kwargs):
        self.calls.append(rgb.shape)
        # Represent an isolated label by a dark square, including its location.
        import cv2

        _, _, stats, _ = cv2.connectedComponentsWithStats((rgb[:, :, 0] < 80).astype(np.uint8))
        return [
            item(str(rgb[y, x, 0]), box=(int(x), int(y), int(x + w), int(y + h)))
            for x, y, w, h, _ in stats[1:]
        ]


def test_region_move_one_pixel_edit_delete_and_restore():
    v = PixelVision()
    frames = Frames()

    def read(img):
        return {x.box: x.text for x in frames.read(img, "auto", v, Event())}

    a = Image.new("RGB", (960, 540), "white")
    ImageDraw.Draw(a).rectangle((700, 394, 788, 422), fill="black")
    b = a.copy()
    ImageDraw.Draw(b).rectangle((60, 50, 128, 103), fill="black")
    assert len(read(b)) == 2
    c = b.copy()
    c.putpixel((60, 50), (12, 0, 0))
    assert read(c)[(60, 50, 129, 104)] == "12" and frames.kind == "region"
    moved = a.copy()
    ImageDraw.Draw(moved).rectangle((330, 52, 394, 84), fill="black")
    assert set(read(moved)) == {(330, 52, 395, 85), (700, 394, 789, 423)}
    assert set(read(a)) == {(700, 394, 789, 423)}
    total = len(v.calls)
    assert len(read(b)) == 2 and frames.kind == "frame" and total == len(v.calls)
    assert len(read(Image.new("RGB", (640, 480), "white"))) == 0
    assert frames.kind == "full"


def test_region_cancellation_has_no_incomplete_cache():
    frames = Frames()
    img = Image.new("RGB", (100, 120))
    evt = Event()

    class Interrupt:
        def read(self, *args):
            evt.set()
            return [item("Never use")]

    with pytest.raises(Cancelled):
        frames.read(img, "auto", Interrupt(), evt)
    assert not frames.recent


def test_fast_disabled_preserves_other_translations():
    mt = RecordMT("查看全部")
    t = Translator(mt, RecordFast(""))
    p, n = t.translate([item("View all")], "cpu", Event())
    assert n == 1 and p[0][1] == "查看全部" and t.stats["hy"] == 1


def test_wide_rows_tiled_render_matches_reference():
    a = Image.new("RGB", (351, 99), "#355566")
    pairs = [
        (item("Details", box=(7, 10, 150, 46)), "详情"),
        (item("Close", box=(215, 45, 325, 85)), "关闭"),
    ]
    expected = render(a, pairs)
    canvas = Painter(np.asarray(a), tiles_only=True)
    for row in [pairs[:1], pairs]:
        canvas.add(row)
        for x, y, tile in canvas.tiles:
            a.paste(tile, (x, y))
        canvas.tiles.clear()
    assert expected.tobytes() == a.tobytes()
