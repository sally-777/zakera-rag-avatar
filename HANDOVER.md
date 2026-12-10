# ورقة التسليم: ربط الشات بوت والأفاتار بالموقع

الفكرة: **سيرفر واحد** (FastAPI) فيه الشات بوت وتحويل الصوت وصفحات الأفاتار، والموقع بيحط الأفاتار جواه عن طريق `iframe`.

```
الموقع (iframe)  ──►  https://السيرفر/avatar/avatar_video.html?api=https://السيرفر
                              │  السؤال            │  الصوت
                              ▼                    ▼
                         POST /chat           POST /tts   (mp3 عربي مصري/إنجليزي، رجالي)
```

## 1) تشغيل السيرفر (أي استضافة بتشغّل Python: Render / Railway / VPS ...)

الملفات اللي تترفع: كل مجلد المشروع **بما فيه** `data/` (ملف الإكسيل) و`avatar/` (ومعاه `avatar/video/*.mp4`).

| الإعداد | القيمة |
|---|---|
| Build | `pip install -r requirements-api.txt && python ingest.py` |
| Start | `uvicorn app:app --host 0.0.0.0 --port $PORT` |
| Python | 3.10 أو أحدث |

`python ingest.py` بيبني الفهرس من ملف الإكسيل (مجلد `index/` مش بيترفع على GitHub).

### المتغيرات (Environment Variables): تتحط في إعدادات الاستضافة، **مش في الكود**
| الاسم | الوظيفة |
|---|---|
| `GEMINI_API_KEY` أو `GROQ_API_KEY` | مفتاح الـ LLM اللي بيكتب الإجابة (شوفي `.env.example` أو `config.py` للاسم المظبوط) |
| `ALLOWED_ORIGINS` | دومين الموقع، مثال `https://example.com,https://www.example.com`. لو سبتيه فاضي الكل مسموح (للتجربة بس) |
| `ADMIN_TOKEN` | كلمة سر لـ `POST /reindex` |
| `AZURE_SPEECH_KEY` + `AZURE_SPEECH_REGION` | اختياري: صوت أسرع وأضمن من edge-tts على السيرفرات |

**ماترفعوش `.env` على GitHub أبدًا.**

### اختبار سريع بعد التشغيل
- `https://السيرفر/health` لازم يرجّع `status: ok`.
- `https://السيرفر/docs` صفحة تجربة الـ API.
- `https://السيرفر/avatar/avatar_video.html?api=https://السيرفر` اكتبوا سؤال: لازم الأسطى يتحرك ويتكلم.

## 2) تحطوا الأفاتار في الموقع

```html
<iframe src="https://السيرفر/avatar/avatar_video.html?api=https://السيرفر"
        allow="autoplay" title="الأسطى"
        style="border:0;width:360px;height:480px"></iframe>
```
بيظهر الأفاتار ومعاه خانة سؤال، وبيكلّم `/chat` ثم `/tts` لوحده. لازم الموقع يكون **HTTPS**.

### لو الموقع عنده شات خاص بيه
خلوا الشات يكلّم `POST /chat` (body: `{"question": "...", "session_id": "..."}` والرد فيه `answer` و`sources`)، وبعدين ابعتوا الرد للأفاتار من غير `?api=`:
```js
fetch(SERVER + "/tts", {method:"POST", headers:{"Content-Type":"application/json"}, body: JSON.stringify({text: answer})})
  .then(r => r.blob()).then(b => {
     const url = URL.createObjectURL(b);
     frame.contentWindow.postMessage({type:"zakera-avatar:speak", audioUrl:url, text:answer}, "*");
  });
frame.contentWindow.postMessage({type:"zakera-avatar:stop"}, "*");   // إيقاف
```
(وصفحة الأفاتار في الحالة دي بتتحمّل من `https://السيرفر/avatar/avatar_video.html` من غير `?api=`.)

## 3) الداتا
- الشات بوت بيجاوب **من ملف الإكسيل بس** وبيستشهد بالمصادر `[1]`.
- قارئ الإكسيل (`rag/loader.py`) مربوط بأسماء شيتات وأعمدة معينة. أي ملف بأعمدة مختلفة هيحتاج توحيد أو تعديل في الكود.
- بعد تعديل الملف: `POST /reindex` (مع `x-admin-token`) أو إعادة تشغيل السيرفر.
- الشات بوت ما يعرفش هيكل الموقع (الأقسام والروابط). لو عايزينه يجاوب "الحرفة دي تحت أي قسم" لازم يتضاف ملف بأقسام الموقع كمصدر.

## 4) ملاحظات مهمة
- الاستضافة المجانية غالبًا بتنام لو محدش استخدمها، فأول طلب بيبقى بطيء.
- توليد الصوت ممكن ياخد من ثواني لنحو نص دقيقة على بعض الشبكات. النتيجة بتتحفظ للسؤال المتكرر. Azure Speech بيسرّعه.
- `edge-tts` بيتمنع من بعض السيرفرات. لو `/tts` رجّع 503 جرّبوا Azure.
- الـ API مفتوح للجميع. لو الموقع عام، راجعوا حدود استهلاك مفتاح الـ LLM وفكّروا في تحديد عدد الطلبات.
- حركة شفايف الأسطى من فيديو طبيعي، مش مطابقة للكلمات حرف بحرف.
- في التجربة الأخيرة على Streamlit اتأكدنا إن الأفاتار يشتغل. أما تشغيل السيرفر (FastAPI) والصفحات من `/avatar` على استضافة حقيقية فلسه ما اتجرّبش، اختبروه بالخطوات اللي فوق.
