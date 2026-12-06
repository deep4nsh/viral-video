#!/usr/bin/env python3
"""
Ultra-Viral Multi-Scene YouTube Shorts Generator
- High-frequency visual pacing (12-18 scenes per Short, cuts every 2-3 seconds)
- Snappy Ken Burns camera dynamics (Fast Push, Whip Pan, Punch Zoom, Camera Shake)
- Center-screen kinetic word-by-word typography with neon yellow pops & drop shadows
- Animated Dr. Hoot narrator avatar with live speech bounce & pulsating gold halo
- Cinematic flash cuts and vignette lighting
"""

import os
import sys
import json
import math
import shutil
import random
import asyncio
import subprocess
import re
import hashlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
OUTPUT_DIR = BASE_DIR / "output"
FINAL_DIR = BASE_DIR / "final"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
FINAL_DIR.mkdir(parents=True, exist_ok=True)

FFMPEG_BIN = shutil.which("ffmpeg") or "/opt/homebrew/bin/ffmpeg"
_venv_tts = BASE_DIR / ".venv" / "bin" / "edge-tts"
EDGE_TTS_BIN = str(_venv_tts) if _venv_tts.exists() else (shutil.which("edge-tts") or "edge-tts")

def _pick_font(candidates):
    for p in candidates:
        if os.path.exists(p):
            return p
    return None

FONT_PATH = _pick_font([
    "/System/Library/Fonts/Supplemental/Impact.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
])

FONT_BADGE = _pick_font([
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]) or FONT_PATH

SCENE_ASSETS = {
    "hook": ASSETS_DIR / "character.jpg",
    "dr_hoot_pointing": ASSETS_DIR / "scene_dr_hoot_pointing.jpg",
    "avatar_face": ASSETS_DIR / "avatar_face.jpg"
}

# Global production preset applied to every Short
VIDEO_PRESET = {
    "split_threshold_sec": 3.2,   # Split scenes >3.2s into 2 rapid cuts (~2.2-2.9s each)
    "enhance_contrast": 1.12,
    "enhance_color": 1.15,
    "enhance_sharpness": 1.22,
    "enhance_brightness": 1.03,
    "bg_music_pool": [
        "hitman_epic.mp3",
        "relent_tension.mp3",
        "sovereign_history.mp3",
        "the_escalation.mp3",
        "smoking_gun.mp3",
        "comfortable_mystery_2.mp3",
    ],
    "bg_volume": 0.13,
    "sfx_boom_volume": 0.30,
    "sfx_whoosh_volume": 0.18,
    "hook_banner_sec": 2.8,
    "progress_bar_height": 7,
}

def clean_banner_text(title: str) -> str:
    """Strips hashtags and non-ASCII emojis so Linux/macOS fonts render crisp text with no missing glyphs."""
    t = re.sub(r"#\w+", "", title or "")
    t = t.encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", t).strip(" -—:")

def wrap_text_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    """Wraps text into balanced lines fitting within max_width."""
    words = text.split()
    lines, cur = [], []
    for w in words:
        trial = " ".join(cur + [w])
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] <= max_width or not cur:
            cur.append(w)
        else:
            lines.append(" ".join(cur))
            cur = [w]
    if cur:
        lines.append(" ".join(cur))
    return lines[:2]

def build_blurred_backdrop(img: Image.Image, target_w=1080, target_h=1920) -> Image.Image:
    """Creates a dark blurred 9:16 ambient backdrop for wide landscape paintings."""
    sw, sh = img.size
    scale = max(target_w / sw, target_h / sh)
    bg = img.resize((int(sw * scale), int(sh * scale)), Image.Resampling.BILINEAR)
    cx, cy = (bg.width - target_w) // 2, (bg.height - target_h) // 2
    bg = bg.crop((cx, cy, cx + target_w, cy + target_h))
    bg = bg.filter(ImageFilter.GaussianBlur(radius=22))
    return ImageEnhance.Brightness(bg).enhance(0.42)

