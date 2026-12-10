"""تحويل رد الشات بوت لصوت (عربي مصري + إنجليزي) للأفاتار.

الاستخدام:
    from tts import synthesize
    mp3_bytes = synthesize(answer_text)        # None لو فشل (والأفاتار بيكمل بحركة الشفايف من النص)

- بيشيل أرقام المصادر [1] والرموز والروابط قبل النطق.
- بيقسّم الرد لجمل، وكل جملة بتتنطق بصوت لغتها (عربي: ar-EG-ShakirNeural | إنجليزي: en-US-RogerNeural).
- أصوات رجالة بس. الأساسي edge-tts (بنجرّب أكتر من صوت وبنعيد المحاولة)، ولو معاك مفتاح Azure Speech
  (AZURE_SPEECH_KEY + AZURE_SPEECH_REGION) بيتستخدم الأول لأنه أضمن على سيرفرات النشر.
- لو كله فشل بنرجّع None، وسبب الفشل في tts.LAST_ERROR (والواجهة بتعرضه).
- لتغيير الأصوات: TTS_VOICE_AR و TTS_VOICE_EN و TTS_RATE (مثال: -5%).
"""
import asyncio
import io
import logging
import os
import re
import threading

log = logging.getLogger("zakera.tts")

# أصوات رجالة بس، بالترتيب (لو الأول مش شغال بنجرّب اللي بعده)
VOICES_AR = [os.getenv("TTS_VOICE_AR", "ar-EG-ShakirNeural")]                  # مصري فقط (الصوت الرجالي المصري الوحيد المتاح)
VOICES_EN = [v for v in [os.getenv("TTS_VOICE_EN", "en-US-ChristopherNeural"), "en-US-SteffanNeural", "en-US-RogerNeural", "en-US-BrianNeural"] if v]
RATE = os.getenv("TTS_RATE", "-14%")      # أبطأ شوية = صوت أكبر وأهدى
PITCH = os.getenv("TTS_PITCH", "-18Hz")   # أعمق شوية = صوت راجل كبير (جرّبي -4Hz لأخف و -16Hz لأتقل)
MAX_CHARS = int(os.getenv("TTS_MAX_CHARS", "900"))  # أطول نص بيتنطق (الباقي بيتقصّ عند آخر جملة)
# مزوّد Azure الرسمي (اختياري، أضمن على السيرفرات): نفس الأصوات. محتاج AZURE_SPEECH_KEY و AZURE_SPEECH_REGION
AZURE_KEY = os.getenv("AZURE_SPEECH_KEY", "")
AZURE_REGION = os.getenv("AZURE_SPEECH_REGION", "")
ALLOW_GTTS = os.getenv("TTS_ALLOW_GTTS", "0") == "1"   # صوت gTTS ست، فمقفول افتراضيًا
LAST_ERROR = ""   # آخر سبب فشل (بيظهر في الواجهة عشان نعرف المشكلة)

_AR = re.compile(r"[؀-ۿݐ-ݿ]")
_EN = re.compile(r"[A-Za-z]")


def clean_for_speech(text: str) -> str:
    """ينضّف الرد من اللي ميتنطقش: [1] [2][3] وروابط وماركداون وإيموجي."""
    t = text or ""
    t = re.sub(r"\[\s*\d+\s*\]", " ", t)                       # [1]
    t = re.sub(r"https?://\S+", " ", t)                         # روابط
    t = re.sub(r"[*_`#>|~]+", " ", t)                           # ماركداون
    t = re.sub(r"^\s*[-•]\s+", "", t, flags=re.M)               # بداية نقطة
    t = re.sub(r"^\s*(\d{1,2})[.)]\s+", "", t, flags=re.M)      # ترقيم الخطوات
    t = re.sub("[\U00010000-\U0010FFFF☀-➿️]", " ", t)  # إيموجي
    t = re.sub(r"[«»“”\"]", " ", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{2,}", "\n", t)
    return t.strip()


def _lang_of(s: str) -> str:
    return "ar" if len(_AR.findall(s)) >= len(_EN.findall(s)) else "en"


def split_segments(text: str, max_chars: int = MAX_CHARS):
    """[(lang, نص)] — جملة بجملة، وبندمج الجمل المتتالية بنفس اللغة."""
    text = clean_for_speech(text)
    if len(text) > max_chars:
        cut = text[:max_chars]
        m = max(cut.rfind(c) for c in ".!؟?\n")
        text = cut[: m + 1] if m > 200 else cut
    parts = [p.strip() for p in re.split(r"(?<=[.!؟?])\s+|\n+", text) if p.strip()]
    segs = []
    for p in parts:
        if not (_AR.search(p) or _EN.search(p)):
            continue  # جملة كلها أرقام/رموز
        lang = _lang_of(p)
        if segs and segs[-1][0] == lang:
            segs[-1] = (lang, segs[-1][1] + " " + p)
        else:
            segs.append((lang, p))
    return segs


async def _edge(text: str, voice: str, rate: str, pitch: str) -> bytes:
    import edge_tts
    buf = bytearray()

    async def go():
        async for chunk in edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).stream():
            if chunk["type"] == "audio":
                buf.extend(chunk["data"])

    await asyncio.wait_for(go(), timeout=45)   # لو السيرفر معلّق منستناش للأبد
    if not buf:
        raise RuntimeError("edge-tts رجّع صوت فاضي")
    return bytes(buf)


