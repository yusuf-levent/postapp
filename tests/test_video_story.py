from app.render.video_renderer import ReelScene, build_storyboard, overlay_html
from app.render.qa import _parse_qa
from app.models import ClaimVerification, Evidence
from app.verify.verifier import validate_evidence


def test_real_card_schema_populates_all_video_scenes():
    deck = {"cover":{"title":"Yeni çip", "subtitle":"Kaynaklı açıklama"}}
    for key in ("context", "details", "impact"):
        deck[key] = {"cards":[{"card_title":key, "card_body":f"Somut bilgi: {key}"}]}
    scenes = build_storyboard(deck)
    assert len(scenes) == 4
    assert [s.body for s in scenes[1:]] == ["Somut bilgi: context", "Somut bilgi: details", "Somut bilgi: impact"]


def test_video_text_is_html_escaped():
    result = overlay_html(ReelScene("TEST", "<script>bad</script>", "a & b"),
                          index=0, total=4, sources=["a"], fonts_dir=None)
    assert "<script>" not in result
    assert "a &amp; b" in result


def test_unparseable_visual_qa_cannot_pass():
    assert _parse_qa("looks fine")[0] == "fail"
    assert _parse_qa('{"issues":[]}')[0] == "fail"


def test_a_quote_from_a_different_url_is_not_evidence():
    item = ClaimVerification(claim="a", verdict="supported", evidence=[Evidence(url="https://wrong.com", quote="exact text")])
    assert validate_evidence([item], [item], {"https://right.com":"exact text"})[0].verdict == "not_found"


def test_same_publisher_aliases_are_not_independent_sources():
    from app.common import source_identity
    assert source_identity("https://blog.google/story") == source_identity("https://deepmind.google/blog/story")
    assert source_identity("https://www.bbc.com/news/1") == source_identity("https://news.bbc.co.uk/2")
    assert source_identity("https://blogs.microsoft.com/1") == source_identity("https://microsoft.com/2")


def test_event_image_is_preferred_to_an_incidental_ceo_portrait(tmp_path, monkeypatch):
    from unittest.mock import Mock
    from app.media import collector
    from app.models import Candidate, ImageCandidate
    event = ImageCandidate(source="ogimage", url="https://example.com/rocket.png")
    monkeypatch.setattr(collector.ogimage, "og_image", lambda *a, **kw: event)
    def accept(llm, image, candidate, directory, width, selected):
        selected.append(image)
        return True
    monkeypatch.setattr(collector, "_accept_and_save", accept)
    portrait, stock = Mock(), Mock()
    monkeypatch.setattr(collector.wikimedia, "person_image", portrait)
    monkeypatch.setattr(collector.pexels, "search_images", stock)
    result = collector.collect_images(Mock(), Candidate(title="SpaceX catches Starship", url="u"), ["Elon Musk"], tmp_path)
    assert result == [event]
    portrait.assert_not_called()
    stock.assert_not_called()


def test_factual_review_uses_source_text_and_visual_review_only_checks_rendering():
    from unittest.mock import Mock
    from app.render.qa import run_qa, TextReview
    llm = Mock()
    llm.generate_structured.return_value = TextReview(verdict="pass")
    llm.analyze_images.return_value = '{"verdict":"pass","issues":[]}'
    assert run_qa(llm, [], verified_claims=["The upper stage was caught; the booster was not."],
                  content_json='{"title":"Upper stage caught"}', captions_json="captions")[0]
    text_prompt = llm.generate_structured.call_args.args[0]
    assert "The upper stage was caught" in text_prompt
    assert '"title":"Upper stage caught"' in text_prompt
    visual_prompt = llm.analyze_images.call_args.args[0]
    assert "The upper stage was caught" not in visual_prompt
    assert "yalnızca teknik görsel" in visual_prompt


