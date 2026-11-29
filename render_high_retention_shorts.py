#!/usr/bin/env python3
"""
Ultra-High-Retention 21-Scene 3D Animated YouTube Shorts Generator
- 21 rapid-fire scenes (cuts every 1.8-2.2 seconds)
- Bespoke 3D Dr. Hoot character scenes (Pixar/DreamWorks render)
- Fast-paced human voiceover (+10% rate)
- Center-screen kinetic word-level subtitles with neon yellow highlights
- Dynamic camera choreography: Fast Push, Whip Pan, Dramatic Pull, Punch Zoom, Shake
- Flash cuts on scene boundaries + cinematic vignette
"""

import os
import sys
import json
import math
import random
import asyncio
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
TEMP_DIR = ASSETS_DIR / "temp_scenes"
OUTPUT_DIR = BASE_DIR / "output"
FINAL_DIR = BASE_DIR / "final"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FINAL_DIR.mkdir(parents=True, exist_ok=True)

FFMPEG_BIN = "/opt/homebrew/bin/ffmpeg"
EDGE_TTS_BIN = str(BASE_DIR / ".venv" / "bin" / "edge-tts")

FONT_PATH = "/System/Library/Fonts/Supplemental/Impact.ttf"
if not os.path.exists(FONT_PATH):
    FONT_PATH = "/System/Library/Fonts/Helvetica.ttc"

FONT_BADGE = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
if not os.path.exists(FONT_BADGE):
    FONT_BADGE = FONT_PATH

# 21 Rapid Scenes: Text, Weight, Scene Key, Camera Motion
SCRIPT_21_SCENES = [
    ("You have heard of deadly water tsunamis,", 2.0, "shot_1", "fast_push"),
    ("but in 1919, a twenty-five foot wave of pure molasses", 2.2, "shot_2", "punch_zoom"),
    ("swept through Boston at thirty-five miles an hour!", 2.1, "shot_3", "whip_pan_right"),
    ("A massive steel industrial tank,", 2.0, "shot_5", "dramatic_pull"),
    ("containing 2.3 million gallons of fermented syrup,", 2.2, "shot_6", "fast_push"),
    ("suddenly began to violently shudder under pressure.", 2.2, "shot_4", "whip_pan_left"),
    ("Then it detonated with a roar like machine gun fire!", 2.2, "shot_7", "punch_zoom"),
    ("A two-story wall of thick brown syrup hurled down the street,", 2.2, "shot_8", "fast_push"),
    ("demolishing wooden storefronts and wagons into kindling.", 2.1, "shot_9", "whip_pan_right"),
    ("The wave tore an entire firehouse right off its concrete foundation,", 2.2, "shot_10", "dramatic_pull"),
    ("and bent the steel pillars of the elevated railway like toothpicks!", 2.2, "shot_11", "fast_push"),
    ("Horses and wagons were caught in the sticky surge,", 2.1, "shot_12", "whip_pan_left"),
    ("instantly trapped like flies in amber,", 2.0, "shot_14", "punch_zoom"),
    ("as the freezing January air hardened the syrup into deadly quicksand.", 2.3, "shot_13", "fast_push"),
    ("The catastrophic wave claimed 21 lives and injured 150 people,", 2.2, "shot_15", "dramatic_pull"),
    ("in one of the strangest disasters in American history.", 2.1, "shot_16", "whip_pan_right"),
    ("Locals swore that for decades afterward,", 2.0, "shot_17", "fast_push"),
    ("on hot summer days, the entire city still smelled like sweet molasses pancakes!", 2.5, "shot_18", "punch_zoom"),
    ("Boston was perfumed by syrup for over eighty years.", 2.0, "shot_19", "dramatic_pull"),
    ("If you were trapped in a thirty-five mile per hour syrup tsunami,", 2.2, "shot_20", "bounce_in"),
    ("what would you climb first? Tell Dr. Hoot below!", 2.5, "shot_21", "bounce_in")
]

