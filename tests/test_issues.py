import json
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock

import responses

from app import main
from app.models import Caption, Captions, HistoryEntry, PlatformStatus
from app.store import issues


def _fake_settings():
    return SimpleNamespace(
        github_repository="yusuf-levent/postapp",
        github_token="tok",
        gh_pat="",
    )


@responses.activate
def test_notify_post_published_silent_when_no_platform_failed(monkeypatch):
    monkeypatch.setattr(issues, "settings", _fake_settings)
    smtp = Mock()
    monkeypatch.setattr(issues, "_send_smtp", smtp)

    statuses = {
        "instagram": PlatformStatus(platform="instagram", state="submitted", external_id="1"),
        "tiktok": PlatformStatus(platform="tiktok", state="pending", last_error="429"),
        "x": PlatformStatus(platform="x", state="published", permalink="https://x.com/1"),
        "threads": PlatformStatus(platform="threads", state="published"),
        "linkedin": PlatformStatus(platform="linkedin", state="pending"),
        "facebook": PlatformStatus(platform="facebook", state="published"),
    }

    res = issues.notify_post_published(
        date_label="2026-12-11",
        slot="09:00",
        ptype="news",
        title_tr="Örnek başlık",
        statuses=statuses,
        image_urls=["https://example.com/1.png"],
    )

    assert res is None
    assert len(responses.calls) == 0
    smtp.assert_not_called()


@responses.activate
def test_notify_post_published_alerts_only_when_failed(monkeypatch):
    monkeypatch.setattr(issues, "settings", _fake_settings)
    smtp = Mock()
    monkeypatch.setattr(issues, "_send_smtp", smtp)
    responses.post(
        f"{issues.API}/repos/yusuf-levent/postapp/issues",
        status=201,
        json={"number": 301},
    )

    statuses = {
        "x": PlatformStatus(platform="x", state="published"),
        "threads": PlatformStatus(platform="threads", state="failed", last_error="HTTP 400"),
    }

    num = issues.notify_post_published(
        date_label="2026-12-11",
        slot="12:00",
        ptype="news",
        title_tr="Örnek başlık",
        statuses=statuses,
        image_urls=[],
    )

    assert num == 301
    assert len(responses.calls) == 1
    payload = json.loads(responses.calls[0].request.body)
    assert payload["title"].startswith("❌ Paylaşım Hatası")
    assert payload["assignees"] == ["yusuf-levent"]
    assert "@yusuf-levent" in payload["body"]
    smtp.assert_called_once()


def test_publish_prepared_notifies_only_on_failed_platforms(tmp_path, monkeypatch):
    post_dir = tmp_path / "output" / "2026-12-11" / "01-0900-test"
    post_dir.mkdir(parents=True)
    monkeypatch.setattr(main, "OUTPUT_DIR", tmp_path / "output")
    monkeypatch.setattr(main, "_repo_root", lambda: tmp_path)
    monkeypatch.setattr(main.history_store, "HISTORY_FILE", tmp_path / "history.json")
    monkeypatch.setattr(main, "commit_and_push", Mock(return_value=True))
    monkeypatch.setattr(main, "_channel_map", lambda: {})
    monkeypatch.setattr(main, "_public_urls", lambda *args, **kwargs: [])
    monkeypatch.setattr(main, "_public_video_url", lambda *args: "")

    captions = Captions(**{
        p: Caption(text="Açıklama")
        for p in ("instagram", "tiktok", "x", "threads", "linkedin", "facebook")
    })
    rendered = {"slides": [], "slides_9x16": []}
    entry = HistoryEntry(
        id="2026-12-11-0900",
        date="2026-12-11",
        slot="09:00",
        type="news",
        title_tr="Test Başlık",
    )

    # 1) No platform failed (published + submitted + pending) -> zero error issues, rc == 0
    open_mock = Mock()
    close_mock = Mock()
    monkeypatch.setattr(main, "open_issue", open_mock)
    monkeypatch.setattr(main, "close_resolved_issues", close_mock)
    monkeypatch.setattr(
        main,
        "publish_all",
        lambda *args, **kwargs: {
            "x": PlatformStatus(platform="x", state="published"),
            "instagram": PlatformStatus(platform="instagram", state="submitted"),
            "tiktok": PlatformStatus(platform="tiktok", state="pending"),
        },
    )

    rc = main._publish_prepared(entry, post_dir, captions, rendered, None, dry_run=False, started=0.0)
    assert rc == 0
    open_mock.assert_not_called()
    close_mock.assert_called_once_with("x")

    # 2) One platform failed -> open_issue called only for failed platform, rc == 1
    open_mock.reset_mock()
    close_mock.reset_mock()
    monkeypatch.setattr(
        main,
        "publish_all",
        lambda *args, **kwargs: {
            "x": PlatformStatus(platform="x", state="published"),
            "threads": PlatformStatus(platform="threads", state="failed", last_error="Token expired"),
        },
    )

    rc = main._publish_prepared(entry, post_dir, captions, rendered, None, dry_run=False, started=0.0)
    assert rc == 1
    open_mock.assert_called_once_with("threads", "2026-12-11", "Token expired")
    close_mock.assert_called_once_with("x")


def test_recovery_pass_opens_issue_only_for_newly_failed_platform(tmp_path, monkeypatch):
    now = datetime.now(timezone.utc)
    entry = HistoryEntry(
        id="2026-12-11-0900",
        date="2026-12-11",
        slot="09:00",
        type="news",
        created_at=now.isoformat(),
        status_per_platform=[
            PlatformStatus(platform="instagram", state="submitted", external_id="buf-1"),
            PlatformStatus(platform="tiktok", state="failed", attempts=5, last_error="Old failure"),
        ],
    )
    post_dir = tmp_path / "output" / entry.date / "01-0900-post"
    post_dir.mkdir(parents=True)
    (post_dir / "captions.json").write_text(json.dumps({"captions": {
        "instagram": "text", "tiktok": "text",
    }}))

    monkeypatch.setattr(main.history_store, "HISTORY_FILE", tmp_path / "history.json")
    monkeypatch.setattr(main, "OUTPUT_DIR", tmp_path / "output")
    monkeypatch.setattr(main, "_repo_root", lambda: tmp_path)
    monkeypatch.setattr(main, "_find_post_dir", lambda e: post_dir)
    monkeypatch.setattr(main, "_channel_map", lambda: {"instagram": ("A", "ch-ig")})
    monkeypatch.setattr(main, "commit_and_push", Mock(return_value=True))
    open_mock = Mock()
    close_mock = Mock()
    monkeypatch.setattr(main, "open_issue", open_mock)
    monkeypatch.setattr(main, "close_resolved_issues", close_mock)
    monkeypatch.setattr(
        main,
        "recover_failed",
        lambda *args, **kwargs: {
            "instagram": PlatformStatus(platform="instagram", state="failed", external_id="buf-1", last_error="Buffer rejected"),
            "tiktok": PlatformStatus(platform="tiktok", state="failed", attempts=5, last_error="Old failure"),
        },
    )

    main.history_store.save_history([entry])
    main._recovery_pass(dry_run=False)

    open_mock.assert_called_once_with("instagram", "2026-12-11", "Buffer rejected")
    close_mock.assert_not_called()
