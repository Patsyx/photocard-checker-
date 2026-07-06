# PC Check — AI Photocard Verifier (ฉบับรันในเครื่องด้วย VS Code)

โปรเจกต์นี้ใช้ AI ของ Claude ช่วยดูรูป photo card แล้ววิเคราะห์
สัญญาณคุณภาพภาพเบื้องต้น (ความคมชัด สี ขอบตัด ลาย moiré) เพื่อช่วย
สังเกตว่าการ์ดมีลักษณะน่าสงสัยหรือไม่ **ไม่ใช่การยืนยันของแท้ 100%**

---

## ขั้นตอนที่ 1: ติดตั้ง Python

1. ไปที่ https://www.python.org/downloads/
2. ดาวน์โหลดเวอร์ชันล่าสุด (3.11 ขึ้นไป) แล้วติดตั้ง
3. **สำคัญมาก (Windows):** ตอนติดตั้ง ให้ติ๊กช่อง "Add python.exe to PATH" ก่อนกด Install
4. เช็คว่าติดตั้งสำเร็จ เปิด Terminal (หรือ Command Prompt) แล้วพิมพ์:
   ```
   python --version
   ```
   ถ้าขึ้นเลขเวอร์ชัน เช่น `Python 3.12.1` แปลว่าสำเร็จ

## ขั้นตอนที่ 2: ติดตั้ง VS Code และ Extension

1. ดาวน์โหลด VS Code จาก https://code.visualstudio.com/ (ถ้ายังไม่มี)
2. เปิด VS Code → ไปที่แท็บ Extensions (ไอคอนสี่เหลี่ยมด้านซ้าย) → ค้นหา
   "Python" (ของ Microsoft) → กด Install

## ขั้นตอนที่ 3: เปิดโปรเจกต์นี้ใน VS Code

1. แตกไฟล์/วางโฟลเดอร์ `photocard-checker` ไว้ที่ไหนก็ได้ในเครื่อง เช่น Desktop
2. เปิด VS Code → File → Open Folder → เลือกโฟลเดอร์ `photocard-checker`

## ขั้นตอนที่ 4: สร้าง Virtual Environment (พื้นที่แยกสำหรับโปรเจกต์นี้)

เปิด Terminal ใน VS Code (เมนู Terminal → New Terminal) แล้วพิมพ์:

**Mac/Linux:**
```
python3 -m venv venv
source venv/bin/activate
```

**Windows:**
```
python -m venv venv
venv\Scripts\activate
```

ถ้าสำเร็จ จะเห็น `(venv)` ขึ้นหน้า prompt ใน terminal

## ขั้นตอนที่ 5: ติดตั้งไลบรารีที่ต้องใช้

ใน terminal เดิม (ที่มี `(venv)` แล้ว) พิมพ์:
```
pip install -r requirements.txt
```

## ขั้นตอนที่ 6: สมัครและใส่ Anthropic API Key

1. ไปที่ https://console.anthropic.com/ แล้วสมัครสมาชิก (แยกจาก claude.ai ที่ใช้แชท)
2. ไปที่เมนู "API Keys" → กด "Create Key" → คัดลอกคีย์ที่ได้ (ขึ้นต้นด้วย `sk-ant-...`)
   *หมายเหตุ: การใช้ API จะคิดเงินตามปริมาณการใช้งาน แยกจากค่าสมาชิก Claude Pro*
3. ในโฟลเดอร์โปรเจกต์ ให้คัดลอกไฟล์ `.env.example` แล้วเปลี่ยนชื่อเป็น `.env`
4. เปิดไฟล์ `.env` แล้วแทนที่ด้วยคีย์จริงของคุณ:
   ```
   ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxxxxxxxxxxxxx
   ```
5. บันทึกไฟล์ (ไฟล์ `.env` จะไม่ถูกอัปโหลดขึ้น GitHub ถ้าคุณใช้ git — เพราะเป็นข้อมูลลับ)

