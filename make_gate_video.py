#!/usr/bin/env python3
"""
Custom GATE Exam & Physics Wallah Advertisement Short
- Generates 9:16 vertical high-retention video
- Dynamic 3D scenes: Study desk, IIT campus, PW smart classroom, PSU Engineer
- Indian neural narration (en-IN-PrabhatNeural)
- Kinetic animated subtitles with high-contrast yellow emphasis
- Auto-uploads directly to YouTube channel and deletes local video assets upon verification
"""

import os
import sys
import json
import math
import asyncio
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
FINAL_DIR = BASE_DIR / "final"
OUTPUT_DIR = BASE_DIR / "output"
FINAL_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

FFMPEG_BIN = "/opt/homebrew/bin/ffmpeg"
EDGE_TTS_BIN = str(BASE_DIR / ".venv" / "bin" / "edge-tts")

FONT_PATH = "/System/Library/Fonts/Supplemental/Impact.ttf"
if not os.path.exists(FONT_PATH):
    FONT_PATH = "/System/Library/Fonts/Helvetica.ttc"

FONT_BADGE = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
if not os.path.exists(FONT_BADGE):
    FONT_BADGE = FONT_PATH

GATE_TOPIC = {
    "id": "gate_exam_pw",
    "title": "How AIR 1 Cracks the GATE Exam 🔥 | Physics Wallah #shorts",
    "hook": "If you are preparing for GATE, 90% of students quit before November because of unstructured study. Stop wasting your prime engineering years.",
    "script": [
        ("If you are preparing for GATE, 90% of students quit before November because of unstructured study. Stop wasting your prime engineering years.", 6.6, "gate_study", "push_in"),
        ("Expensive offline coaching charges over 1 lakh rupees with zero personalized doubt clearing, leaving brilliant students stranded.", 5.8, "gate_study", "zoom_out"),
        ("This is where Physics Wallah changed the game. PW's GATE batches bring India's topmost faculties right on your screen at a fraction of offline fees.", 7.2, "gate_pw", "pan_right"),
        ("Get live interactive lectures, curated daily practice problems, 24/7 AI doubt engine, and India's highest-rated national test series.", 6.8, "gate_pw", "push_in"),
        ("Whether your dream is a high-paying Maharatna PSU job or an M.Tech seat in IIT Bombay, consistency with PW brings AIR 1 within your reach.", 7.1, "gate_iit", "pan_left"),
        ("Start your GATE journey with Physics Wallah today. Enroll now and claim your engineering dream!", 4.8, "gate_success", "bounce_in")
    ],
    "keywords": {
        "GATE", "90%", "QUIT", "NOVEMBER", "UNSTRUCTURED", "PRIME", "ENGINEERING",
        "OFFLINE", "COACHING", "1 LAKH", "PHYSICS", "WALLAH", "PW'S", "FACULTIES",
        "LIVE", "LECTURES", "PRACTICE", "AI", "DOUBT", "TEST", "SERIES",
        "PSU", "IIT", "BOMBAY", "AIR 1", "ENROLL", "TODAY", "DREAM"
    },
    "tags": ["#shorts", "#GATE", "#gateexam", "#physicswallah", "#pw", "#iit", "#psu", "#engineering", "#motivation"]
}

SCENE_MAP = {
    "gate_study": ASSETS_DIR / "scene_gate_study.jpg",
    "gate_iit": ASSETS_DIR / "scene_gate_iit.jpg",
    "gate_pw": ASSETS_DIR / "scene_gate_pw.jpg",
    "gate_success": ASSETS_DIR / "scene_gate_success.jpg",
    "avatar_face": ASSETS_DIR / "avatar_face.jpg"
}