def select_bg_music(topic: dict) -> Path | None:
    """Selects a different background score every video by rotating through the pool without repeating the last used track."""
    explicit = topic.get("bg_music")
    if explicit:
        p = ASSETS_DIR / explicit
        if p.exists():
            return p

    available = [ASSETS_DIR / name for name in VIDEO_PRESET["bg_music_pool"] if (ASSETS_DIR / name).exists()]
    if not available:
        return None

    # Rotate sequentially based on uploaded_registry.json so consecutive videos never repeat the same track
    registry_path = FINAL_DIR / "uploaded_registry.json"
    if registry_path.exists():
        try:
            reg = json.loads(registry_path.read_text(encoding="utf-8"))
            if isinstance(reg, dict) and reg:
                last_entry = list(reg.values())[-1]
                last_track = last_entry.get("bg_music") if isinstance(last_entry, dict) else None
                names = [p.name for p in available]
                if last_track in names:
                    next_idx = (names.index(last_track) + 1) % len(available)
                    return available[next_idx]
                return available[len(reg) % len(available)]
        except Exception:
            pass

    tid = topic.get("id", "default")
    digest = int(hashlib.md5(tid.encode("utf-8")).hexdigest(), 16)
    return available[digest % len(available)]

def enhance_scene_image(img: Image.Image) -> Image.Image:
    """Applies cinematic color, contrast, brightness, and sharpness enhancement."""
    img = ImageEnhance.Brightness(img).enhance(VIDEO_PRESET["enhance_brightness"])
    img = ImageEnhance.Contrast(img).enhance(VIDEO_PRESET["enhance_contrast"])
    img = ImageEnhance.Color(img).enhance(VIDEO_PRESET["enhance_color"])
    img = ImageEnhance.Sharpness(img).enhance(VIDEO_PRESET["enhance_sharpness"])
    return img

TOPIC = {
    "id": "napoleon_rabbits",
    "title": "The Time Napoleon Was Defeated by Bunnies 🐰 #shorts",
    "hook": "Napoleon conquered most of Europe and defeated mighty empires, but he was once completely overwhelmed by 3,000 bunnies.",
    "keywords": {"NAPOLEON", "BUNNIES", "EMPIRES", "1807", "RABBITS", "CHARGED", "SWARM", "FLEE", "HORSES", "SUBSCRIBE", "100%"},
    "tags": ["#shorts", "#history", "#napoleon", "#facts", "#funnyhistory", "#weirdhistory", "#didyouknow"]
}

async def generate_voiceover(script_segments, out_audio_path):
    full_text = " ".join([seg[0] for seg in script_segments])
    temp_vtt = out_audio_path.with_suffix(".vtt")
    
    cmd = [
        EDGE_TTS_BIN,
        "--text", full_text,
        "--voice", "en-US-ChristopherNeural",
        "--rate", "+10%",  # High-energy, fast-paced human storytelling speed
        "--write-media", str(out_audio_path),
        "--write-subtitles", str(temp_vtt)
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"edge-tts failed: {proc.stderr}")

    probe = subprocess.run([FFMPEG_BIN, "-i", str(out_audio_path)], capture_output=True, text=True)
    duration = 42.0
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
    """
    Transforms sentence subtitles into rapid 2-word kinetic chunks
    with exact active-word timing for mobile Shorts center viewing.
    """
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
    """Generates an animated circular Dr. Hoot avatar with glowing pulsing ring."""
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

def build_scene_schedule(script_segments, total_duration, available_keys=None):
    """Calculates exact start and end times for each visual shot, auto-splitting long scenes into rapid B-roll cuts."""
    available_keys = set(available_keys or [])
    alt_motions = ["fast_push", "whip_pan_right", "dramatic_pull", "whip_pan_left", "punch_zoom"]
    schedule = []
    total_weights = sum(s[1] for s in script_segments)
    curr = 0.0
    shot_idx = 0

    for seg in script_segments:
        text, weight, scene_key, motion_type = seg
        seg_duration = (weight / total_weights) * total_duration
        sub_key = f"{scene_key}_b"
        is_outro = scene_key in ["outro", "shot_14", "scene_dr_hoot_pointing"]

        if not is_outro and seg_duration > VIDEO_PRESET["split_threshold_sec"] and sub_key in available_keys:
            half = seg_duration / 2.0
            schedule.append({
                "idx": shot_idx,
                "scene_key": scene_key,
                "motion": motion_type,
                "start": curr,
                "end": curr + half,
                "text": text
            })
            shot_idx += 1
            next_motion = alt_motions[shot_idx % len(alt_motions)]
            schedule.append({
                "idx": shot_idx,
                "scene_key": sub_key,
                "motion": next_motion,
                "start": curr + half,
                "end": curr + seg_duration,
                "text": text
            })
            shot_idx += 1
        else:
            schedule.append({
                "idx": shot_idx,
                "scene_key": scene_key,
                "motion": motion_type,
                "start": curr,
                "end": curr + seg_duration,
                "text": text
            })
            shot_idx += 1
        curr += seg_duration
    return schedule

