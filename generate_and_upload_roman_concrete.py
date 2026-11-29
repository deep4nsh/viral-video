#!/usr/bin/env python3
"""
Ancient Roman Concrete YouTube Shorts Generator & Uploader
- 18 rapid-fire scenes (cuts every ~2.0-2.3s)
- 3D animated Dr. Hoot character integration (Roman Pantheon, Mediterranean harbor)
- Fast-paced human voiceover (+10% speed)
- Balanced thriller/mystery background music (Comfortable Mystery 2 at 11% volume)
- Center-screen kinetic word-by-word highlighted captions
- Automatically uploads to YouTube as PUBLIC and cleans up temp assets
"""

import os
import sys
import json
import math
import shutil
import asyncio
import subprocess
from pathlib import Path
from datetime import datetime, timezone
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
TEMP_DIR = ASSETS_DIR / "temp_scenes"
FINAL_DIR = BASE_DIR / "final"
OUTPUT_DIR = BASE_DIR / "output"
LOGS_DIR = BASE_DIR / "logs"
FINAL_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
LOGS_DIR.mkdir(parents=True, exist_ok=True)

FFMPEG_BIN = "/opt/homebrew/bin/ffmpeg"
EDGE_TTS_BIN = str(BASE_DIR / ".venv" / "bin" / "edge-tts")

FONT_PATH = "/System/Library/Fonts/Supplemental/Impact.ttf"
if not os.path.exists(FONT_PATH):
    FONT_PATH = "/System/Library/Fonts/Helvetica.ttc"

FONT_BADGE = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
if not os.path.exists(FONT_BADGE):
    FONT_BADGE = FONT_PATH

import auto_uploader

PANTHEON_SCENE = ASSETS_DIR / "scene_roman_dr_hoot_pantheon.jpg"
if not PANTHEON_SCENE.exists():
    PANTHEON_SCENE = ASSETS_DIR / "character.jpg"

HARBOR_SCENE = ASSETS_DIR / "scene_roman_dr_hoot_harbor.jpg"
if not HARBOR_SCENE.exists():
    HARBOR_SCENE = ASSETS_DIR / "character.jpg"