async def generate_gate_voiceover(script_segments, out_audio_path):
    full_text = " ".join([seg[0] for seg in script_segments])
    temp_vtt = out_audio_path.with_suffix(".vtt")
    
    cmd = [
        EDGE_TTS_BIN,
        "--text", full_text,
        "--voice", "en-IN-PrabhatNeural",
        "--rate", "+4%",
        "--write-media", str(out_audio_path),
        "--write-subtitles", str(temp_vtt)
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"edge-tts failed: {proc.stderr}")

    probe = subprocess.run([FFMPEG_BIN, "-i", str(out_audio_path)], capture_output=True, text=True)
    duration = 38.0
    for line in probe.stderr.splitlines():
        if "Duration:" in line:
            parts = line.split("Duration:")[1].split(",")[0].strip().split(":")
            duration = float(parts[0]) * 3600 + float(parts[1]) * 60 + float(parts[2])
            break

    timed_subs = []
    if temp_vtt.exists():
        blocks = temp_vtt.read_text(encoding="utf-8").strip().split("\n\n")
        for b in blocks:
            lines = [l.strip() for l in b.splitlines() if l.strip()]
            time_line, text_lines = None, []
            for l in lines:
                if "-->" in l:
                    time_line = l
                elif time_line and not l.isdigit():
                    text_lines.append(l)
            if time_line and text_lines:
                start_str, end_str = [x.strip() for x in time_line.split("-->")]
                def p_time(s):
                    s = s.replace(",", ".")
                    p = s.split(":")
                    if len(p) == 3: return float(p[0]) * 3600 + float(p[1]) * 60 + float(p[2])
                    return float(p[0]) * 60 + float(p[1])
                timed_subs.append((p_time(start_str), p_time(end_str), " ".join(text_lines)))

    return duration, timed_subs

def build_schedule(script_segments, total_duration):
    schedule = []
    total_weights = sum(s[1] for s in script_segments)
    curr = 0.0
    for idx, seg in enumerate(script_segments):
        text, weight, scene_key, motion_type = seg
        seg_duration = (weight / total_weights) * total_duration
        schedule.append({
            "idx": idx,
            "scene_key": scene_key,
            "motion": motion_type,
            "start": curr,
            "end": curr + seg_duration,
            "text": text
        })
        curr += seg_duration
    return schedule

