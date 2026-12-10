"""Screen capture and OCR for Zaino AI."""

import base64
import io


def capture():
    from PIL import ImageGrab

    return ImageGrab.grab()


def to_base64(image):
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


def ocr_text(image):
    """Read the text on a screenshot. Returns '' if OCR is not available."""
    try:
        import numpy as np
        from rapidocr_onnxruntime import RapidOCR
    except Exception:
        return ""

    try:
        engine = RapidOCR()
        result, _ = engine(np.array(image))
        if not result:
            return ""
        return "\n".join(line[1] for line in result).strip()
    except Exception:
        return ""