ROMAN_CONCRETE_CONFIG = {
    "id": "roman_concrete",
    "title": "Why Ancient Roman Concrete Heals Itself 🏛️ #shorts",
    "privacy": "public",
    "bg_music": ASSETS_DIR / "comfortable_mystery_2.mp3",
    "bg_music_vol": 0.11,
    "script": [
        ("Modern concrete bridges and dams crack and crumble in just fifty years...", 2.3, "shot_1", "fast_push"),
        ("yet two-thousand-year-old Roman harbors are still standing strong today!", 2.4, "shot_2", "punch_zoom"),
        ("For centuries, scientists couldn't explain how the Roman Pantheon dome...", 2.2, "shot_3", "dramatic_pull"),
        ("built in 125 AD, survived massive earthquakes with zero steel reinforcement!", 2.4, "shot_4", "fast_push"),
        ("In 2023, MIT researchers finally cracked the ancient secret!", 2.2, "shot_5", "punch_zoom"),
        ("Roman concrete actually possesses self-healing chemical superpowers.", 2.2, "shot_6", "whip_pan_left"),
        ("Ancient Roman engineers mixed volcanic ash with scorching hot quicklime,", 2.3, "shot_7", "fast_push"),
        ("locking tiny white mineral deposits called lime clasts inside the stone.", 2.3, "shot_8", "dramatic_pull"),
        ("Whenever rainwater or seawater seeps into a fresh micro-crack,", 2.2, "shot_9", "whip_pan_right"),
        ("it instantly triggers a chemical reaction with those hidden lime clasts,", 2.3, "shot_10", "fast_push"),
        ("crystallizing into solid calcium carbonate and sealing the crack shut automatically!", 2.5, "shot_11", "punch_zoom"),
        ("Even wilder—in crashing ocean seawater, Roman concrete actually grows stronger over time!", 2.5, "shot_12", "dramatic_pull"),
        ("Meanwhile, modern Portland cement corrodes and collapses in salt water.", 2.2, "shot_13", "whip_pan_left"),
        ("From the Colosseum to submerged Mediterranean piers,", 2.1, "shot_14", "fast_push"),
        ("ancient Roman chemists were literally two thousand years ahead of modern science.", 2.4, "shot_15", "punch_zoom"),
        ("Today, engineers are racing to bring back this lost Roman formula.", 2.2, "shot_16", "dramatic_pull"),
        ("Why did we forget how to build structures that last millennia?", 2.3, "shot_17", "bounce_in"),
        ("Tell Dr. Hoot in the comments below!", 2.2, "shot_18", "bounce_in")
    ],
    "keywords": {
        "MODERN", "CONCRETE", "CRUMBLE", "FIFTY", "ROMAN", "HARBORS", "STRONG",
        "PANTHEON", "125", "EARTHQUAKES", "ZERO", "STEEL", "2023", "MIT", "SECRET",
        "SELF-HEALING", "SUPERPOWERS", "VOLCANIC", "ASH", "QUICKLIME", "LIME",
        "CLASTS", "MICRO-CRACK", "CRYSTALLIZING", "SEALING", "SEAWATER", "STRONGER",
        "COLOSSEUM", "TWO", "THOUSAND", "FORMULA", "MILLENNIA", "HOOT", "COMMENTS"
    },
    "asset_map": {
        "shot_1": TEMP_DIR / "roman_concrete_scene_2.jpg",
        "shot_2": HARBOR_SCENE,
        "shot_3": TEMP_DIR / "roman_concrete_hook.jpg",
        "shot_4": PANTHEON_SCENE,
        "shot_5": PANTHEON_SCENE,
        "shot_6": TEMP_DIR / "roman_concrete_scene_4.jpg",
        "shot_7": TEMP_DIR / "roman_concrete_scene_3.jpg",
        "shot_8": TEMP_DIR / "roman_concrete_scene_2.jpg",
        "shot_9": HARBOR_SCENE,
        "shot_10": TEMP_DIR / "roman_concrete_scene_4.jpg",
        "shot_11": PANTHEON_SCENE,
        "shot_12": HARBOR_SCENE,
        "shot_13": TEMP_DIR / "roman_concrete_scene_1.jpg",
        "shot_14": TEMP_DIR / "roman_concrete_scene_5.jpg",
        "shot_15": TEMP_DIR / "roman_concrete_hook.jpg",
        "shot_16": TEMP_DIR / "roman_concrete_scene_5.jpg",
        "shot_17": PANTHEON_SCENE,
        "shot_18": ASSETS_DIR / "scene_dr_hoot_pointing.jpg"
    },
    "dr_hoot_full_scenes": {"shot_2", "shot_4", "shot_5", "shot_9", "shot_11", "shot_12", "shot_17", "shot_18"},
    "shake_keywords": ["CRUMBLE", "EARTHQUAKES", "CRACKED", "SUPERPOWERS", "SCORCHING", "CRASHING", "COLLAPSES"],
    "description": "Modern concrete structures crack and crumble in 50 to 100 years, yet 2,000-year-old Roman harbors and the Pantheon are still standing strong. Here is the self-healing chemistry MIT discovered!\n\nWhy did modern engineering forget this 2,000-year-old secret? Tell Dr. Hoot below!\n\n#shorts #science #history #engineering #ancientrome #architecture #romanconcrete #facts #drhoot #animation",
    "tags": ["shorts", "science", "history", "engineering", "ancientrome", "architecture", "romanconcrete", "facts", "drhoot", "animation"],
    "pinned_comment": "How did ancient Romans engineer concrete that heals itself for 2,000 years while ours crumbles in 50? Tell Dr. Hoot below! 👇🏛️"
}

async def generate_voiceover(script_segments, out_audio_path):
    full_text = " ".join([seg[0] for seg in script_segments])
    temp_vtt = out_audio_path.with_suffix(".vtt")
    
    cmd = [
        EDGE_TTS_BIN,
        "--text", full_text,
        "--voice", "en-US-ChristopherNeural",
        "--rate", "+10%",
        "--write-media", str(out_audio_path),
        "--write-subtitles", str(temp_vtt)
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"edge-tts failed: {proc.stderr}")

    probe = subprocess.run([FFMPEG_BIN, "-i", str(out_audio_path)], capture_output=True, text=True)
    duration = 40.0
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

