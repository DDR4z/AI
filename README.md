# AI Clip Maker — Surefire (Pexels-only)

รุ่นเสถียรสุด: ไม่ใช้ Hugging Face — อาศัยเฉพาะ
- gTTS (สร้างเสียง, ไทย/อังกฤษ)
- Pexels API (ดึงภาพสต็อกตามข้อความ)
- FFmpeg ผ่าน imageio-ffmpeg (รวมภาพ+เสียงเป็น MP4)

## Deploy บน Streamlit Cloud
1) สร้าง GitHub repo แล้วอัปโหลดไฟล์:
   - `app.py`
   - `requirements.txt`
   - `README.md`
2) ไป https://share.streamlit.io → Deploy App → ชี้ไปที่ repo (`app.py`)
3) ที่หน้า App → Settings → Secrets ใส่ค่า:
   ```toml
   PEXELS_API_KEY = "xxxxxxxxxxxxxxxxxxxxx"
   ```

## วิธีใช้งาน
- ใส่สคริปต์ → ระบุจำนวนฉาก → โหมดภาพ = Pexels หรืออัปโหลดเอง
- กด 🚀 สร้างคลิป → ดาวน์โหลด MP4

## หมายเหตุ
- ถ้า Pexels หาไม่เจอ ระบบจะแจ้งเตือน เพื่อให้เปลี่ยนคีย์เวิร์ด/อัปโหลดภาพเอง
- แนะนำปรับสคริปต์เป็นประโยคสั้น ๆ เพื่อให้ดึงภาพตรงประเด็นต่อฉาก
