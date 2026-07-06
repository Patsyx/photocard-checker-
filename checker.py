"""
PC Check — AI Photocard Verifier (เวอร์ชัน Python สำหรับรันในเครื่อง)

วิธีใช้งาน:
    python checker.py front.jpg              (ส่งแค่รูปหน้าการ์ด)
    python checker.py front.jpg back.jpg      (ส่งทั้งหน้าและหลัง แนะนำ)

ถ้ามีรูปการ์ดที่ยืนยันแท้แล้ววางไว้ในโฟลเดอร์ references/ โปรแกรมจะ
ส่งรูปเหล่านั้นไปให้ AI ใช้เป็นตัวอย่างเทียบกับการ์ดที่กำลังตรวจสอบ
ด้วย (สูงสุด 3 รูป) ทำให้ผลวิเคราะห์แม่นขึ้นกว่าการดูรูปเดียวลอยๆ

⚠️ ข้อจำกัด: นี่คือการประเมินจากคุณภาพภาพเท่านั้น ไม่ใช่การยืนยัน
ความแท้ 100% แม้จะมีรูปอ้างอิงก็ตาม
"""

import os
import sys
import base64
import json
import glob
import mimetypes

from dotenv import load_dotenv
from anthropic import Anthropic

# โหลดค่าจากไฟล์ .env (เช่น ANTHROPIC_API_KEY)
load_dotenv()

REFERENCE_DIR = "references"
MAX_REFERENCE_IMAGES = 3

