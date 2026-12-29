"""Per-region recognition and literal protection, without launching inference."""

from threading import Event

import pytest
from PIL import Image

from paopao.core import Line
from paopao.pipeline import Pipeline
from paopao.terms import normalize_ocr
from paopao.translate import Translator, validate, wanted
from paopao.vision import guess, region_language


def line(text):
    return Line((20, 20, 320, 50), text, guess(text), 0.98)


@pytest.mark.parametrize(
    "s",
    [
        "DNA",
        "dna",
        "http",
        "HTTP",
        "TCP",
        "TCP/IP",
        "DNS / HTTPS / API",
        "DNA + RNA",
        "Ctrl + Shift + S",
        "128 GB",
        "100 Mbps",
        "2.5 GHz",
        "60 FPS",
        "v1.2.3",
        "0xAB67",
        "C++",
        "sample_file.py",
        "Windows 11",
        "Python 3.12",
        "AMD Ryzen 5 4600H",
        "NVIDIA GTX 1650",
        "RTX 5060 Ti",
        "value_count",
        "send_message()",
        "x = sin(x) + y",
        "当前连接使用 TCP",
        "这是中文说明，保持原样。",
    ],
)
def test_keep_literals(s):
    assert not wanted(line(s))


@pytest.mark.parametrize(
    "s",
    [
        "SAVE",
        "START",
        "EXIT",
        "ATTACK",
        "LOAD",
        "OPEN",
        "SETTINGS",
        "Save",
        "Continue",
        "REST",
        "DNA replication",
        "HTTP Request Timeout",
        "TCP/IP Protocol Settings",
        "Read https://example.org",
        "このサイトではHTTPとTCPを使用します。",
        "打开 Open Settings",
        "Request timeout / タイムアウト",
        "Ошибка HTTP",
        "TCP 연결 실패",
    ],
)
def test_foreign_prose(s):
    assert wanted(line(s))


def test_local_language_context():
    nearby = [(20, 65, 315, 99)]
    assert region_language("装備", line("").box, []) == "ja"
    assert region_language("防御力+12", line("").box, nearby) == "ja"
    assert region_language("保存", line("").box, [(1300, 300, 1390, 335)]) == "zh"
    assert region_language("这是中文说明", line("").box, nearby) == "zh"
    assert region_language("Settings", line("").box, nearby) == "en"


def test_keep_exact_acronyms():
    assert validate("dna replication", "DNA 复制") == "dna 复制"
    assert validate("HTTP Request Timeout", "http 请求超时") == "HTTP 请求超时"
    assert validate("TCP接続", "TCP 连接") == "TCP 连接"
    assert not validate("TCP接続", "TCP/IP 连接")
    assert not validate("HTTP Request Timeout", "请求超时")
    assert not validate("Use TCP", "使用 TCP TCP")
    assert not validate("Use TCP and TCP", "使用 TCP")
    assert not validate("Read https://example.org", "阅读 https://example.com")
    assert (
        normalize_ocr("このサイトではＨＴＴＰとTCＰを使用します。")
        == "このサイトではHTTPとTCPを使用します。"
    )


class Model:
    def __init__(self, answers):
        self.answers = iter(answers)
        self.sent = []

    def start(self, *args):
        pass

    def complete(self, prompt, limit, cancel):
        self.sent.append(prompt.split("\n")[-1])
        return next(self.answers)


def test_embedded_chinese():
    m = Model(["打开设置"])
    pairs, n = Translator(m).translate([line("菜单 Open Settings")], "cpu", Event())
    assert n == 1 and pairs[0][1] == "菜单 打开设置"
    assert m.sent == ["Open Settings"]


def test_recover_lost_literal_without_overwriting_it():
    m = Model(["脱氧核糖核酸复制", "复制"])
    tr = Translator(m)
    out, n = tr.translate([line("DNA replication")], "cpu", Event())
    assert n == 1 and out[0][1] == "DNA 复制"
    assert m.sent == ["DNA replication", "replication"]


def test_language_engine_not_started_for_skipped_content(monkeypatch):
    engine = Pipeline()
    monkeypatch.setattr(
        engine.vision, "read", lambda *args: [line(s) for s in ("中文", "HTTP", "TCP", "128 GB")]
    )

    def unexpected(*args):
        pytest.fail("started inference without any translatable text")

    monkeypatch.setattr(engine.mt, "start", unexpected)
    try:
        r = engine.run(Image.new("RGB", (100, 100)), "auto", "cpu", Event())
        assert r.requested == 0 and not r.pairs and not engine.mt.process
    finally:
        engine.close()
