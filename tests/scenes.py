"""Original, deterministic test screens. No personal screenshots needed."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

STRINGS = {
    "en": (
        "Equipment",
        "Moonstone",
        "Defense +12",
        "Quantity: 25",
        "Equip",
        "Discard",
        "Open the gate before sunset.",
    ),
    "ja": (
        "装備",
        "月の石",
        "防御力 +12",
        "所持数 25",
        "装備する",
        "捨てる",
        "この扉を開くには鍵が必要です。",
    ),
    "ko": ("장비", "달의 돌", "방어력 +12", "수량 25", "장착", "버리기", "이 아이템을 버리시겠습니까?"),
    "ru": (
        "Снаряжение",
        "Лунный камень",
        "Защита +12",
        "Количество: 25",
        "Надеть",
        "Выбросить",
        "Для открытия двери нужен ключ.",
    ),
}
FONTS = {"en": "segoeui.ttf", "ja": "YuGothM.ttc", "ko": "malgun.ttf", "ru": "segoeui.ttf"}


def mixed_page():
    """An article, a Japanese sidebar and Chinese text sharing one screen."""
    im = Image.new("RGB", (1600, 950), "#f4f7fb")
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle((64, 48, 1536, 896), 22, fill="white")
    draw.line((804, 104, 804, 833), fill="#dce2ec", width=2)
    for i, (s, font) in enumerate(
        (
            ("Network settings", "segoeuib.ttf"),
            ("HTTP Request Timeout", "segoeui.ttf"),
            ("TCP/IP Protocol Settings", "segoeui.ttf"),
            ("DNA replication", "segoeui.ttf"),
            ("SAVE", "segoeuib.ttf"),
            ("DNA   HTTP   TCP", "segoeui.ttf"),
            ("128 GB", "segoeui.ttf"),
            ("日本語の設定", "YuGothM.ttc"),
            ("このサイトでは HTTP と TCP を使用します。", "YuGothM.ttc"),
            ("設定を保存してください。", "YuGothM.ttc"),
            ("这是中文说明，保持原样。", "msyh.ttc"),
            ("当前连接使用 TCP", "msyh.ttc"),
            ("https://example.org", "segoeui.ttf"),
            ("Ctrl + Shift + S", "segoeui.ttf"),
        )
    ):
        x, y = (116 if i < 7 else 855), 97 + 108 * (i % 7)
        size = 39 if i % 7 == 0 else 30
        draw.text((x, y), s, font=ImageFont.truetype(font, size), fill="#193553")
    return im


def screen(lang="en", short=False):
    im = Image.new("RGB", (1920, 1080))
    d = ImageDraw.Draw(im)
    for y in range(1080):
        blue = 85 - int(60 * y / 1080)
        d.line((0, y, 1919, y), (blue // 4, int(blue * 0.69), blue))
    for j in range(3):
        points = [(i, 540 + 80 * j - (i * (113 + j * 75) % 297)) for i in range(0, 2300, 250)]
        d.polygon([*points, (1920, 1080), (0, 1080)], fill=(18 - j * 4, 48 - j * 9, 71 - j * 11))
    d.ellipse((250, 108, 410, 268), fill="#e1ddb9")
    d.ellipse((282, 86, 442, 246), fill="#133751")
    for x in range(30):
        d.ellipse(
            (x * 197 % 1920, x * 127 % 295, x * 197 % 1920 + 3, x * 127 % 295 + 3), fill="#749699"
        )
    words = STRINGS[lang]

    def label(i, x, y, size, anchor="lm", color="#f6e5c2"):
        d.text((x, y), words[i], font=ImageFont.truetype(FONTS[lang], size), anchor=anchor, fill=color)

    if not short:
        d.rounded_rectangle((884, 95, 1768, 774), radius=20, fill="#151f32", outline="#d5b57c", width=3)
        label(0, 950, 169, 42)
        d.line((950, 232, 1700, 232), fill="#5b5956", width=2)
        d.rounded_rectangle(
            (951, 290, 1201, 540), radius=12, fill="#222f49", outline="#42516a", width=2
        )
        diamond(d, 1076, 415)
        for i in range(1, 4):
            label(
                i,
                1264,
                321 + (i - 1) * 82,
                36 if i == 1 else 31,
                color="#a1ede1" if i == 2 else "#fff2d9",
            )
        for i, x in enumerate((1124, 1528)):
            d.rounded_rectangle(
                (x - 173, 613, x + 173, 712), radius=10, fill="#274159", outline="#998767", width=2
            )
            label(i + 4, x, 659, 34, "mm")
    d.rounded_rectangle((240, 855, 1680, 1005), radius=24, fill="#121c29", outline="#818984", width=2)
    label(6, 960, 926, 40, "mm", color="#f7f9f8")
    return im


def diamond(d, x, y):
    a = (x, y - 101)
    b = (x + 69, y - 25)
    c = (x, y + 101)
    e = (x - 69, y - 25)
    m = (x - 12, y - 5)
    for vertices, color in [
        ([a, b, m], "#befdf6"),
        ([a, m, e], "#57c3d4"),
        ([b, c, m], "#398fb9"),
        ([c, e, m], "#28669d"),
    ]:
        d.polygon(vertices, fill=color)
    d.line([a, b, c, e, a], fill="#daf6fb", width=2)


if __name__ == "__main__":
    from threading import Event
    from time import perf_counter

    from paopao.vision import Vision

    v = Vision()
    Path("artifacts").mkdir(exist_ok=True)
    for lang in STRINGS:
        img = screen(lang)
        img.save("artifacts/" + lang + ".png")
        for source in ("auto", lang):
            start = perf_counter()
            lines = v.read(img, source, Event())
            print(
                source,
                lang,
                round(perf_counter() - start, 3),
                [(x.text, round(x.confidence, 2), x.lang) for x in lines],
            )
