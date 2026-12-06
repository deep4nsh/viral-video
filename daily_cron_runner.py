#!/usr/bin/env python3
"""
Fully Autonomous Daily YouTube Shorts Creator & Uploader
- Runs daily at 12:00 PM (12 noon) via macOS LaunchAgent or Cron
- 0 manual input: picks next unused viral topic, generates audio & multi-scene video
- Automatically uploads directly to YouTube channel and logs result
"""

import os
import sys
import json
import asyncio
import subprocess
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).resolve().parent
TOPICS_FILE = BASE_DIR / "topics.json"
FINAL_DIR = BASE_DIR / "final"
LOGS_DIR = BASE_DIR / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)
UPLOAD_LOG = LOGS_DIR / "daily_uploads.log"

FINAL_DIR.mkdir(parents=True, exist_ok=True)
REGISTRY_FILE = FINAL_DIR / "uploaded_registry.json"

import pipeline
import auto_uploader
import asset_fetcher

def log_event(message: str):
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    line = f"[{timestamp}] {message}"
    print(line)
    with open(UPLOAD_LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")

def main():
    log_event("=== STARTING AUTOPILOT UPLOAD RUN (4x Daily Schedule) ===")

    if not TOPICS_FILE.exists():
        log_event("ERROR: topics.json not found!")
        sys.exit(1)

    topics = json.loads(TOPICS_FILE.read_text(encoding="utf-8"))
    registry = auto_uploader.load_registry()

    # 18-hour cooldown guard to prevent same-day double uploads (e.g. manual + delayed cron)
    if os.getenv("FORCE_UPLOAD", "").lower() != "true" and registry:
        latest_ts = None
        for entry in registry.values():
            ts_str = entry.get("uploaded_at") if isinstance(entry, dict) else None
            if ts_str:
                try:
                    dt = datetime.fromisoformat(ts_str.replace("Z", "+00:00"))
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=timezone.utc)
                    if latest_ts is None or dt > latest_ts:
                        latest_ts = dt
                except ValueError:
                    pass
        if latest_ts is not None:
            hours_since = (datetime.now(timezone.utc) - latest_ts).total_seconds() / 3600.0
            if hours_since < 18.0:
                log_event(
                    f"Skipping upload: last Short was uploaded {hours_since:.1f}h ago (< 18.0h cooldown). "
                    "Set FORCE_UPLOAD=true to override."
                )
                sys.exit(0)

    # Find first unuploaded topic
    chosen_topic = None
    for t in topics:
        video_name = f"{t['id']}_shorts_multiscene.mp4"
        if video_name not in registry and f"01_why_carrots_are_a_political_lie.mp4" != video_name:
            chosen_topic = t
            break

    if not chosen_topic:
        log_event("All scheduled topics in topics.json have already been uploaded! Please add more topics.")
        sys.exit(0)

    log_event(f"Selected Topic: '{chosen_topic['title']}' (ID: {chosen_topic['id']})")

    # 1. Fetch Dynamic Topic-Specific Visual Assets
    log_event("Wiping any leftover temporary scene images...")
    asset_fetcher.wipe_temp_scene_assets()
    log_event(f"Fetching unique theme-specific scene images for '{chosen_topic['id']}'...")
    scene_assets = asset_fetcher.fetch_scene_assets(chosen_topic)
    log_event(f"Staged {len(scene_assets)} scene assets.")

    # 2. Synthesize Audio
    audio_path = pipeline.OUTPUT_DIR / f"{chosen_topic['id']}_voice.mp3"
    log_event("Synthesizing voiceover with edge-tts...")
    duration, timed_subs = asyncio.run(
        pipeline.generate_voiceover(chosen_topic["script"], audio_path)
    )
    log_event(f"Audio synthesized: {duration:.2f}s with {len(timed_subs)} subtitle timestamps.")

    # 3. Render Multi-Scene Video
    out_video = FINAL_DIR / f"{chosen_topic['id']}_shorts_multiscene.mp4"
    if out_video.exists():
        out_video.unlink()
    log_event(f"Rendering ultra-responsive animated video to: {out_video.name}...")
    chosen_topic["keywords"] = set(chosen_topic.get("keywords", []))
    pipeline.TOPIC = chosen_topic
    pipeline.render_multi_scene_shorts(audio_path, duration, timed_subs, out_video, scene_assets=scene_assets)
    log_event("Rendering complete.")

    # Save a local preview copy for direct viewing (skip in CI)
    if not os.getenv("GITHUB_ACTIONS"):
        import shutil
        preview_copy = BASE_DIR / f"preview_{chosen_topic['id']}.mp4"
        shutil.copy2(out_video, preview_copy)
        log_event(f"Saved local preview copy to: {preview_copy.name}")

    # 3. Save Metadata
    meta_path = FINAL_DIR / f"{chosen_topic['id']}_metadata.json"
    meta = {
        "title": chosen_topic["title"],
        "description": f"{chosen_topic['hook']}\n\nDid you know this bizarre history fact? Share your thoughts below!\n\n#shorts #facts #history #education #animation #mindblown",
        "tags": chosen_topic["tags"],
        "pinned_comment": "Which bizarre history secret should Dr. Hoot uncover next? Drop it below! 👇",
        "video_file": str(out_video),
        "duration_seconds": round(duration, 2)
    }
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")

    # 4. Upload to YouTube
    log_event("Connecting to YouTube Data API for automatic upload...")
    youtube = auto_uploader.get_authenticated_service()
    video_id, video_url = auto_uploader.upload_video(youtube, out_video, meta)

    # 5. Record to Registry
    bg_used = pipeline.select_bg_music(chosen_topic)
    registry[out_video.name] = {
        "youtube_id": video_id,
        "url": video_url,
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        "title": chosen_topic["title"],
        "bg_music": bg_used.name if bg_used else "synth"
    }
    auto_uploader.save_registry(registry)
    log_event(f"Cleaning up local video file and temp assets for {out_video.name}...")
    auto_uploader.delete_video_assets(out_video)

    log_event(f"🎉 SUCCESS! Daily Short uploaded and published at: {video_url}")
    log_event("=== AUTOPILOT RUN FINISHED ===")

if __name__ == "__main__":
    main()
