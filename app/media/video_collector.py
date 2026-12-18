"""Yüksek kaliteli ve konuyla uyumlu gerçek video toplama (AI video üretimi YOK).

İki aşamalı yaklaşım:
1. Aşama 1 (Birebir gerçek görüntü): Haber makalesi + çapraz doğrulama kaynaklarındaki
   gömülü resmi videolar (.mp4/.webm/JSON-LD VideoObject) ve spesifik ürün araması.
2. Aşama 2 (Temsili teknoloji B-roll): Aşama 1 bulunamazsa ve haberin somut bir teknoloji/
   bilim/donanım/uzay görsel karşılığı varsa Pexels/Pixabay/NASA üzerinden HD (≥720p)
   temsili B-roll aranır; videoda şeffafça "Temsili görüntü" rozeti basılır.
   Soyut hukuk/siyaset/şirket skandalı gibi görsel karşılığı olmayan haberlerde zorla
   stok video aranmaz → None döner ve temiz 6'lı slayt paylaşılır.

Kalite ve alaka garantileri:
- Aynı video URL/ID'si tekrar kullanılmaz (dedup).
- Stok adayları indirilmeden önce yasaklı slug + thumbnail Vision ön elemesinden geçer.
- İndirilen video en az 720p HD, ≥23 fps, ≥7.5s ve 3 farklı zaman noktasından (%15, %50, %80)
  Gemini Vision onayı almak zorundadır.
"""
from __future__ import annotations

from datetime import date, timedelta
import json
import logging
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlencode, urljoin

from app.common import http_get
from app.config import OUTPUT_DIR, settings
from app.llm.gemini import GeminiClient
from app.models import Candidate

log = logging.getLogger("tekno-pusula.video_collector")

PEXELS_VIDEOS_URL = "https://api.pexels.com/videos/search"
PIXABAY_VIDEOS_URL = "https://pixabay.com/api/videos/"
NASA_SEARCH_URL = "https://images-api.nasa.gov/search"
NASA_MEDIA_URL = "https://images-assets.nasa.gov/video/{nasa_id}/collection.json"
WIKIMEDIA_API = "https://commons.wikimedia.org/w/api.php"

MAX_VIDEO_BYTES = 50 * 1024 * 1024  # 50 MB üst sınır (1080p klipler için)
MIN_VIDEO_SHORT_SIDE = 720          # Minimum 720p HD (360p/480p bulanık videolar elenir)
MIN_VIDEO_FPS = 23.0                # Akıcı kare hızı eşiği
MIN_VIDEO_DURATION = 7.5            # Saniye
MIN_SHORT_CLIP_DURATION = 4.0       # Kısa HD klip alt sınırı (montaj için)
MIN_MONTAGE_DURATION = 10.0         # Montaj toplam süre alt sınırı
STOCK_DEDUP_DAYS = 60               # Pexels/Pixabay stok video tekrar yasağı (gün)
MAX_DOWNLOAD_ATTEMPTS = 8           # Toplam indirme bütçesi
MAX_THUMB_CHECKS = 14               # Toplam thumbnail Vision ön eleme bütçesi

# Alakasız / yanlış anlamaya yol açan veya soyut klişe stok kelimeleri
BANNED_SLUG_WORDS = {
    "rainforest", "forest", "jungle", "tree", "trees", "nature", "river", "waterfall",
    "animal", "bird", "monkey", "dog", "cat", "horse", "farm", "fruit", "orchard",
    "cooking", "kitchen", "food", "coffee", "cafe", "restaurant",
    "amusement", "park", "statue", "mickey", "castle", "fireworks", "parade",
    "beach", "ocean", "mountain", "sunset", "flower", "garden", "wedding", "dance",
    "party", "fashion", "fitness", "yoga", "couple", "family", "baby", "child",
    "handshake", "meeting", "smiling", "interview", "cartoon", "gaming",
    # Soyut / klişe CGI / neon animasyon yasağı
    "abstract", "visualization", "particles", "particle", "neon",
    "animation", "animated", "plexus", "matrix", "binary", "background",
    "wallpaper", "futuristic", "cyber", "cyberpunk", "glow", "glowing",
    "lines", "waves", "loop", "hologram", "fractal", "geometric", "tunnel",
    "vortex", "sphere", "grid", "hud", "graphic", "graphics", "illustration",
    "render", "cgi", "sci", "scifi", "spacecraft-cgi", "pattern", "texture",
}

BANNED_ARTICLE_VIDEO_PATTERNS = (
    "doubleclick", "googlesyndication", "adservice", "analytics", "tracker",
    "pixel", "sponsor", "promo-ad", "/ads/", "avatar", "favicon", "emoji",
)

SPACE_KEYWORDS = (
    "nasa", "space", "rocket", "satellite", "orbit", "lunar", "moon", "mars",
    "voyager", "starship", "blue origin", "spacex", "telescope", "asteroid",
    "astronaut", "launch", "probe", "uzay", "roket", "uydu",
)


def _is_space_topic(headline: str, entities: list[str]) -> bool:
    haystack = f"{headline} {' '.join(entities)}".lower()
    return any(kw in haystack for kw in SPACE_KEYWORDS)


def _slug_is_banned(slug: str) -> bool:
    tokens = set(re.findall(r"[a-z]+", (slug or "").lower()))
    return bool(tokens & BANNED_SLUG_WORDS)


