# whisper-service/comparator.py
# مسؤول عن مقارنة النص المكتشف بالنص القرآني الصحيح

import difflib
import re

def normalize_arabic(text: str) -> str:
    """
    تنظيف وتوحيد النص العربي للمقارنة
    - إزالة التشكيل
    - توحيد الألف والهمزات
    - إزالة المسافات الزائدة
    """
    # إزالة التشكيل
    tashkeel = re.compile(r'[\u064B-\u0652\u0670]')
    text = tashkeel.sub('', text)
    
    # توحيد الألف
    text = re.sub('[إأآا]', 'ا', text)
    
    # توحيد الياء والتاء المربوطة
    text = text.replace('ى', 'ي')
    text = text.replace('ة', 'ه')
    
    # إزالة المسافات الزائدة
    text = ' '.join(text.split())
    
    return text.strip()

def compare_texts(expected: str, actual: str) -> dict:
    """
    مقارنة النص المتوقع بالنص الفعلي واستخراج الأخطاء
    
    Args:
        expected: النص القرآني الصحيح
        actual: ما سمعه النظام من الطالب
    
    Returns:
        dict: {
            "status": "success" | "mistake" | "review_needed",
            "score": نسبة التطابق,
            "errors": قائمة الأخطاء,
            "normalized_expected": النص المتوقع بعد التنظيف,
            "normalized_actual": النص الفعلي بعد التنظيف
        }
    """
    # تنظيف النصوص للمقارنة
    norm_expected = normalize_arabic(expected)
    norm_actual = normalize_arabic(actual)
    
    # حساب نسبة التطابق
    matcher = difflib.SequenceMatcher(None, norm_expected, norm_actual)
    ratio = matcher.ratio()
    
    result = {
        "score": round(ratio * 100, 2),
        "normalized_expected": norm_expected,
        "normalized_actual": norm_actual,
        "original_expected": expected,
        "original_actual": actual
    }
    
    # تصنيف النتيجة
    if ratio >= 0.98:
        result["status"] = "success"
        result["message"] = "التلاوة صحيحة ومطابقة ✅"
        result["errors"] = []
        
    elif ratio >= 0.75:
        result["status"] = "mistake"
        result["message"] = "يوجد أخطاء طفيفة"
        result["errors"] = extract_errors(matcher, norm_expected, norm_actual)
        
    else:
        result["status"] = "review_needed"
        result["message"] = "التلاوة غير واضحة، تم تحويلها للمعلم للمراجعة"
        result["errors"] = extract_errors(matcher, norm_expected, norm_actual)
    
    return result

def extract_errors(matcher, expected: str, actual: str) -> list:
    """
    استخراج الأخطاء التفصيلية من المقارنة
    """
    errors = []
    
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == 'replace':
            errors.append({
                "type": "استبدال",
                "expected": expected[i1:i2],
                "actual": actual[j1:j2],
                "message": f"قرأ '{actual[j1:j2]}' بدلاً من '{expected[i1:i2]}'"
            })
        elif tag == 'delete':
            errors.append({
                "type": "حذف",
                "expected": expected[i1:i2],
                "actual": "",
                "message": f"نسي قراءة '{expected[i1:i2]}'"
            })
        elif tag == 'insert':
            errors.append({
                "type": "إضافة",
                "expected": "",
                "actual": actual[j1:j2],
                "message": f"أضاف كلمة زائدة '{actual[j1:j2]}'"
            })
    
    return errors

def quick_match(expected: str, actual: str) -> bool:
    """
    فحص سريع للتطابق التام (للأداء)
    """
    return normalize_arabic(expected) == normalize_arabic(actual)
