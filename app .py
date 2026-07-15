"""
PC Check — เวอร์ชันเว็บ (Streamlit)

รันทดสอบในเครื่องตัวเอง:
    streamlit run app.py

พอ deploy ขึ้น Streamlit Community Cloud แล้ว เพื่อนจะเข้าใช้งานได้
ผ่านลิงก์เว็บโดยตรง ไม่ต้องติดตั้งอะไรเลย
"""

import base64
import json
import os

import streamlit as st
from anthropic import Anthropic

st.set_page_config(page_title="PC Check — AI Photocard Verifier", page_icon="✧")

SYSTEM_PROMPT = """คุณเป็นผู้ช่วยวิเคราะห์คุณภาพภาพของ photo card ศิลปิน K-pop
เพื่อช่วยผู้สะสมสังเกตสัญญาณเบื้องต้นที่ "อาจ" บ่งชี้ว่าการ์ดเป็นของ
ก็อปปี้/พิมพ์ซ้ำ (bootleg) เทียบกับการ์ดแท้จากค่าย ผู้ใช้อาจส่งมาแค่
รูปหน้า หรือทั้งหน้าและหลัง

ให้พิจารณาเฉพาะสิ่งที่สังเกตได้จากคุณภาพภาพเท่านั้น เช่น:
- ความคมชัดของภาพพิมพ์ ตัวหนังสือ และโลโก้ค่าย
- ความแม่นยำของสีเมื่อเทียบกับโทนสีที่สมจริง
- ความเรียบร้อยของขอบการ์ดและรูปร่างมุมการ์ด (corner shape)
- ลักษณะแสงสะท้อนบนผิวการ์ด (surface reflection)
- ตำแหน่งโลโก้/ตัวหนังสือว่าเยื้องหรือผิดสัดส่วนหรือไม่
- ลาย moiré หรือสัญญาณว่าเป็นภาพถ่ายซ้ำจากหน้าจอ/สำเนา
- ถ้ามีรูปด้านหลัง: ความสอดคล้องของดีไซน์ด้านหลังกับมาตรฐานการ์ดค่าย
- ร่องรอยการตัดต่อ/แก้ไขภาพ

ห้ามอ้างว่ารู้จักดีไซน์การ์ดจริงของศิลปินคนใดคนหนึ่งโดยเฉพาะ เพราะไม่มี
ฐานข้อมูลอ้างอิง เตือนผู้ใช้เสมอว่านี่คือการประเมินเบื้องต้น ไม่ใช่การ
ยืนยันความแท้

ตอบกลับเป็น JSON เท่านั้น ห้ามมีข้อความอื่นนอกเหนือจาก JSON ห้ามใส่
markdown code fence รูปแบบ:
{
  "confidence_score": <0-100>,
  "verdict": "<'Likely Authentic' หรือ 'Suspicious' หรือ 'Needs Manual Review'>",
  "verdict_th": "<คำแปลไทย>",
  "summary": "<สรุป 1-2 ประโยค>",
  "observations": [{"type": "positive หรือ concern", "text": "<ข้อสังเกต>"}],
  "disclaimer": "<คำเตือนภาษาไทย เขียนโทนมืออาชีพ เช่น 'ผลลัพธ์เป็นการประเมินเชิงเทคนิคเบื้องต้น แนะนำให้ตรวจสอบเพิ่มเติมก่อนตัดสินใจซื้อขาย' — ต้องคงความหมายว่านี่ไม่ใช่การยืนยันความแท้แบบเบ็ดเสร็จ แต่ไม่ต้องพูดว่า 'ไม่ใช่ 100%' ตรงๆ>"
}
ให้มี observations 3-7 ข้อ
เกณฑ์: >=70 Likely Authentic, 40-69 Needs Manual Review, <40 Suspicious
"""

VERDICT_COLOR = {
    "Likely Authentic": "🟢",
    "Needs Manual Review": "🟡",
    "Suspicious": "🔴",
}


def analyze(front_bytes, front_type, back_bytes=None, back_type=None) -> dict:
    api_key = st.secrets.get("ANTHROPIC_API_KEY") or os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError("ไม่พบ ANTHROPIC_API_KEY — ต้องตั้งค่าใน Streamlit secrets ก่อนใช้งาน")

    client = Anthropic(api_key=api_key)

    content = [
        {"type": "text", "text": "นี่คือรูปด้านหน้าของการ์ดที่ต้องการตรวจสอบ:"},
        {"type": "image", "source": {"type": "base64", "media_type": front_type,
                                      "data": base64.standard_b64encode(front_bytes).decode("utf-8")}},
    ]
    if back_bytes:
        content.append({"type": "text", "text": "นี่คือรูปด้านหลังของการ์ดใบเดียวกัน:"})
        content.append({"type": "image", "source": {"type": "base64", "media_type": back_type,
                                                      "data": base64.standard_b64encode(back_bytes).decode("utf-8")}})
    content.append({"type": "text", "text": "วิเคราะห์รูป photo card นี้ตามคำสั่งของระบบ ตอบเป็น JSON เท่านั้น"})

    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=1500,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": content}],
    )
    raw_text = "".join(b.text for b in response.content if b.type == "text").strip()
    cleaned = raw_text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(cleaned)


st.title("✧ PC Check")
st.caption("นี่คือเวอร์ชันทดลองของระบบวิเคราะห์และตรวจสอบความแท้ของโฟโต้การ์ดศิลปิน โดยประเมินจากคุณภาพงานพิมพ์ รายละเอียดของภาพ และองค์ประกอบต่าง ๆ บนการ์ด เพื่อช่วยระบุเบื้องต้นว่าการ์ดเป็นของแท้หรือของปลอม
")
st.caption("ผลลัพธ์เป็นการประเมินเชิงเทคนิคเบื้องต้น เหมาะสำหรับใช้ประกอบการตัดสินใจร่วมกับการตรวจสอบเพิ่มเติม")

front_file = st.file_uploader("อัปโหลดรูปหน้าการ์ด", type=["jpg", "jpeg", "png", "webp"])
back_file = st.file_uploader("อัปโหลดรูปหลังการ์ด (ไม่บังคับ)", type=["jpg", "jpeg", "png", "webp"])

if st.button("วิเคราะห์การ์ด", type="primary", disabled=front_file is None):
    with st.spinner("กำลังวิเคราะห์รูปภาพ..."):
        try:
            back_bytes = back_file.getvalue() if back_file else None
            back_type = back_file.type if back_file else None
            result = analyze(front_file.getvalue(), front_file.type, back_bytes, back_type)

            verdict = result.get("verdict", "?")
            icon = VERDICT_COLOR.get(verdict, "⚪")
            st.subheader(f"{icon} {verdict} — {result.get('verdict_th', '')}")
            st.metric("คะแนนความมั่นใจ", f"{result.get('confidence_score', '?')}/100")
            st.write(result.get("summary", ""))

            for obs in result.get("observations", []):
                mark = "✅" if obs.get("type") == "positive" else "⚠️"
                st.write(f"{mark} {obs.get('text', '')}")

            st.info(result.get("disclaimer", ""))
        except Exception as e:
            st.error(f"เกิดข้อผิดพลาด: {e}")

if front_file:
    st.image(front_file, caption="รูปหน้าการ์ด", width=250)
if back_file:
    st.image(back_file, caption="รูปหลังการ์ด", width=250)
