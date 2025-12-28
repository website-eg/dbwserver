# whisper-service/main.py
# تطبيق FastAPI الرئيسي لخدمة التحقق من التلاوة

from fastapi import FastAPI, HTTPException, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import base64

from transcriber import transcribe_base64, transcribe_audio
from comparator import compare_texts

app = FastAPI(
    title="خدمة التحقق من التلاوة",
    description="API للتحقق من تلاوة القرآن الكريم باستخدام Faster-Whisper",
    version="1.0.0"
)

# إعداد CORS للسماح بالطلبات من الواجهة الأمامية
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # يمكن تحديد النطاقات المسموحة لاحقاً
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== النماذج ====================

class VerifyRequest(BaseModel):
    """طلب التحقق من التلاوة"""
    audio_base64: str  # الصوت بصيغة base64
    expected_text: str  # النص القرآني المتوقع
    student_id: Optional[str] = None  # معرف الطالب (اختياري)
    ayah_id: Optional[str] = None  # معرف الآية (اختياري)

class TranscribeRequest(BaseModel):
    """طلب تحويل الصوت لنص فقط"""
    audio_base64: str

class VerifyResponse(BaseModel):
    """استجابة التحقق"""
    status: str  # success, mistake, review_needed
    score: float  # نسبة التطابق
    transcript: str  # النص المكتشف
    message: str  # رسالة توضيحية
    errors: list  # قائمة الأخطاء
    confidence: float  # نسبة ثقة النموذج في التحويل

# ==================== نقاط API ====================

@app.get("/")
async def root():
    """الصفحة الرئيسية"""
    return {
        "service": "خدمة التحقق من التلاوة",
        "version": "1.0.0",
        "endpoints": {
            "/api/verify-recitation": "التحقق من تلاوة مقارنة بنص متوقع",
            "/api/transcribe": "تحويل صوت إلى نص فقط",
            "/health": "فحص حالة الخدمة"
        }
    }

@app.get("/health")
async def health_check():
    """فحص حالة الخدمة"""
    return {"status": "healthy", "message": "الخدمة تعمل بشكل سليم ✅"}

@app.post("/api/verify-recitation", response_model=VerifyResponse)
async def verify_recitation(request: VerifyRequest):
    """
    التحقق من تلاوة الطالب مقارنة بالنص المتوقع
    
    1. يستقبل الصوت + النص المتوقع
    2. يحول الصوت لنص عربي
    3. يقارن النص المكتشف بالنص المتوقع
    4. يرجع النتيجة مع تفاصيل الأخطاء
    """
    try:
        # 1. تحويل الصوت لنص
        transcription = transcribe_base64(request.audio_base64)
        
        if "error" in transcription:
            raise HTTPException(status_code=400, detail=transcription["error"])
        
        detected_text = transcription.get("text", "")
        confidence = transcription.get("confidence", 0)
        
        if not detected_text:
            return VerifyResponse(
                status="review_needed",
                score=0,
                transcript="",
                message="لم يتم اكتشاف أي كلام في التسجيل",
                errors=[],
                confidence=0
            )
        
        # 2. مقارنة النص المكتشف بالنص المتوقع
        comparison = compare_texts(request.expected_text, detected_text)
        
        return VerifyResponse(
            status=comparison["status"],
            score=comparison["score"],
            transcript=detected_text,
            message=comparison["message"],
            errors=comparison["errors"],
            confidence=confidence
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"خطأ في المعالجة: {str(e)}")

@app.post("/api/transcribe")
async def transcribe_only(request: TranscribeRequest):
    """
    تحويل الصوت إلى نص فقط (بدون مقارنة)
    مفيد للاختبار أو للتلاوة الحرة
    """
    try:
        result = transcribe_base64(request.audio_base64)
        
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"خطأ في التحويل: {str(e)}")

@app.post("/api/verify-file")
async def verify_file(
    audio: UploadFile = File(...),
    expected_text: str = Form(...)
):
    """
    التحقق من تلاوة باستخدام ملف صوتي مباشر (multipart/form-data)
    """
    try:
        audio_bytes = await audio.read()
        
        # تحويل الصوت لنص
        transcription = transcribe_audio(audio_bytes)
        
        if "error" in transcription:
            raise HTTPException(status_code=400, detail=transcription["error"])
        
        detected_text = transcription.get("text", "")
        confidence = transcription.get("confidence", 0)
        
        # مقارنة النص
        comparison = compare_texts(expected_text, detected_text)
        
        return {
            "status": comparison["status"],
            "score": comparison["score"],
            "transcript": detected_text,
            "message": comparison["message"],
            "errors": comparison["errors"],
            "confidence": confidence
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"خطأ في المعالجة: {str(e)}")

# ==================== تشغيل السيرفر ====================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