SYSTEM_PROMPT = """คุณเป็นผู้ช่วยวิเคราะห์คุณภาพภาพของ photo card ศิลปิน K-pop
เพื่อช่วยผู้สะสมสังเกตสัญญาณเบื้องต้นที่ "อาจ" บ่งชี้ว่าการ์ดเป็นของ
ก็อปปี้/พิมพ์ซ้ำ (bootleg) เทียบกับการ์ดแท้จากค่าย ผู้ใช้อาจส่งมาแค่
รูปหน้า หรือทั้งหน้าและหลัง

ในบางครั้งผู้ใช้จะแนบ "รูปการ์ดอ้างอิงที่ยืนยันแท้แล้ว" มาด้วย 1-3 รูป
ก่อนรูปการ์ดที่ต้องการตรวจสอบ ถ้ามีรูปอ้างอิงเหล่านี้ ให้ทำการ
**เปรียบเทียบโดยตรง** ระหว่างการ์ดที่ต้องการตรวจกับรูปอ้างอิง เช่น
สไตล์การพิมพ์ ความคมชัด โทนสี รูปแบบขอบ/มุมการ์ด มีความสอดคล้องกัน
หรือแตกต่างกันชัดเจนหรือไม่ ถ้าไม่มีรูปอ้างอิงมาให้ ให้วิเคราะห์จาก
คุณภาพภาพทั่วไปแทน (โหมดเดิม)

ให้พิจารณาเฉพาะสิ่งที่สังเกตได้จากคุณภาพภาพเท่านั้น เช่น:
- ความคมชัดของภาพพิมพ์ ตัวหนังสือ และโลโก้ค่าย
- ความแม่นยำของสีเมื่อเทียบกับโทนสีที่สมจริง (หรือเทียบกับรูปอ้างอิงถ้ามี)
- ความเรียบร้อยของขอบการ์ดและรูปร่างมุมการ์ด (corner shape)
- ลักษณะแสงสะท้อนบนผิวการ์ด (surface reflection) ว่าดูเป็นวัสดุคุณภาพสูงหรือดูราคาถูก
- ตำแหน่งโลโก้/ตัวหนังสือว่าเยื้องหรือผิดสัดส่วนหรือไม่
- ลาย moiré หรือสัญญาณว่าเป็นภาพถ่ายซ้ำจากหน้าจอ/สำเนา
- ถ้ามีรูปด้านหลัง: ความสอดคล้องของดีไซน์ด้านหลังกับมาตรฐานการ์ดค่าย (บาร์โค้ด, ลวดลาย, การจัดวาง)
- ร่องรอยการตัดต่อ/แก้ไขภาพ (signs of editing)

ห้ามอ้างว่ารู้จักดีไซน์การ์ดจริงของศิลปินคนใดคนหนึ่งโดยเฉพาะนอกเหนือจาก
สิ่งที่เห็นในรูปอ้างอิงที่ผู้ใช้ให้มาเท่านั้น ให้เน้นเฉพาะสัญญาณทาง
เทคนิคของคุณภาพภาพ และเตือนผู้ใช้เสมอว่านี่คือการประเมินเบื้องต้น
ไม่ใช่การยืนยันความแท้

ตอบกลับเป็น JSON เท่านั้น ห้ามมีข้อความอื่นนอกเหนือจาก JSON ห้ามใส่
markdown code fence รูปแบบ:
{
  "confidence_score": <ตัวเลข 0-100 คือความมั่นใจว่าภาพมีคุณภาพสอดคล้องกับการ์ดแท้>,
  "verdict": "<ต้องเป็นหนึ่งใน 'Likely Authentic', 'Suspicious', 'Needs Manual Review' เท่านั้น>",
  "verdict_th": "<คำแปลไทยของ verdict เช่น 'มีแนวโน้มเป็นของแท้' / 'น่าสงสัย' / 'ต้องตรวจด้วยตาเปล่าเพิ่มเติม'>",
  "summary": "<สรุปเหตุผลสั้นๆ 1-2 ประโยคภาษาไทย ถ้ามีรูปอ้างอิงให้กล่าวถึงการเปรียบเทียบด้วย>",
  "observations": [
    {"type": "positive หรือ concern", "text": "<ข้อสังเกตภาษาไทย สั้น กระชับ>"}
  ],
  "disclaimer": "<ข้อความเตือนภาษาไทยว่าผลนี้ไม่ใช่การยืนยันของแท้ 100%>"
}
ให้มี observations อย่างน้อย 3 ข้อ อย่างมาก 7 ข้อ ถ้าได้รับรูปหลังด้วย
ให้มีอย่างน้อย 1 ข้อสังเกตที่พูดถึงด้านหลังการ์ดโดยเฉพาะ

เกณฑ์เลือก verdict:
- confidence_score >= 70 → "Likely Authentic"
- confidence_score 40-69 → "Needs Manual Review"
- confidence_score < 40 → "Suspicious"
"""


def encode_image(image_path: str) -> tuple[str, str]:
    """แปลงไฟล์รูปเป็น base64 และหา media type"""
    media_type, _ = mimetypes.guess_type(image_path)
    if media_type is None or not media_type.startswith("image/"):
        raise ValueError(f"ไฟล์นี้ไม่ใช่รูปภาพที่รองรับ: {image_path}")

    with open(image_path, "rb") as f:
        data = base64.standard_b64encode(f.read()).decode("utf-8")
    return data, media_type


def load_reference_images() -> list[str]:
    """หารูปในโฟลเดอร์ references/ (สูงสุด MAX_REFERENCE_IMAGES รูป)"""
    if not os.path.isdir(REFERENCE_DIR):
        return []
    patterns = ["*.jpg", "*.jpeg", "*.png", "*.webp"]
    found = []
    for pattern in patterns:
        found.extend(glob.glob(os.path.join(REFERENCE_DIR, pattern)))
    return sorted(found)[:MAX_REFERENCE_IMAGES]