## ขั้นตอนที่ 7: รันโปรแกรม

นำรูป photo card ที่ต้องการตรวจไปวางในโฟลเดอร์นี้ เช่น `front.jpg` และ
`back.jpg` แล้วรันใน terminal:
```
python checker.py front.jpg back.jpg
```
(ถ้ามีแค่รูปหน้า พิมพ์ `python checker.py front.jpg` ก็ได้)

โปรแกรมจะพิมพ์ผลออกมาเป็นหมวด **Likely Authentic / Suspicious / Needs
Manual Review** พร้อมคะแนนความมั่นใจและข้อสังเกตในเทอร์มินัล

---

## โครงสร้างไฟล์

```
photocard-checker/
├── checker.py        <- โค้ดหลัก
├── requirements.txt   <- รายชื่อไลบรารีที่ต้องติดตั้ง
├── .env.example        <- ตัวอย่างไฟล์เก็บ API key
├── .env                <- ไฟล์จริงที่คุณสร้างเอง (ห้าม commit)
└── README.md            <- ไฟล์นี้
```

## AI ตัวที่ 1 แบบ API Server (สำหรับทีมที่จะทำ Next.js/frontend เอง)

ถ้ามีคนในทีมจะสร้าง frontend เอง (เช่นตาม UI/UX spec ที่ได้รับมา) ใช้
ไฟล์ `api_server.py` เป็น backend ได้เลย — ใช้ logic วิเคราะห์เดียวกับ
`checker.py` แค่ห่อเป็น web API

**รันเซิร์ฟเวอร์:**
```
python api_server.py
```
จะเปิดที่ `http://localhost:5000`

**Endpoint:** `POST /api/check-card`
- รับแบบ `multipart/form-data`
- field `front` (จำเป็น), field `back` (ไม่บังคับ)
- คืนค่า JSON พร้อม `confidence_score`, `verdict`, `verdict_th`,
  `summary`, `observations`, `disclaimer` — ตรงกับที่ frontend
  ต้องการแสดงผลได้ทันที

**ทดสอบง่ายๆ ด้วย curl:**
```
curl -F front=@front.jpg http://localhost:5000/api/check-card
```

**หมายเหตุ:** ตอนนี้ backend รันในเครื่อง (localhost) เท่านั้น ถ้า
frontend จะเรียกจากเครื่องอื่นหรือจาก production ต้อง deploy
`api_server.py` ขึ้นเซิร์ฟเวอร์จริงก่อน (เช่น Render, Railway) และ
แก้ URL ใน frontend ให้ตรงกับที่ deploy ไว้

## AI ตัวที่ 2 — Packing / Unboxing Verifier (ต้นแบบ)

ไฟล์ `pack_check.py` เปรียบเทียบ "รูปตอนแพ็ค" กับ "รูปตอนแกะกล่อง"
เพื่อดูว่าเป็นการ์ดใบเดียวกันหรือไม่ และมีการใส่ซอง/ท็อปโหลดเดอร์
หรือไม่ — เป็น**ต้นแบบที่ใช้รูปภาพแทนวิดีโอ** (เวอร์ชันเต็มที่รองรับ
วิดีโอจริงเป็นแผนพัฒนาต่อในอนาคต)

วิธีใช้:
```
python pack_check.py packing.jpg unboxing.jpg
```
- `packing.jpg` = รูปตอนผู้ขายแพ็คสินค้า (เห็นการ์ดชัด เห็นซอง/ท็อปโหลดเดอร์ถ้ามี)
- `unboxing.jpg` = รูปตอนผู้ซื้อแกะกล่องได้รับสินค้า

ผลลัพธ์จะเป็นหมวด **Match / Mismatch / Needs Manual Review** พร้อม
คะแนนความมั่นใจและข้อสังเกต

## เชื่อมกับ UI/เว็บที่มีอยู่แล้ว (API Server)

