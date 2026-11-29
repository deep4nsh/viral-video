#!/usr/bin/env python3
"""
Automated YouTube Uploader for /final directory
- Detects unuploaded .mp4 videos in the /final folder
- Pairs them with their corresponding metadata JSON
- Uploads directly via YouTube Data API v3
- Tracks uploaded videos in uploaded_registry.json to prevent duplicates
"""

import os
import sys
import time
import json
import argparse
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).resolve().parent
FINAL_DIR = BASE_DIR / "final"
REGISTRY_FILE = FINAL_DIR / "uploaded_registry.json"
CLIENT_SECRETS_FILE = BASE_DIR / "client_secret.json"
if not CLIENT_SECRETS_FILE.exists():
    alt = BASE_DIR / "client_secrets.json"
    if alt.exists():
        CLIENT_SECRETS_FILE = alt

TOKEN_FILE = BASE_DIR / "token.json"

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

def load_registry():
    if REGISTRY_FILE.exists():
        try:
            return json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}

def save_registry(registry):
    REGISTRY_FILE.write_text(json.dumps(registry, indent=2), encoding="utf-8")

def get_authenticated_service():
    """Authenticates using stored token or initiates OAuth flow."""
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build

    creds = None
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Refreshing expired OAuth token...")
            creds.refresh(Request())
        else:
            if not CLIENT_SECRETS_FILE.exists():
                print("\n" + "=" * 70)
                print("⚠️  MISSING: client_secret.json")
                print("=" * 70)
                print("To give YouTube Studio access, you need a free Google Cloud OAuth key:")
                print("1. Go to Google Cloud Console: https://console.cloud.google.com")
                print("2. Create a project (e.g. 'YouTube-Automator')")
                print("3. Go to 'APIs & Services' -> 'Library' -> search 'YouTube Data API v3' -> click ENABLE")
                print("4. Go to 'Credentials' -> 'Create Credentials' -> 'OAuth client ID'")
                print("   - Application type: 'Desktop App'")
                print("   - Name: 'YouTube Auto Uploader'")
                print("5. Download the JSON file, rename it to 'client_secret.json', and place it in:")
                print(f"   {CLIENT_SECRETS_FILE}")
                print("=" * 70 + "\n")
                sys.exit(1)

            print("Opening browser for 1-time YouTube Studio OAuth authorization...")
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRETS_FILE), SCOPES)
            creds = flow.run_local_server(port=0)

        TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
        print("✓ Authentication token saved to token.json.")

    return build("youtube", "v3", credentials=creds)

def find_metadata_for_video(video_path: Path):
    """Finds matching metadata JSON for a given video."""
    stem = video_path.stem
    candidates = [
        video_path.with_name(f"{stem}_metadata.json"),
        video_path.with_suffix(".json"),
        FINAL_DIR / "carrots_metadata.json"
    ]
    for c in candidates:
        if c.exists():
            try:
                return json.loads(c.read_text(encoding="utf-8"))
            except Exception:
                pass
    
    # Fallback default metadata
    clean_title = stem.replace("_", " ").title()
    return {
        "title": f"{clean_title} #shorts",
        "description": f"Interesting animated facts with Dr. Hoot!\n\n#shorts #facts #history",
        "tags": ["shorts", "facts", "history", "animation"],
        "privacy": "public"
    }