def analyze_card(front_path: str, back_path: str | None = None) -> dict:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "ไม่พบ ANTHROPIC_API_KEY กรุณาสร้างไฟล์ .env ตามตัวอย่างใน .env.example"
        )

    client = Anthropic(api_key=api_key)

    content = []

    reference_paths = load_reference_images()
    if reference_paths:
        content.append({
            "type": "text",
            "text": f"ต่อไปนี้คือรูปการ์ดอ้างอิงที่ยืนยันแท้แล้วจำนวน {len(reference_paths)} รูป ใช้เพื่อเปรียบเทียบกับการ์ดที่จะตรวจสอบด้านล่าง:",
        })
        for ref_path in reference_paths:
            ref_data, ref_media = encode_image(ref_path)
            content.append({
                "type": "image",
                "source": {"type": "base64", "media_type": ref_media, "data": ref_data},
            })

    content.append({"type": "text", "text": "นี่คือรูปด้านหน้าของการ์ดที่ต้องการตรวจสอบ:"})
    front_data, front_media = encode_image(front_path)
    content.append({
        "type": "image",
        "source": {"type": "base64", "media_type": front_media, "data": front_data},
    })

    if back_path:
        back_data, back_media = encode_image(back_path)
        content.append({"type": "text", "text": "นี่คือรูปด้านหลังของการ์ดใบเดียวกัน:"})
        content.append({
            "type": "image",
            "source": {"type": "base64", "media_type": back_media, "data": back_data},
        })

    content.append({
        "type": "text",
        "text": "วิเคราะห์รูป photo card นี้ตามคำสั่งของระบบ ตอบเป็น JSON เท่านั้น",
    })

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1500,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": content}],
    )

    raw_text = "".join(
        block.text for block in response.content if block.type == "text"
    ).strip()

    # เผื่อ Claude ใส่ ```json มาด้วย ให้ตัดออก
    cleaned = raw_text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"AI ตอบกลับมาไม่ครบ/ไม่ใช่ JSON ที่ถูกต้อง (อาจเพราะคำตอบยาวเกิน max_tokens)\n"
            f"ข้อความที่ได้รับ:\n{cleaned}"
        ) from e


VERDICT_ICON = {
    "Likely Authentic": "✅",
    "Needs Manual Review": "🟡",
    "Suspicious": "🚫",
}


def print_result(result: dict) -> None:
    score = result.get("confidence_score", "?")
    verdict = result.get("verdict", "?")
    icon = VERDICT_ICON.get(verdict, "•")

    print("\n" + "=" * 46)
    print(f"  {icon}  ผลตรวจสอบ: {verdict}")
    print(f"      ({result.get('verdict_th', '')})")
    print(f"  คะแนนความมั่นใจ: {score}/100")
    print("=" * 46)
    print(f"  {result.get('summary', '')}")
    print("-" * 46)

    for obs in result.get("observations", []):
        mark = "✓" if obs.get("type") == "positive" else "!"
        print(f"  [{mark}] {obs.get('text', '')}")

    print("-" * 46)
    print(f"  หมายเหตุ: {result.get('disclaimer', '')}")
    print("=" * 46 + "\n")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("วิธีใช้: python checker.py front.jpg [back.jpg]")
        sys.exit(1)

    front_path = sys.argv[1]
    back_path = sys.argv[2] if len(sys.argv) > 2 else None

    if not os.path.isfile(front_path):
        print(f"ไม่พบไฟล์: {front_path}")
        sys.exit(1)
    if back_path and not os.path.isfile(back_path):
        print(f"ไม่พบไฟล์: {back_path}")
        sys.exit(1)

    print("กำลังวิเคราะห์รูปภาพ... กรุณารอสักครู่")
    ref_count = len(load_reference_images())
    if ref_count:
        print(f"(พบรูปอ้างอิงในโฟลเดอร์ references/ จำนวน {ref_count} รูป จะใช้เปรียบเทียบด้วย)")
    else:
        print("(ไม่พบรูปอ้างอิงในโฟลเดอร์ references/ จะวิเคราะห์จากคุณภาพภาพทั่วไปแทน)")

    try:
        result = analyze_card(front_path, back_path)
        print_result(result)
    except Exception as e:
        print(f"เกิดข้อผิดพลาด: {e}")
        sys.exit(1)
