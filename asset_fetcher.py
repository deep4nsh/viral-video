#!/usr/bin/env python3
"""
Smart Dynamic Asset Fetcher for YouTube Shorts
- Fetches unique, topic-specific high-resolution artwork & historical images
- Uses Wikipedia Page Images & Wikimedia Commons 1920px thumbnail endpoints for zero rate limits
- Wipes out all temporary scene images upon upload verification
"""

import os
import io
import re
import json
import time
import urllib.request
import urllib.parse
import urllib.error
from pathlib import Path
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
TEMP_SCENES_DIR = ASSETS_DIR / "temp_scenes"
TEMP_SCENES_DIR.mkdir(parents=True, exist_ok=True)

API_USER_AGENT = "ViralVideoEducationBot/1.0 (https://github.com/viralvideo; contact@viralvideobot.com) Python-urllib/3.14"
CDN_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://commons.wikimedia.org"
}

def clean_query(q: str) -> str:
    """Removes special characters that might break API queries."""
    return re.sub(r"[^\w\s-]", "", q).strip()

def download_image_pil(img_url: str, timeout: int = 15, retries: int = 2) -> Image.Image:
    """Downloads an image from URL with polite retry/backoff and returns a valid Pillow RGB Image."""
    headers = {"User-Agent": API_USER_AGENT, "Accept": "image/*,*/*;q=0.8"}
    last_err = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(img_url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read()
                im = Image.open(io.BytesIO(data))
                return im.convert("RGB")
        except urllib.error.HTTPError as e:
            last_err = e
            if e.code in (429, 503) and attempt < retries:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
    raise last_err

def search_openverse_image(query: str, exclude_urls=None):
    """Searches Openverse CC/Public-Domain image API as a zero-key fallback."""
    exclude_urls = exclude_urls or set()
    try:
        ov_url = f"https://api.openverse.org/v1/images/?q={urllib.parse.quote(query)}&page_size=8&mature=false"
        req = urllib.request.Request(ov_url, headers={"User-Agent": API_USER_AGENT})
        with urllib.request.urlopen(req, timeout=10) as r:
            data = json.loads(r.read().decode("utf-8"))
        for item in data.get("results", []):
            u = item.get("url")
            w = item.get("width") or 0
            if u and u not in exclude_urls and w >= 600:
                if not any(u.lower().endswith(ext) for ext in (".svg", ".gif", ".webp")):
                    return u, f"Openverse ({item.get('source', 'cc')})"
    except Exception:
        pass
    return None, None

def search_wikipedia_page_image(query: str, exclude_urls=None):
    """Searches Wikipedia for the best matching article and retrieves its 1920px thumbnail image URL."""
    exclude_urls = exclude_urls or set()
    try:
        # 1. Search Wikipedia for top page
        s_url = f"https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(query)}&format=json"
        req = urllib.request.Request(s_url, headers={"User-Agent": API_USER_AGENT})
        titles_to_try = []
        with urllib.request.urlopen(req, timeout=8) as r:
            s_data = json.loads(r.read().decode("utf-8"))
            for res in s_data.get("query", {}).get("search", [])[:5]:
                titles_to_try.append(res["title"])

        if not titles_to_try:
            titles_to_try = [query]

        # 2. Try getting 1920px thumbnail for top titles
        for title in titles_to_try:
            p_url = f"https://en.wikipedia.org/w/api.php?action=query&titles={urllib.parse.quote(title)}&prop=pageimages&pithumbsize=1920&format=json"
            req_p = urllib.request.Request(p_url, headers={"User-Agent": API_USER_AGENT})
            with urllib.request.urlopen(req_p, timeout=8) as r_p:
                p_data = json.loads(r_p.read().decode("utf-8"))
                for page in p_data.get("query", {}).get("pages", {}).values():
                    thumb = page.get("thumbnail", {})
                    src = thumb.get("source")
                    if src and src not in exclude_urls:
                        return src, f"Wikipedia ({title})"
    except Exception:
        pass
    return None, None

def search_commons_image(query: str, exclude_urls=None):
    """Searches Wikimedia Commons for 1920px thumbnail images matching the query."""
    exclude_urls = exclude_urls or set()
    try:
        c_url = f"https://commons.wikimedia.org/w/api.php?action=query&list=search&srsearch={urllib.parse.quote(query)}&srnamespace=6&srlimit=10&format=json"
        req_c = urllib.request.Request(c_url, headers={"User-Agent": API_USER_AGENT})
        with urllib.request.urlopen(req_c, timeout=8) as r_c:
            c_data = json.loads(r_c.read().decode("utf-8"))
            results = c_data.get("query", {}).get("search", [])

        for res in results[:8]:
            t = res["title"]
            if any(ext in t.lower() for ext in [".pdf", ".ogg", ".oga", ".mp3", ".wav", ".webm", ".djvu", ".svg"]):
                continue

            info_url = f"https://commons.wikimedia.org/w/api.php?action=query&titles={urllib.parse.quote(t)}&prop=imageinfo&iiprop=url|size&iiurlwidth=1920&format=json"
            req_info = urllib.request.Request(info_url, headers={"User-Agent": API_USER_AGENT})
            with urllib.request.urlopen(req_info, timeout=8) as r_info:
                d_info = json.loads(r_info.read().decode("utf-8"))
                for p in d_info.get("query", {}).get("pages", {}).values():
                    imginfo = p.get("imageinfo", [{}])[0]
                    u = imginfo.get("thumburl") or imginfo.get("url")
                    if u and u not in exclude_urls:
                        return u, f"Commons ({t})"
    except Exception:
        pass
    return None, None

def fetch_single_scene_image(query: str, out_path: Path, exclude_urls=None, prefer_commons=False) -> str | None:
    """Tries multiple strategies to fetch a high-res image and save it as JPEG. Returns fetched URL or None."""
    clean_q = clean_query(query)
    exclude_urls = exclude_urls if exclude_urls is not None else set()

    if prefer_commons:
        img_url, src = search_commons_image(clean_q, exclude_urls)
        if not img_url:
            img_url, src = search_wikipedia_page_image(clean_q, exclude_urls)
    else:
        img_url, src = search_wikipedia_page_image(clean_q, exclude_urls)
        if not img_url:
            img_url, src = search_commons_image(clean_q, exclude_urls)

    # Strategy 3: Openverse CC image search (reliable fallback if Wikimedia 429s)
    if not img_url:
        img_url, src = search_openverse_image(clean_q, exclude_urls)

    # Strategy 4: Simplified query
    if not img_url and len(clean_q.split()) > 2:
        shorter_q = " ".join(clean_q.split()[:2])
        img_url, src = search_commons_image(shorter_q, exclude_urls) if prefer_commons else search_wikipedia_page_image(shorter_q, exclude_urls)
        if not img_url:
            img_url, src = search_openverse_image(shorter_q, exclude_urls)

    if img_url:
        try:
            im = download_image_pil(img_url)
            # Ensure minimum 1080 resolution for HD Shorts
            w, h = im.size
            if w < 1080 and h < 1080:
                scale = max(1080 / w, 1080 / h)
                im = im.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)

            im.save(out_path, "JPEG", quality=92)
            exclude_urls.add(img_url)
            print(f"  ✓ Fetched [{query[:32]}] via {src} ({im.size[0]}x{im.size[1]})")
            return img_url
        except Exception as e:
            print(f"  Error downloading image from {img_url}: {e}")
            # Final fallback to Openverse if Wikimedia download itself returned 429
            ov_url, ov_src = search_openverse_image(clean_q, exclude_urls)
            if ov_url and ov_url != img_url:
                try:
                    im = download_image_pil(ov_url)
                    w, h = im.size
                    if w < 1080 and h < 1080:
                        scale = max(1080 / w, 1080 / h)
                        im = im.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
                    im.save(out_path, "JPEG", quality=92)
                    exclude_urls.add(ov_url)
                    print(f"  ✓ Fetched [{query[:32]}] via {ov_src} ({im.size[0]}x{im.size[1]})")
                    return ov_url
                except Exception as e2:
                    print(f"  Error downloading Openverse fallback {ov_url}: {e2}")

    return None