KEYWORDS = {
    "TSUNAMIS", "1919", "MOLASSES", "BOSTON", "35", "THIRTY-FIVE", "TANK", "2.3",
    "MILLION", "FERMENTED", "PRESSURE", "DETONATED", "ROAR", "TWO-STORY", "WALL",
    "SYRUP", "DEMOLISHING", "FIREHOUSE", "RAILWAY", "HORSES", "SURGE", "AMBER",
    "FREEZING", "QUICKSAND", "21", "DISASTERS", "SUMMER", "PANCAKES", "EIGHTY",
    "CLIMB", "HOOT"
}

SCENE_ASSET_MAP = {
    "avatar_face": ASSETS_DIR / "avatar_face.jpg",
    "shot_1": TEMP_DIR / "great_molasses_flood_shot_1.jpg",           # Ocean wave
    "shot_2": ASSETS_DIR / "scene_dr_hoot_molasses_wave.jpg",        # 3D Dr. Hoot fleeing wave
    "shot_3": TEMP_DIR / "great_molasses_flood_shot_3.jpg",           # Boston North End street
    "shot_4": TEMP_DIR / "great_molasses_flood_shot_4.jpg",           # Historic Boston street
    "shot_5": TEMP_DIR / "great_molasses_flood_shot_5.jpg",           # Giant molasses tank
    "shot_6": TEMP_DIR / "great_molasses_flood_scene_1.jpg",          # Industrial tank boiler
    "shot_7": TEMP_DIR / "great_molasses_flood_shot_7.jpg",           # Explosion wreckage
    "shot_8": TEMP_DIR / "great_molasses_flood_shot_8.jpg",           # Flood ruins
    "shot_9": TEMP_DIR / "great_molasses_flood_shot_9.jpg",           # Destroyed buildings
    "shot_10": TEMP_DIR / "great_molasses_flood_shot_10.jpg",         # House floating in flood
    "shot_11": TEMP_DIR / "great_molasses_flood_shot_11.jpg",         # Elevated railway trestle
    "shot_12": TEMP_DIR / "great_molasses_flood_shot_12.jpg",         # Horse & wagon stuck
    "shot_13": TEMP_DIR / "great_molasses_flood_shot_13.jpg",         # Freezing winter street
    "shot_14": TEMP_DIR / "great_molasses_flood_scene_2.jpg",         # Amber/syrup macro texture
    "shot_15": TEMP_DIR / "great_molasses_flood_shot_15.jpg",         # Newspaper front page
    "shot_16": TEMP_DIR / "great_molasses_flood_scene_3.jpg",         # Rescue aftermath
    "shot_17": TEMP_DIR / "great_molasses_flood_scene_5.jpg",         # Summer city skyline
    "shot_18": ASSETS_DIR / "scene_dr_hoot_pancakes.jpg",            # 3D Dr. Hoot sniffing pancakes
    "shot_19": TEMP_DIR / "great_molasses_flood_scene_4.jpg",         # Boston historic view
    "shot_20": ASSETS_DIR / "scene_dr_hoot_pointing_rooftop.jpg",    # 3D Dr. Hoot on rooftop
    "shot_21": ASSETS_DIR / "scene_dr_hoot_pointing.jpg"             # Dr. Hoot outro question
}

async def generate_voiceover(script_segments, out_audio_path):
    full_text = " ".join([seg[0] for seg in script_segments])
    temp_vtt = out_audio_path.with_suffix(".vtt")
    
    cmd = [
        EDGE_TTS_BIN,
        "--text", full_text,
        "--voice", "en-US-ChristopherNeural",
        "--rate", "+10%",  # Brisk, high-energy storytelling speed
        "--write-media", str(out_audio_path),
        "--write-subtitles", str(temp_vtt)
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"edge-tts failed: {proc.stderr}")

    probe = subprocess.run([FFMPEG_BIN, "-i", str(out_audio_path)], capture_output=True, text=True)
    duration = 44.0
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

