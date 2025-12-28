# خدمة التحقق من التلاوة (Whisper Recitation Service)

خدمة Python للتحقق من تلاوة القرآن الكريم باستخدام Faster-Whisper.

## 🚀 النشر على Hugging Face Spaces

### الخطوات:

1. **إنشاء حساب:** سجل في [huggingface.co](https://huggingface.co)

2. **إنشاء Space جديد:**
   - اذهب إلى [huggingface.co/new-space](https://huggingface.co/new-space)
   - اختر اسماً مثل: `quran-recitation-verifier`
   - **SDK:** اختر `Docker`
   - **Hardware:** اختر `CPU basic` (مجاني)

3. **رفع الملفات:**
   - ارفع جميع ملفات مجلد `whisper-service` إلى الـ Space
   - الملفات المطلوبة: `app.py`, `requirements.txt`, `Dockerfile`

4. **انتظر البناء:**
   - Hugging Face سيبني الـ Docker تلقائياً
   - قد يستغرق 5-10 دقائق

5. **احصل على الرابط:**
   - الرابط سيكون: `https://username-spacename.hf.space`

## 📡 نقاط API

| Endpoint | Method | الوصف |
|----------|--------|-------|
| `/` | GET | معلومات الخدمة |
| `/health` | GET | فحص الحالة |
| `/api/verify-recitation` | POST | التحقق من تلاوة |
| `/api/transcribe` | POST | تحويل صوت لنص |

## ⚙️ التشغيل المحلي

```bash
cd whisper-service
pip install -r requirements.txt
uvicorn app:app --reload --port 7860
```

## 📝 مثال طلب

```bash
curl -X POST "https://your-space.hf.space/api/transcribe" \
  -H "Content-Type: application/json" \
  -d '{"audio_base64": "data:audio/wav;base64,..."}'
```

## 🔗 ربط بالواجهة الأمامية

بعد النشر، حدث الرابط في الـ Frontend:
```javascript
AIService.setWhisperUrl("https://your-space.hf.space");
```
