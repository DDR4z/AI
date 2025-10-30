import os, re, math, tempfile, subprocess, requests
from pathlib import Path
import streamlit as st
from gtts import gTTS
from PIL import Image
import imageio_ffmpeg

st.set_page_config(page_title="AI Clip Maker — Surefire", page_icon="🎬", layout="centered")
st.title("🎬 AI Clip Maker — Surefire (Pexels-only)")
st.caption("เสถียรที่สุด: ใช้ gTTS + Pexels API + FFmpeg (ไม่พึ่ง Hugging Face)")

# ---------- Helpers ----------
def split_script_to_prompts(text, n):
    s = re.split(r'[\n\r\.!?]+', text)
    s = [t.strip() for t in s if t.strip()]
    if not s:
        s = [text.strip()]
    out = []
    if len(s) <= n:
        out = (s + [s[-1]] * n)[:n]
    else:
        size = math.ceil(len(s)/n)
        for i in range(0, len(s), size):
            chunk = ' '.join(s[i:i+size])
            out.append(chunk)
        out = out[:n]
    return out

def pexels_fetch_images(api_key, prompts, save_dir, retries=3):
    saved = []
    headers = {"Authorization": api_key}
    for i, prompt in enumerate(prompts, 1):
        q = (prompt or "abstract background")[:60]
        ok = False
        last_err = None
        for r in range(retries):
            try:
                params = {"query": q, "per_page": 10, "orientation": "landscape"}
                resp = requests.get("https://api.pexels.com/v1/search", headers=headers, params=params, timeout=30)
                if resp.status_code == 200:
                    data = resp.json()
                    photos = data.get("photos") or []
                    if not photos:
                        last_err = "no candidates"; continue
                    photo = photos[0]
                    url = photo["src"].get("large2x") or photo["src"].get("large") or photo["src"].get("original")
                    if not url:
                        last_err = "no url"; continue
                    img = requests.get(url, timeout=30)
                    img.raise_for_status()
                    path = save_dir / f"auto_{i:03d}.jpg"
                    with open(path, "wb") as f:
                        f.write(img.content)
                    saved.append(path)
                    ok = True
                    break
                else:
                    last_err = f"{resp.status_code}"
            except Exception as e:
                last_err = str(e)
        if not ok:
            st.warning(f"Pexels ไม่พบภาพสำหรับ prompt #{i}: {q} ({last_err})")
    return saved

def build_video(images, audio_path, out_path, seconds_per_image):
    ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
    tmpdir = out_path.parent / "tmpframes"
    tmpdir.mkdir(parents=True, exist_ok=True)

    list_path = tmpdir / "list.txt"
    if list_path.exists():
        list_path.unlink()

    # Convert images to 1920x1080 cover and build concat list
    for idx, img_path in enumerate(images, 1):
        out_img = tmpdir / f"img{idx:03d}.jpg"
        cmd = [
            ffmpeg_path, "-y", "-i", str(img_path),
            "-vf", "scale=1920:1080:force_original_aspect_ratio=cover,crop=1920:1080",
            str(out_img)
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        with open(list_path, "a", encoding="utf-8") as f:
            f.write(f"file '{out_img.as_posix()}'\n")
            f.write(f"duration {seconds_per_image}\n")

    # Make silent video
    video_noaudio = tmpdir / "video_noaudio.mp4"
    cmd = [ffmpeg_path, "-y", "-f", "concat", "-safe", "0", "-i", str(list_path),
           "-r", "30", "-pix_fmt", "yuv420p", str(video_noaudio)]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    # Merge audio
    cmd = [ffmpeg_path, "-y", "-i", str(video_noaudio), "-i", str(audio_path),
           "-shortest", "-c:v", "libx264", "-c:a", "aac", "-b:a", "192k", str(out_path)]
    subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)

# ---------- UI ----------
default_script = "วันนี้เราจะให้ AI คิดภาพจากสคริปต์ แล้วรวมเป็นวิดีโออัตโนมัติด้วย Pexels + gTTS + FFmpeg"
script = st.text_area("สคริปต์", value=default_script, height=150)
lang = st.selectbox("ภาษาเสียงพูด (gTTS)", ["th", "en"], index=0)
seconds = st.slider("วินาทีต่อภาพ", min_value=2, max_value=12, value=4, step=1)
scenes = st.slider("จำนวนภาพ (ฉาก)", min_value=1, max_value=12, value=4, step=1)
filename = st.text_input("ชื่อไฟล์เอาต์พุต", value="ai-clip.mp4")

st.markdown("---")
st.subheader("ภาพประกอบ (เสถียรสุด)")
st.caption("แนะนำ: ใช้ Pexels API (เร็วและนิ่ง) หรืออัปโหลดภาพเอง")
mode = st.radio("เลือกแหล่งภาพ", ["Pexels API", "อัปโหลดภาพเอง"], index=0)

pexels_key = st.text_input("PEXELS_API_KEY", value=st.secrets.get("PEXELS_API_KEY", ""), type="password")
uploaded = st.file_uploader("อัปโหลดภาพ (หลายไฟล์ได้)", type=["jpg","jpeg","png"], accept_multiple_files=True)

go = st.button("🚀 สร้างคลิป")

if go:
    if mode == "Pexels API" and not pexels_key:
        st.error("กรุณาใส่ PEXELS_API_KEY ก่อน หรือสลับไปโหมดอัปโหลดภาพเอง")
        st.stop()

    with st.spinner("กำลังสร้างคลิป..."):
        with tempfile.TemporaryDirectory() as td:
            tmpdir = Path(td)
            input_dir = tmpdir / "input_images"
            output_dir = tmpdir / "output"
            input_dir.mkdir(parents=True, exist_ok=True)
            output_dir.mkdir(parents=True, exist_ok=True)

            # 1) Images
            prompts = split_script_to_prompts(script, scenes)
            saved_paths = []
            if mode == "Pexels API":
                saved_paths = pexels_fetch_images(pexels_key, prompts, input_dir)
            else:
                if not uploaded:
                    st.error("ยังไม่ได้อัปโหลดภาพ")
                    st.stop()
                for f in uploaded:
                    p = input_dir / f.name
                    p.write_bytes(f.read())
                    saved_paths.append(p)
            if not saved_paths:
                st.error("ไม่มีภาพให้ทำวิดีโอ (Pexels ไม่พบภาพ และไม่ได้อัปโหลดเอง)")
                st.stop()

            # 2) TTS
            audio_mp3 = output_dir / "audio.mp3"
            try:
                t = gTTS(text=script, lang=lang)
                t.save(str(audio_mp3))
            except Exception as e:
                st.error(f"สร้างเสียงล้มเหลว: {e}")
                st.stop()

            # 3) Build video
            out_mp4 = output_dir / filename
            try:
                build_video(saved_paths, audio_mp3, out_mp4, seconds)
            except Exception as e:
                st.error(f"รวมวิดีโอล้มเหลว: {e}")
                st.stop()

            # 4) Download
            st.success("สำเร็จ! ดาวน์โหลดไฟล์ด้านล่าง")
            with open(out_mp4, "rb") as f:
                st.download_button("⬇️ ดาวน์โหลด MP4", f, file_name=filename, mime="video/mp4")
            st.video(str(out_mp4))