def test_nasa_search_parses_string_collection_and_item_links(monkeypatch):
    from unittest.mock import Mock
    from app.media import video_collector

    search_resp = Mock(status_code=200)
    search_resp.json.return_value = {
        "collection": {
            "items": [{
                "data": [{"nasa_id": "NASA-TEST-1", "title": "Rocket Launch HD"}],
                "links": [{"render": "image", "href": "https://images-assets.nasa.gov/video/NASA-TEST-1/thumb.jpg"}],
            }]
        }
    }
    media_resp = Mock(status_code=200)
    media_resp.json.return_value = [
        "https://images-assets.nasa.gov/video/NASA-TEST-1/NASA-TEST-1~small.mp4",
        "https://images-assets.nasa.gov/video/NASA-TEST-1/NASA-TEST-1~orig.mp4",
    ]
    monkeypatch.setattr(video_collector, "_load_used_video_urls", lambda: set())
    monkeypatch.setattr(video_collector, "http_get", Mock(side_effect=[search_resp, media_resp]))
    results = video_collector._search_nasa_candidates("rocket launch")
    assert len(results) == 1
    assert results[0]["video_url"].endswith("~orig.mp4")
    assert results[0]["thumb_url"].endswith("thumb.jpg")


def test_pexels_rejects_low_res_and_accepts_landscape_and_portrait_hd(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock
    from app.media import video_collector

    resp = Mock(status_code=200)
    resp.json.return_value = {
        "videos": [
            {
                "id": 1, "duration": 12, "url": "https://pexels.com/video/low-res-1",
                "image": "https://img/1.jpg", "user": {"name": "A"},
                "video_files": [{"file_type": "video/mp4", "width": 640, "height": 360, "link": "https://v/low.mp4"}],
            },
            {
                "id": 2, "duration": 15, "url": "https://pexels.com/video/microchip-hd-2",
                "image": "https://img/2.jpg", "user": {"name": "B"},
                "video_files": [{"file_type": "video/mp4", "width": 1920, "height": 1080, "link": "https://v/land1080.mp4"}],
            },
            {
                "id": 3, "duration": 15, "url": "https://pexels.com/video/server-portrait-3",
                "image": "https://img/3.jpg", "user": {"name": "C"},
                "video_files": [{"file_type": "video/mp4", "width": 1080, "height": 1920, "link": "https://v/port1080.mp4"}],
            },
        ]
    }
    monkeypatch.setattr(video_collector, "settings", lambda: SimpleNamespace(pexels_api_key="k"))
    monkeypatch.setattr(video_collector, "_load_used_video_urls", lambda: set())
    monkeypatch.setattr(video_collector, "http_get", lambda *a, **kw: resp)
    results = video_collector._search_pexels_candidates("microchip")
    assert [r["video_url"] for r in results] == ["https://v/port1080.mp4", "https://v/land1080.mp4"]


def test_verify_downloaded_video_rejects_low_res_and_low_fps(tmp_path, monkeypatch):
    from unittest.mock import Mock
    from app.media import video_collector, video_probe

    fake = tmp_path / "v.mp4"
    fake.write_bytes(b"0" * 100)
    monkeypatch.setattr(video_probe, "probe_video", lambda p: {"duration": 12.0, "width": 854, "height": 480, "fps": 30.0})
    assert not video_collector._verify_downloaded_video(Mock(), "Chip news", ["NVIDIA"], fake, mode="broll")
    monkeypatch.setattr(video_probe, "probe_video", lambda p: {"duration": 12.0, "width": 1920, "height": 1080, "fps": 12.0})
    assert not video_collector._verify_downloaded_video(Mock(), "Chip news", ["NVIDIA"], fake, mode="broll")


def test_find_article_video_supports_jsonld_and_webm(monkeypatch):
    from unittest.mock import Mock
    from app.media import video_collector

    resp = Mock(status_code=200, text='<html><script>{"@type":"VideoObject","contentUrl":"https://cdn.example.com/demo.webm"}</script></html>')
    monkeypatch.setattr(video_collector, "http_get", lambda *a, **kw: resp)
    assert video_collector._find_article_video("https://example.com/post") == "https://cdn.example.com/demo.webm"


def test_find_article_videos_captures_custom_attr_and_filters_ads(monkeypatch):
    from unittest.mock import Mock
    from app.media import video_collector

    html = (
        '<div or-mp4-video-url="https://storage.googleapis.com/blog/genie-4-demo.mp4"></div>'
        '<a href="https://doubleclick.net/pixel.mp4"></a>'
    )
    monkeypatch.setattr(video_collector, "http_get", lambda *a, **kw: Mock(status_code=200, text=html))
    urls = video_collector._find_article_videos("https://blog.google/genie-4/")
    assert urls == ["https://storage.googleapis.com/blog/genie-4-demo.mp4"]


def test_incompetech_music_filters_modern_tracks_and_skips_used(tmp_path, monkeypatch):
    from unittest.mock import Mock
    from app.media import music

    catalog = [
        {
            "title": "Medieval Polka", "filename": "Medieval Polka.mp3",
            "genre": "22", "feel": "Humorous, Medieval", "instruments": "Accordion, Tuba",
            "bpm": "120", "length": "00:02:00",
        },
        {
            "title": "Already Used Synth", "filename": "Already Used Synth.mp3",
            "genre": "7", "feel": "Grooving, Driving", "instruments": "Synths, Drums, Bass",
            "bpm": "120", "length": "00:03:00",
        },
        {
            "title": "Brain Dance", "filename": "Brain Dance.mp3",
            "genre": "7", "feel": "Grooving, Driving", "instruments": "Synths, Percussion, Bass",
            "bpm": "124", "length": "00:03:35",
        },
    ]
    cat_resp = Mock(status_code=200)
    cat_resp.json.return_value = catalog
    mp3_resp = Mock(status_code=200, content=b"ID3" + b"x" * 50_000)

    monkeypatch.setattr(music, "http_get", Mock(side_effect=[cat_resp, mp3_resp]))
    dest = tmp_path / "music.mp3"
    result = music._find_incompetech_music("driving", {"already used synth"}, dest)
    assert result is not None
    assert result["title"] == "Brain Dance"
    assert result["source"] == "incompetech"
    assert dest.exists()


def test_openverse_music_skips_sfx_and_noncommercial(tmp_path, monkeypatch):
    from unittest.mock import Mock
    from app.media import music

    resp = Mock(status_code=200)
    resp.json.return_value = {
        "results": [
            {"title": "pounding heart beat.wav", "creator": "X", "license": "cc0",
             "duration": 40000, "url": "https://cdn.example/hb.mp3"},
            {"title": "NC Synth Track", "creator": "Y", "license": "by-nc",
             "duration": 40000, "url": "https://cdn.example/nc.mp3"},
            {"title": "Electro Pop Beat", "creator": "Frankum", "license": "cc0",
             "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
             "duration": 35000, "url": "https://cdn.example/electro.mp3"},
        ]
    }
    mp3_resp = Mock(status_code=200, content=b"ID3" + b"y" * 50_000)
    monkeypatch.setattr(music, "http_get", Mock(side_effect=[resp, mp3_resp]))
    dest = tmp_path / "ov.mp3"
    result = music._find_openverse_music("energetic", set(), dest)
    assert result is not None
    assert result["title"] == "Electro Pop Beat"
    assert result["source"] == "openverse"
    assert dest.exists()


def test_banned_slug_words_block_irrelevant_and_abstract_stock():
    from app.media.video_collector import _slug_is_banned

    assert _slug_is_banned("https://pexels.com/video/business-meeting-handshake-123")
    assert _slug_is_banned("https://pexels.com/video/amazon-rainforest-river-456")
    assert _slug_is_banned("https://www.pexels.com/video/abstract-data-visualization-in-motion-36252897/")
    assert not _slug_is_banned("https://pexels.com/video/microchip-silicon-wafer-789")


def test_fallback_broll_queries_cover_tech_topics_without_banned_words():
    from app.media.video_collector import _fallback_broll_queries, _slug_is_banned
    from app.models import Candidate

    for topic, title in [
        ("ai", "OpenAI releases new coding agent"),
        ("software", "macOS adds new developer tools"),
        ("security", "FBI warns of cloud encryption breach"),
        ("chips", "Nvidia unveils next-gen GPU silicon"),
        ("space", "NASA prepares lunar satellite launch"),
    ]:
        queries = _fallback_broll_queries(Candidate(title=title, url="https://example.com", topic=topic), [])
        assert len(queries) >= 2
        assert all(not _slug_is_banned(q) for q in queries)


def test_pexels_fetches_page2_when_page1_exhausted_and_accepts_up_to_90s(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock
    from app.media import video_collector

    page1_videos = [
        {
            "id": i, "duration": 20, "url": f"https://pexels.com/video/used-{i}",
            "image": f"https://img/{i}.jpg", "user": {"name": "A"},
            "video_files": [{"file_type": "video/mp4", "width": 1920, "height": 1080, "link": f"https://v/used-{i}.mp4"}],
        }
        for i in range(1, 21)
    ]
    page2_videos = [
        {
            "id": 99, "duration": 75, "url": "https://pexels.com/video/server-rack-99",
            "image": "https://img/99.jpg", "user": {"name": "B"},
            "video_files": [{"file_type": "video/mp4", "width": 1080, "height": 1920, "link": "https://v/99.mp4"}],
        }
    ]
    resp1 = Mock(status_code=200)
    resp1.json.return_value = {"videos": page1_videos}
    resp2 = Mock(status_code=200)
    resp2.json.return_value = {"videos": page2_videos}

    used = {f"pexels_id:{i}" for i in range(1, 21)}
    monkeypatch.setattr(video_collector, "settings", lambda: SimpleNamespace(pexels_api_key="k"))
    monkeypatch.setattr(video_collector, "_load_used_video_urls", lambda: used)
    http_mock = Mock(side_effect=[resp1, resp2])
    monkeypatch.setattr(video_collector, "http_get", http_mock)

    results = video_collector._search_pexels_candidates("server rack")
    assert http_mock.call_count == 2
    assert [r["video_url"] for r in results] == ["https://v/99.mp4"]


def test_find_article_videos_supports_hls_after_mp4_priority(monkeypatch):
    from unittest.mock import Mock
    from app.media import video_collector

    html = (
        '<video><source src="https://cdn.example.com/stream.m3u8"></video>'
        '<meta property="og:video" content="https://cdn.example.com/hero.mp4">'
    )
    monkeypatch.setattr(video_collector, "http_get", lambda *a, **kw: Mock(status_code=200, text=html))
    urls = video_collector._find_article_videos("https://example.com/story")
    assert urls == ["https://cdn.example.com/hero.mp4", "https://cdn.example.com/stream.m3u8"]


def test_slug_ban_allows_slow_motion_real_footage_while_blocking_abstract():
    from app.media.video_collector import _slug_is_banned

    assert not _slug_is_banned("https://pexels.com/video/slow-motion-microchip-123")
    assert _slug_is_banned("https://www.pexels.com/video/abstract-data-visualization-in-motion-36252897/")


def test_load_used_video_urls_expires_old_stock_and_tracks_montage_clips(tmp_path, monkeypatch):
    import json
    from datetime import date, timedelta
    from app.media import video_collector

    out_dir = tmp_path / "output"
    old_day = (date.today() - timedelta(days=75)).isoformat()
    recent_day = (date.today() - timedelta(days=10)).isoformat()

    old_meta = out_dir / old_day / "01-0900-old" / "video" / "video_meta.json"
    old_meta.parent.mkdir(parents=True)
    old_meta.write_text(json.dumps({
        "source": "pexels",
        "video_url": "https://videos.pexels.com/video-files/111/111-hd.mp4",
    }))

    recent_meta = out_dir / recent_day / "01-0900-new" / "video" / "video_meta.json"
    recent_meta.parent.mkdir(parents=True)
    recent_meta.write_text(json.dumps({
        "source": "pexels",
        "video_url": "https://videos.pexels.com/video-files/222/222-hd.mp4",
        "extra_video_urls": ["https://videos.pexels.com/video-files/333/333-hd.mp4"],
    }))

    monkeypatch.setattr(video_collector, "OUTPUT_DIR", out_dir)
    used = video_collector._load_used_video_urls(max_age_days=60)
    assert "pexels_id:111" not in used
    assert "pexels_id:222" in used
    assert "pexels_id:333" in used


def test_pixabay_fetches_page2_when_exhausted_and_accepts_short_hd_clips(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import Mock
    from app.media import video_collector

    page1_hits = [
        {
            "id": i, "duration": 15, "pageURL": f"https://pixabay.com/videos/used-{i}/",
            "tags": "chip", "user": "A",
            "videos": {"large": {"url": f"https://cdn.pixabay.com/vid_{i}.mp4", "width": 1920, "height": 1080, "thumbnail": f"https://img/{i}.jpg"}},
        }
        for i in range(1, 21)
    ]
    page2_hits = [
        {
            "id": 777, "duration": 5, "pageURL": "https://pixabay.com/videos/microchip-777/",
            "tags": "microchip", "user": "B",
            "videos": {"large": {"url": "https://cdn.pixabay.com/vid_777.mp4", "width": 1920, "height": 1080, "thumbnail": "https://img/777.jpg"}},
        }
    ]
    resp1 = Mock(status_code=200)
    resp1.json.return_value = {"hits": page1_hits}
    resp2 = Mock(status_code=200)
    resp2.json.return_value = {"hits": page2_hits}

    used = {f"pixabay_id:{i}" for i in range(1, 21)}
    monkeypatch.setattr(video_collector, "settings", lambda: SimpleNamespace(pixabay_api_key="k"))
    monkeypatch.setattr(video_collector, "_load_used_video_urls", lambda: used)
    http_mock = Mock(side_effect=[resp1, resp2])
    monkeypatch.setattr(video_collector, "http_get", http_mock)

    results = video_collector._search_pixabay_candidates("microchip")
    assert http_mock.call_count == 2
    assert [r["video_url"] for r in results] == ["https://cdn.pixabay.com/vid_777.mp4"]


def test_collect_video_assembles_montage_from_two_verified_short_hd_clips(tmp_path, monkeypatch):
    import json
    from unittest.mock import Mock
    from app.media import video_collector, video_probe
    from app.models import Candidate

    post_dir = tmp_path / "post"
    post_dir.mkdir()
    cand = Candidate(title="Nvidia unveils new chip", url="https://example.com/news", topic="chips")

    monkeypatch.setattr(video_collector, "_load_used_video_urls", lambda: set())
    monkeypatch.setattr(video_collector, "_find_article_videos", lambda u: [])
    monkeypatch.setattr(video_collector, "_strict_video_queries", lambda *a: [])
    monkeypatch.setattr(video_collector, "_broll_video_queries", lambda *a: ["microchip close up"])
    monkeypatch.setattr(video_collector, "_search_pixabay_candidates", lambda q: [])
    monkeypatch.setattr(video_collector, "_search_pexels_candidates", lambda q: [
        {"video_url": "https://videos.pexels.com/video-files/10/10-hd.mp4", "thumb_url": "https://img/10.jpg", "slug": "microchip-10", "license": "Pexels License", "author": "A", "page_url": "https://pexels.com/10"},
        {"video_url": "https://videos.pexels.com/video-files/20/20-hd.mp4", "thumb_url": "https://img/20.jpg", "slug": "microchip-20", "license": "Pexels License", "author": "B", "page_url": "https://pexels.com/20"},
    ])
    monkeypatch.setattr(video_collector, "_verify_video_relevance", lambda *a, **kw: True)
    monkeypatch.setattr(video_collector, "_download_video", lambda url, p: p.write_bytes(b"mp4") or True)
    monkeypatch.setattr(video_probe, "probe_video", lambda p: {"duration": 5.5, "width": 1080, "height": 1920, "fps": 30.0})
    monkeypatch.setattr(video_collector, "_verify_downloaded_video", lambda *a, **kw: True)

    def fake_concat(clips, dest):
        assert len(clips) == 2
        dest.write_bytes(b"merged-mp4")
        return True

    monkeypatch.setattr(video_collector, "_concat_verified_clips", fake_concat)

    out = video_collector.collect_video(Mock(), cand, ["Nvidia"], post_dir)
    assert out is not None and out.exists()
    meta = json.loads((post_dir / "video" / "video_meta.json").read_text(encoding="utf-8"))
    assert meta["montage_clips"] == 2
    assert meta["video_url"] == "https://videos.pexels.com/video-files/10/10-hd.mp4"
    assert meta["extra_video_urls"] == ["https://videos.pexels.com/video-files/20/20-hd.mp4"]
    assert not list((post_dir / "video").glob("cand_*.mp4"))
