"""Measure the bundled detector at several sizes on CPU or DirectML."""

import json
import sys
from pathlib import Path
from statistics import median
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image, ImageDraw, ImageFont

from paopao.vision import boxes_from_prob
from tests.benchmark import article
from tests.scenes import STRINGS, mixed_page, screen


def dense():
    im = Image.new("RGB", (1920, 1080), "#fafbfc")
    d = ImageDraw.Draw(im)
    labels = []
    for ci, size in enumerate((14, 16, 18, 22, 28)):
        f = ImageFont.truetype("segoeui.ttf", size)
        for gi, extra in enumerate((1, 4, 8, 14)):
            for idx, s in enumerate(
                ("Open Settings", "Save Changes", "Network Options", "Show Details", "Close Window")
            ):
                lt = (48 + ci * 366, 55 + gi * 245 + idx * (size + extra))
                d.text(lt, s, font=f, fill="#0b1529")
                labels.append((d.textbbox(lt, s, font=f), size, extra, s))
    return im, labels


def run():
    dml = "--dml" in sys.argv
    index = int(sys.argv[-1]) if dml else 0
    provider = (
        [("DmlExecutionProvider", {"device_id": index}), "CPUExecutionProvider"]
        if dml
        else ["CPUExecutionProvider"]
    )
    print(ort.__version__, ort.get_available_providers(), provider, flush=True)
    src = [*(screen(lang) for lang in STRINGS), article(), mixed_page(), dense()[0]]
    images = [cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR) for image in src]
    results = []
    for version, path in [
        ("v5", ROOT / "models/det.onnx"),
    ]:
        if not path.exists():
            continue
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 4
        opts.inter_op_num_threads = 1
        opts.log_severity_level = 3
        opts.enable_mem_pattern = False
        opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
        start = perf_counter()
        ses = ort.InferenceSession(str(path), opts, providers=provider)
        assert not dml or ses.get_providers()[0] == "DmlExecutionProvider"
        init = perf_counter() - start
        for size in [960, 1536] if dml else [768, 960, 1152, 1280, 1536]:
            timings = []
            counts = []
            for im in images:
                t = perf_counter()
                h, w = im.shape[:2]
                shape = (size, round(size * h / w / 32) * 32)
                tensor = cv2.resize(im, shape).astype(np.float32) * (1 / 255)
                tensor -= np.array([0.485, 0.456, 0.406], np.float32)
                tensor /= np.array([0.229, 0.224, 0.225], np.float32)
                pred = ses.run(None, {ses.get_inputs()[0].name: tensor.transpose(2, 0, 1)[None]})[0]
                boxes = boxes_from_prob(pred[0, 0], w, h)
                timings.append(round(1000 * (perf_counter() - t), 1))
                counts.append(len(boxes))
            row = {
                "engine": version,
                "ort": ort.__version__,
                "name": ses.get_providers()[0],
                "device": index,
                "side": size,
                "counts": counts,
                "init_ms": round(init * 1000, 1),
                "first_ms": timings[0],
                "menu_ms": median(timings[1:4]),
                "all_ms": timings,
            }
            print(row, flush=True)
            results.append(row)
            (ROOT / "artifacts" / ("det-" + (f"dml{index}" if dml else "cpu") + ".json")).write_text(
                json.dumps(results, indent=2)
            )
        del ses


if __name__ == "__main__":
    run()
