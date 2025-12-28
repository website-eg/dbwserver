FROM python:3.11-slim

WORKDIR /app

# تثبيت المتطلبات النظامية لـ Faster-Whisper
RUN apt-get update && apt-get install -y \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# نسخ ملف المتطلبات وتثبيتها
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# نسخ ملفات التطبيق
COPY . .

# المنفذ (Hugging Face Spaces يستخدم 7860)
EXPOSE 7860

# تشغيل السيرفر
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]
