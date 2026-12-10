"""اختبار الصوت لوحده: python test_tts.py  (بيطبع السبب الحقيقي ووقت التوليد)"""
import time
import tts

txt = ("مراحل صناعة المشبك الدمياطي الرئيسية هي: تجهيز العجين بخلط الدقيق والماء والخميرة جيدًا حتى تكون عجينة مناسبة. "
       "ثم تُترك العجينة لتتخمر ما بين ست عشرة ساعة في الصيف وأربع وعشرين ساعة في الشتاء حسب طريقة الصانع. "
       "بعد كده يتم تشكيل الخيوط داخل الزيت الساخن مع تحريكه. Hello my friend, welcome to the workshop.")
t = time.time()
mp3 = tts.synthesize(txt)
print("الوقت: %.1f ثانية" % (time.time() - t))
print("تمام، حجم الصوت", len(mp3), "bytes" if mp3 else "") if mp3 else print("فشل:", tts.LAST_ERROR)
