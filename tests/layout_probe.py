"""Can a later line erase a previous translation? Compare pixels in isolated and full images."""

import json
from pathlib import Path
from threading import Event

import numpy as np

from paopao.layout import allocate, intersection
from paopao.render import Painter
from paopao.vision import Vision
from tests.detectors import dense


def assess(im, pairs):
    obj = Painter(im)
    out = np.asarray(obj.add(pairs))
    affected = 0
    for ln, z in obj.painted:
        l, t, r, b = ln.box
        single = np.asarray(Painter(im).add([(ln, z)]).crop(ln.box))
        affected += int(np.any((single[:, :, 0] < 100) & (out[t:b, l:r, 0] > 170)))
    overlap = sum(
        min(intersection(ln.box, other.box)) > 0
        for i, (ln, _) in enumerate(pairs)
        for other, _ in pairs[:i]
    )
    return obj.image, {
        "boxes": len(pairs),
        "overlaps": overlap,
        "overwritten": affected,
        "painted": len(obj.painted),
    }


def main():
    im, labels = dense()
    lines = Vision().read(im, "auto", Event())

    def collect(regions):
        pairs = []
        for x in regions:
            l, t, r, b = x.box
            hits = [
                i
                for i, ((a, c, d, e), *_) in enumerate(labels)
                if l <= (a + d) / 2 < r and t <= (c + e) / 2 < b
            ]
            if len(hits) == 1:
                pairs.append(
                    (x, ["打开设置", "保存更改", "网络选项", "显示详情", "关闭窗口"][hits[0] % 5])
                )
        return pairs

    a, raw = assess(im, collect(lines))
    b, fixed = assess(im, collect(allocate(lines)))
    root = Path("artifacts")
    root.mkdir(exist_ok=True)
    a.crop((0, 0, 1080, 460)).save(root / "layout-raw.png")
    b.crop((0, 0, 1080, 460)).save(root / "layout-fixed.png")
    summary = {
        "source": 100,
        "detected": len(lines),
        "without_allocation": raw,
        "with_allocation": fixed,
    }
    print(summary)
    (root / "layout-probe.json").write_text(json.dumps(summary, indent=2))
    assert fixed == {"boxes": 100, "overlaps": 0, "overwritten": 0, "painted": 100}


if __name__ == "__main__":
    main()
