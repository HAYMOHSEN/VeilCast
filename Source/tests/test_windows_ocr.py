import sys
import pytest


@pytest.mark.skipif(sys.platform != "win32", reason="Windows OCR integration")
def test_windows_ocr_recognizes_sample_email():
    from PySide6.QtGui import QColor, QFont, QImage, QPainter
    from PySide6.QtWidgets import QApplication
    from veilcast.platform.base import CapturedImage
    from veilcast.platform.ocr_engines import WindowsOcrEngine
    from concurrent.futures import ThreadPoolExecutor

    app = QApplication.instance() or QApplication([])
    image = QImage(800, 100, QImage.Format_RGB32)
    image.fill(QColor("white"))
    painter = QPainter(image)
    painter.setFont(QFont("Arial", 28))
    painter.drawText(20, 65, "contact@example.com")
    painter.end()
    sample = CapturedImage(bytes(image.bits()), image.width(), image.height(), 0, 0)

    def recognize():
        engine = WindowsOcrEngine()
        if not engine.available():
            pytest.skip("No installed Windows OCR engine")
        return " ".join(w.text for line in engine.recognize(sample) for w in line.words)

    with ThreadPoolExecutor(max_workers=1) as worker:
        assert "contact@example.com" in worker.submit(recognize).result().replace(" ", "").lower()
