from flask import Flask, request, jsonify
import requests
import os

app = Flask(__name__)

# آدرس API مقصد خود را اینجا قرار دهید
# می‌توانید این آدرس را از طریق متغیرهای محیطی هم تنظیم کنید
TARGET_API_URL = os.environ.get("TARGET_API_URL", "https://api.example.com") # یک URL نمونه

@app.route('/api/proxy', methods=['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'OPTIONS'])
def proxy_request():
    """
    این تابع درخواست‌های دریافتی را به API مقصد ارسال می‌کند
    و پاسخ را برمی‌گرداند.
    """
    try:
        # مسیر درخواستی را استخراج می‌کنیم (مثلاً /users یا /items/123)
        path = request.path.replace('/api/proxy', '', 1) # حذف '/api/proxy' از ابتدا
        if not path:
            path = '/' # اگر فقط /api/proxy بود، مسیر اصلی را ارسال کن

        # URL کامل API مقصد
        target_url = TARGET_API_URL + path

        # اطلاعات درخواست اصلی
        method = request.method
        headers = dict(request.headers)
        data = request.get_data()
        params = dict(request.args)

        # حذف هدرهای مربوط به هاستینگ (Vercel) که ممکن است باعث مشکل شوند
        headers.pop('Host', None)
        headers.pop('X-Forwarded-Host', None)
        headers.pop('X-Forwarded-Proto', None)
        headers.pop('X-Amzn-Trace-Id', None) # اگر روی AWS هم Deploy می‌کنید
        headers.pop('User-Agent', None) # در صورت نیاز می‌توانید این را هم حذف کنید

        # ارسال درخواست به API مقصد
        response = requests.request(
            method=method,
            url=target_url,
            headers=headers,
            data=data,
            params=params,
            stream=True # برای مدیریت پاسخ‌های بزرگ
        )

        # آماده‌سازی پاسخ برای ارسال به کلاینت
        # کپی کردن هدرهای پاسخ (به جز هدرهای خاص Vercel)
        response_headers = {}
        for key, value in response.raw.headers.items():
            if not key.lower().startswith('x-vercel-'):
                response_headers[key] = value

        # برگرداندن پاسخ با استریم کردن محتوا
        # استفاده از response.iter_content برای پاسخ‌های حجیم
        return Response(response.iter_content(chunk_size=8192), response.status_code, response_headers)

    except Exception as e:
        return jsonify({"error": str(e), "message": "An error occurred during proxying."}), 500

# برای اجرای مستقیم (اگر نیاز بود، مثلاً هنگام توسعه محلی)
if __name__ == '__main__':
    # در حالت توسعه، از پورت دلخواه استفاده کنید
    # متغیر محیطی PORT توسط Vercel تنظیم می‌شود
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