ถ้าเพื่อนอยากเอา AI ทั้ง 2 ตัวไปต่อกับ UI ที่มีอยู่แล้ว (เว็บไซต์)
ใช้ไฟล์ `api_server.py` — มันห่อ AI ทั้งสองไว้เป็น REST API ที่ UI ไหน
ก็เรียกได้ ไม่ต้องยุ่งกับโค้ด Python เลย

**รันเซิร์ฟเวอร์:**
```
python api_server.py
```
จะรันที่ `http://localhost:5000`

**Endpoint ที่มี:**

1. `POST /api/check-card` — ตรวจของแท้/ปลอม
   ส่งไฟล์แบบ `multipart/form-data`:
   - `front` (จำเป็น)
   - `back` (ไม่จำเป็น)

2. `POST /api/check-packing` — ตรวจแพ็ค/แกะกล่อง
   ส่งไฟล์แบบ `multipart/form-data`:
   - `packing` (จำเป็น)
   - `unboxing` (จำเป็น)

**ตัวอย่างเรียกจาก JavaScript ฝั่งหน้าเว็บ:**
```javascript
const formData = new FormData();
formData.append("front", frontFileInput.files[0]);

const res = await fetch("http://localhost:5000/api/check-card", {
  method: "POST",
  body: formData,
});
const result = await res.json();
console.log(result);
```

⚠️ **ข้อควรระวัง:** เซิร์ฟเวอร์นี้ตั้งไว้สำหรับทดสอบในเครื่อง (development)
เท่านั้น ยังไม่มีระบบจำกัดการเรียกใช้งาน ถ้าจะเอาขึ้นใช้งานจริงบน
อินเทอร์เน็ต ต้อง deploy บนเซิร์ฟเวอร์จริง (เช่น Render, Railway) และ
เพิ่มระบบ rate limiting/authentication ก่อน ไม่งั้นใครก็เรียกได้ไม่
จำกัดและเปลืองเครดิต API ของคุณ

## ขั้นต่อไปที่แนะนำ (เมื่อคล่องแล้ว)

- เพิ่มโหมดเปรียบเทียบสองรูป (การ์ดที่สงสัย vs การ์ดที่ยืนยันแท้แล้ว)
- เก็บรวบรวมรูปการ์ดแท้ที่ยืนยันแล้วให้ได้เยอะๆ เพื่อใช้เป็นข้อมูลอ้างอิง
- ทำเป็นหน้าเว็บง่ายๆ ด้วย Flask หรือ Streamlit แทนการรันผ่าน terminal

## แผนงานระยะยาว (สเปคเต็มจากทีม)

โปรเจกต์นี้ตอนนี้มี 2 ส่วนต้นแบบแล้ว:

1. **Photocard authenticity AI** (`checker.py`) — วิเคราะห์รูปหน้า/หลัง
   ให้ผลเป็น Likely Authentic / Suspicious / Needs Manual Review
   รองรับการเทียบกับรูปอ้างอิงในโฟลเดอร์ `references/` ด้วย
2. **Packing / unboxing verification AI** (`pack_check.py`) — ต้นแบบ
   ที่เทียบรูปแพ็ค/แกะกล่อง 1 ภาพต่อฝั่ง แทนวิดีโอเต็มรูปแบบ

**สิ่งที่ยังไม่ได้ทำ (เวอร์ชันโปรดักต์จริงในอนาคต):**
- รองรับอัปโหลดวิดีโอจริง + ดึงเฟรมอัตโนมัติ (ต้องใช้ ffmpeg/OpenCV)
- ระบบเก็บไฟล์วิดีโอบน cloud storage
- ระบบผู้ใช้แยกผู้ขาย/ผู้ซื้อ พร้อมเชื่อมกับออเดอร์จริง
- ฐานข้อมูลเก็บ: รูปหน้า/หลังการ์ด, วิดีโอแพ็ค, วิดีโอแกะกล่อง,
  คะแนนจาก AI, ผลตัดสินสุดท้าย, หลักฐานประกอบการเคลม
