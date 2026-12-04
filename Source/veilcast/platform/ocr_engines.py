"""Text recognition back-ends.

* :class:`WindowsOcrEngine` uses the OCR engine built into Windows 10/11
  (Windows.Media.Ocr). It is offline, needs no download, and recognises the
  languages whose OCR component is installed with Windows language packs.
* :class:`TesseractEngine` is used only for development and tests on Linux.
"""
from __future__ import annotations

import logging
import sys
from typing import List, Optional, Sequence

from ..core.geometry import Rect
from ..core.ocr_map import OcrLine, OcrWord, merge_tile_lines, tiles
from .base import CapturedImage

log = logging.getLogger(__name__)


def crop_bgra(img: CapturedImage, r: Rect) -> bytes:
    if r.left == 0 and r.top == 0 and r.width == img.width and r.height == img.height:
        return img.data
    stride = img.width * 4
    x0, x1 = r.left * 4, r.right * 4
    return b"".join(img.data[y * stride + x0: y * stride + x1] for y in range(r.top, r.bottom))


class OcrEngineBase:
    name = "none"
    max_dim = 4096

    def available(self) -> bool:
        return False

    def languages(self) -> List[str]:
        return []

    def status(self) -> str:
        return "unavailable"

    def recognize(self, img: CapturedImage) -> List[OcrLine]:
        lines_per_tile = []
        for t in tiles(img.width, img.height, self.max_dim):
            lines_per_tile.append((t, self._recognize_region(img, t)))
        return merge_tile_lines(lines_per_tile)

    def _recognize_region(self, img: CapturedImage, r: Rect) -> List[OcrLine]:
        return []


class WindowsOcrEngine(OcrEngineBase):
    name = "windows"

    def __init__(self, want_arabic: bool = True) -> None:
        self._engines: list = []
        self._langs: List[str] = []
        self._error = ""
        self.want_arabic = want_arabic
        self._ready = False
        self._mods = None

    def _setup(self) -> None:
        if self._ready:
            return
        self._ready = True
        try:
            from winrt.windows.globalization import Language
            from winrt.windows.graphics.imaging import BitmapAlphaMode, BitmapPixelFormat, SoftwareBitmap
            from winrt.windows.media.ocr import OcrEngine

            self._mods = (SoftwareBitmap, BitmapPixelFormat, BitmapAlphaMode)
            try:
                self.max_dim = int(OcrEngine.max_image_dimension) or 4096
            except Exception:
                self.max_dim = 2600
            available = [lang.language_tag for lang in OcrEngine.available_recognizer_languages]
            engines = []
            primary = OcrEngine.try_create_from_user_profile_languages()
            if primary is None:
                for tag in available:
                    if tag.lower().startswith("en"):
                        primary = OcrEngine.try_create_from_language(Language(tag))
                        break
            if primary is not None:
                engines.append(primary)
            primary_tag = primary.recognizer_language.language_tag if primary is not None else ""
            if self.want_arabic and not primary_tag.lower().startswith("ar"):
                for tag in available:
                    if tag.lower().startswith("ar"):
                        eng = OcrEngine.try_create_from_language(Language(tag))
                        if eng is not None:
                            engines.append(eng)
                        break
            self._engines = engines
            self._langs = [e.recognizer_language.language_tag for e in engines]
            self._available_tags = available
            if not engines:
                self._error = "no-language"
        except Exception as exc:  # winrt missing or OCR disabled by policy
            self._error = f"{type(exc).__name__}: {exc}"
            log.warning("Windows OCR unavailable: %s", self._error)

    def available(self) -> bool:
        self._setup()
        return bool(self._engines)

    def languages(self) -> List[str]:
        self._setup()
        return list(self._langs)

    def installed_languages(self) -> List[str]:
        self._setup()
        return list(getattr(self, "_available_tags", []))

    def status(self) -> str:
        self._setup()
        if self._engines:
            return "ready"
        return self._error or "unavailable"

    def _recognize_region(self, img: CapturedImage, r: Rect) -> List[OcrLine]:
        SoftwareBitmap, BitmapPixelFormat, BitmapAlphaMode = self._mods
        data = crop_bgra(img, r)
        bmp = SoftwareBitmap.create_copy_from_buffer(
            data, BitmapPixelFormat.BGRA8, r.width, r.height, BitmapAlphaMode.IGNORE
        )
        out: List[OcrLine] = []
        for eng in self._engines:
            result = eng.recognize_async(bmp).get()
            for line in result.lines:
                words = []
                for w in line.words:
                    br = w.bounding_rect
                    words.append(OcrWord(w.text, Rect.from_xywh(int(br.x), int(br.y), int(br.width + 0.5), int(br.height + 0.5))))
                if words:
                    out.append(OcrLine(words))
        return out


class TesseractEngine(OcrEngineBase):
    """Development/test engine (Linux). Requires the tesseract binary and pytesseract."""

    name = "tesseract"
    max_dim = 4096

    def __init__(self, lang: str = "eng+ara") -> None:
        self.lang = lang
        try:
            import pytesseract  # noqa: F401
            from PIL import Image  # noqa: F401

            self._ok = True
        except ImportError:
            self._ok = False

    def available(self) -> bool:
        return self._ok

    def languages(self) -> List[str]:
        return self.lang.split("+")

    def status(self) -> str:
        return "ready" if self._ok else "unavailable"

    def _recognize_region(self, img: CapturedImage, r: Rect) -> List[OcrLine]:
        import pytesseract
        from PIL import Image

        pil = Image.frombytes("RGB", (r.width, r.height), crop_bgra(img, r), "raw", "BGRX")
        data = pytesseract.image_to_data(pil, lang=self.lang, output_type=pytesseract.Output.DICT)
        groups = {}
        for i, txt in enumerate(data["text"]):
            txt = (txt or "").strip()
            if not txt:
                continue
            key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
            groups.setdefault(key, []).append(
                OcrWord(txt, Rect.from_xywh(data["left"][i], data["top"][i], data["width"][i], data["height"][i]))
            )
        return [OcrLine(sorted(ws, key=lambda w: w.rect.left)) for ws in groups.values()]


def default_engine(want_arabic: bool = True) -> OcrEngineBase:
    if sys.platform == "win32":
        return WindowsOcrEngine(want_arabic)
    eng = TesseractEngine()
    return eng if eng.available() else OcrEngineBase()