def create_vignette_overlay(width, height):
    """Creates a cinematic radial vignette to keep focus locked in the center."""
    vignette = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(vignette)
    cx, cy = width // 2, height // 2
    max_dist = math.sqrt(cx**2 + cy**2)
    # Step-gradient vignette
    for r in range(int(max_dist), int(width * 0.4), -25):
        alpha = int(140 * ((r - width * 0.4) / (max_dist - width * 0.4)) ** 1.8)
        alpha = min(160, max(0, alpha))
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(0, 0, 0, alpha), width=26)
    return vignette

def get_scene_frame(scene_img, t_rel, dur, motion_type, target_w=1080, target_h=1920, shake=0):
    """Applies cubic-eased full-screen 9:16 camera motion with velocity cut-entry punch and wide-art sweep."""
    sw, sh = scene_img.size
    raw_p = max(0.0, min(1.0, t_rel / max(0.1, dur)))
    progress = raw_p * raw_p * (3.0 - 2.0 * raw_p)  # Smooth cubic ease-in-out

    base_scale = max(target_w / sw, target_h / sh) * 1.16
    nw, nh = int(sw * base_scale), int(sh * base_scale)

    # Snappy 0.22s CapCut-style velocity zoom settle on every cut
    cut_punch = 0.055 * ((1.0 - min(1.0, t_rel / 0.22)) ** 2) if t_rel < 0.22 else 0.0
    wide_sweep = 180 if (sw / max(1, sh)) > 1.25 else 95

    if motion_type in ("fast_push", "push_in"):
        zoom = 1.05 + 0.22 * progress + cut_punch
        pan_x = int(35 * math.sin(progress * math.pi))
        pan_y = int(18 * progress)
    elif motion_type in ("dramatic_pull", "zoom_out"):
        zoom = 1.26 - 0.20 * progress + cut_punch
        pan_x = int(30 * math.cos(progress * math.pi))
        pan_y = int(-15 * progress)
    elif motion_type in ("whip_pan_left", "pan_left"):
        zoom = 1.14 + cut_punch
        pan_x = int(wide_sweep - 2 * wide_sweep * progress)
        pan_y = int(14 * math.sin(progress * 2 * math.pi))
    elif motion_type in ("whip_pan_right", "pan_right"):
        zoom = 1.14 + cut_punch
        pan_x = int(-wide_sweep + 2 * wide_sweep * progress)
        pan_y = int(14 * math.cos(progress * 2 * math.pi))
    elif motion_type == "punch_zoom":
        zoom = 1.10 + 0.16 * math.sin(min(1.0, raw_p * 3.5) * math.pi / 2) + cut_punch
        pan_x = int(15 * math.sin(progress * 6))
        pan_y = int(14 * progress)
    elif motion_type == "bounce_in":
        zoom = 1.08 + 0.05 * math.sin(raw_p * 4 * math.pi) + cut_punch
        pan_x = int(15 * math.sin(raw_p * 3 * math.pi))
        pan_y = int(10 * math.cos(raw_p * 3 * math.pi))
    else:
        zoom = 1.06 + 0.08 * progress + cut_punch
        pan_x, pan_y = 0, 0

    if shake > 0:
        pan_x += int(shake * math.sin(t_rel * 45))
        pan_y += int(shake * math.cos(t_rel * 40))

    zw, zh = int(nw * zoom), int(nh * zoom)
    scaled = scene_img.resize((zw, zh), Image.Resampling.BICUBIC)

    crop_x = max(0, min(zw - target_w, (zw - target_w) // 2 + pan_x))
    crop_y = max(0, min(zh - target_h, (zh - target_h) // 2 + pan_y))
    return scaled.crop((crop_x, crop_y, crop_x + target_w, crop_y + target_h))

def render_multi_scene_shorts(audio_path, duration, timed_subs, out_video_path, scene_assets=None):
    width, height = 1080, 1920
    fps = 30
    total_frames = int(duration * fps)

    print("Loading visual scene assets...")
    active_assets = scene_assets if scene_assets else SCENE_ASSETS
    loaded_scenes = {}
    default_bg = ASSETS_DIR / "character.jpg"

    for k, p in active_assets.items():
        if Path(p).exists():
            try:
                raw_im = Image.open(p).convert("RGB")
                loaded_scenes[k] = raw_im if k == "avatar_face" else enhance_scene_image(raw_im)
            except Exception as e:
                print(f"Warning: could not open {p} for {k}: {e}, using default.")
                loaded_scenes[k] = enhance_scene_image(Image.open(default_bg).convert("RGB"))
        else:
            print(f"Warning: asset {p} not found for [{k}], using default.")
            loaded_scenes[k] = enhance_scene_image(Image.open(default_bg).convert("RGB"))

    avatar_face_img = loaded_scenes.get("avatar_face")
    if not avatar_face_img:
        avatar_face_img = Image.open(ASSETS_DIR / "avatar_face.jpg").convert("RGB") if (ASSETS_DIR / "avatar_face.jpg").exists() else Image.open(default_bg).convert("RGB")

    schedule = build_scene_schedule(TOPIC["script"], duration, available_keys=loaded_scenes.keys())
    keywords_set = TOPIC["keywords"]
    kinetic_chunks = build_kinetic_word_schedule(timed_subs, keywords_set)

    font_main = ImageFont.truetype(FONT_PATH, 74)
    font_active = ImageFont.truetype(FONT_PATH, 84)
    font_badge = ImageFont.truetype(FONT_BADGE, 28)
    font_banner = ImageFont.truetype(FONT_BADGE, 38)

    # Pre-render vignette, subtitle contrast scrim, white flash, hook title banner, and outro CTA pill
    vignette_overlay = create_vignette_overlay(width, height)
    sub_scrim = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    scrim_draw = ImageDraw.Draw(sub_scrim)
    scrim_cy = height // 2 + 165
    for dy in range(-120, 121, 6):
        alpha = int(115 * max(0.0, 1.0 - (abs(dy) / 120.0) ** 1.6))
        scrim_draw.rectangle([(0, scrim_cy + dy), (width, scrim_cy + dy + 6)], fill=(0, 0, 0, alpha))

    white_flash = Image.new("RGB", (width, height), (255, 255, 255))

    hook_banner_ov = None
    banner_title = clean_banner_text(TOPIC.get("title", ""))
    if banner_title:
        hook_banner_ov = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        hb_draw = ImageDraw.Draw(hook_banner_ov)
        lines = wrap_text_lines(hb_draw, banner_title.upper(), font_banner, 860)
        box_h = 40 + len(lines) * 48
        box_y = 145
        hb_draw.rounded_rectangle(
            [(70, box_y), (width - 70, box_y + box_h)],
            radius=22,
            fill=(10, 10, 14, 215),
            outline=(255, 215, 0, 235),
            width=3,
        )
        for li, line_txt in enumerate(lines):
            lb = hb_draw.textbbox((0, 0), line_txt, font=font_banner)
            lw = lb[2] - lb[0]
            hb_draw.text(((width - lw) // 2, box_y + 20 + li * 48), line_txt, font=font_banner, fill="#FFE600")

    cta_overlay = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    cta_draw = ImageDraw.Draw(cta_overlay)
    cta_txt = "COMMENT YOUR ANSWER BELOW!"
    cb = cta_draw.textbbox((0, 0), cta_txt, font=font_badge)
    cw = cb[2] - cb[0]
    cx1 = (width - (cw + 64)) // 2
    cy1 = height - 470
    cta_draw.rounded_rectangle(
        [(cx1, cy1), (cx1 + cw + 64, cy1 + 62)],
        radius=20,
        fill=(15, 15, 20, 225),
        outline=(255, 215, 0, 240),
        width=3,
    )
    cta_draw.text((cx1 + 32, cy1 + 14), cta_txt, font=font_badge, fill="#FFE600")

    mixed_audio = OUTPUT_DIR / f"{TOPIC['id']}_voice_mixed.mp3"
    bg_track = select_bg_music(TOPIC)
    bg_vol = VIDEO_PRESET["bg_volume"]
    sfx_boom = ASSETS_DIR / "sfx_boom.wav"
    sfx_whoosh = ASSETS_DIR / "sfx_whoosh.wav"
    print(f"Mixing cinematic background score: {bg_track.name if bg_track else 'synth fallback'} (vol={bg_vol}) + SFX...")
    fade_out_start = max(1.0, duration - 2.0)
    if bg_track and bg_track.exists():
        cmd_inputs = ["-i", str(audio_path), "-stream_loop", "-1", "-i", str(bg_track)]
        filters = [
            "[0:a]acompressor=threshold=-18dB:ratio=2.5:attack=5:release=50,volume=1.08[v]",
            f"[1:a]highpass=f=90,lowpass=f=11000,volume={bg_vol},afade=t=in:ss=0:d=0.4,afade=t=out:st={fade_out_start:.2f}:d=2[bg]",
        ]
        mix_labels = ["[v]", "[bg]"]
        in_idx = 2

        if sfx_boom.exists():
            cmd_inputs.extend(["-i", str(sfx_boom)])
            filters.append(f"[{in_idx}:a]adelay=30|30,volume={VIDEO_PRESET['sfx_boom_volume']}[boom]")
            mix_labels.append("[boom]")
            in_idx += 1

        cut_times_ms = [int(s["start"] * 1000) for s in schedule[1:] if "_b" not in s["scene_key"] and s["start"] > 0.8][:8]
        if sfx_whoosh.exists() and cut_times_ms:
            cmd_inputs.extend(["-i", str(sfx_whoosh)])
            split_labels = [f"[w{i}]" for i in range(len(cut_times_ms))]
            filters.append(f"[{in_idx}:a]volume={VIDEO_PRESET['sfx_whoosh_volume']},asplit={len(cut_times_ms)}{''.join(split_labels)}")
            for i, ms in enumerate(cut_times_ms):
                filters.append(f"[w{i}]adelay={ms}|{ms}[wd{i}]")
                mix_labels.append(f"[wd{i}]")

        filter_complex = "; ".join(filters) + f"; {''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0[aout]"
        mix_cmd = [
            FFMPEG_BIN, "-y",
            *cmd_inputs,
            "-filter_complex", filter_complex,
            "-map", "[aout]",
            "-c:a", "libmp3lame",
            "-b:a", "192k",
            str(mixed_audio)
        ]
    else:
        mix_cmd = [
            FFMPEG_BIN, "-y",
            "-i", str(audio_path),
            "-f", "lavfi",
            "-i", "aevalsrc=0.04*sin(2*PI*110*t)+0.025*sin(2*PI*146.83*t)+0.02*sin(2*PI*220*t):s=24000",
            "-filter_complex",
            f"[0:a]volume=1.0[v]; [1:a]volume=0.20,afade=t=in:ss=0:d=0.8,afade=t=out:st={fade_out_start:.2f}:d=2[bg]; [v][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]",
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
    print(f"Rendering {total_frames} frames ({duration:.1f}s) across {len(schedule)} rapid scenes...")

    crossfade_dur = 0.20  # Fast snappy cut

    for f in range(total_frames):
        t = f / fps

        # Active scene lookup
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
        fallback_scene = loaded_scenes.get("shot_1", Image.open(default_bg).convert("RGB"))
        cur_img = loaded_scenes.get(active_scene["scene_key"], fallback_scene)

        # Check for camera shake triggers
        shake_amt = 0
        if any(kw in active_scene["text"].upper() for kw in ["OVERWHELMED", "CHARGED", "SWARM", "FLEE", "EXPLOSION", "BUNNIES", "TSUNAMI", "EXPLODED", "SURGE", "MOLASSES", "COLLAPSED", "SWEPT"]):
            if 0.2 < t_rel < 1.4:
                shake_amt = 12

        # 1. Full-screen 9:16 frame render with cubic easing & velocity cut punch
        frame = get_scene_frame(cur_img, t_rel, dur, active_scene["motion"], width, height, shake=shake_amt)

        # 2. Flash cut on scene boundary (first 3 frames)
        if t_rel < 0.10:
            flash_alpha = 0.25 * (1.0 - t_rel / 0.10)
            frame = Image.blend(frame, white_flash, flash_alpha)

        # 3. Fast Crossfade near scene exit
        time_to_end = active_scene["end"] - t
        if next_scene and time_to_end < crossfade_dur and time_to_end >= 0:
            alpha = (crossfade_dur - time_to_end) / crossfade_dur
            next_img = loaded_scenes.get(next_scene["scene_key"], fallback_scene)
            next_frame = get_scene_frame(next_img, 0.0, next_scene["end"] - next_scene["start"], next_scene["motion"], width, height)
            frame = Image.blend(frame, next_frame, alpha * 0.8)

        # 4. Cinematic Vignette + Subtitle Contrast Scrim
        frame.paste(vignette_overlay, (0, 0), vignette_overlay)
        frame.paste(sub_scrim, (0, 0), sub_scrim)

        # 4b. Viral Hook Title Banner (0.0s - 2.8s)
        if hook_banner_ov is not None and t < VIDEO_PRESET["hook_banner_sec"]:
            frame.paste(hook_banner_ov, (0, 0), hook_banner_ov)

        # 5. Animated Narrator Bubble (PiP) on B-roll scenes
        is_outro = active_scene["scene_key"] in ["shot_14", "outro", "scene_dr_hoot_pointing"]
        if not is_outro:
            speech_bounce = math.sin(t * 16.0)
            cur_size = int(220 + 12 * speech_bounce)
            glow_phase = t * 7.0
            avatar_bubble = create_circular_avatar(avatar_face_img, cur_size, glow_phase)
            
            av_x = 60
            av_y = height - 740 + int(6 * math.sin(t * 3.5))
            frame.paste(avatar_bubble, (av_x, av_y), avatar_bubble)

            # Narrator Name Badge underneath
            badge_w, badge_h = 160, 44
            bx = av_x + (cur_size - badge_w) // 2 + 8
            by = av_y + cur_size + 6
            badge_ov = Image.new("RGBA", (width, height), (0, 0, 0, 0))
            b_draw = ImageDraw.Draw(badge_ov)
            b_draw.rounded_rectangle([(bx, by), (bx + badge_w, by + badge_h)], radius=15, fill=(0, 0, 0, 220), outline=(255, 215, 0, 230), width=2)
            frame.paste(badge_ov, (0, 0), badge_ov)
            
            d_frame = ImageDraw.Draw(frame)
            d_frame.text((bx + 18, by + 6), "DR. HOOT", font=font_badge, fill="#FFE600")

            # Live animated gold speech waveform bars beside Dr. Hoot
            wx_base = av_x + cur_size + 26
            wy_mid = av_y + cur_size // 2
            for bi in range(5):
                bar_h = int(14 + 26 * abs(math.sin(t * 14.0 + bi * 1.1)))
                bx1 = wx_base + bi * 14
                d_frame.rounded_rectangle(
                    [(bx1, wy_mid - bar_h // 2), (bx1 + 8, wy_mid + bar_h // 2)],
                    radius=4,
                    fill="#FFE600"
                )
        else:
            frame.paste(cta_overlay, (0, 0), cta_overlay)

        # 6. Responsive Center-Screen Kinetic Subtitles (MrBeast Style)
        # Find current 2-word chunk
        active_chunk = None
        for c in kinetic_chunks:
            if c["start"] <= t <= c["end"]:
                active_chunk = c
                break

        if active_chunk:
            draw = ImageDraw.Draw(frame)
            center_y = height // 2 + 120  # Centered below visual focal point

            # Calculate total width of the 2-3 word chunk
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
                # Color scheme: Active keyword = Neon Yellow, active word = Neon Yellow, inactive = White
                if e["is_active"] or e["is_keyword"]:
                    color = "#FFE600"
                    stroke_w = 12
                else:
                    color = "#FFFFFF"
                    stroke_w = 9

                # Deep Drop Shadow
                draw.text(
                    (curr_x + 6, center_y + 6), e["word"],
                    font=e["font"],
                    fill=(0, 0, 0, 180)
                )

                # Heavy Black Stroke Outline + Text
                draw.text(
                    (curr_x, center_y), e["word"],
                    font=e["font"],
                    fill=color,
                    stroke_width=stroke_w,
                    stroke_fill="black"
                )
                curr_x += e["width"] + 24

        # 7. Sleek Retention Progress Bar at top edge
        pb_h = VIDEO_PRESET["progress_bar_height"]
        pb_w = int(width * min(1.0, max(0.0, t / max(0.1, duration))))
        if pb_w > 0:
            d_pb = ImageDraw.Draw(frame)
            d_pb.rectangle([(0, 0), (width, pb_h)], fill=(20, 20, 20))
            d_pb.rectangle([(0, 0), (pb_w, pb_h)], fill="#FFE600")

        pipe.stdin.write(frame.tobytes())

    pipe.stdin.close()
    pipe.wait()
    if pipe.returncode != 0:
        err = pipe.stderr.read().decode()
        raise RuntimeError(f"FFmpeg render error: {err}")
    print(f"Ultra-viral Short successfully generated at: {out_video_path}")

def main():
    print(f"=== ULTRA-VIRAL REEL GENERATOR: {TOPIC['title']} ===")
    audio_path = OUTPUT_DIR / f"{TOPIC['id']}_voice.mp3"
    duration, timed_subs = asyncio.run(generate_voiceover(TOPIC["script"], audio_path))
    out_video = FINAL_DIR / f"{TOPIC['id']}_shorts_multiscene.mp4"
    render_multi_scene_shorts(audio_path, duration, timed_subs, out_video)

if __name__ == "__main__":
    main()