def get_scene_frame(scene_img, t_rel, dur, motion_type, target_w=1080, target_h=1920):
    sw, sh = scene_img.size
    base_scale = max(target_w / sw, target_h / sh) * 1.08
    nw, nh = int(sw * base_scale), int(sh * base_scale)
    progress = max(0.0, min(1.0, t_rel / max(0.1, dur)))

    if motion_type == "push_in":
        zoom = 1.0 + 0.16 * progress
        pan_x = int(25 * math.sin(progress * math.pi))
        pan_y = int(20 * progress)
    elif motion_type == "zoom_out":
        zoom = 1.18 - 0.14 * progress
        pan_x = int(25 * math.cos(progress * math.pi))
        pan_y = int(-15 * progress)
    elif motion_type == "pan_right":
        zoom = 1.12
        pan_x = int(-80 + 160 * progress)
        pan_y = int(15 * math.sin(progress * 2 * math.pi))
    elif motion_type == "pan_left":
        zoom = 1.12
        pan_x = int(80 - 160 * progress)
        pan_y = int(15 * math.cos(progress * 2 * math.pi))
    elif motion_type == "bounce_in":
        zoom = 1.06 + 0.05 * math.sin(progress * 4 * math.pi)
        pan_x = int(15 * math.sin(progress * 3 * math.pi))
        pan_y = int(10 * math.cos(progress * 3 * math.pi))
    else:
        zoom = 1.05 + 0.05 * progress
        pan_x, pan_y = 0, 0

    zw, zh = int(nw * zoom), int(nh * zoom)
    scaled = scene_img.resize((zw, zh), Image.Resampling.BILINEAR)
    crop_x = max(0, min(zw - target_w, (zw - target_w) // 2 + pan_x))
    crop_y = max(0, min(zh - target_h, (zh - target_h) // 2 + pan_y))
    return scaled.crop((crop_x, crop_y, crop_x + target_w, crop_y + target_h))

def render_gate_short(audio_path, duration, timed_subs, out_video_path):
    width, height = 1080, 1920
    fps = 30
    total_frames = int(duration * fps)

    print("Loading GATE scene assets...")
    loaded_scenes = {}
    for k, p in SCENE_MAP.items():
        if p.exists():
            loaded_scenes[k] = Image.open(p).convert("RGB")
        else:
            fallback = ASSETS_DIR / "character.jpg"
            loaded_scenes[k] = Image.open(fallback).convert("RGB")

    schedule = build_schedule(GATE_TOPIC["script"], duration)
    font_sub = ImageFont.truetype(FONT_PATH, 58)

    # Energetic motivational background synth bed
    mixed_audio = OUTPUT_DIR / "gate_voice_mixed.mp3"
    print("Mixing motivational background audio...")
    mix_cmd = [
        FFMPEG_BIN, "-y",
        "-i", str(audio_path),
        "-f", "lavfi",
        "-i", "aevalsrc=0.035*sin(2*PI*130.81*t)+0.025*sin(2*PI*196.00*t)+0.02*sin(2*PI*261.63*t):s=24000",
        "-filter_complex",
        "[0:a]volume=1.0[v]; [1:a]volume=0.20,afade=t=in:ss=0:d=1,afade=t=out:st=35:d=2[bg]; [v][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
        "-map", "[aout]",
        "-c:a", "libmp3lame",
        "-b:a", "192k",
        str(mixed_audio)
    ]
    subprocess.run(mix_cmd, capture_output=True)
    if not mixed_audio.exists():
        mixed_audio = audio_path

    ffmpeg_cmd = [
        FFMPEG_BIN, "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-s", f"{width}x{height}",
        "-pix_fmt", "rgb24",
        "-r", str(fps),
        "-i", "-",
        "-i", str(mixed_audio),
        "-c:v", "libx264",
        "-preset", "faster",
        "-crf", "21",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        str(out_video_path)
    ]

    pipe = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    print(f"Rendering {total_frames} frames ({duration:.1f}s) for GATE Video...")

    crossfade_dur = 0.35
    keywords_set = GATE_TOPIC["keywords"]

    for f in range(total_frames):
        t = f / fps

        active_scene = schedule[0]
        next_scene = None
        for i, s in enumerate(schedule):
            if s["start"] <= t <= s["end"]:
                active_scene = s
                if i + 1 < len(schedule):
                    next_scene = schedule[i + 1]
                break

        t_rel = t - active_scene["start"]
        dur = active_scene["end"] - active_scene["start"]
        cur_img = loaded_scenes.get(active_scene["scene_key"], loaded_scenes["gate_study"])

        frame = get_scene_frame(cur_img, t_rel, dur, active_scene["motion"], width, height)

        time_to_end = active_scene["end"] - t
        if next_scene and time_to_end < crossfade_dur and time_to_end >= 0:
            alpha = (crossfade_dur - time_to_end) / crossfade_dur
            next_img = loaded_scenes.get(next_scene["scene_key"], loaded_scenes["gate_study"])
            next_frame = get_scene_frame(next_img, 0.0, next_scene["end"] - next_scene["start"], next_scene["motion"], width, height)
            frame = Image.blend(frame, next_frame, alpha)

        # Brand Badge top header: "PHYSICS WALLAH | GATE WALLAH"
        badge_ov = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        b_draw = ImageDraw.Draw(badge_ov)
        b_draw.rounded_rectangle([(180, 80), (width - 180, 140)], radius=20, fill=(0, 0, 0, 190), outline=(255, 215, 0, 240), width=3)
        frame.paste(badge_ov, (0, 0), badge_ov)

        d_frame = ImageDraw.Draw(frame)
        d_frame.text((width // 2, 110), "PHYSICS WALLAH • GATE 2025/2026", font=ImageFont.truetype(FONT_BADGE, 32), fill="#FFE600", anchor="mm")

        # Active subtitle text
        active_sub = ""
        for s_start, s_end, txt in timed_subs:
            if s_start <= t <= s_end:
                active_sub = txt
                break
        if not active_sub and active_scene:
            active_sub = active_scene["text"]

        if active_sub:
            words = active_sub.upper().split()
            lines = []
            cur_l = []
            for w in words:
                cur_l.append(w)
                if len(" ".join(cur_l)) >= 18 or len(cur_l) >= 4:
                    lines.append(" ".join(cur_l))
                    cur_l = []
            if cur_l:
                lines.append(" ".join(cur_l))

            line_height = 76
            box_h = len(lines) * line_height + 40
            start_y = height - 440 - (box_h // 2)

            sub_bg = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            sub_draw = ImageDraw.Draw(sub_bg)
            sub_draw.rounded_rectangle([(70, start_y - 12), (width - 70, start_y + box_h - 12)], radius=24, fill=(0, 0, 0, 180))
            frame.paste(sub_bg, (0, 0), sub_bg)

            draw = ImageDraw.Draw(frame)
            for idx, line in enumerate(lines):
                ly = start_y + idx * line_height
                line_words = line.split()
                total_w = sum(draw.textbbox((0, 0), w, font=font_sub)[2] - draw.textbbox((0, 0), w, font=font_sub)[0] for w in line_words)
                total_w += (len(line_words) - 1) * 16
                curr_x = (width - total_w) // 2

                for w in line_words:
                    clean_w = w.strip(".,!?:;\"'()[]{}")
                    is_kw = clean_w in keywords_set
                    w_color = "#FFE600" if is_kw else "#FFFFFF"
                    draw.text((curr_x, ly), w, font=font_sub, fill=w_color, stroke_width=6, stroke_fill="black")
                    wb = draw.textbbox((0, 0), w, font=font_sub)
                    curr_x += (wb[2] - wb[0]) + 16

        pipe.stdin.write(frame.tobytes())

    pipe.stdin.close()
    pipe.wait()
    if pipe.returncode != 0:
        err = pipe.stderr.read().decode()
        raise RuntimeError(f"FFmpeg error: {err}")
    print(f"Video generated: {out_video_path}")

def main():
    print("=== GENERATING & UPLOADING GATE EXAM / PW ADVERTISEMENT SHORT ===")
    
    # 1. Synthesize audio
    audio_path = OUTPUT_DIR / "gate_voice.mp3"
    print("Synthesizing voiceover with en-IN-PrabhatNeural...")
    dur, timed_subs = asyncio.run(generate_gate_voiceover(GATE_TOPIC["script"], audio_path))
    print(f"Synthesized: {dur:.2f}s with {len(timed_subs)} subtitle cues.")

    # 2. Render video
    out_video = FINAL_DIR / "gate_exam_pw_shorts.mp4"
    render_gate_short(audio_path, dur, timed_subs, out_video)

    # 3. Save metadata
    meta = {
        "title": GATE_TOPIC["title"],
        "description": f"{GATE_TOPIC['hook']}\n\nCrack GATE with India's top faculties at Physics Wallah!\nLive classes, DPPs, doubt engine & national test series.\n\n👉 Join PW GATE Batches today: https://pw.live\n\n#GATE #gateexam #physicswallah #pw #shorts #engineering #iit #psu",
        "tags": GATE_TOPIC["tags"],
        "privacy": "public"
    }
    meta_path = FINAL_DIR / "gate_exam_pw_shorts_metadata.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    # 4. Upload to YouTube
    import auto_uploader
    print("\nConnecting to YouTube Studio API...")
    youtube = auto_uploader.get_authenticated_service()
    video_id, video_url = auto_uploader.upload_video(youtube, out_video, meta)

    # 5. Record & clean up
    registry = auto_uploader.load_registry()
    from datetime import datetime, timezone
    registry[out_video.name] = {
        "youtube_id": video_id,
        "url": video_url,
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        "title": GATE_TOPIC["title"]
    }
    auto_uploader.save_registry(registry)
    print(f"\n🎉 LIVE ON YOUTUBE: {video_url}")

    print("Cleaning up video assets after verified upload...")
    auto_uploader.delete_video_assets(out_video)
    print("=== DONE ===")

if __name__ == "__main__":
    main()
