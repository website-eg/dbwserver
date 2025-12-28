# whisper-service/transcriber.py
# مسؤول عن تحويل الصوت إلى نص عربي باستخدام Faster-Whisper

from faster_whisper import WhisperModel
import os
import tempfile
import base64

# تحميل النموذج مرة واحدة عند بدء السيرفر
# نستخدم "medium" للتوازن بين السرعة والدقة، أو "large-v3" لأعلى دقة
MODEL_SIZE = os.getenv("WHISPER_MODEL", "medium")

# استخدام CPU مع int8 للسرعة والتوفير في الموارد
model = None

def get_model():
    """تحميل النموذج (Lazy Loading)"""
    global model
    if model is None:
        print(f"🔄 جاري تحميل نموذج Whisper ({MODEL_SIZE})...")
        model = WhisperModel(MODEL_SIZE, device="cpu", compute_type="int8")
        print("✅ تم تحميل النموذج بنجاح!")
    return model

def transcribe_audio(audio_data: bytes) -> dict:
    """
    تحويل الصوت إلى نص عربي
    
    Args:
        audio_data: بيانات الصوت (bytes)
    
    Returns:
        dict: {"text": النص, "confidence": نسبة الثقة}
    """
    try:
        whisper = get_model()
        
        # حفظ الصوت مؤقتاً
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp.write(audio_data)
            tmp_path = tmp.name
        
        # تحويل الصوت لنص
        segments, info = whisper.transcribe(tmp_path, language="ar")
        
        # تجميع النص من المقاطع
        full_text = ""
        total_confidence = 0
        segment_count = 0
        
        for segment in segments:
            full_text += segment.text
            # حساب متوسط الثقة
            if hasattr(segment, 'avg_logprob'):
                total_confidence += segment.avg_logprob
                segment_count += 1
        
        # حذف الملف المؤقت
        os.unlink(tmp_path)
        
        # حساب نسبة الثقة (تحويل log probability لنسبة مئوية)
        avg_confidence = 0.0
        if segment_count > 0:
            avg_confidence = min(1.0, max(0.0, 1 + (total_confidence / segment_count)))
        
        return {
            "text": full_text.strip(),
            "confidence": round(avg_confidence * 100, 2),
            "language": info.language,
            "duration": info.duration
        }
        
    except Exception as e:
        return {
            "text": "",
            "confidence": 0,
            "error": str(e)
        }

def transcribe_base64(audio_base64: str) -> dict:
    """
    تحويل صوت base64 إلى نص
    
    Args:
        audio_base64: الصوت بصيغة base64 (مع أو بدون data URI prefix)
    
    Returns:
        dict: نتيجة التحويل
    """
    try:
        # إزالة data URI prefix إن وجد
        if "," in audio_base64:
            audio_base64 = audio_base64.split(",")[1]
        
        audio_bytes = base64.b64decode(audio_base64)
        return transcribe_audio(audio_bytes)
        
    except Exception as e:
        return {
            "text": "",
            "confidence": 0,
            "error": f"خطأ في فك تشفير الصوت: {str(e)}"
        }