def build_kinetic_word_schedule(timed_subs, keywords_set):
    chunks = []
    for s_start, s_end, sentence in timed_subs:
        words = sentence.upper().split()
        if not words:
            continue
        total_dur = max(0.2, s_end - s_start)
        per_word_dur = total_dur / len(words)
        
        i = 0
        while i < len(words):
            group_size = 2
            if len(words) - i == 3:
                group_size = 3
            group = words[i:i+group_size]
            c_start = s_start + i * per_word_dur
            c_end = s_start + (i + len(group)) * per_word_dur
            
            word_timings = []
            for j, w in enumerate(group):
                w_start = s_start + (i + j) * per_word_dur
                w_end = w_start + per_word_dur
                clean = w.strip(".,!?:;\"'()[]{}")
                is_kw = clean in keywords_set
                word_timings.append({
                    "word": w,
                    "clean": clean,
                    "start": w_start,
                    "end": w_end,
                    "is_keyword": is_kw
                })
            
            chunks.append({
                "start": c_start,
                "end": c_end,
                "words": word_timings
            })
            i += len(group)
    return chunks

def create_circular_avatar(avatar_img, size, glow_phase):
    mask = Image.new("L", (size, size), 0)
    draw_m = ImageDraw.Draw(mask)
    draw_m.ellipse((4, 4, size - 4, size - 4), fill=255)

    face_scaled = avatar_img.resize((size, size), Image.Resampling.LANCZOS)
    output = Image.new("RGBA", (size + 16, size + 16), (0, 0, 0, 0))
    output.paste(face_scaled, (8, 8), mask)

    draw_ring = ImageDraw.Draw(output)
    glow_alpha = int(190 + 65 * math.sin(glow_phase))
    ring_color = (255, 215, 0, glow_alpha)
    draw_ring.ellipse((4, 4, size + 12, size + 12), outline=ring_color, width=5)
    draw_ring.ellipse((2, 2, size + 14, size + 14), outline=(255, 255, 255, 140), width=2)
    return output

def build_scene_schedule(script_segments, total_duration):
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

def create_vignette_overlay(width, height):
    vignette = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(vignette)
    cx, cy = width // 2, height // 2
    max_dist = math.sqrt(cx**2 + cy**2)
    for r in range(int(max_dist), int(width * 0.4), -25):
        alpha = int(140 * ((r - width * 0.4) / (max_dist - width * 0.4)) ** 1.8)
        alpha = min(160, max(0, alpha))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(0, 0, 0, alpha), width=26)
    return vignette

