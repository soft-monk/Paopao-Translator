from threading import Event

import numpy as np
import pytest
from PIL import Image

from paopao.core import Cancelled, Line, missing
from paopao.pipeline import Pipeline
from paopao.render import render
from paopao.translate import Translator, batches, parse_batch, validate, wanted
from paopao.vision import boxes_from_prob, choose, guess


def entry(s, lang="en"):
    return Line((10, 12, 218, 55), s, lang, 0.98)


@pytest.mark.parametrize(
    "source,language",
    [
        ("Open the door", "en"),
        ("確認する", "ja"),
        ("다음", "ko"),
        ("Завершить", "ru"),
        ("打开菜单", "zh"),
        ("25/90", ""),
    ],
)
def test_script(source, language):
    assert guess(source) == language


def test_conservative_decoding():
    assert (
        choose({"ja": ("个营25", 0.84), "ko": ("수량 25", 0.99), "ru": ("25", 0.998)})[0] == "수량 25"
    )


@pytest.mark.parametrize(
    "text",
    ["3", "HP", "FPS", "Ctrl", "F2", "https://example.net", "a@b.com", "X:\\example\\config.py"],
)
def test_literals_not_translated(text):
    assert not wanted(entry(text))


def test_skip_chinese_and_low_confidence():
    assert not wanted(entry("中文内容", "zh"))
    assert not wanted(Line((0, 0, 50, 10), "Nonsense", "en", 0.3))


def test_numeric_safety():
    assert not validate("Attack +12", "攻击力 12")
    assert not validate("Save 20%", "节省 20")
    assert not validate("Speed 20", "速度 30")
    assert validate("Defense +12", "防御力＋12")
    assert validate("Durability 80/100", "耐久度 80/100")
    assert not validate("Moonstone", "Moonstone")


def test_batch_identity():
    assert parse_batch(["Start", "Quit"], "2. 离开\n1. 开始") == ["开始", "离开"]
    assert parse_batch(["Start", "Quit"], "2. 离开\n2. 开始") == ["", ""]
    assert parse_batch(["Start", "Quit"], "开始\n离开") == ["", ""]
    assert parse_batch(["Start", "Quit"], "2. 退出") == ["", "退出"]


def test_batch_limit():
    assert [len(k) for k in batches([entry(str(i)) for i in range(20)])] == [8, 8, 4]
    assert len(list(batches([entry("東" * 200) for _ in range(2)]))) == 2


def test_translator_retry_and_unique_cache():
    calls = []

    class Fake:
        def start(self, *a):
            pass

        def complete(self, prompt, limit, cancel):
            calls.append(prompt)
            return ["bad response", "打开", "退出"][len(calls) - 1]

    t = Translator(Fake())
    lines = [entry("Open"), entry("Exit"), entry("Exit")]
    out, n = t.translate(lines, "cpu", Event())
    assert n == 3
    assert [p for _, p in out] == ["打开", "退出", "退出"]
    assert t.translate(lines, "cpu", Event()) == (out, 3)
    assert len(calls) == 3


def test_render_no_changes_outside_rect():
    src = Image.new("RGB", (250, 100), "#1a2327")
    result = render(src, [(entry("Inventory"), "物品栏")])
    assert np.all(np.array(src) == [26, 35, 39])
    assert np.array_equal(np.array(result)[60:], np.array(src)[60:])
    assert not np.array_equal(np.array(result), np.array(src))
    assert render(src, [(entry("Hi"), "")]).tobytes() == src.tobytes()


def test_boxes_are_clamped_and_rescaled():
    prob = np.zeros((160, 320), np.float32)
    prob[:25, :80] = 0.96
    p = boxes_from_prob(prob, 640, 320)
    assert len(p) == 1
    assert p[0][:2] == (0, 0) and 160 < p[0][2] < 250


def test_request_cancel_before_loading():
    event = Event()
    event.set()
    p = Pipeline()
    with pytest.raises(Cancelled):
        p.run(Image.new("RGB", (80, 100)), "auto", "cpu", event)
    assert not p.mt.process


def test_offline_assets_present():
    assert not missing()
