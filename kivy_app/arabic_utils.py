"""
أدوات معالجة النصوص العربية لـ Kivy — تشكيل واتجاه RTL.
"""
import arabic_reshaper
from bidi.algorithm import get_display

ARABIC_FONT = "Candarab"  # خط Arabic Typesetting على ويندوز


def a(text):
    """إعادة تشكيل النص العربي ليعرض بشكل صحيح في Kivy."""
    if not text:
        return text
    try:
        reshaped = arabic_reshaper.reshape(text)
        return get_display(reshaped)
    except Exception:
        return text


from kivy.uix.label import Label as _Label
from kivy.uix.button import Button as _Button
from kivy.uix.textinput import TextInput as _TextInput


class ALabel(_Label):
    """Label يدعم العربية — يشكل النص ويطبق الخط تلقائياً."""

    def __init__(self, **kw):
        t = kw.get("text", "")
        if t:
            kw["text"] = a(t)
        kw.setdefault("font_name", ARABIC_FONT)
        super().__init__(**kw)


class AButton(_Button):
    """Button يدعم العربية."""

    def __init__(self, **kw):
        t = kw.get("text", "")
        if t:
            kw["text"] = a(t)
        kw.setdefault("font_name", ARABIC_FONT)
        super().__init__(**kw)


class AInput(_TextInput):
    """TextInput يدعم العربية."""

    def __init__(self, **kw):
        kw.setdefault("font_name", ARABIC_FONT)
        super().__init__(**kw)