def render_roman_concrete_video(cfg, audio_path, duration, timed_subs, out_video_path):
    width, height = 1080, 1920
    fps = 30
    total_frames = int(duration * fps)

    print(f"Loading scene visual assets for '{cfg['id']}'...")
    loaded_scenes = {}
    default_bg = ASSETS_DIR / "character.jpg"
    
    for k, p in cfg["asset_map"].items():
        if Path(p).exists() and Path(p).stat().st_size > 5000:
            try:
                loaded_scenes[k] = Image.open(p).convert("RGB")
            except Exception as e:
                print(f"Warning: error loading {p}: {e}")
                loaded_scenes[k] = Image.open(default_bg).convert("RGB")
        else:
            print(f"Warning: asset {p} not found or too small, fallback.")
            loaded_scenes[k] = Image.open(default_bg).convert("RGB")

    avatar_face_img = Image.open(ASSETS_DIR / "avatar_face.jpg").convert("RGB") if (ASSETS_DIR / "avatar_face.jpg").exists() else Image.open(default_bg).convert("RGB")

    schedule = build_scene_schedule(cfg["script"], duration)
    kinetic_chunks = build_kinetic_word_schedule(timed_subs, cfg["keywords"])

    font_main = ImageFont.truetype(FONT_PATH, 74)
    font_active = ImageFont.truetype(FONT_PATH, 84)
    font_badge = ImageFont.truetype(FONT_BADGE, 28)

    vignette_overlay = create_vignette_overlay(width, height)
    white_flash = Image.new("RGB", (width, height), (255, 255, 255))

    mixed_audio = OUTPUT_DIR / f"{cfg['id']}_voice_mixed.mp3"
    print("Mixing mysterious thriller score (Comfortable Mystery 2)...")
    bg_track = cfg["bg_music"]
    bg_vol = cfg.get("bg_music_vol", 0.11)

    fade_out_start = max(1.0, duration - 2.0)
    mix_cmd = [
        FFMPEG_BIN, "-y",
        "-i", str(audio_path),
        "-stream_loop", "-1",
        "-i", str(bg_track),
        "-filter_complex",
        f"[0:a]volume=1.0[v]; [1:a]volume={bg_vol:.2f},afade=t=in:ss=0:d=0.5,afade=t=out:st={fade_out_start:.2f}:d=2[bg]; [v][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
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
    print(f"Rendering {total_frames} frames ({duration:.1f}s) across {len(schedule)} rapid scenes (cuts every ~2.2s)...")

    crossfade_dur = 0.16
    dr_hoot_full_scenes = cfg["dr_hoot_full_scenes"]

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
        if any(kw in active_scene["text"].upper() for kw in cfg["shake_keywords"]):
            if 0.15 < t_rel < 1.2:
                shake_amt = 12

        frame = get_scene_frame(cur_img, t_rel, dur, active_scene["motion"], width, height, shake=shake_amt)

        if t_rel < 0.09:
            flash_alpha = 0.32 * (1.0 - t_rel / 0.09)
            frame = Image.blend(frame, white_flash, flash_alpha)

        time_to_end = active_scene["end"] - t
        if next_scene and time_to_end < crossfade_dur and time_to_end >= 0:
            alpha = (crossfade_dur - time_to_end) / crossfade_dur
            next_img = loaded_scenes.get(next_scene["scene_key"], loaded_scenes["shot_1"])
            next_frame = get_scene_frame(next_img, 0.0, next_scene["end"] - next_scene["start"], next_scene["motion"], width, height)
            frame = Image.blend(frame, next_frame, alpha * 0.75)

        frame.paste(vignette_overlay, (0, 0), vignette_overlay)

        if active_scene["scene_key"] not in dr_hoot_full_scenes:
            speech_bounce = math.sin(t * 16.0)
            cur_size = int(220 + 12 * speech_bounce)
            glow_phase = t * 7.0
            avatar_bubble = create_circular_avatar(avatar_face_img, cur_size, glow_phase)
            
            av_x = 60
            av_y = height - 740 + int(6 * math.sin(t * 3.5))
            frame.paste(avatar_bubble, (av_x, av_y), avatar_bubble)

            badge_w, badge_h = 160, 44
            bx = av_x + (cur_size - badge_w) // 2 + 8
            by = av_y + cur_size + 6
            badge_ov = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            b_draw = ImageDraw.Draw(badge_ov)
            b_draw.rounded_rectangle([(bx, by), (bx + badge_w, by + badge_h)], radius=15, fill=(0, 0, 0, 220), outline=(255, 215, 0, 230), width=2)
            frame.paste(badge_ov, (0, 0), badge_ov)
            
            d_frame = ImageDraw.Draw(frame)
            d_frame.text((bx + 18, by + 6), "DR. HOOT", font=font_badge, fill="#FFE600")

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

                draw.text(
                    (curr_x + 6, center_y + 6), e["word"],
                    font=e["font"],
                    fill=(0, 0, 0, 180)
                )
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
    print(f"Short successfully generated at: {out_video_path}")

def main():
    print("=" * 70)
    print(f"🎬 PRODUCING & UPLOADING: {ROMAN_CONCRETE_CONFIG['title']}")
    print(f"🎵 Background Music: {ROMAN_CONCRETE_CONFIG['bg_music'].name} (Vol: {ROMAN_CONCRETE_CONFIG['bg_music_vol']*100:.0f}%)")
    print("=" * 70)

    audio_path = OUTPUT_DIR / f"{ROMAN_CONCRETE_CONFIG['id']}_voice.mp3"
    print("1. Synthesizing fast-paced voiceover (+10%)...")
    duration, timed_subs = asyncio.run(generate_voiceover(ROMAN_CONCRETE_CONFIG["script"], audio_path))
    print(f"   Audio duration: {duration:.2f}s with {len(timed_subs)} subtitle timestamps.")

    out_video = FINAL_DIR / f"{ROMAN_CONCRETE_CONFIG['id']}_shorts_multiscene.mp4"
    if out_video.exists():
        out_video.unlink()

    print("2. Rendering multi-scene 3D animated video with thriller music...")
    render_roman_concrete_video(ROMAN_CONCRETE_CONFIG, audio_path, duration, timed_subs, out_video)

    metadata = {
        "title": ROMAN_CONCRETE_CONFIG["title"],
        "description": ROMAN_CONCRETE_CONFIG["description"],
        "tags": ROMAN_CONCRETE_CONFIG["tags"],
        "privacy": ROMAN_CONCRETE_CONFIG["privacy"],
        "pinned_comment": ROMAN_CONCRETE_CONFIG["pinned_comment"]
    }
    meta_path = FINAL_DIR / f"{out_video.stem}_metadata.json"
    meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print(f"3. Uploading to YouTube as {ROMAN_CONCRETE_CONFIG['privacy'].upper()}...")
    youtube = auto_uploader.get_authenticated_service()
    video_id, video_url = auto_uploader.upload_video(youtube, out_video, metadata)

    registry = auto_uploader.load_registry()
    registry[out_video.name] = {
        "youtube_id": video_id,
        "url": video_url,
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        "title": ROMAN_CONCRETE_CONFIG["title"],
        "privacy": ROMAN_CONCRETE_CONFIG["privacy"]
    }
    auto_uploader.save_registry(registry)
    print(f"   ✓ Recorded in upload registry as {ROMAN_CONCRETE_CONFIG['privacy'].upper()}: {video_url}")

    auto_uploader.delete_video_assets(out_video)
    for extra in [ASSETS_DIR / "scene_roman_dr_hoot_pantheon.jpg", ASSETS_DIR / "scene_roman_dr_hoot_harbor.jpg"]:
        if extra.exists():
            extra.unlink()
            print(f"🗑️ Cleaned topic 3D asset: {extra.name}")

    print("=" * 70)
    print(f"🎉 ROMAN CONCRETE SHORT SUCCESSFULLY UPLOADED: {video_url}")
    print("=" * 70)

if __name__ == "__main__":
    main()
