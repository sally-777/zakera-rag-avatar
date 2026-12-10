"""عرض أفاتار «الأسطى» داخل Streamlit.

    from avatar_component import render_avatar
    render_avatar(audio_bytes=mp3, text=answer)     # بيتكلم بالصوت ده
    render_avatar()                                  # واقف (من غير كلام)

الأشكال (style): "video" (فيديوهات الأسطى الحقيقية، الافتراضي) | "photo" (صورة ناطقة) | "cartoon" (رسم)
"""
import base64
import json
from functools import lru_cache
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

_DIR = Path(__file__).parent / "avatar"
DEFAULT_STYLE = "video"
_PAGES = {"video": "avatar_video.html", "photo": "avatar_photo.html", "cartoon": "avatar.html"}
_HEIGHT = {"video": 480, "photo": 600, "cartoon": 560}


@lru_cache(maxsize=1)
def _videos() -> dict:
    """بنحوّل الفيديوهات لـ data URI مرة واحدة (حجمهم صغير، حوالي 800KB كلهم)."""
    def uri(name):
        return "data:video/mp4;base64," + base64.b64encode((_DIR / "video" / name).read_bytes()).decode()
    return {"idle": uri("idle.mp4"), "talk": [uri("talk1.mp4"), uri("talk2.mp4")]}


def render_avatar(audio_bytes: bytes | None = None, text: str = "", height: int | None = None, style: str | None = None):
    style = style or DEFAULT_STYLE
    page = _DIR / _PAGES.get(style, "avatar_video.html")
    if not page.exists() or (style == "video" and not (_DIR / "video" / "idle.mp4").exists()):
        style, page = "photo", _DIR / "avatar_photo.html"
    cfg = {}
    if audio_bytes:
        cfg.update(audio_b64=base64.b64encode(audio_bytes).decode(), mime="audio/mpeg", text=text)
    elif text:
        cfg["text"] = text  # مفيش صوت مسجّل: بيحاول نطق المتصفح (صوت راجل بس)، وإلا بيتحرك من غير صوت
    if style == "video":
        cfg["videos"] = _videos()
    html = page.read_text(encoding="utf-8").replace("/*__CONFIG__*/ null", json.dumps(cfg) if cfg else "null", 1)
    h = height or _HEIGHT.get(style, 560)
    if hasattr(st, "iframe"):   # Streamlit الجديدة (components.html اتلغت)
        st.iframe(html, height=h, width="stretch")
    else:                       # نسخ أقدم
        components.html(html, height=h, scrolling=False)
