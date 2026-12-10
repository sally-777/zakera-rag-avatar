# أفاتار «الأسطى» لذاكرة مصر / Avatar integration guide

صنايعي مصري متحرك بينطق ردود الشات بوت بالعربي المصري والإنجليزي، وشفايفه بتتحرك مع الصوت.

## الملفات
| ملف | وظيفته |
|---|---|
| `avatar/avatar_video.html` + `avatar/video/*.mp4` | **الأفاتار الأساسي**: فيديوهات الأسطى الحقيقية (واحد ساكت واتنين بيتكلم). بيشغّل فيديو الكلام طول ما الصوت شغال، ويرجع للساكت في الوقفات وعند الإيقاف المؤقت. حركة الفم من الفيديو نفسه، فهي طبيعية لكن مش مطابقة لكلمات الصوت حرف بحرف |
| `avatar/avatar_photo.html` | الأفاتار الأساسي: صورة الأسطى الحقيقية ناطقة (الفك بيتحرك مع الصوت + رمش + حركة راس خفيفة). الصورة جوه الملف نفسه |
| `avatar/avatar.html` | نسخة الرسم الكرتوني (احتياطي). الاتنين نفس طريقة الاستخدام |
| `tts.py` | تحويل النص لصوت: edge-tts (`ar-EG-ShakirNeural` عربي / `en-US-ChristopherNeural` إنجليزي، رجالي فقط) وAzure اختياري |
| `avatar_component.py` | عرض الأفاتار داخل Streamlit |
| `demo.py` | واجهة Streamlit (اتعدّل: الأفاتار في الشريط الجانبي + مفتاح تشغيل/إيقاف الصوت) |
| `app.py` | سيرفر FastAPI (اتضاف: `POST /tts` يرجّع mp3) |
| `requirements.txt` | اتضاف: `streamlit`, `edge-tts`, `gTTS` |

للتبديل بين الأشكال في Streamlit: `render_avatar(..., style="photo")` أو `"cartoon"` أو غيّر `DEFAULT_STYLE` في `avatar_component.py`. وفي الموقع التاني استخدم `avatar_video.html` (لازم مجلد `video` يكون جنبه)، أو `avatar_photo.html` / `avatar.html`.
لتغيير الصورة: مواضع الفم والعينين في أول `avatar_photo.html` (المتغيرات `M` و`EYE_L` و`EYE_R`)، والصورة نفسها base64 في `IMG.src`.

## 1) داخل Streamlit
`pip install -r requirements.txt` ثم `streamlit run demo.py`. مفيش خطوات تانية.

## 2) داخل موقع تاني (للي هيربطه)
شغّل السيرفر: `uvicorn app:app --port 8000` (الـ CORS مفتوح)، وبعدين:

```html
<iframe src="avatar/avatar.html?api=https://عنوان-السيرفر" allow="autoplay"
        style="border:0;width:360px;height:560px"></iframe>
```
مع `?api=` بتظهر خانة سؤال جوه الأفاتار، وهو بيكلّم `/chat` ثم `/tts` ويتكلم.

لو الموقع عنده شات خاص بيه، ابعت الرد للأفاتار بدل `?api=`:
```js
frame.contentWindow.postMessage({type:"zakera-avatar:speak", audioUrl:"https://.../reply.mp3", text:"..."}, "*");
frame.contentWindow.postMessage({type:"zakera-avatar:stop"}, "*");
```
(أو `audioBase64` + `mime` بدل `audioUrl`. لو الصوت من دومين تاني لازم يسمح بـ CORS عشان الشفايف تتحرك مع علو الصوت.)

## لو الصوت طلع صوت ست أو مش صوت الأسطى
- الأفاتار مبقاش بيستخدم أي صوت ست. لو توليد الصوت فشل بيظهر تحذير في الشريط الجانبي فيه السبب، والأفاتار بيحرّك شفايفه من غير صوت.
- السبب الأشهر: `edge-tts` بيتمنع من بعض سيرفرات الاستضافة. الحل الأضمن مفتاح Azure Speech المجاني (500 ألف حرف في الشهر): ضيفي `AZURE_SPEECH_KEY` و`AZURE_SPEECH_REGION` في `.env` أو في Secrets بتاعة Streamlit، والنظام هيستخدمه تلقائيًا بنفس الأصوات الرجالي.

## ملاحظات
- المتصفحات ساعات بتمنع التشغيل التلقائي: في الحالة دي بيظهر زرار «اسمع الرد».
- لو تحويل الصوت فشل خالص، الأفاتار بيحاول نطق المتصفح، ولو مفيش بيحرّك شفايفه من النص بس.
- لتغيير الأصوات: متغيرات البيئة `TTS_VOICE_AR` و`TTS_VOICE_EN` و`TTS_RATE`.
- `edge-tts` محتاج إنترنت على السيرفر (متاح على Streamlit Cloud).
- ألوان الأفاتار في `:root` أول ملف `avatar.html`.
- الشات بوت دلوقتي بيجاوب بالإنجليزي لو السؤال إنجليزي (`rag/pipeline.py`): بيترجم السؤال للعربي للبحث، وبيطلب من الـ LLM الرد بالإنجليزي. ده محتاج مفتاح LLM شغال (Gemini أو Groq)؛ من غير LLM الرد بيفضل عربي.