def fetch_scene_assets(topic: dict) -> dict:
    """
    Fetches topic-specific unique images for every scene in the topic,
    including a secondary B-roll image (<scene_key>_b) for rapid multi-cut pacing.
    Returns a dict mapping scene_key to Path.
    """
    TEMP_SCENES_DIR.mkdir(parents=True, exist_ok=True)
    scene_paths = {}
    used_urls = set()

    scene_queries = topic.get("scene_queries", {})
    topic_id = topic.get("id", "topic")

    # Default character fallback images
    character_portrait = ASSETS_DIR / "character.jpg"
    dr_hoot_pointing = ASSETS_DIR / "scene_dr_hoot_pointing.jpg"
    if not dr_hoot_pointing.exists():
        dr_hoot_pointing = character_portrait
    avatar_face = ASSETS_DIR / "avatar_face.jpg"

    # Always map avatar_face
    scene_paths["avatar_face"] = avatar_face

    for scene_key, query in scene_queries.items():
        time.sleep(0.8)  # Polite pause between queries to avoid Wikimedia 429
        out_file = TEMP_SCENES_DIR / f"{topic_id}_{scene_key}.jpg"

        # Check if query is narrator directly
        if query in ["character", "dr_hoot", "narrator"]:
            scene_paths[scene_key] = character_portrait
            continue
        if query in ["dr_hoot_pointing", "outro", "subscribe"]:
            scene_paths[scene_key] = dr_hoot_pointing
            continue

        # Primary image
        if out_file.exists() and out_file.stat().st_size > 15000:
            scene_paths[scene_key] = out_file
            print(f"  Using cached asset for [{scene_key}]: {out_file.name}")
        else:
            print(f"Fetching unique image for [{scene_key}]: '{query}'...")
            fetched_url = fetch_single_scene_image(query, out_file, exclude_urls=used_urls, prefer_commons=False)
            if fetched_url and out_file.exists():
                scene_paths[scene_key] = out_file
            else:
                print(f"  ⚠️ Could not find image for [{query}], using character fallback.")
                scene_paths[scene_key] = character_portrait

        # Secondary B-roll image (<scene_key>_b) for rapid 2-3s cuts
        sub_key = f"{scene_key}_b"
        out_file_b = TEMP_SCENES_DIR / f"{topic_id}_{sub_key}.jpg"
        if out_file_b.exists() and out_file_b.stat().st_size > 15000:
            scene_paths[sub_key] = out_file_b
        else:
            time.sleep(0.8)
            fetched_b = fetch_single_scene_image(query, out_file_b, exclude_urls=used_urls, prefer_commons=True)
            if fetched_b and out_file_b.exists():
                scene_paths[sub_key] = out_file_b

    # Ensure hook and outro have entries if omitted
    if "hook" not in scene_paths:
        scene_paths["hook"] = character_portrait
    if "outro" not in scene_paths:
        scene_paths["outro"] = dr_hoot_pointing

    return scene_paths

def wipe_temp_scene_assets():
    """Wipes out all temporary scene images after verified upload."""
    if TEMP_SCENES_DIR.exists():
        count = 0
        for f in TEMP_SCENES_DIR.glob("*"):
            if f.is_file():
                try:
                    f.unlink()
                    count += 1
                except Exception as e:
                    print(f"Error deleting {f.name}: {e}")
        print(f"🗑️ Cleaned {count} topic scene image(s) from assets/temp_scenes/")

if __name__ == "__main__":
    test_topic = {
        "id": "year_without_summer",
        "title": "The Year Summer Never Happened ❄️ #shorts",
        "scene_queries": {
            "hook": "Year Without a Summer 1816",
            "scene_1": "Winter Landscape with Skaters",
            "scene_2": "John Martin Le Pandemonium",
            "scene_3": "Mount Tambora 1815 eruption",
            "scene_4": "Krakatoa sunset atmosphere",
            "scene_5": "Mary Shelley Frankenstein",
            "outro": "dr_hoot_pointing"
        }
    }
    paths = fetch_scene_assets(test_topic)
    print("\nResult scene paths:")
    for k, v in paths.items():
        print(f"  {k} -> {v.name}")
