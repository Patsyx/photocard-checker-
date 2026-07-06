"""
PC Check — Packing / Unboxing Verifier (เวอร์ชันต้นแบบ ใช้รูปภาพแทนวิดีโอ)

วิธีใช้งาน:
    python pack_check.py packing.jpg unboxing.jpg

โปรแกรมนี้เป็นต้นแบบ (prototype) ของระบบตรวจสอบว่า "การ์ดที่ผู้ขาย
แพ็คส่ง" กับ "การ์ดที่ผู้ซื้อได้รับตอนแกะกล่อง" เป็นใบเดียวกันหรือไม่
เพื่อช่วยลดข้อพิพาทเรื่องการ์ดถูกสลับ

📌 หมายเหตุสำคัญ: เวอร์ชันนี้ใช้ "รูปถ่าย 1 ภาพ" แทนวิดีโอเต็มรูปแบบ
เพื่อให้เป็นต้นแบบที่รันได้จริงในเวลาจำกัด รูปที่ใช้ควรเป็นภาพนิ่งที่
ตัดมาจากช่วงสำคัญของวิดีโอ เช่น เฟรมที่เห็นการ์ดชัดที่สุดตอนแพ็ค และ
เฟรมที่เห็นการ์ดชัดที่สุดตอนแกะกล่อง เวอร์ชันโปรดักต์จริงในอนาคตควร
รองรับการอัปโหลดวิดีโอและดึงเฟรมอัตโนมัติ

⚠️ ข้อจำกัด: นี่คือการเปรียบเทียบจากภาพเท่านั้น ไม่ใช่การยืนยัน
100% ว่าไม่มีการสลับการ์ดเกิดขึ้นนอกเฟรมที่ถ่าย
"""

import os
import sys
import base64
import json
import mimetypes

from dotenv import load_dotenv
from anthropic import Anthropic

load_dotenv()

SYSTEM_PROMPT = """คุณเป็นผู้ช่วยตรวจสอบข้อพิพาทการซื้อขาย photo card
K-pop มือสอง โดยเปรียบเทียบรูปสองรูป:
1. รูปตอนผู้ขาย "แพ็คสินค้า" ก่อนส่ง (packing photo)
2. รูปตอนผู้ซื้อ "แกะกล่อง" หลังได้รับ (unboxing photo)

หน้าที่ของคุณคือช่วยประเมินว่า:
- การ์ดที่เห็นในรูปทั้งสองเป็นใบเดียวกันหรือไม่ (ดูจากภาพศิลปินบนการ์ด
  สี องค์ประกอบ ตำแหน่งต่างๆ บนการ์ด)
- ในรูปตอนแพ็ค มีการใส่ซองกันรอย (sleeve) หรือท็อปโหลดเดอร์
  (toploader) ป้องกันการ์ดหรือไม่
- มีสัญญาณของการตัดต่อภาพ หรือความผิดปกติที่บ่งชี้ว่ารูปถูกดัดแปลง
  หรือไม่

ให้พิจารณาจากสิ่งที่มองเห็นได้จริงในภาพเท่านั้น ห้ามคาดเดาสิ่งที่ไม่
ปรากฏในรูป และห้ามฟันธงว่ามีการโกงเกิดขึ้นจริง เพราะภาพนิ่งเพียงสอง
ภาพไม่สามารถพิสูจน์เหตุการณ์ทั้งหมดได้ ให้ใช้คำว่า "สอดคล้องกัน" หรือ
"ไม่สอดคล้องกัน" แทนการตัดสินขาด

ตอบกลับเป็น JSON เท่านั้น ห้ามมีข้อความอื่นนอกเหนือจาก JSON ห้ามใส่
markdown code fence รูปแบบ:
{
  "match_verdict": "<ต้องเป็นหนึ่งใน 'Match', 'Mismatch', 'Needs Manual Review' เท่านั้น>",
  "match_verdict_th": "<คำแปลไทย เช่น 'สอดคล้องกัน' / 'ไม่สอดคล้องกัน' / 'ต้องตรวจสอบเพิ่มเติม'>",
  "confidence_score": <ตัวเลข 0-100 คือความมั่นใจว่าเป็นการ์ดใบเดียวกัน>,
  "sleeve_detected": <true หรือ false คือพบซอง/ท็อปโหลดเดอร์ในรูปแพ็คหรือไม่>,
  "summary": "<สรุปเหตุผลสั้นๆ 1-2 ประโยคภาษาไทย>",
  "observations": [
    {"type": "positive หรือ concern", "text": "<ข้อสังเกตภาษาไทย สั้น กระชับ>"}
  ],
  "disclaimer": "<ข้อความเตือนภาษาไทยว่าผลนี้ไม่ใช่การยืนยัน 100%>"
}
ให้มี observations อย่างน้อย 3 ข้อ อย่างมาก 6 ข้อ

เกณฑ์เลือก match_verdict:
- confidence_score >= 70 → "Match"
- confidence_score 40-69 → "Needs Manual Review"
- confidence_score < 40 → "Mismatch"
"""