def collect_video(
    llm: GeminiClient,
    candidate: Candidate | None,
    entities: list[str],
    post_dir: Path,
    *,
    extra_urls: list[str] | None = None,
) -> Path | None:
    """Bounded, HD-only, Vision-verified video collection (article -> strict -> B-roll)."""
    if not candidate:
        return None
    from app.media.video_probe import probe_video

    used = _load_used_video_urls()
    video_dir = post_dir / "video"
    video_dir.mkdir(parents=True, exist_ok=True)
    dest = video_dir / "source_video.mp4"
    attempted_downloads: set[str] = set()
    seen_thumbs: set[str] = set()
    short_clips: list[tuple[Path, dict[str, str], str, float]] = []
    all_entities = list(dict.fromkeys([*(entities or []), *(candidate.entities or [])]))
    space_topic = _is_space_topic(candidate.title, all_entities)

    def _cleanup_short_clips() -> None:
        for clip_path, _, _, _ in short_clips:
            clip_path.unlink(missing_ok=True)
        short_clips.clear()

    def accept(item: dict[str, str], source: str, *, mode: str) -> bool:
        url = item.get("video_url", "")
        if not url or url in used or url in attempted_downloads or len(attempted_downloads) >= MAX_DOWNLOAD_ATTEMPTS:
            return False
        if source != "article" and _slug_is_banned(item.get("slug", "")):
            return False
        # Stok kaynaklarında indirmeden önce ucuz thumbnail ön elemesi
        thumb_url = item.get("thumb_url", "")
        if source != "article" and thumb_url and thumb_url not in seen_thumbs:
            if len(seen_thumbs) >= MAX_THUMB_CHECKS:
                return False
            seen_thumbs.add(thumb_url)
            if not _verify_video_relevance(llm, candidate.title, all_entities, item.get("slug", ""), thumb_url, mode=mode):
                log.info("Video thumbnail elendi (%s/%s): %s", source, mode, item.get("slug", "")[:70])
                return False
        attempted_downloads.add(url)
        candidate_path = video_dir / f"cand_{len(attempted_downloads)}.mp4"
        if not _download_video(url, candidate_path):
            candidate_path.unlink(missing_ok=True)
            return False

        dur = float((probe_video(candidate_path) or {}).get("duration") or 0)
        if source != "article" and MIN_SHORT_CLIP_DURATION <= dur < MIN_VIDEO_DURATION:
            if not _verify_downloaded_video(
                llm, candidate.title, all_entities, candidate_path,
                mode=mode, min_duration=MIN_SHORT_CLIP_DURATION,
            ):
                candidate_path.unlink(missing_ok=True)
                return False
            short_clips.append((candidate_path, item, source, dur))
            if len(short_clips) >= 2 and sum(c[3] for c in short_clips) >= MIN_MONTAGE_DURATION:
                clips_snapshot = list(short_clips)
                ok = _concat_verified_clips([c[0] for c in clips_snapshot], dest)
                _cleanup_short_clips()
                if not ok:
                    return False
                first_item, first_source = clips_snapshot[0][1], clips_snapshot[0][2]
                extra_video_urls = [c[1].get("video_url", "") for c in clips_snapshot[1:] if c[1].get("video_url")]
                meta = _save_video_meta(video_dir, first_item["video_url"], first_source)
                meta.update({key: first_item.get(key, "") for key in ("license", "author", "page_url")})
                meta["illustrative"] = True
                meta["mode"] = mode
                meta["montage_clips"] = len(clips_snapshot)
                meta["extra_video_urls"] = extra_video_urls
                (video_dir / "video_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
                log.info("Video montajı onaylandı (%s/%s, %d klip): %s", first_source, mode, len(clips_snapshot), first_item["video_url"][:90])
                return True
            return False

        if not _verify_downloaded_video(llm, candidate.title, all_entities, candidate_path, mode=mode):
            candidate_path.unlink(missing_ok=True)
            return False
        _cleanup_short_clips()
        candidate_path.replace(dest)
        meta = _save_video_meta(video_dir, url, source)
        meta.update({key: item.get(key, "") for key in ("license", "author", "page_url")})
        meta["illustrative"] = source != "article"
        meta["mode"] = mode
        (video_dir / "video_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        log.info("Video onaylandı (%s/%s): %s", source, mode, url[:90])
        return True

    try:
        # 1) Makale ve çapraz doğrulama kaynaklarındaki gömülü gerçek videolar (MP4/WebM/HLS)
        article_urls = list(dict.fromkeys(u for u in [candidate.url, *(extra_urls or [])] if u))
        for page_url in article_urls[:3]:
            for article_video in _find_article_videos(page_url)[:3]:
                if accept({"video_url": article_video, "slug": candidate.title}, "article", mode="strict"):
                    return dest
                if len(attempted_downloads) >= MAX_DOWNLOAD_ATTEMPTS:
                    return None

        # 2) Aşama 1: Spesifik ürün / araştırma araması (HD kaynaklar önce, Wikimedia en sonda)
        strict_queries = _strict_video_queries(llm, candidate, all_entities)
        strict_providers = [
            ("pexels", _search_pexels_candidates),
            ("pixabay", _search_pixabay_candidates),
        ]
        if space_topic:
            strict_providers.insert(0, ("nasa", _search_nasa_candidates))
        strict_providers.append(("wikimedia", lambda q: _search_wikimedia_video_candidates(q, limit=2)))

        for query in strict_queries[:2]:
            for provider, search in strict_providers:
                for item in search(query)[:2]:
                    if accept(item, provider, mode="strict"):
                        return dest
                    if len(attempted_downloads) >= MAX_DOWNLOAD_ATTEMPTS:
                        return None

        # 3) Aşama 2: Konuya doğrudan uyan yüksek kaliteli temsili teknoloji B-roll
        broll_queries = _broll_video_queries(llm, candidate, all_entities)
        if len(broll_queries) < 2:
            for fq in _fallback_broll_queries(candidate, all_entities):
                if fq.lower() not in {q.lower() for q in broll_queries}:
                    broll_queries.append(fq)
            broll_queries = broll_queries[:3]
        broll_providers = [
            ("pexels", _search_pexels_candidates),
            ("pixabay", _search_pixabay_candidates),
        ]
        if space_topic:
            broll_providers.insert(0, ("nasa", _search_nasa_candidates))

        for query in broll_queries[:3]:
            for provider, search in broll_providers:
                for item in search(query)[:5]:
                    if accept(item, provider, mode="broll"):
                        return dest
                    if len(attempted_downloads) >= MAX_DOWNLOAD_ATTEMPTS:
                        return None

        return None
    finally:
        _cleanup_short_clips()


def _load_used_video_urls(max_age_days: int = STOCK_DEDUP_DAYS) -> set[str]:
    """Daha önceki postlarda kullanılmış video URL'lerini döndürür (stok için 60 gün penceresi)."""
    used: set[str] = set()
    if not OUTPUT_DIR.exists():
        return used
    cutoff = date.today() - timedelta(days=max_age_days) if max_age_days > 0 else None
    for meta_file in OUTPUT_DIR.glob("*/*/video/video_meta.json"):
        try:
            data = json.loads(meta_file.read_text(encoding="utf-8"))
            if cutoff is not None and data.get("source") in ("pexels", "pixabay"):
                try:
                    post_date = date.fromisoformat(meta_file.parents[2].name)
                except ValueError:
                    post_date = None
                if post_date is not None and post_date < cutoff:
                    continue
            urls = [data.get("video_url", "").strip()]
            urls.extend(str(x).strip() for x in (data.get("extra_video_urls") or []))
            for u in urls:
                if not u:
                    continue
                used.add(u)
                m = re.search(r"/video-files/(\d+)/", u)
                if m:
                    used.add(f"pexels_id:{m.group(1)}")
                m = re.search(r"pixabay\.com/.*?_(\d+)", u)
                if m:
                    used.add(f"pixabay_id:{m.group(1)}")
                m = re.search(r"images-assets\.nasa\.gov/video/([^/]+)/", u)
                if m:
                    used.add(f"nasa_id:{m.group(1)}")
        except Exception:
            pass
    backfill = OUTPUT_DIR.parent / "data" / "used_videos.txt"
    if backfill.exists():
        try:
            for line in backfill.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line and not line.startswith("#"):
                    used.add(line)
        except Exception:
            pass
    return used


def _save_video_meta(video_dir: Path, video_url: str, source: str) -> dict:
    meta = {"video_url": video_url, "source": source}
    (video_dir / "video_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return meta


def _search_wikimedia_video_candidates(query: str, *, limit: int = 4) -> list[dict[str, str]]:
    """Wikimedia Commons'tan HD (1080p/720p) videolar arar."""
    params = {
        "action": "query",
        "list": "search",
        "srnamespace": "6",
        "srsearch": f"filetype:video {query}",
        "srlimit": limit,
        "format": "json",
    }
    resp = http_get(
        f"{WIKIMEDIA_API}?{urlencode(params)}",
        headers={"User-Agent": "TeknoPusula/1.0 (github-actions)"},
        retries=1,
        timeout=15,
    )
    if resp is None or resp.status_code != 200:
        return []
    try:
        hits = resp.json().get("query", {}).get("search", []) or []
    except ValueError:
        return []

    out: list[dict[str, str]] = []
    for hit in hits:
        title = hit.get("title") or ""
        if not title.startswith("File:"):
            continue
        iparams = {
            "action": "query",
            "titles": title,
            "prop": "videoinfo",
            "viprop": "derivatives|url|size|mime|extmetadata",
            "format": "json",
        }
        r2 = http_get(
            f"{WIKIMEDIA_API}?{urlencode(iparams)}",
            headers={"User-Agent": "TeknoPusula/1.0 (github-actions)"},
            retries=1,
            timeout=15,
        )
        if r2 is None or r2.status_code != 200:
            continue
        try:
            pages = r2.json().get("query", {}).get("pages", {})
            page = next(iter(pages.values()), {})
            vi = (page.get("videoinfo") or [{}])[0]
        except (ValueError, StopIteration):
            continue

        # Yalnızca 1080p/720p HD transcode veya orijinal dosya (360p/480p alınmaz)
        best_url = ""
        for key in ("1080p.vp9.webm", "1080p.mpeg4.mov", "720p.vp9.webm", "720p.mpeg4.mov"):
            for d in (vi.get("derivatives") or []):
                if d.get("transcodekey") == key:
                    best_url = d.get("src") or ""
                    break
            if best_url:
                break
        if not best_url:
            best_url = vi.get("url") or ""

        em = vi.get("extmetadata") or {}
        license_name = (em.get("LicenseShortName") or {}).get("value", "")
        artist_raw = (em.get("Artist") or {}).get("value", "")
        artist = re.sub(r"<[^>]+>", "", artist_raw).strip()

        thumb_url = ""
        for d in (vi.get("derivatives") or []):
            if "thumb" in (d.get("transcodekey") or "").lower():
                thumb_url = d.get("src") or ""
                break

        if best_url and "video" in (vi.get("mime") or ""):
            out.append({
                "video_url": best_url,
                "thumb_url": thumb_url,
                "slug": title,
                "license": license_name,
                "author": artist,
                "page_url": f"https://commons.wikimedia.org/wiki/{title.replace(' ', '_')}",
            })
    return out


def _find_article_videos(article_url: str) -> list[str]:
    """Haber sayfasındaki gömülü gerçek .mp4/.webm/.m3u8 videolarını bulur.

    og:video, <video>/<source>, JSON-LD VideoObject, custom HTML öznitelikleri
    (ör. or-mp4-video-url, data-video-url) ve gömülü JSON içindeki doğrudan
    video bağlantılarını öncelik sırasıyla döndürür.
    """
    resp = http_get(article_url, retries=1, timeout=15)
    if resp is None or resp.status_code != 200:
        return []
    html = resp.text[:600_000]

    priority_patterns = [
        r'<meta[^>]+property=["\'](?:og:video|og:video:secure_url|og:video:url)["\'][^>]+content=["\']([^"\']+\.(?:mp4|webm)[^"\']*)["\']',
        r'<meta[^>]+content=["\']([^"\']+\.(?:mp4|webm)[^"\']*)["\'][^>]+property=["\'](?:og:video|og:video:secure_url|og:video:url)["\']',
        r'(?:or-mp4-video-url|data-video-url|data-mp4-url|data-video-src|data-src)\s*=\s*["\']([^"\']+\.(?:mp4|webm)[^"\']*)["\']',
        r'<source[^>]+src=["\']([^"\']+\.(?:mp4|webm)[^"\']*)["\']',
        r'<video[^>]+src=["\']([^"\']+\.(?:mp4|webm)[^"\']*)["\']',
        r'"(?:contentUrl|videoUrl|mp4Url|src)"\s*:\s*"(https?:\\/\\/[^"]+\.(?:mp4|webm)[^"]*|https?://[^"]+\.(?:mp4|webm)[^"]*)"',
        r'(https?://[^\s"\'<>\\]+\.(?:mp4|webm)(?:\?[^\s"\'<>\\]*)?)',
        # HLS (.m3u8) akışları MP4/WebM yedeği olarak en sonda denenir
        r'<meta[^>]+property=["\'](?:og:video|og:video:secure_url|og:video:url)["\'][^>]+content=["\']([^"\']+\.m3u8[^"\']*)["\']',
        r'<meta[^>]+content=["\']([^"\']+\.m3u8[^"\']*)["\'][^>]+property=["\'](?:og:video|og:video:secure_url|og:video:url)["\']',
        r'<source[^>]+src=["\']([^"\']+\.m3u8[^"\']*)["\']',
        r'"(?:contentUrl|hlsUrl|videoUrl|src)"\s*:\s*"(https?:\\/\\/[^"]+\.m3u8[^"]*|https?://[^"]+\.m3u8[^"]*)"',
        r'(https?://[^\s"\'<>\\]+\.m3u8(?:\?[^\s"\'<>\\]*)?)',
    ]

    found: list[str] = []
    seen: set[str] = set()
    for pat in priority_patterns:
        for m in re.finditer(pat, html, flags=re.IGNORECASE):
            raw_url = m.group(1).strip().replace("\\/", "/")
            if not raw_url.startswith("http"):
                raw_url = urljoin(article_url, raw_url)
            low = raw_url.lower()
            if any(bad in low for bad in BANNED_ARTICLE_VIDEO_PATTERNS):
                continue
            if raw_url not in seen:
                seen.add(raw_url)
                found.append(raw_url)
    return found


def _find_article_video(article_url: str) -> str | None:
    """Geriye dönük uyumluluk: ilk makale videosunu döndürür."""
    videos = _find_article_videos(article_url)
    return videos[0] if videos else None


def _search_pexels_candidates(query: str, *, per_page: int = 20) -> list[dict[str, str]]:
    """Pexels Videos API'den HD (≥720p, dikey+yatay) aday videoları döndürür."""
    api_key = settings().pexels_api_key
    if not api_key:
        return []
    used = _load_used_video_urls()
    ranked: list[tuple[int, dict[str, str]]] = []
    seen_ids: set[str] = set()

    def _fetch_page(page: int) -> list[dict]:
        params = {
            "query": query,
            "per_page": per_page,
            "page": page,
        }
        resp = http_get(
            f"{PEXELS_VIDEOS_URL}?{urlencode(params)}",
            headers={"Authorization": api_key},
            retries=2,
            timeout=20,
        )
        if resp is None or resp.status_code != 200:
            return []
        try:
            return resp.json().get("videos", []) or []
        except ValueError:
            return []

    def _collect_from(videos: list[dict]) -> None:
        for vid in videos:
            vid_id = str(vid.get("id") or "")
            if not vid_id or vid_id in seen_ids or f"pexels_id:{vid_id}" in used:
                continue
            seen_ids.add(vid_id)
            dur = int(vid.get("duration") or 0)
            if dur < 4 or dur > 90:
                continue
            page_url = str(vid.get("url") or "")
            thumb_url = str(vid.get("image") or "")
            files = vid.get("video_files", []) or []
            hd_files = [
                f for f in files
                if "mp4" in (f.get("file_type") or "").lower()
                and f.get("link")
                and min(int(f.get("width") or 0), int(f.get("height") or 0)) >= MIN_VIDEO_SHORT_SIDE
                and max(int(f.get("width") or 0), int(f.get("height") or 0)) <= 2560
            ]
            if not hd_files or not thumb_url:
                continue
            # 1080p HD en öncelikli, çok ağır 4K yerine ideal 1080p seç
            hd_files.sort(key=lambda f: abs(min(int(f.get("width") or 0), int(f.get("height") or 0)) - 1080))
            chosen = hd_files[0]
            w, h = int(chosen.get("width") or 0), int(chosen.get("height") or 0)
            # Dikey (9:16) ve tek parça (≥8s) kliplere sıralama önceliği ver
            priority = (2 if h > w else 1) * 1000 + (200 if dur >= 8 else 0) + min(w, h)
            ranked.append((priority, {
                "video_url": chosen["link"],
                "thumb_url": thumb_url,
                "slug": page_url,
                "license": "Pexels License",
                "author": str((vid.get("user") or {}).get("name") or ""),
                "page_url": page_url,
            }))

    page1 = _fetch_page(1)
    _collect_from(page1)
    if len(page1) >= per_page and len(ranked) < 3:
        _collect_from(_fetch_page(2))
    ranked.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in ranked]


def _search_pixabay_candidates(query: str, *, per_page: int = 20) -> list[dict[str, str]]:
    """Pixabay Videos API'den HD (≥720p) aday videoları döndürür."""
    api_key = settings().pixabay_api_key
    if not api_key:
        return []
    used = _load_used_video_urls()
    out: list[dict[str, str]] = []
    seen_ids: set[str] = set()

    def _fetch_page(page: int) -> list[dict]:
        params = {
            "key": api_key,
            "q": query,
            "video_type": "all",
            "per_page": per_page,
            "page": page,
        }
        resp = http_get(
            f"{PIXABAY_VIDEOS_URL}?{urlencode(params)}",
            retries=2,
            timeout=20,
        )
        if resp is None or resp.status_code != 200:
            return []
        try:
            return resp.json().get("hits", []) or []
        except ValueError:
            return []

    def _collect_from(hits: list[dict]) -> None:
        for vid in hits:
            vid_id = str(vid.get("id") or "")
            if not vid_id or vid_id in seen_ids or f"pixabay_id:{vid_id}" in used:
                continue
            seen_ids.add(vid_id)
            dur = int(vid.get("duration") or 0)
            if dur < 4 or dur > 90:
                continue
            page_url = str(vid.get("pageURL") or "")
            tags = str(vid.get("tags") or "")
            vids = vid.get("videos") or {}
            thumb = ""
            for size in ("large", "medium", "small"):
                t = (vids.get(size) or {}).get("thumbnail") or ""
                if t:
                    thumb = t
                    break
            mp4_url = ""
            # Yalnızca HD (≥720p) sürümleri al: large → medium
            for size in ("large", "medium"):
                v = vids.get(size) or {}
                link = v.get("url") or ""
                w, h = int(v.get("width") or 0), int(v.get("height") or 0)
                if link and min(w, h) >= MIN_VIDEO_SHORT_SIDE and max(w, h) <= 2560:
                    mp4_url = link
                    break
            if mp4_url and thumb:
                out.append({
                    "video_url": mp4_url,
                    "thumb_url": thumb,
                    "slug": f"{page_url} {tags}".strip(),
                    "license": "Pixabay License",
                    "author": str(vid.get("user") or ""),
                    "page_url": page_url,
                })

    page1 = _fetch_page(1)
    _collect_from(page1)
    if len(page1) >= per_page and len(out) < 3:
        _collect_from(_fetch_page(2))
    return out


def _search_nasa_candidates(query: str, *, per_page: int = 8) -> list[dict[str, str]]:
    """NASA Image/Video Library'den HD aday videoları döndürür."""
    used = _load_used_video_urls()
    params = {
        "q": query,
        "media_type": "video",
        "page_size": per_page,
    }
    resp = http_get(
        f"{NASA_SEARCH_URL}?{urlencode(params)}",
        retries=2,
        timeout=25,
    )
    if resp is None or resp.status_code != 200:
        return []
    try:
        items = resp.json().get("collection", {}).get("items", []) or []
    except ValueError:
        return []

    out: list[dict[str, str]] = []
    for item in items:
        data_list = item.get("data") or []
        if not data_list:
            continue
        d = data_list[0]
        nasa_id = str(d.get("nasa_id") or "")
        title = str(d.get("title") or "")
        if not nasa_id or f"nasa_id:{nasa_id}" in used:
            continue
        thumb_url = ""
        for lnk in (item.get("links") or []):
            if lnk.get("render") == "image" and lnk.get("href"):
                thumb_url = str(lnk["href"])
                break
        media_resp = http_get(NASA_MEDIA_URL.format(nasa_id=nasa_id), retries=1, timeout=15)
        if media_resp is None or media_resp.status_code != 200:
            continue
        try:
            assets = media_resp.json() or []
        except ValueError:
            continue
        # NASA collection.json string listesi (veya dict listesi) dönebilir
        mp4_urls: list[str] = []
        for entry in assets:
            href = entry if isinstance(entry, str) else str((entry or {}).get("href") or "")
            if href.lower().endswith(".mp4") and href.startswith("http"):
                mp4_urls.append(href)
        mp4_url = ""
        for suffix in ("~orig.mp4", "~large.mp4", "~medium.mp4"):
            match = next((u for u in mp4_urls if u.lower().endswith(suffix)), "")
            if match:
                mp4_url = match
                break
        if mp4_url and thumb_url:
            out.append({
                "video_url": mp4_url,
                "thumb_url": thumb_url,
                "slug": title,
                "license": "NASA Public Domain",
                "author": "NASA",
                "page_url": f"https://images.nasa.gov/details/{nasa_id}",
            })
    return out


def _verify_downloaded_video(
    llm: GeminiClient,
    headline: str,
    entities: list[str],
    path: Path,
    *,
    mode: str = "strict",
    min_duration: float = MIN_VIDEO_DURATION,
) -> bool:
    from app.media.video_probe import probe_video

    info = probe_video(path)
    duration = float(info.get("duration") or 0)
    short_side = min(int(info.get("width") or 0), int(info.get("height") or 0))
    fps = float(info.get("fps") or 0)
    if duration < min_duration or short_side < MIN_VIDEO_SHORT_SIDE:
        log.info("Video kalite filtresini geçemedi (süre=%.1fs, min_kenar=%dpx)", duration, short_side)
        return False
    if fps and fps < MIN_VIDEO_FPS:
        log.info("Video FPS filtresini geçemedi (fps=%.1f)", fps)
        return False

    frames = []
    try:
        for index, fraction in enumerate((0.15, 0.5, 0.8)):
            frame = path.parent / f"check-{index}.jpg"
            proc = subprocess.run(
                ["ffmpeg", "-y", "-ss", str(duration * fraction), "-i", str(path),
                 "-frames:v", "1", "-vf", "scale=640:-2", str(frame)],
                capture_output=True, timeout=30,
            )
            if proc.returncode != 0 or not frame.exists():
                return False
            frames.append(frame)

        if mode == "broll":
            prompt = (
                f"Headline: {headline}\nEntities: {', '.join(entities)}\n"
                "These are three frames from ONE candidate illustrative B-roll video for a Turkish tech news Reel "
                "(clearly labeled 'Temsili görüntü'). Inspect ALL three frames.\n"
                "APPROVE (YES) IF all three frames are REAL-WORLD CAMERA FOOTAGE (physically filmed, NOT CGI) "
                "of sharp, clear technology, computing, coding/developer screens, smartphones, servers/data centers, "
                "microchips/hardware, robotics, laboratories, or space scenes that thematically fit this tech news category.\n"
                "STRICT REJECT (NO) IF ANY frame shows:\n"
                "- Abstract animations, glowing dots/lines/particles, data visualizations, 3D CGI/neon graphics, "
                "matrix/binary/cyberpunk/hologram loops, futuristic HUD overlays\n"
                "- Unrelated nature/scenery/animals/food/beach, generic smiling people, office meetings, handshakes\n"
                "- Video games/cartoons, wrong brand logo or wrong product, text/watermarks, blurry/dark footage.\n"
                "Respond with ONE word only: YES or NO."
            )
        else:
            prompt = (
                f"Headline: {headline}\nEntities: {', '.join(entities)}\n"
                "These are three frames from ONE candidate news video. Inspect ALL frames. "
                "Is this real, sharp, clear footage directly relevant to the specific subject? "
                "Reject unrelated scenery, generic offices, games, abstract animations, wrong products/brands, "
                "static screenshots, watermarks across the subject, or blurry/illegible footage. "
                "A real screen recording demonstrating the named software is acceptable. Do not infer unseen details. "
                "Respond with one word: YES or NO."
            )
        answer = llm.analyze_images(prompt, [str(p) for p in frames], label=f"video-frames-{mode}")
        return answer.strip().upper().startswith(("YES", "EVET"))
    except Exception as exc:
        log.warning("Gerçek video kareleri doğrulanamadı: %s", type(exc).__name__)
        return False
    finally:
        for frame in frames:
            frame.unlink(missing_ok=True)


def _strict_video_queries(llm: GeminiClient, candidate: Candidate, entities: list[str]) -> list[str]:
    """Haberdeki somut ürün/araştırma için en fazla 2 spesifik İngilizce arama terimi üretir."""
    prompt = (
        f"News headline: {candidate.title}\n"
        f"Entities: {', '.join(entities or candidate.entities or [])}\n\n"
        "Task: Output at most 2 specific English video search queries for the exact product, hardware, or research. "
        "NEVER use ambiguous brand names alone like 'Amazon' (returns jungle), 'Disney' (returns theme park), "
        "or 'Apple' (returns fruit). If no exact product footage exists in public archives, return an empty list."
    )
    try:
        from app.models import SearchQueries
        result = llm.generate_structured(
            prompt + "\nReturn {queries: []} if none, otherwise at most 2 short queries.",
            SearchQueries, label="video-strict-query",
        )
        return [q.strip() for q in result.queries if 3 < len(q.strip()) < 55 and q.upper() != "NONE"][:2]
    except Exception:
        return []


def _broll_video_queries(llm: GeminiClient, candidate: Candidate, entities: list[str]) -> list[str]:
    """Gerçek dünyada filme alınabilecek fiziksel teknoloji B-roll sorguları üretir."""
    prompt = (
        f"News headline: {candidate.title}\n"
        f"Summary: {(candidate.summary or '')[:400]}\n"
        f"Entities: {', '.join(entities or candidate.entities or [])}\n\n"
        "Task: Produce 2 to 3 concrete, PHYSICAL real-world camera footage search queries (2-4 words each) "
        "for Pexels/Pixabay that visually represent this technology/science story.\n"
        "Good examples:\n"
        "- AI models / agents / cloud / LLM -> 'data center server rack', 'developer coding laptop screen'\n"
        "- Software / apps / OS / mobile -> 'programmer typing laptop code', 'smartphone screen close up'\n"
        "- Cybersecurity / breach / privacy -> 'server room cables lights', 'computer code monitor dark'\n"
        "- Chips / GPU / hardware -> 'microchip processor close up', 'circuit board soldering macro'\n"
        "- Robotics / autonomous / drones -> 'robotic arm laboratory', 'industrial robot factory'\n"
        "- Space / rocket / satellite -> 'rocket launch pad', 'satellite earth orbit'\n"
        "- Biotech / medical / science -> 'science laboratory microscope', 'researcher laboratory equipment'\n"
        "Return EMPTY list {queries: []} ONLY IF the story is pure politics, court gossip, or stock-price finance with no tech angle.\n"
        "NEVER use brand names and NEVER output words like 'abstract', 'visualization', 'futuristic', 'neon', "
        "'digital', 'network', 'animation', 'cyber', 'office', or 'people'."
    )
    try:
        from app.models import SearchQueries
        result = llm.generate_structured(
            prompt + "\nReturn {queries: [...]}.",
            SearchQueries, label="video-broll-query",
        )
        cleaned = []
        for q in result.queries:
            qs = q.strip()
            if 3 < len(qs) < 45 and qs.upper() != "NONE" and not _slug_is_banned(qs):
                cleaned.append(qs)
        return cleaned[:3]
    except Exception:
        return []


def _fallback_broll_queries(candidate: Candidate, entities: list[str]) -> list[str]:
    """Konu ve anahtar kelimelere göre deterministik gerçek kamera B-roll yedek sorguları."""
    haystack = f"{candidate.title} {candidate.summary or ''} {' '.join(entities)}".lower()
    topic = (candidate.topic or "").lower()

    if topic == "space" or _is_space_topic(candidate.title, entities):
        return ["rocket launch pad", "satellite earth orbit"]
    if topic == "chips" or any(k in haystack for k in ("chip", "gpu", "semiconductor", "wafer", "silicon", "nvidia", "intel", "amd", "tsmc", "processor")):
        return ["microchip processor close up", "circuit board soldering macro"]
    if topic == "robotics" or any(k in haystack for k in ("robot", "humanoid", "autonomous", "drone", "lidar", "self-driving")):
        return ["robotic arm laboratory", "industrial robot factory"]
    if topic == "security" or any(k in haystack for k in ("cyber", "hack", "breach", "vulnerability", "malware", "encryption", "privacy", "security", "fbi")):
        return ["server room cables lights", "computer code monitor dark"]
    if topic == "ai" or any(k in haystack for k in ("ai", "llm", "agent", "model", "openai", "anthropic", "gemini", "claude", "meta", "apple", "google", "microsoft")):
        return ["data center server rack", "developer coding laptop screen"]
    if topic == "software" or any(k in haystack for k in ("software", "app", "macos", "ios", "android", "browser", "cloud", "api", "developer")):
        return ["programmer typing laptop code", "smartphone screen close up"]
    if topic == "science" or any(k in haystack for k in ("biotech", "medical", "fda", "cancer", "quantum", "lab", "battery", "energy", "climate")):
        return ["science laboratory microscope", "researcher laboratory equipment"]
    return ["developer typing laptop screen", "server room hardware rack"]


def _verify_video_relevance(
    llm: GeminiClient,
    headline: str,
    entities: list[str],
    slug: str,
    thumb_url: str,
    *,
    mode: str = "strict",
) -> bool:
    """İndirmeden önce ucuz thumbnail + slug ön elemesi (Gemini Vision)."""
    import os
    import tempfile

    from app.common import http_get as _http_get

    tmp_path = None
    if thumb_url:
        try:
            resp = _http_get(thumb_url, retries=1, timeout=15)
            if resp is not None and resp.status_code == 200 and len(resp.content) > 4000:
                with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                    tmp.write(resp.content)
                    tmp_path = tmp.name
        except Exception:
            tmp_path = None

    if mode == "broll":
        prompt = (
            f"News headline: {headline}\n"
            f"Entities: {', '.join(entities)}\n"
            f"Video metadata: {slug}\n\n"
            "TASK: Look at this video thumbnail for an illustrative B-roll clip (labeled 'Temsili görüntü'). "
            "Is it REAL-WORLD CAMERA FOOTAGE (NOT CGI, NOT abstract animation) of real technology, computing, "
            "coding/screens, smartphones, servers/data centers, chips/hardware, robotics, laboratories, or space "
            "that thematically fits this tech news story?\n"
            "Answer NO if it shows: abstract glowing lines/dots/particles/data visualizations/neon CGI/matrix graphics, "
            "nature/forest/animals/food/beach, smiling people/office meetings/handshakes, cartoons/games, watermarks, "
            "blurry footage, wrong brand logos, or anything off-topic.\n"
            "Answer ONE word ONLY: YES or NO."
        )
    else:
        prompt = (
            f"News headline: {headline}\n"
            f"Entities: {', '.join(entities)}\n"
            f"Video description (URL slug): {slug}\n\n"
            "TASK: Look at the provided video thumbnail image. Does it show a real technology/physical "
            "device/product that DIRECTLY relates to the news headline above?\n"
            "REJECT rules (answer NO):\n"
            "- Nature, forest, trees, rivers, animals, amusement park, statue, food, dance, beach etc. -> NO\n"
            "- Random/unrelated stock footage that doesn't match the headline -> NO\n"
            "- Abstract graphics, generic office scenes, or people talking -> NO\n"
            "Answer with ONE word ONLY: YES or NO."
        )
    try:
        if tmp_path:
            ans = llm.analyze_images(prompt, [tmp_path], label=f"video-thumb-{mode}").strip().upper()
        else:
            ans = llm.generate_text(prompt, label=f"video-text-{mode}").strip().upper()
        return ans.startswith("YES") or ans.startswith("EVET")
    except Exception:
        return False
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


def _concat_verified_clips(clip_paths: list[Path], dest: Path) -> bool:
    """Doğrulanmış 2-3 kısa gerçek HD klibi 1080x1920 30fps tek kaynak videoda birleştirir."""
    if len(clip_paths) < 2 or not shutil.which("ffmpeg"):
        return False
    from app.media.video_probe import probe_video

    inputs: list[str] = []
    filters: list[str] = []
    for idx, clip in enumerate(clip_paths):
        info = probe_video(clip)
        w, h = int(info.get("width") or 0), int(info.get("height") or 0)
        inputs += ["-t", "7.5", "-i", str(clip.resolve())]
        if h > w > 0:
            filters.append(
                f"[{idx}:v]scale=1080:1920:force_original_aspect_ratio=increase,"
                f"crop=1080:1920,setsar=1,fps=30[v{idx}]"
            )
        else:
            filters.append(f"[{idx}:v]split=2[bgsrc{idx}][fgsrc{idx}]")
            filters.append(
                f"[bgsrc{idx}]scale=1080:1920:force_original_aspect_ratio=increase,"
                f"crop=1080:1920,boxblur=20:2,eq=brightness=-0.4[bg{idx}]"
            )
            filters.append(
                f"[fgsrc{idx}]scale=1320:1180:force_original_aspect_ratio=decrease,"
                f"crop=w='min(iw,1080)':h=ih[fg{idx}]"
            )
            filters.append(
                f"[bg{idx}][fg{idx}]overlay=x=(W-w)/2:y=150+(1180-h)/2,setsar=1,fps=30[v{idx}]"
            )

    concat_inputs = "".join(f"[v{idx}]" for idx in range(len(clip_paths)))
    filters.append(f"{concat_inputs}concat=n={len(clip_paths)}:v=1:a=0[outv]")

    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-filter_complex_threads", "2",
        *inputs,
        "-filter_complex", ";".join(filters),
        "-map", "[outv]",
        "-c:v", "libx264", "-threads", "2", "-preset", "fast", "-crf", "19",
        "-pix_fmt", "yuv420p", "-r", "30", "-movflags", "+faststart",
        str(dest.resolve()),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except Exception:
        dest.unlink(missing_ok=True)
        return False
    if proc.returncode != 0 or not dest.exists():
        dest.unlink(missing_ok=True)
        return False
    merged = probe_video(dest)
    if (merged.get("width"), merged.get("height")) != (1080, 1920) or float(merged.get("duration") or 0) < MIN_VIDEO_DURATION:
        dest.unlink(missing_ok=True)
        return False
    return True


def _download_video(url: str, dest: Path) -> bool:
    """Video dosyasını (doğrudan MP4/WebM veya HLS .m3u8) indirir ve boyutunu doğrular."""
    if ".m3u8" in url.split("?", 1)[0].lower():
        if not shutil.which("ffmpeg"):
            return False
        dest.parent.mkdir(parents=True, exist_ok=True)
        cmd = [
            "ffmpeg", "-y", "-i", url, "-t", "25",
            "-c:v", "libx264", "-preset", "fast", "-crf", "20",
            "-c:a", "aac", "-movflags", "+faststart", str(dest),
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, timeout=45)
        except Exception:
            dest.unlink(missing_ok=True)
            return False
        if proc.returncode != 0 or not dest.exists():
            dest.unlink(missing_ok=True)
            return False
        size = dest.stat().st_size
        if size < 80_000 or size > MAX_VIDEO_BYTES:
            dest.unlink(missing_ok=True)
            return False
        return True

    resp = http_get(url, retries=2, timeout=40)
    if resp is None or resp.status_code != 200:
        return False
    content = resp.content
    if not content or len(content) < 80_000 or len(content) > MAX_VIDEO_BYTES:
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(content)
    return True
