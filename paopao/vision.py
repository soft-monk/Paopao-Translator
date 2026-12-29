"""PP-OCRv5 Mobile, BGR input. All weights and character sets are local."""

from __future__ import annotations

import hashlib
import math
import re
from collections import OrderedDict
from threading import Event

import cv2
import numpy as np
import onnxruntime as ort
import yaml

from .core import MODELS, Line, check
from .layout import intersection
from .terms import normalize_ocr

ort.disable_telemetry_events()

CYR = re.compile("[\u0400-\u052f]")
KOR = re.compile("[가-힣ㄱ-ㆎ]")
KANA = re.compile("[ぁ-ゖァ-ヺｦ-ﾟ]")
HAN = re.compile("[\u3400-\u9fff]")
ENG = re.compile("[a-zA-Z]")
EAST = re.compile("[ぁ-ヿ\u3400-\u9fff가-힣]")
SCRIPT = {"ko": KOR, "ru": CYR, "ja": KANA, "en": ENG}
_SUSPECT_LATIN = re.compile("[a-z][A-Z0-9][a-zA-Z]|[A-Z][a-z][A-Z]{2}|[a-z][A-Z]{2,}|[^\x00-\x7f]")
_JAPANESE_LABEL = re.compile(
    r"装備|所持数|設定|接続|再読込|読込|選択|終了|開始|続行|有効|無効|言語|確認|戻[るす]?|"
    r"操作説明|変更|削除|閉[じ鎖]|決定|一時停止|体験版|一覧|表示中|進行中|日本語|詳細|戦闘|攻撃|"
    r"使用中止|電源|再起動|登録|検索|拡大|縮小|閲覧|保存先|通信中"
)
_SHARED_LABELS = {"防御力", "攻撃力", "体力", "使用", "保存", "取消", "選択", "確認", "回復"}


def guess(text: str):
    if KOR.search(text):
        return "ko"
    if CYR.search(text):
        return "ru"
    if KANA.search(text):
        return "ja"
    if HAN.search(text):
        return "zh"
    return "en" if ENG.search(text) else ""


def region_language(text, box, japanese_boxes):
    script = guess(text)
    if script != "zh":
        return script
    # A single Japanese caption must never force all Chinese text on the
    # screen through the Japanese translator. Only consider nearby evidence
    # for short, ambiguous interface labels.
    label = "".join(HAN.findall(text))
    if _JAPANESE_LABEL.fullmatch(label):
        return "ja"
    if label in _SHARED_LABELS:
        l, t, r, b = box
        for x, y, u, v in japanese_boxes:
            h = max(b - t, v - y)
            if max(x - r, l - u) <= 4 * h and max(y - b, t - v) <= 5 * h:
                return "ja"
    return "zh"


