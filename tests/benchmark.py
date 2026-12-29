"""Synthetic, non-interactive end-to-end evaluation. No capture of the real desktop."""

from __future__ import annotations

import json
import re
import sys
import threading
import time
from pathlib import Path

import psutil
from PIL import Image, ImageDraw, ImageFont

from paopao.pipeline import Pipeline
from paopao.render import Painter
from tests.scenes import FONTS, STRINGS, mixed_page, screen

OUT = Path("artifacts")
OUT.mkdir(exist_ok=True)


def article():
    img = Image.new("RGB", (1920, 1080), "#f5f5f4")
    d = ImageDraw.Draw(img)
    d.rectangle((312, 0, 1608, 1079), fill="#ffffff")
    d.text(
        (410, 108),
        "Measuring response time",
        font=ImageFont.truetype("segoeuib.ttf", 42),
        fill="#162434",
    )
    for i, s in enumerate(
        [
            "A single average can hide important delays.",
            "Measure the first request separately from later requests.",
            "Record how long each step takes before changing the design.",
            "A slow network should have no impact on an offline system.",
            "Use a fixed set of inputs to compare two implementations.",
            "Do not discard failed requests when calculating the error rate.",
            "A small sample may produce misleading conclusions.",
            "Report both the median and the longest observed response time.",
            "The following experiment uses 20 images in each group.",
            "The results apply only to the devices tested.",
        ]
    ):
        d.text((410, 220 + i * 62), s, font=ImageFont.truetype("segoeui.ttf", 24), fill="#17242f")
    return img


def columns():
    im = Image.new("RGB", (950, 720), "#ffffff")
    d = ImageDraw.Draw(im)
    for j, t in enumerate(("確認してください", "新しい世界へ")):
        for k, s in enumerate(t):
            d.text(
                (530 - j * 100, 80 + k * 55),
                s,
                fill="#222222",
                font=ImageFont.truetype("YuGothM.ttc", 48),
            )
    return im


def mixed():
    labels = [
        "Вы нашли редкий предмет.",
        "Не выключайте компьютер.",
        "Осталось 15 секунд.",
        "Команда готова к бою.",
        "Следующая глава",
        "Game over",
        "Save changes",
        "Открыть карту",
        "Выберите действие",
        "Quick Save",
    ]
    im = Image.new("RGB", (1300, 900), "#131e27")
    for i, t in enumerate(labels):
        ImageDraw.Draw(im).text(
            (55, 40 + i * 80), t, font=ImageFont.truetype("segoeui.ttf", 34), fill="white"
        )
    return im, labels


def benchmark(mode):
    proc = psutil.Process()
    engine = Pipeline()
    reports = []
    failed = []

    def run(name, im, expect=None):
        t = time.perf_counter()
        res = engine.run(im, "auto", mode, threading.Event())
        painter = Painter(im)
        result = painter.add(res.pairs)
        end = time.perf_counter()
        raw = [l.text for l in res.lines]
        merged = lambda s: re.sub(r"\s+", "", s)
        missed = [x for x in (expect or []) if merged(x) not in [merged(w) for w in raw]]
        entry = {
            "case": name,
            "recognition": round(res.ocr, 3),
            "translation_and_load": round(res.mt, 3),
            "total_s": round(end - t, 3),
            "detected": len(res.lines),
            "requested": res.requested,
            "translated": len(res.pairs),
            "shown": len(painter.painted),
            "hover_only": len(painter.skipped),
            "breakdown": res.stats,
            "device": res.device,
            "cached_frame": res.cached,
            "memory_mib": round(
                (
                    proc.memory_info().rss
                    + sum(c.memory_info().rss for c in proc.children(recursive=True))
                )
                / 1024**2
            ),
            "missed": missed,
            "translations": [[ln.text, z] for ln, z in res.pairs],
        }
        print(
            name,
            entry["total_s"],
            entry["shown"],
            "/",
            entry["requested"],
            res.stats["frame"],
            entry["missed"],
            flush=True,
        )
        reports.append(entry)
        if missed or (expect and len(painter.painted) < len(expect)):
            failed.append(name)
        if not res.cached:
            result.save(OUT / (mode + "-" + name + ".png"))
        return res

    try:
        for lang in STRINGS:
            img = screen(lang)
            run(lang, img, STRINGS[lang])
            run(lang + "-repeat", img, STRINGS[lang])
        for lang, text in [
            ("ja", "出口はどこですか？"),
            ("en", "Your progress has been saved."),
            ("ko", "다시 시도하시겠습니까?"),
            ("ru", "Игра сохранена."),
        ]:
            img = screen(lang, True)
            d = ImageDraw.Draw(img)
            d.rectangle((300, 870, 1600, 985), fill="#121c29")
            d.text(
                (960, 926), text, font=ImageFont.truetype(FONTS[lang], 40), fill="white", anchor="mm"
            )
            run(lang + "-short", img, [text])
        if mode == "cpu":
            run("document", article())
            run("vertical", columns(), ["確認してください", "新しい世界へ"])
            run("mixed", *mixed())
            webpage = mixed_page()
            webpage.save(OUT / "mixed-page.png")
            page = run("webpage", webpage)
            expected = {
                "Networksettings": ("网络",),
                "HTTPRequestTimeout": ("HTTP", "超时"),
                "TCP/IPProtocolSettings": ("TCP/IP", "协议"),
                "DNAreplication": ("DNA", "复制"),
                "SAVE": ("保存",),
                "日本語の設定": ("日语",),
                "このサイトではHTTPとTCPを使用します。": ("HTTP", "TCP"),
                "設定を保存してください。": ("保存",),
            }
            translated = {re.sub(r"\s+", "", ln.text): out for ln, out in page.pairs}
            if set(translated) != set(expected) or any(
                word not in translated[key] for key, checks in expected.items() for word in checks
            ):
                failed.append("webpage languages and terms")
            skipped = [ln.text for ln in page.lines if ln not in dict(page.pairs)]
            reports[-1]["skipped"] = skipped
            if len(skipped) < 6:
                failed.append("webpage skipped")
            run("blank", Image.new("RGB", (1200, 800), "white"))
    finally:
        engine.close()
        (OUT / f"bench-v2-{mode}.json").write_text(
            json.dumps(reports, ensure_ascii=False, indent=2), encoding="utf8"
        )
    if failed:
        print("Review", failed)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(benchmark(sys.argv[1] if len(sys.argv) > 1 else "cpu"))