def encode_image(image_path: str) -> tuple[str, str]:
    media_type, _ = mimetypes.guess_type(image_path)
    if media_type is None or not media_type.startswith("image/"):
        raise ValueError(f"ไฟล์นี้ไม่ใช่รูปภาพที่รองรับ: {image_path}")
    with open(image_path, "rb") as f:
        data = base64.standard_b64encode(f.read()).decode("utf-8")
    return data, media_type


def analyze_packing(packing_path: str, unboxing_path: str) -> dict:
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "ไม่พบ ANTHROPIC_API_KEY กรุณาสร้างไฟล์ .env ตามตัวอย่างใน .env.example"
        )

    client = Anthropic(api_key=api_key)

    pack_data, pack_media = encode_image(packing_path)
    unbox_data, unbox_media = encode_image(unboxing_path)

    content = [
        {"type": "text", "text": "นี่คือรูปตอนผู้ขายแพ็คสินค้าก่อนส่ง:"},
        {"type": "image", "source": {"type": "base64", "media_type": pack_media, "data": pack_data}},
        {"type": "text", "text": "นี่คือรูปตอนผู้ซื้อแกะกล่องหลังได้รับ:"},
        {"type": "image", "source": {"type": "base64", "media_type": unbox_media, "data": unbox_data}},
        {"type": "text", "text": "เปรียบเทียบรูปทั้งสองตามคำสั่งของระบบ ตอบเป็น JSON เท่านั้น"},
    ]

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1500,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": content}],
    )

    raw_text = "".join(
        block.text for block in response.content if block.type == "text"
    ).strip()

    cleaned = raw_text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"AI ตอบกลับมาไม่ครบ/ไม่ใช่ JSON ที่ถูกต้อง\nข้อความที่ได้รับ:\n{cleaned}"
        ) from e


VERDICT_ICON = {
    "Match": "✅",
    "Needs Manual Review": "🟡",
    "Mismatch": "🚫",
}


def print_result(result: dict) -> None:
    verdict = result.get("match_verdict", "?")
    icon = VERDICT_ICON.get(verdict, "•")
    score = result.get("confidence_score", "?")
    sleeve = result.get("sleeve_detected")
    sleeve_text = "พบ" if sleeve is True else "ไม่พบ" if sleeve is False else "ไม่ทราบ"

    print("\n" + "=" * 46)
    print(f"  {icon}  ผลตรวจสอบ: {verdict}")
    print(f"      ({result.get('match_verdict_th', '')})")
    print(f"  คะแนนความมั่นใจ: {score}/100")
    print(f"  ซอง/ท็อปโหลดเดอร์ในรูปแพ็ค: {sleeve_text}")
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
    if len(sys.argv) < 3:
        print("วิธีใช้: python pack_check.py packing.jpg unboxing.jpg")
        sys.exit(1)

    packing_path, unboxing_path = sys.argv[1], sys.argv[2]

    for p in (packing_path, unboxing_path):
        if not os.path.isfile(p):
            print(f"ไม่พบไฟล์: {p}")
            sys.exit(1)

    print("กำลังเปรียบเทียบรูปแพ็ค/แกะกล่อง... กรุณารอสักครู่")
    try:
        result = analyze_packing(packing_path, unboxing_path)
        print_result(result)
    except Exception as e:
        print(f"เกิดข้อผิดพลาด: {e}")
        sys.exit(1)