def get_scene_frame(scene_img, t_rel, dur, motion_type, target_w=1080, target_h=1920, shake=0):
    sw, sh = scene_img.size
    base_scale = max(target_w / sw, target_h / sh) * 1.15
    nw, nh = int(sw * base_scale), int(sh * base_scale)
    progress = max(0.0, min(1.0, t_rel / max(0.1, dur)))

    if motion_type == "fast_push":
        zoom = 1.05 + 0.22 * (progress ** 0.8)
        pan_x = int(25 * math.sin(progress * math.pi))
        pan_y = int(20 * progress)
    elif motion_type == "dramatic_pull":
        zoom = 1.25 - 0.20 * (progress ** 0.8)
        pan_x = int(20 * math.cos(progress * math.pi))
        pan_y = int(-15 * progress)
    elif motion_type == "whip_pan_left":
        zoom = 1.14
        pan_x = int(100 - 200 * progress)
        pan_y = int(15 * math.sin(progress * 2 * math.pi))
    elif motion_type == "whip_pan_right":
        zoom = 1.14
        pan_x = int(-100 + 200 * progress)
        pan_y = int(15 * math.cos(progress * 2 * math.pi))
    elif motion_type == "punch_zoom":
        zoom = 1.10 + 0.18 * math.sin(min(1.0, progress * 3.5) * math.pi / 2)
        pan_x = int(10 * math.sin(progress * 6))
        pan_y = int(15 * progress)
    elif motion_type == "bounce_in":
        zoom = 1.08 + 0.06 * math.sin(progress * 4 * math.pi)
        pan_x = int(15 * math.sin(progress * 3 * math.pi))
        pan_y = int(10 * math.cos(progress * 3 * math.pi))
    else:
        zoom = 1.06 + 0.10 * progress
        pan_x, pan_y = 0, 0

    if shake > 0:
        pan_x += int(shake * math.sin(t_rel * 45))
        pan_y += int(shake * math.cos(t_rel * 40))

    zw, zh = int(nw * zoom), int(nh * zoom)
    scaled = scene_img.resize((zw, zh), Image.Resampling.BILINEAR)

    crop_x = max(0, min(zw - target_w, (zw - target_w) // 2 + pan_x))
    crop_y = max(0, min(zh - target_h, (zh - target_h) // 2 + pan_y))
    return scaled.crop((crop_x, crop_y, crop_x + target_w, crop_y + target_h))

def render_21_scene_short(audio_path, duration, timed_subs, out_video_path):
    width, height = 1080, 1920
    fps = 30
    total_frames = int(duration * fps)

    print("Loading 21 scene visual assets...")
    loaded_scenes = {}
    default_bg = ASSETS_DIR / "character.jpg"
    
    for k, p in SCENE_ASSET_MAP.items():
        if Path(p).exists() and Path(p).stat().st_size > 5000:
            try:
                loaded_scenes[k] = Image.open(p).convert("RGB")
            except Exception as e:
                print(f"Warning: error loading {p}: {e}")
                loaded_scenes[k] = Image.open(default_bg).convert("RGB")
        else:
            print(f"Warning: asset {p} not found or too small, fallback.")
            loaded_scenes[k] = Image.open(default_bg).convert("RGB")

    avatar_face_img = loaded_scenes.get("avatar_face", Image.open(default_bg).convert("RGB"))

    schedule = build_scene_schedule(SCRIPT_21_SCENES, duration)
    kinetic_chunks = build_kinetic_word_schedule(timed_subs, KEYWORDS)

    font_main = ImageFont.truetype(FONT_PATH, 74)
    font_active = ImageFont.truetype(FONT_PATH, 84)
    font_badge = ImageFont.truetype(FONT_BADGE, 28)

    vignette_overlay = create_vignette_overlay(width, height)
    white_flash = Image.new("RGB", (width, height), (255, 255, 255))

    mixed_audio = OUTPUT_DIR / "great_molasses_flood_voice_mixed.mp3"
    print("Mixing high-energy atmospheric score & sub-bass drops...")
    mix_cmd = [
        FFMPEG_BIN, "-y",
        "-i", str(audio_path),
        "-f", "lavfi",
        "-i", "aevalsrc=0.04*sin(2*PI*110*t)+0.025*sin(2*PI*146.83*t)+0.02*sin(2*PI*220*t):s=24000",
        "-filter_complex",
        "[0:a]volume=1.0[v]; [1:a]volume=0.20,afade=t=in:ss=0:d=0.8,afade=t=out:st=40:d=2[bg]; [v][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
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
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        str(out_video_path)
    ]

    pipe = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    print(f"Rendering {total_frames} frames ({duration:.1f}s) across 21 RAPID scenes (cuts every ~2.0s)...")

    crossfade_dur = 0.16  # Snappy cinematic cut
    dr_hoot_full_scenes = {"shot_2", "shot_18", "shot_20", "shot_21"}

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
        cur_img = loaded_scenes.get(active_scene["scene_key"], loaded_scenes["shot_1"])

        shake_amt = 0
        if any(kw in active_scene["text"].upper() for kw in ["DETONATED", "ROAR", "WALL", "SWEPT", "EXPLODED", "SURGE", "MOLASSES"]):
            if 0.15 < t_rel < 1.2:
                shake_amt = 14

        # 1. Base frame render with motion
        frame = get_scene_frame(cur_img, t_rel, dur, active_scene["motion"], width, height, shake=shake_amt)

        # 2. Flash cut on scene boundary (first 3 frames)
        if t_rel < 0.09:
            flash_alpha = 0.30 * (1.0 - t_rel / 0.09)
            frame = Image.blend(frame, white_flash, flash_alpha)

        # 3. Fast Crossfade near scene exit
        time_to_end = active_scene["end"] - t
        if next_scene and time_to_end < crossfade_dur and time_to_end >= 0:
            alpha = (crossfade_dur - time_to_end) / crossfade_dur
            next_img = loaded_scenes.get(next_scene["scene_key"], loaded_scenes["shot_1"])
            next_frame = get_scene_frame(next_img, 0.0, next_scene["end"] - next_scene["start"], next_scene["motion"], width, height)
            frame = Image.blend(frame, next_frame, alpha * 0.75)

        # 4. Cinematic Vignette
        frame.paste(vignette_overlay, (0, 0), vignette_overlay)

        # 5. Animated Narrator Bubble (PiP) - only shown when Dr. Hoot is NOT already the main scene
        if active_scene["scene_key"] not in dr_hoot_full_scenes:
            speech_bounce = math.sin(t * 16.0)
            cur_size = int(220 + 12 * speech_bounce)
            glow_phase = t * 7.0
            avatar_bubble = create_circular_avatar(avatar_face_img, cur_size, glow_phase)
            
            av_x = 60
            av_y = height - 740 + int(6 * math.sin(t * 3.5))
            frame.paste(avatar_bubble, (av_x, av_y), avatar_bubble)

            # Name Badge underneath
            badge_w, badge_h = 160, 44
            bx = av_x + (cur_size - badge_w) // 2 + 8
            by = av_y + cur_size + 6
            badge_ov = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            b_draw = ImageDraw.Draw(badge_ov)
            b_draw.rounded_rectangle([(bx, by), (bx + badge_w, by + badge_h)], radius=15, fill=(0, 0, 0, 220), outline=(255, 215, 0, 230), width=2)
            frame.paste(badge_ov, (0, 0), badge_ov)
            
            d_frame = ImageDraw.Draw(frame)
            d_frame.text((bx + 18, by + 6), "DR. HOOT", font=font_badge, fill="#FFE600")

        # 6. Center-Screen Kinetic Subtitles
        active_chunk = None
        for c in kinetic_chunks:
            if c["start"] <= t <= c["end"]:
                active_chunk = c
                break

        if active_chunk:
            draw = ImageDraw.Draw(frame)
            center_y = height // 2 + 120

            chunk_elements = []
            for w_info in active_chunk["words"]:
                is_active = w_info["start"] <= t <= w_info["end"]
                fnt = font_active if is_active else font_main
                text_word = w_info["word"]
                bbox = draw.textbbox((0, 0), text_word, font=fnt)
                word_w = bbox[2] - bbox[0]
                chunk_elements.append({
                    "word": text_word,
                    "font": fnt,
                    "width": word_w,
                    "is_active": is_active,
                    "is_keyword": w_info["is_keyword"]
                })

            total_chunk_w = sum(e["width"] for e in chunk_elements) + (len(chunk_elements) - 1) * 24
            curr_x = (width - total_chunk_w) // 2

            for e in chunk_elements:
                if e["is_active"] or e["is_keyword"]:
                    color = "#FFE600"
                    stroke_w = 12
                else:
                    color = "#FFFFFF"
                    stroke_w = 9

                # Drop Shadow
                draw.text(
                    (curr_x + 6, center_y + 6), e["word"],
                    font=e["font"],
                    fill=(0, 0, 0, 180)
                )

                # Black Stroke Outline + Text
                draw.text(
                    (curr_x, center_y), e["word"],
                    font=e["font"],
                    fill=color,
                    stroke_width=stroke_w,
                    stroke_fill="black"
                )
                curr_x += e["width"] + 24

        pipe.stdin.write(frame.tobytes())

    pipe.stdin.close()
    pipe.wait()
    if pipe.returncode != 0:
        err = pipe.stderr.read().decode()
        raise RuntimeError(f"FFmpeg render error: {err}")
    print(f"21-scene Short successfully generated at: {out_video_path}")

def main():
    import shutil
    print("=== ULTRA-VIRAL 21-SCENE SHORTS GENERATOR ===")
    audio_path = OUTPUT_DIR / "great_molasses_flood_21scenes_voice.mp3"
    print("Synthesizing fast-paced (+10%) voiceover...")
    duration, timed_subs = asyncio.run(generate_voiceover(SCRIPT_21_SCENES, audio_path))
    print(f"Voiceover synthesized: {duration:.2f}s with {len(timed_subs)} subtitle timestamps.")

    out_video = FINAL_DIR / "great_molasses_flood_shorts_multiscene.mp4"
    if out_video.exists():
        out_video.unlink()
    render_21_scene_short(audio_path, duration, timed_subs, out_video)

    preview_copy = BASE_DIR / "preview_great_molasses_flood.mp4"
    shutil.copy2(out_video, preview_copy)
    print(f"SUCCESS! Local preview updated at: {preview_copy}")

if __name__ == "__main__":
    main()