def small_hints(bgr):
    """Find short horizontal runs of strokes that a reduced detector may miss."""
    if min(bgr.shape[:2]) < 7:
        return []
    gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
    diff = cv2.absdiff(gray[:, :-1], gray[:, 1:])
    _, mask = cv2.threshold(diff, 38, 255, cv2.THRESH_BINARY)
    grouped = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_RECT, (9, 3)))
    found = []
    for c in cv2.findContours(grouped, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
        x, y, w, h = cv2.boundingRect(c)
        if 7 <= h <= 25 and w >= max(17, h * 1.8) and cv2.contourArea(c) > w * h * 0.3:
            found.append((x, y, x + w, y + h))
    return found


def _poly_score(prob, contour):
    x, y, w, h = cv2.boundingRect(contour)
    mask = np.zeros((h, w), np.uint8)
    cv2.fillPoly(mask, [contour - (x, y)], 1)
    return cv2.mean(prob[y : y + h, x : x + w], mask)[0]


def boxes_from_prob(prob, width, height):
    contours = cv2.findContours((prob > 0.29).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[
        0
    ]
    ry, rx = height / prob.shape[0], width / prob.shape[1]
    boxes = []
    for c in sorted(contours, key=cv2.contourArea, reverse=True)[:1200]:
        if len(c) < 3:
            continue
        center, (a, b), angle = cv2.minAreaRect(c)
        if min(a, b) < 2.5 or max(a, b) < 5 or _poly_score(prob, c) < 0.52:
            continue
        # Offset a rectangular text kernel by 1.55 * area/perimeter on each side.
        expand = 1.55 * a * b / (a + b)
        p = cv2.boxPoints((center, (a + expand, b + expand), angle))
        x1, y1 = np.floor(p.min(axis=0) * (rx, ry)).astype(int)
        x2, y2 = np.ceil(p.max(axis=0) * (rx, ry)).astype(int)
        box = (max(0, int(x1)), max(0, int(y1)), min(width, int(x2)), min(height, int(y2)))
        if min(box[2] - box[0], box[3] - box[1]) >= 7:
            boxes.append(box)
    return sorted(boxes, key=lambda box: (box[1], box[0]))


def choose(candidates, preferred=""):
    """Compare CTC results, avoiding spurious Latin guesses on non-Latin screens."""

    def score(item):
        lang, (s, conf) = item
        if not s:
            return -1.0
        script = guess(s)
        bonus = 0.0
        if lang in ("ru", "ko") and script == lang:
            bonus = 0.038 if len(SCRIPT[lang].findall(s)) >= 2 else 0.005
            if (
                lang == "ru"
                and conf > 0.86
                and len(CYR.findall(s)) >= 3
                and _SUSPECT_LATIN.search(candidates.get("ja", ("", 0))[0])
            ):
                bonus += 0.092
        elif lang == "ja" and script in ("zh", "ja"):
            bonus = 0.045
        elif lang == "en" and script == "en":
            bonus = 0.018
        if preferred and preferred == script:
            bonus += 0.03
        if not script:
            bonus -= 0.055
        return conf + bonus

    _, (text, confidence) = max(candidates.items(), key=score)
    return text, confidence


class Vision:
    def __init__(self):
        self.sessions = {}
        self.charsets = {}
        self.mode = "cpu"
        self.detector = "cpu"
        self.acceleration_failed = False
        self.crops = OrderedDict()
        self.stats = {}

    def set_mode(self, mode):
        if self.mode != mode:
            self.sessions.pop("det", None)
            self.mode = mode
            self.detector = "cpu"
            self.acceleration_failed = False

    def _gpu(self):
        if self.mode != "gpu" or self.acceleration_failed:
            return None
        try:
            for device in ort.get_ep_devices():
                if device.ep_name == "DmlExecutionProvider" and device.device.vendor_id == 0x10DE:
                    return int(device.device.metadata["DxgiAdapterNumber"])
        except (AttributeError, KeyError, TypeError, ValueError, RuntimeError):
            pass
        return None

    def session(self, name):
        if name not in self.sessions:
            opts = ort.SessionOptions()
            opts.intra_op_num_threads = 4
            opts.inter_op_num_threads = 1
            opts.log_severity_level = 3
            opts.enable_mem_pattern = False
            opts.enable_cpu_mem_arena = True
            opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
            opts.add_session_config_entry("session.inter_op.allow_spinning", "0")
            gpu = self._gpu() if name == "det" else None
            ses = None
            path = str(MODELS / f"{name}.onnx")
            if gpu is not None:
                opts.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
                try:
                    ses = ort.InferenceSession(
                        path,
                        opts,
                        providers=[
                            ("DmlExecutionProvider", {"device_id": gpu}),
                            "CPUExecutionProvider",
                        ],
                    )
                    if ses.get_providers()[0] == "DmlExecutionProvider":
                        self.detector = "gpu"
                except Exception:  # noqa: BLE001 - DirectML's native initialization errors vary by driver
                    self.acceleration_failed = True
            if ses is None:
                ses = ort.InferenceSession(path, opts, providers=["CPUExecutionProvider"])
            if name != "det":
                data = (MODELS / f"{name}.yml").read_text("utf-8")
                dic = yaml.load(data, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
                chars = [""] + [str(s) for s in dic["PostProcess"]["character_dict"]] + [" "]
                if len(chars) != ses.get_outputs()[0].shape[-1]:
                    raise ValueError(f"{name} 识别字典与模型不匹配")
                self.charsets[name] = chars
            self.sessions[name] = ses
        return self.sessions[name]

    def detect(self, image, limit=960, *, boost=False):
        h, w = image.shape[:2]
        scale = min(
            limit / max(w, h), 2.5 if boost else 1.7, max(1.0, (880 if boost else 320) / min(h, w))
        )
        shape = tuple(max(32, round(side * scale / 32) * 32) for side in (w, h))
        x = cv2.resize(image, shape).astype(np.float32)
        x *= 1 / 255
        x -= np.array([0.485, 0.456, 0.406], dtype=np.float32)
        x /= np.array([0.229, 0.224, 0.225], dtype=np.float32)
        s = self.session("det")
        inp = np.ascontiguousarray(x.transpose(2, 0, 1)[None])
        try:
            pred = s.run(None, {s.get_inputs()[0].name: inp})[0]
        except Exception:
            if self.detector != "gpu":
                raise
            self.detector = "cpu"
            self.acceleration_failed = True
            self.sessions.pop("det", None)
            s = self.session("det")
            pred = s.run(None, {s.get_inputs()[0].name: inp})[0]
        return boxes_from_prob(pred[0, 0], w, h)

    def recognize(self, images, lang, cancel):
        out = []
        missing = {}
        for image in images:
            key = (lang, image.shape, hashlib.sha256(image.tobytes()).digest()[:16])
            out.append(key)
            if key not in self.crops:
                missing[key] = image
            else:
                self.crops.move_to_end(key)
        if missing:
            self.crops.update(zip(missing, self._recognize(list(missing.values()), lang, cancel)))
        self.stats["reads"] = self.stats.get("reads", 0) + len(missing)
        self.stats["reused"] = self.stats.get("reused", 0) + len(images) - len(missing)
        decoded = [self.crops[k] for k in out]
        while len(self.crops) > 1024:
            self.crops.popitem(last=False)
        return decoded

    def _recognize(self, images, lang, cancel):
        s = self.session(lang)
        chars = self.charsets[lang]
        widths = [min(1920, math.ceil(48 * img.shape[1] / img.shape[0])) for img in images]
        order = sorted(range(len(images)), key=widths.__getitem__)
        out = [None] * len(images)
        for i in range(0, len(order), 6):
            check(cancel)
            indices = order[i : i + 6]
            maxw = max(160, math.ceil(widths[indices[-1]] / 16) * 16)
            batch = np.zeros((len(indices), 3, 48, maxw), dtype=np.float32)
            for k, index in enumerate(indices):
                w = widths[index]
                x = cv2.resize(images[index], (w, 48)).astype(np.float32)
                batch[k, :, :, :w] = (x / 127.5 - 1).transpose(2, 0, 1)
            result = s.run(None, {s.get_inputs()[0].name: batch})[0]
            for index, pred in zip(indices, result):
                ids = pred.argmax(axis=1)
                take = (ids != 0) & np.r_[True, ids[1:] != ids[:-1]]
                text = normalize_ocr("".join(chars[j] for j in ids[take]).strip())
                confidence = float(pred[np.flatnonzero(take), ids[take]].mean()) if take.any() else 0
                out[index] = (text, confidence)
        return out

    def _locate(self, bgr, cancel, local=False):
        h, w = bgr.shape[:2]
        hints = small_hints(bgr)
        detail = len(hints) >= 7 or max(h, w) > 2400
        limit = 1536 if detail else 960
        if local and not hints:
            limit = min(max(w, h), limit)
        boxes = self.detect(bgr, limit)
        check(cancel)
        if not boxes and not hints and max(h, w) > 960 and bgr.std() > 2:
            boxes = self.detect(bgr, 1536)
        # Retry isolated strokes at their original coordinates. Never add a
        # guessed label on stroke density alone; require a detector hit.
        count = 0
        for hint in sorted(hints, key=lambda b: b[0] - b[2])[:160]:
            x, y, r, b = hint
            if any(min(intersection(hint, box)) > 0 for box in boxes):
                continue
            if count >= 6:
                break
            check(cancel)
            left, top = max(0, x - 80), max(0, y - 24)
            crop = bgr[top : b + 24, left : r + 80]
            count += 1
            for u, v, p, q in self.detect(crop, 1152, boost=True):
                rect = (left + u, top + v, left + p, top + q)
                if min(intersection(hint, rect)) <= 0:
                    continue
                if any(min(intersection(rect, old)) > 2 for old in boxes):
                    continue
                boxes.append(rect)
                self.stats["recovered"] = self.stats.get("recovered", 0) + 1
        self.stats["rechecks"] = self.stats.get("rechecks", 0) + count
        self.stats["boxes"] = self.stats.get("boxes", 0) + len(boxes)
        return sorted(boxes, key=lambda b: (b[1], b[0]))

    def read(self, rgb, lang: str, cancel: Event, *, local=False, focus=None, english=None):
        check(cancel)
        bgr = cv2.cvtColor(np.asarray(rgb), cv2.COLOR_RGB2BGR)
        boxes = self._locate(bgr, cancel, local)
        if focus:
            boxes = [box for box in boxes if any(min(intersection(box, m)) > 0 for m in focus)]
        if not boxes:
            return []
        crops, vertical = [], []
        for left, top, right, bottom in boxes:
            crop = bgr[top:bottom, left:right]
            tall = bottom - top > 1.65 * (right - left)
            vertical.append(tall)
            if tall:
                crop = cv2.rotate(crop, cv2.ROTATE_90_COUNTERCLOCKWISE)
            crops.append(crop)
        first = lang if lang != "auto" else "ja"
        options = [{first: result} for result in self.recognize(crops, first, cancel)]
        if lang == "auto":
            # The general dictionary includes English, Japanese and Chinese.
            # Compare specialist alphabets on ambiguous crops and low scores.
            for specialist in ("ko", "ru", "en"):
                indices = []
                for i, opt in enumerate(options):
                    s, quality = opt["ja"]
                    if quality >= 0.90 and (
                        KANA.search(s) or _JAPANESE_LABEL.fullmatch("".join(HAN.findall(s)))
                    ):
                        continue
                    possible_ru = (
                        specialist == "ru"
                        and guess(s) == "en"
                        and (quality < 0.984 or _SUSPECT_LATIN.search(s))
                        and not (english and quality >= 0.94 and re.sub(r"\d+", "#", s) in english)
                    )
                    if quality >= 0.94 and not possible_ru:
                        continue
                    if specialist == "en" and any(
                        guess(t) == l and conf > 0.94
                        for l, (t, conf) in opt.items()
                        if l in ("ko", "ru")
                    ):
                        continue
                    indices.append(i)
                if not indices:
                    continue
                recognized = self.recognize([crops[i] for i in indices], specialist, cancel)
                for i, res in zip(indices, recognized):
                    options[i][specialist] = res
                # A Cyrillic label can look exactly like Latin text. On a page
                # with clear primary-script evidence, compare the remaining
                # labels with the same specialist before choosing.
                if specialist in ("ru", "ko"):
                    hits = sum(guess(s) == specialist and c > 0.88 for s, c in recognized)
                    if hits >= 2:
                        todo = [i for i, o in enumerate(options) if specialist not in o]
                        if todo:
                            extra = self.recognize([crops[i] for i in todo], specialist, cancel)
                            for i, res in zip(todo, extra):
                                options[i][specialist] = res
        read = [choose(opt) for opt in options]
        uncertain = [i for i, (text, score) in enumerate(read) if not text or score < 0.79][:24]
        if uncertain:
            enhanced = []
            for i in uncertain:
                gray = cv2.cvtColor(crops[i], cv2.COLOR_BGR2GRAY)
                gray = cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX)
                if np.median(gray) < 100:
                    gray = 255 - gray
                resized = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
                enhanced.append(cv2.cvtColor(resized, cv2.COLOR_GRAY2BGR))
            for i, (text, score) in zip(uncertain, self.recognize(enhanced, first, cancel)):
                if text and score > read[i][1] + 0.04:
                    read[i] = text, score
            self.stats["enhanced"] = self.stats.get("enhanced", 0) + len(uncertain)
        japanese_boxes = [box for box, (t, conf) in zip(boxes, read) if KANA.search(t) and conf >= 0.7]
        lines = []
        for box, (text, conf), is_vertical in zip(boxes, read, vertical):
            script = region_language(text, box, japanese_boxes)
            if script == "zh" and lang == "ja":
                script = "ja"
            if conf >= 0.53 and text:
                lines.append(Line(box, text, script, conf, is_vertical))
            else:
                self.stats["unreadable"] = self.stats.get("unreadable", 0) + 1
        return lines