def delete_video_assets(video_path: Path):
    """Deletes the video file, metadata, intermediate files, and wipes temp scene images after verified upload."""
    stem = video_path.stem
    # 1. Delete video file in final/
    if video_path.exists():
        video_path.unlink()
        print(f"🗑️ Deleted uploaded video: {video_path.name}")
    
    # 2. Delete matching metadata in final/
    for mf in [video_path.with_name(f"{stem}_metadata.json"), video_path.with_suffix(".json")]:
        if mf.exists():
            mf.unlink()
            print(f"🗑️ Deleted metadata file: {mf.name}")
    
    # 3. Clean intermediate files in output/
    output_dir = BASE_DIR / "output"
    if output_dir.exists():
        prefix = stem.replace("_shorts_multiscene", "").replace("_shorts", "")
        # Also handle leading numbering like 01_why_carrots... -> carrots
        parts = prefix.split("_")
        candidates = [prefix] + [p for p in parts if len(p) > 3]
        for f in output_dir.iterdir():
            if f.is_file() and any(c.lower() in f.name.lower() for c in candidates):
                f.unlink()
                print(f"🗑️ Cleaned intermediate file: {f.name}")

    # 4. Wipe out all temporary scene images
    try:
        import asset_fetcher
        asset_fetcher.wipe_temp_scene_assets()
    except Exception as e:
        print(f"Notice: could not auto-wipe temp scenes: {e}")

def upload_video(youtube, video_path: Path, metadata: dict):
    from googleapiclient.http import MediaFileUpload
    from googleapiclient.errors import HttpError

    title = metadata.get("title", f"{video_path.stem} #shorts")
    if "#shorts" not in title.lower():
        title = f"{title} #shorts"

    description = metadata.get("description", "Interesting animated story!\n#shorts")
    tags = metadata.get("tags", ["#shorts", "facts"])
    # Strip # from tags list for YouTube tag format
    clean_tags = [t.lstrip("#") for t in tags]

    privacy_status = metadata.get("privacy", "public")

    body = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": clean_tags[:50],
            "categoryId": "27"  # 27 = Education
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
            "embeddable": True
        }
    }

    media = MediaFileUpload(
        str(video_path),
        mimetype="video/mp4",
        chunksize=1024 * 1024 * 4,
        resumable=True
    )

    print(f"\nUploading to YouTube: {title}")
    print(f"File: {video_path.name} ({round(video_path.stat().st_size / (1024*1024), 1)} MB)")

    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media
    )

    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            progress = int(status.progress() * 100)
            print(f"  Uploading: {progress}% complete...", end="\r", flush=True)

    video_id = response.get("id")
    video_url = f"https://youtube.com/shorts/{video_id}"
    print(f"\n✓ SUCCESS! Uploaded to YouTube:")
    print(f"  URL: {video_url}")
    return video_id, video_url

def process_unuploaded_videos():
    FINAL_DIR.mkdir(parents=True, exist_ok=True)
    registry = load_registry()

    all_videos = sorted(list(FINAL_DIR.glob("*.mp4")))
    if not all_videos:
        print("No .mp4 video files found in /final folder.")
        return 0

    pending = [v for v in all_videos if v.name not in registry]
    if not pending:
        print(f"All {len(all_videos)} video(s) in /final are already uploaded! (Tracked in uploaded_registry.json)")
        return 0

    print(f"Found {len(pending)} unuploaded video(s) in /final:")
    for v in pending:
        print(f"  - {v.name}")

    youtube = get_authenticated_service()

    for v in pending:
        metadata = find_metadata_for_video(v)
        try:
            video_id, video_url = upload_video(youtube, v, metadata)
            registry[v.name] = {
                "youtube_id": video_id,
                "url": video_url,
                "uploaded_at": datetime.now(timezone.utc).isoformat(),
                "title": metadata.get("title", v.stem)
            }
            save_registry(registry)
            delete_video_assets(v)
        except Exception as e:
            print(f"❌ Error uploading {v.name}: {e}")

    print("\nBatch processing complete.")
    return len(pending)

def main():
    parser = argparse.ArgumentParser(description="Upload unuploaded videos from /final to YouTube Studio")
    parser.add_argument("--watch", action="store_true", help="Run as watcher checking /final every 5 minutes")
    args = parser.parse_args()

    if args.watch:
        print("Started YouTube Uploader watcher (checking every 5 minutes)...")
        while True:
            try:
                process_unuploaded_videos()
            except Exception as e:
                print(f"Watcher error: {e}")
            time.sleep(300)
    else:
        process_unuploaded_videos()

if __name__ == "__main__":
    main()