def _azure(text: str, voice: str, rate: str, pitch: str) -> bytes:
    import requests
    from xml.sax.saxutils import escape
    lang = voice.split("-")[0] + "-" + voice.split("-")[1]
    ssml = (f"<speak version='1.0' xml:lang='{lang}'><voice name='{voice}'>"
            f"<prosody rate='{rate}' pitch='{pitch}'>{escape(text)}</prosody></voice></speak>")
    r = requests.post(f"https://{AZURE_REGION}.tts.speech.microsoft.com/cognitiveservices/v1",
                      headers={"Ocp-Apim-Subscription-Key": AZURE_KEY, "Content-Type": "application/ssml+xml",
                               "X-Microsoft-OutputFormat": "audio-24khz-48kbitrate-mono-mp3",
                               "User-Agent": "zakera-avatar"},
                      data=ssml.encode("utf-8"), timeout=30)
    if r.status_code != 200 or not r.content:
        raise RuntimeError(f"Azure {r.status_code}: {r.text[:120]}")
    return r.content


def _gtts(text: str, lang: str) -> bytes:
    from gtts import gTTS
    out = io.BytesIO()
    gTTS(text=text, lang=lang).write_to_fp(out)
    return out.getvalue()


async def _one(lang: str, text: str, opts: dict) -> bytes:
    global LAST_ERROR
    voices = list(VOICES_AR if lang == "ar" else VOICES_EN)
    chosen = opts.get("voice_ar" if lang == "ar" else "voice_en")
    if chosen:
        voices = [chosen] + [v for v in voices if v != chosen]
    rate, pitch = opts.get("rate") or RATE, opts.get("pitch") or PITCH
    errs = []
    for voice in voices:
        if AZURE_KEY and AZURE_REGION:
            try:
                return await asyncio.to_thread(_azure, text, voice, rate, pitch)
            except Exception as e:  # noqa: BLE001
                errs.append(f"azure/{voice}: {e}")
        for attempt in range(2):
            try:
                return await _edge(text, voice, rate, pitch)
            except Exception as e:  # noqa: BLE001
                errs.append(f"edge/{voice}: {type(e).__name__}: {str(e)[:100]}")
                await asyncio.sleep(.4)
    if ALLOW_GTTS:
        try:
            return await asyncio.to_thread(_gtts, text, lang)
        except Exception as e:  # noqa: BLE001
            errs.append(f"gtts: {e}")
    LAST_ERROR = " | ".join(errs[-3:])
    log.error("فشل الصوت (%s): %s", lang, LAST_ERROR)
    raise RuntimeError(LAST_ERROR)


def _chunks(text: str, n: int = 220):
    """بنقطّع النص الطويل لقطع صغيرة (عند آخر مسافة) عشان تتولّد بسرعة وبالتوازي."""
    out = []
    while len(text) > n:
        k = max(text.rfind(" ", 0, n), text.rfind("،", 0, n))
        k = k if k > n // 2 else n
        out.append(text[:k].strip())
        text = text[k:].strip()
    if text:
        out.append(text)
    return out


async def synthesize_async(text: str, **opts):
    """opts اختيارية: voice_ar, voice_en, rate (مثال "-10%"), pitch (مثال "-10Hz")."""
    global LAST_ERROR
    segs = split_segments(text)
    if not segs:
        LAST_ERROR = "مفيش نص صالح للنطق بعد التنضيف"
        return None
    try:
        jobs = [(lang, c) for lang, seg in segs for c in _chunks(seg)]
        sem = asyncio.Semaphore(8)

        async def run_one(lang, c):
            async with sem:
                return await _one(lang, c, opts)

        parts = await asyncio.gather(*[run_one(l, c) for l, c in jobs])
    except Exception as e:  # noqa: BLE001
        log.error("فشل تحويل النص لصوت: %s", e)
        if not LAST_ERROR:
            LAST_ERROR = f"{type(e).__name__}: {str(e)[:150]}"
        return None
    return b"".join(parts)  # دمج ملفات mp3 ورا بعض بيشتغل في المتصفحات


def synthesize(text: str, **opts):
    """نسخة عادية (مش async) — آمنة داخل Streamlit لأنها بتشغّل حلقة asyncio في Thread لوحدها."""
    global LAST_ERROR
    LAST_ERROR = ""
    box = {}

    def run():
        try:
            box["r"] = asyncio.run(synthesize_async(text, **opts))
        except BaseException as e:  # noqa: BLE001
            box["e"] = f"{type(e).__name__}: {str(e)[:150]}"

    th = threading.Thread(target=run, daemon=True)
    th.start()
    th.join(timeout=120)
    if "r" not in box and not LAST_ERROR:
        LAST_ERROR = box.get("e") or "انتهت المهلة: مفيش رد من خدمة الصوت (النت/الفايروول؟)"
    return box.get("r")
