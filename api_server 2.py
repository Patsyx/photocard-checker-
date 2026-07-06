"""
PC Check — API Server (สำหรับให้ UI/เว็บภายนอกเรียกใช้ AI ตรวจสอบการ์ด)

รันเซิร์ฟเวอร์:
    python api_server.py

จะเปิดที่ http://localhost:5000

Endpoint:
    POST /api/check-card
    รับแบบ multipart/form-data
    field: front (จำเป็น), back (ไม่บังคับ)

    คืนค่า JSON:
    {
      "confidence_score": 82,
      "verdict": "Likely Authentic",
      "verdict_th": "...",
      "summary": "...",
      "observations": [{"type": "positive", "text": "..."}, ...],
      "disclaimer": "..."
    }

ทำงานอยู่บน logic เดียวกับ checker.py (ไม่ได้เขียน AI ใหม่ แค่ห่อ
เป็น web API ให้ frontend เรียกได้)
"""

import os
import tempfile

from flask import Flask, request, jsonify
from flask_cors import CORS

from checker import analyze_card  # ใช้ logic วิเคราะห์ตัวเดียวกับ checker.py

app = Flask(__name__)
CORS(app)  # เปิดให้ frontend (เช่น localhost:3000 ตอน dev) เรียกเข้ามาได้

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def save_temp(file_storage) -> str:
    """เซฟไฟล์ที่อัปโหลดมาเป็นไฟล์ชั่วคราว แล้วคืน path"""
    ext = os.path.splitext(file_storage.filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"ไม่รองรับไฟล์นามสกุล {ext}")
    fd, path = tempfile.mkstemp(suffix=ext)
    os.close(fd)
    file_storage.save(path)
    return path


@app.route("/api/check-card", methods=["POST"])
def check_card():
    if "front" not in request.files:
        return jsonify({"error": "กรุณาอัปโหลดรูปหน้าการ์ดอย่างน้อย 1 รูป (field: front)"}), 400

    front_path = None
    back_path = None
    try:
        front_path = save_temp(request.files["front"])

        back_file = request.files.get("back")
        if back_file and back_file.filename:
            back_path = save_temp(back_file)

        result = analyze_card(front_path, back_path)
        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

    finally:
        for p in (front_path, back_path):
            if p and os.path.exists(p):
                os.remove(p)


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    print("เปิดเซิร์ฟเวอร์ที่ http://localhost:5000")
    print("ทดสอบด้วย: curl -F front=@front.jpg http://localhost:5000/api/check-card")
    app.run(debug=True, port=5000)
