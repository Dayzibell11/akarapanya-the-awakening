#!/usr/bin/env bash
# แกะโมเดล ท่า เท็กซ์เจอร์ และเสียงจากไฟล์เกมใน repo นี้ -> $AKP_WORK   (ต้องมี Godot 4.5: ตั้ง GODOT=path)
set -e
: "${AKP_WORK:?ตั้ง AKP_WORK ก่อน}" "${GODOT:?ตั้ง GODOT ก่อน}"
H=$(cd "$(dirname "$0")" && pwd); R=$H/../../..; mkdir -p "$AKP_WORK"/src/{tex,sfx} "$AKP_WORK/pck"
cat "$R"/game-2ccdd322a33b.bin "$R"/game-5f423517bbc3.bin "$R"/game-5f275ce4bbd7.bin > "$AKP_WORK/index.pck"
python3 "$H/unpck.py" "$AKP_WORK/index.pck" "$AKP_WORK/pck" > /dev/null
xvfb-run -a "$GODOT" --rendering-method gl_compatibility --audio-driver Dummy --main-pack "$AKP_WORK/index.pck" --script "$H/export_models.gd"
"$GODOT" --headless --main-pack "$AKP_WORK/index.pck" --script "$H/export_audio.gd"
python3 "$H/../bake_clips.py"
