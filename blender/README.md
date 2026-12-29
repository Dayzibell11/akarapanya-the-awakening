# ปกป้อง VS มิน — อนิเมชันต่อสู้ 3D (Blender)

ฉากดวลบนดาดฟ้าจากบท m1 ของเกม ใช้ตัวละคร ริก และท่าต่อสู้จากเกม แล้ว remodel ใหม่ตามภาพปก `cover.webp`

| ไฟล์ | คืออะไร |
|---|---|
| `akarapanya_duel.mp4` | วิดีโอเสร็จแล้ว 1080p 24fps (ภาพ 3D เรนเดอร์ 720p แล้วขยาย) |
| `akarapanya_duel.blend` | ฉากเต็ม Blender 5.x เท็กซ์เจอร์ฝังในไฟล์ เปิดแล้วกดเล่น/เรนเดอร์ได้เลย |
| `scripts/` | สคริปต์ที่สร้างทุกอย่างใหม่ตั้งแต่ต้น |

## สิ่งที่ remodel
- ผมใหม่ทั้งหัว (กลีบผม 3D แกว่งตามการเคลื่อนไหวและลม), เสื้อแขนบาน ชายเสื้อพอง รอยยับ, กางเกงขาบาน
- เข็มขัด+หัวเข็มขัด 3D, เข็มกลัดคริสตัล (ฟ้า/ทอง), ผ้าพันแขนพร้อมเส้นพลังเรืองแสง
- วัสดุเซลเชดสองโทน + เส้นขอบ, สีหน้าและลิปซิงก์จากข้อมูลเสียงพากย์ในเกม

## แก้แล้วเรนเดอร์ใหม่
แก้คิวบู๊/กล้อง/จังหวะ slow ที่ `scripts/choreo.py`, เอฟเฟกต์ที่ `build.py`, หน้าตาตัวละครที่ `chars.py`

```bash
pip install bpy numpy opencv-python-headless pillow fonttools brotli
export AKP_WORK=/tmp/akp GODOT=/path/to/Godot_v4.5
cd blender/scripts
bash extract/extract.sh                    # แกะของจากไฟล์เกม
python3 chars.py && python3 build.py       # -> $AKP_WORK/duel.blend
python3 render.py 1 759 1 100 8            # เฟรมเริ่ม จบ step ขนาด% samples (100 = 1080p แท้)
python3 post.py out.mp4                    # ตกแต่งภาพ ซับ เสียง
```
เอฟเฟกต์ในขั้น `post.py` (เส้นความเร็ว impact frame แสงฟุ้ง ซับ เสียง) ไม่ได้อยู่ใน `.blend`

## เครดิต
VOICEVOX:離途 (ปกป้อง) VOICEVOX:玄野武宏 (มิน) · เพลง Fragile Symphony — yoru454 (Suno), Battle Theme A — cynicmusic (CC0) · เสียงประกอบ Kenney / OpenGameArt (CC0) · โมเดลฐาน VRoid Studio sample (CC0) · ท่า CMU Motion Capture (mocap.cs.cmu.edu, NSF EIA-0196217) และ Quaternius (CC0) · ฟอนต์ Kanit (OFL)

เอฟเฟกต์น้ำแข็ง/พลังทองสร้างใหม่ทั้งหมดในสคริปต์ ไม่ได้ใช้ภาพ VFX ของ KanaWorks
