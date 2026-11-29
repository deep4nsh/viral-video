#!/usr/bin/env python3
"""
GATE Exam & Physics Wallah Advertisement Short - V2 (Draft)
- Fast-paced, high-retention narration (+18% speech rate)
- Real human students, Alakh Pandey Sir, official PW logo, IIT Bombay, and Maharatna PSU
- Highlights PW's track record: Multiple AIR 1s and consistent best results year after year
- Outputs exclusively to output/draft_gate_pw_v2.mp4 for user review (NO auto-upload)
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
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

FFMPEG_BIN = "/opt/homebrew/bin/ffmpeg"
EDGE_TTS_BIN = str(BASE_DIR / ".venv" / "bin" / "edge-tts")

FONT_PATH = "/System/Library/Fonts/Supplemental/Impact.ttf"
if not os.path.exists(FONT_PATH):
    FONT_PATH = "/System/Library/Fonts/Helvetica.ttc"

FONT_BADGE = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
if not os.path.exists(FONT_BADGE):
    FONT_BADGE = FONT_PATH

SCENE_ASSETS = {
    "student_study": ASSETS_DIR / "natural_student_study.jpg",
    "alakh_pandey": ASSETS_DIR / "alakh_pandey.jpg",
    "pw_smartclass": ASSETS_DIR / "scene_gate_pw.jpg",
    "iit_campus": ASSETS_DIR / "natural_iit_campus.jpg",
    "psu_plant": ASSETS_DIR / "natural_psu_plant.jpg",
    "pw_logo": ASSETS_DIR / "pw_logo.png"
}

TOPIC = {
    "id": "gate_pw_v2",
    "title": "How AIR 1 Cracks the GATE Exam 🔥 | Physics Wallah #shorts",
    "script": [
        ("If you are preparing for GATE, stop wasting your prime engineering years on 14-hour study days without a plan.", 6.2, "student_study", "push_in"),
        ("Expensive offline coaching charges over 1 lakh rupees with zero personalized doubt clearing, leaving brilliant students stranded.", 5.5, "student_study", "zoom_out"),
        ("This is where Physics Wallah and Alakh Pandey Sir revolutionized GATE preparation in India.", 4.8, "alakh_pandey", "push_in"),
        ("Year after year, PW has produced multiple AIR 1 rankers and India's best results at the most affordable fees.", 5.8, "alakh_pandey", "pan_right"),
        ("Get live interactive lectures, curated daily practice problems, 24/7 AI doubt solving, and India's top-rated national test series.", 6.2, "pw_smartclass", "pan_left"),
        ("Whether your dream is an M.Tech seat at IIT Bombay or a high-paying Maharatna PSU job, consistency with PW makes it real.", 6.2, "iit_campus", "push_in"),
        ("Join Physics Wallah's GATE batches today. Enroll now and claim your engineering dream!", 4.5, "psu_plant", "bounce_in")
    ],
    "keywords": {
        "GATE", "PRIME", "ENGINEERING", "14-HOUR", "OFFLINE", "COACHING", "1 LAKH",
        "PHYSICS", "WALLAH", "ALAKH", "PANDEY", "SIR", "AIR 1", "BEST", "RESULTS",
        "AFFORDABLE", "FEES", "LIVE", "LECTURES", "PRACTICE", "AI", "DOUBT", "TEST",
        "IIT", "BOMBAY", "PSU", "JOB", "ENROLL", "TODAY", "DREAM"
    }
}

async def generate_fast_voiceover(script_segments, out_audio_path):
    full_text = " ".join([seg[0] for seg in script_segments])
    temp_vtt = out_audio_path.with_suffix(".vtt")
    
    # Fast-paced speech rate (+18%) for high Shorts retention
    cmd = [
        EDGE_TTS_BIN,
        "--text", full_text,
        "--voice", "en-IN-PrabhatNeural",
        "--rate", "+18%",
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

def render_draft(audio_path, duration, timed_subs, out_draft_path):
    width, height = 1080, 1920
    fps = 30
    total_frames = int(duration * fps)

    print("Loading high-resolution natural assets...")
    loaded_scenes = {}
    for k, p in SCENE_ASSETS.items():
        if k == "pw_logo": continue
        if p.exists():
            loaded_scenes[k] = Image.open(p).convert("RGB")
        else:
            loaded_scenes[k] = Image.open(SCENE_ASSETS["student_study"]).convert("RGB")

    pw_logo = Image.open(SCENE_ASSETS["pw_logo"]).convert("RGBA")

    schedule = build_schedule(TOPIC["script"], duration)
    font_sub = ImageFont.truetype(FONT_PATH, 58)
    font_badge = ImageFont.truetype(FONT_BADGE, 32)
    font_label = ImageFont.truetype(FONT_BADGE, 28)

    # Energetic background audio bed
    mixed_audio = OUTPUT_DIR / "draft_gate_mixed.mp3"
    print("Mixing high-energy motivational background track...")
    mix_cmd = [
        FFMPEG_BIN, "-y",
        "-i", str(audio_path),
        "-f", "lavfi",
        "-i", "aevalsrc=0.04*sin(2*PI*130.81*t)+0.03*sin(2*PI*196.00*t)+0.025*sin(2*PI*261.63*t):s=24000",
        "-filter_complex",
        "[0:a]volume=1.0[v]; [1:a]volume=0.22,afade=t=in:ss=0:d=1,afade=t=out:st=35:d=2[bg]; [v][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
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
        str(out_draft_path)
    ]

    pipe = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    print(f"Rendering {total_frames} frames ({duration:.1f}s) for preview draft...")

    crossfade_dur = 0.35
    keywords_set = TOPIC["keywords"]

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
        cur_img = loaded_scenes.get(active_scene["scene_key"], loaded_scenes["student_study"])

        frame = get_scene_frame(cur_img, t_rel, dur, active_scene["motion"], width, height)

        time_to_end = active_scene["end"] - t
        if next_scene and time_to_end < crossfade_dur and time_to_end >= 0:
            alpha = (crossfade_dur - time_to_end) / crossfade_dur
            next_img = loaded_scenes.get(next_scene["scene_key"], loaded_scenes["student_study"])
            next_frame = get_scene_frame(next_img, 0.0, next_scene["end"] - next_scene["start"], next_scene["motion"], width, height)
            frame = Image.blend(frame, next_frame, alpha)

        # SPECIAL SCENE: Alakh Pandey Sir & PW Logo Presentation
        if active_scene["scene_key"] == "alakh_pandey":
            # Animated Official PW Logo Overlay in top right
            pulse = math.sin(t * 8.0)
            cur_logo_size = int(190 + 8 * pulse)
            logo_scaled = pw_logo.resize((cur_logo_size, cur_logo_size), Image.Resampling.LANCZOS)
            
            # Draw circular backdrop for logo
            logo_x = width - cur_logo_size - 60
            logo_y = 160
            
            logo_bg = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            lbg_draw = ImageDraw.Draw(logo_bg)
            lbg_draw.ellipse(
                [(logo_x - 12, logo_y - 12), (logo_x + cur_logo_size + 12, logo_y + cur_logo_size + 12)],
                fill=(255, 255, 255, 240),
                outline=(255, 215, 0, 255),
                width=5
            )
            frame.paste(logo_bg, (0, 0), logo_bg)
            frame.paste(logo_scaled, (logo_x, logo_y), logo_scaled)

            # Alakh Pandey Sir Title Pill Tag
            tag_w, tag_h = 580, 54
            tx = (width - tag_w) // 2
            ty = height - 560
            tag_ov = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            t_draw = ImageDraw.Draw(tag_ov)
            t_draw.rounded_rectangle([(tx, ty), (tx + tag_w, ty + tag_h)], radius=22, fill=(0, 0, 0, 210), outline=(255, 215, 0, 240), width=3)
            frame.paste(tag_ov, (0, 0), tag_ov)

            d_tag = ImageDraw.Draw(frame)
            d_tag.text((width // 2, ty + 27), "ALAKH PANDEY SIR • FOUNDER, PW", font=font_label, fill="#FFE600", anchor="mm")

            # AIR 1 Stamp Badge
            badge_stamp = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            s_draw = ImageDraw.Draw(badge_stamp)
            s_draw.rounded_rectangle([(70, 180), (380, 250)], radius=18, fill=(230, 30, 30, 230), outline=(255, 255, 255, 240), width=3)
            frame.paste(badge_stamp, (0, 0), badge_stamp)
            d_tag.text((225, 215), "🏆 AIR 1 IN GATE", font=font_label, fill="#FFFFFF", anchor="mm")

        # Top Header Brand Bar: "PHYSICS WALLAH | GATE WALLAH"
        header_ov = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        h_draw = ImageDraw.Draw(header_ov)
        h_draw.rounded_rectangle([(160, 75), (width - 160, 135)], radius=20, fill=(0, 0, 0, 195), outline=(255, 215, 0, 240), width=3)
        frame.paste(header_ov, (0, 0), header_ov)

        d_frame = ImageDraw.Draw(frame)
        d_frame.text((width // 2, 105), "PHYSICS WALLAH • GATE 2025/2026", font=font_badge, fill="#FFE600", anchor="mm")

        # Subtitles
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
            sub_draw.rounded_rectangle([(70, start_y - 12), (width - 70, start_y + box_h - 12)], radius=24, fill=(0, 0, 0, 185))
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
    print(f"Draft video generated: {out_draft_path}")

def main():
    print("=== RENDERING GATE EXAM & PW SHORT DRAFT (V2) ===")
    audio_path = OUTPUT_DIR / "draft_gate_voice.mp3"
    print("Synthesizing fast-paced voiceover with en-IN-PrabhatNeural (+18%)...")
    dur, timed_subs = asyncio.run(generate_fast_voiceover(TOPIC["script"], audio_path))
    print(f"Synthesized audio: {dur:.2f}s with {len(timed_subs)} subtitle cues.")

    out_draft = OUTPUT_DIR / "draft_gate_pw_v2.mp4"
    render_draft(audio_path, dur, timed_subs, out_draft)

    # Save draft metadata
    meta = {
        "title": TOPIC["title"],
        "description": "Crack GATE with India's top faculties at Physics Wallah!\nAIR 1 proven track record year after year.\n\n👉 Join PW GATE Batches today: https://pw.live\n\n#GATE #gateexam #physicswallah #pw #shorts #engineering #iit #psu",
        "tags": ["#shorts", "#GATE", "#gateexam", "#physicswallah", "#pw", "#iit", "#psu", "#engineering", "#motivation"],
        "video_file": str(out_draft),
        "duration_seconds": round(dur, 2)
    }
    meta_path = OUTPUT_DIR / "draft_gate_pw_v2_metadata.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("\n✓ Draft preview is ready for user review!")
    print(f"File: {out_draft}")

if __name__ == "__main__":
    main()
