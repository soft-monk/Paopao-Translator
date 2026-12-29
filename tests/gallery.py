"""Generate documentation examples on a virtual display with the real translation pipeline."""

import os
from pathlib import Path
from threading import Event

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_SCALE_FACTOR"] = "1"

from PIL import Image, ImageDraw, ImageFont
from PySide6.QtCore import QPoint
from PySide6.QtGui import QCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLabel

from paopao.app import prepare
from paopao.lexicon import FIXED
from paopao.pipeline import Pipeline
from paopao.render import Painter
from paopao.widgets import Bubble
from tests.benchmark import article
from tests.scenes import mixed_page, screen


def comic_page():
    """Original two-panel vertical-writing fixture. No existing comic artwork."""
    image = Image.new("RGB", (960, 630), "#fbfaf4")
    d = ImageDraw.Draw(image)
    ink = "#172f43"
    d.rectangle((18, 18, 464, 610), fill="#24455e", outline=ink, width=5)
    d.rectangle((487, 18, 942, 610), fill="#ffcc93", outline=ink, width=5)
    for i in range(34):
        x, y = 36 + (89 * i) % 386, 50 + (107 * i) % 375
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill="#faf3d3")
    d.ellipse((51, 80, 212, 241), fill="#fff3c9")
    d.ellipse((85, 62, 246, 223), fill="#24455e")
    d.ellipse((526, 258, 759, 491), fill="#fff2c2")
    for x, colors in [
        (23, ("#356477", "#1b3f52", "#102a40")),
        (492, ("#d58168", "#905668", "#453b57")),
    ]:
        for i, color in enumerate(colors):
            offset = 72 * i
            d.polygon(
                [
                    (x, 405 + offset),
                    (x + 76, 345 + offset),
                    (x + 123, 409 + offset),
                    (x + 226, 294 + offset),
                    (x + 293, 356 + offset),
                    (x + 357, 338 + offset),
                    (x + 436, 424 + offset),
                    (x + 436, 605),
                    (x, 605),
                ],
                fill=color,
            )
    for x, y, size in [(178, 426, 82), (630, 438, 65)]:
        d.ellipse((x - size - 6, y - size + 8, x + size - 6, y + size + 8), fill=ink)
        d.ellipse((x - size, y - size, x + size, y + size), fill="#8ce9dd", outline=ink, width=5)
        d.ellipse((x - 42, y - 46, x - 22, y - 32), fill="white")
        for eye in (x - 27, x + 26):
            d.ellipse((eye - 5, y - 15, eye + 5, y + 5), fill=ink)
        d.arc((x - 16, y - 2, x + 16, y + 21), 5, 175, fill=ink, width=4)
        for xx, yy, r in ((x + size - 6, y - size - 6, 15), (x + size + 18, y - size - 34, 8)):
            d.ellipse((xx - r, yy - r, xx + r, yy + r), fill="#b6fff4", outline=ink, width=3)
    font = ImageFont.truetype("YuGothM.ttc", 46)
    for x, words in [(347, "また明日"), (816, "冒険の始まり")]:
        bottom = 104 + len(words) * 46
        d.polygon(
            [(x - 33, bottom - 68), (x - 96, bottom - 14), (x - 32, bottom - 27)],
            fill="white",
            outline=ink,
            width=4,
        )
        d.rounded_rectangle((x - 63, 47, x + 63, bottom), 58, fill="white", outline=ink, width=4)
        for i, char in enumerate(words):
            d.text((x, 100 + i * 46), char, font=font, anchor="mm", fill=ink)
    return image


def edge_previews(app, output):
    assert app.platformName() == "offscreen"
    bounds = app.primaryScreen().availableGeometry()
    bg = QLabel()
    bg.setGeometry(bounds)
    bg.setStyleSheet("background:#16334a")
    bg.show()
    pet = Bubble()
    QCursor.setPos(bounds.center())
    pet.place_at(QPoint(bounds.right() + 1 - pet.SIZE, bounds.center().y() - 38))
    pet.show()
    QTest.qWait(150)
    assert pet.geometry() == pet.edge.tab

    def grab(stem):
        s = app.primaryScreen().grabWindow(0, bounds.right() - 179, bounds.center().y() - 55, 180, 110)
        assert s.save(str(output / (stem + ".png")))

    grab("edge-hidden")
    QCursor.setPos(pet.geometry().center())
    QTest.qWait(360)
    assert pet.width() == pet.SIZE
    grab("edge-open")
    pet.edge.detach()
    pet.close()
    bg.close()


def main():
    app = prepare()
    if app.platformName() != "offscreen":
        raise RuntimeError("Documentation examples require a virtual screen")
    output = Path("artifacts/gallery")
    output.mkdir(parents=True, exist_ok=True)
    edge_previews(app, output)
    pipeline = Pipeline()
    try:
        for name, im in (
            ("game", screen("en")),
            ("mixed", mixed_page()),
            ("article", article()),
            ("vertical", comic_page()),
        ):
            result = pipeline.run(im, "auto", "cpu", Event())
            im.save(output / f"{name}-before.png")
            p = Painter(im)
            p.add(result.pairs).save(output / f"{name}-after.png")
            print(name, len(p.painted), "painted", len(p.skipped), "hover", flush=True)
            if name == "vertical":
                assert {line.text for line, _ in p.painted} == {"また明日", "冒険の始まり"}
                print([(line.text, t) for line, t in p.painted])
                # Demonstrate a dictionary override without changing the user's files.
                example = output / "example-config"
                example.mkdir(exist_ok=True)
                (example / FIXED).write_text("また明日=明天见\n", encoding="utf-8")
                pipeline.words.root = example
                corrected = pipeline.run(im, "auto", "cpu", Event())
                assert any(z == "明天见" for _, z in corrected.pairs)
                Painter(im).add(corrected.pairs).save(output / "vertical-custom.png")
    finally:
        pipeline.close()
        app.quit()


if __name__ == "__main__":
    main()
