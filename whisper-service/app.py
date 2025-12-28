# Hugging Face Spaces - خدمة التحقق من التلاوة
# يعمل مع FastAPI على Hugging Face Spaces

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import base64
import tempfile
import os
from faster_whisper import WhisperModel
import difflib
import re

# ==================== تهيئة التطبيق ====================

app = FastAPI(
    title="خدمة التحقق من التلاوة",
    description="API للتحقق من تلاوة القرآن الكريم باستخدام Faster-Whisper",
    version="1.0.0"
)

# إعداد CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== تحميل النموذج ====================

MODEL_SIZE = os.getenv("WHISPER_MODEL", "medium")
model = None

def get_model():
    global model
    if model is None:
        print(f"🔄 جاري تحميل نموذج Whisper ({MODEL_SIZE})...")
        model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")
        print("✅ تم تحميل النموذج بنجاح!")
    return model

# ==================== دوال المعالجة ====================

def normalize_arabic(text: str) -> str:
    """تنظيف وتوحيد النص العربي"""
    tashkeel = re.compile(r'[\u064B-\u0652\u0670]')
    text = tashkeel.sub('', text)
    text = re.sub('[إأآا]', 'ا', text)
    text = text.replace('ى', 'ي').replace('ة', 'ه')
    return ' '.join(text.split()).strip()

def transcribe_audio(audio_bytes):
    """تحويل الصوت لنص"""
    try:
        whisper = get_model()
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name
        
        segments, info = whisper.transcribe(tmp_path, language="ar")
        full_text = "".join([seg.text for seg in segments]).strip()
        os.unlink(tmp_path)
        
        return {"text": full_text, "confidence": 85.0, "language": info.language}
    except Exception as e:
        return {"text": "", "confidence": 0, "error": str(e)}

def compare_texts(expected: str, actual: str) -> dict:
    """مقارنة النصوص"""
    norm_expected = normalize_arabic(expected)
    norm_actual = normalize_arabic(actual)
    
    matcher = difflib.SequenceMatcher(None, norm_expected, norm_actual)
    ratio = matcher.ratio()
    
    errors = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == 'replace':
            errors.append({"type": "استبدال", "expected": norm_expected[i1:i2], "actual": norm_actual[j1:j2]})
        elif tag == 'delete':
            errors.append({"type": "حذف", "expected": norm_expected[i1:i2], "actual": ""})
        elif tag == 'insert':
            errors.append({"type": "إضافة", "expected": "", "actual": norm_actual[j1:j2]})
    
    if ratio >= 0.98:
        status, message = "success", "التلاوة صحيحة ✅"
    elif ratio >= 0.75:
        status, message = "mistake", "يوجد أخطاء طفيفة"
    else:
        status, message = "review_needed", "تم تحويلها للمعلم للمراجعة"
    
    return {"status": status, "score": round(ratio * 100, 2), "message": message, "errors": errors}

# ==================== النماذج ====================

class VerifyRequest(BaseModel):
    audio_base64: str
    expected_text: str
    student_id: Optional[str] = None
    ayah_id: Optional[str] = None

class TranscribeRequest(BaseModel):
    audio_base64: str

# ==================== نقاط API ====================

@app.get("/")
async def root():
    return {"service": "خدمة التحقق من التلاوة", "version": "1.0.0", "status": "running"}

@app.get("/health")
async def health():
    return {"status": "healthy", "message": "الخدمة تعمل ✅"}

@app.post("/api/verify-recitation")
async def verify_recitation(request: VerifyRequest):
    try:
        if "," in request.audio_base64:
            audio_b64 = request.audio_base64.split(",")[1]
        else:
            audio_b64 = request.audio_base64
        
        audio_bytes = base64.b64decode(audio_b64)
        transcription = transcribe_audio(audio_bytes)
        
        if "error" in transcription:
            raise HTTPException(status_code=400, detail=transcription["error"])
        
        detected_text = transcription.get("text", "")
        if not detected_text:
            return {"status": "review_needed", "score": 0, "transcript": "", "message": "لم يتم اكتشاف كلام", "errors": [], "confidence": 0}
        
        comparison = compare_texts(request.expected_text, detected_text)
        return {
            "status": comparison["status"],
            "score": comparison["score"],
            "transcript": detected_text,
            "message": comparison["message"],
            "errors": comparison["errors"],
            "confidence": transcription.get("confidence", 0)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/transcribe")
async def transcribe(request: TranscribeRequest):
    try:
        if "," in request.audio_base64:
            audio_b64 = request.audio_base64.split(",")[1]
        else:
            audio_b64 = request.audio_base64
        
        audio_bytes = base64.b64decode(audio_b64)
        result = transcribe_audio(audio_bytes)
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# للتشغيل المحلي
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7860)
