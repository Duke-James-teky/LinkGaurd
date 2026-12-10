"""Learning paths and curated lesson videos."""
from __future__ import annotations

import re


def test_learning_paths_cover_every_lesson(user_client):
    response = user_client.get("/api/v1/education/paths")
    assert response.status_code == 200, response.text
    paths = response.json()
    assert len(paths) >= 7
    total_lessons = 0
    for path in paths:
        assert path["title"]
        assert path["level"] in ("beginner", "intermediate", "advanced")
        assert path["lesson_count"] >= 1
        assert len(path["lessons"]) == path["lesson_count"]
        assert path["percent"] == 0
        assert path["next_lesson"] is not None
        total_lessons += path["lesson_count"]
    assert total_lessons >= 20


def test_lesson_detail_includes_embedded_video(user_client):
    response = user_client.get("/api/v1/education/articles/phishing")
    assert response.status_code == 200, response.text
    article = response.json()
    assert article["has_video"] is True
    assert article["videos"], "the phishing lesson should carry a curated video"
    video = article["videos"][0]
    assert re.fullmatch(r"[A-Za-z0-9_-]{11}", video["youtube_id"])
    assert video["title"] and video["channel"] and video["description"]
    assert video["watch_url"] == f"https://www.youtube.com/watch?v={video['youtube_id']}"
    assert video["embed_url"].startswith("https://www.youtube-nocookie.com/embed/")


def test_video_records_are_curated_and_unique():
    from app.db.seed_videos import VIDEOS

    assert len(VIDEOS) >= 8
    seen: set[str] = set()
    for video in VIDEOS:
        assert re.fullmatch(r"[A-Za-z0-9_-]{11}", video["youtube_id"])
        assert video["youtube_id"] not in seen
        seen.add(video["youtube_id"])
        assert video["title"] and video["channel"] and video["description"]
        assert video["article_slug"]


def test_marking_a_lesson_updates_path_progress(user_client):
    before = user_client.get("/api/v1/education/paths").json()
    path = next(item for item in before if item["slug"] == "phishing-and-scams")
    next_slug = path["next_lesson"]["slug"]

    marked = user_client.post(f"/api/v1/education/articles/{next_slug}/read")
    assert marked.status_code == 200

    after = user_client.get("/api/v1/education/paths").json()
    updated = next(item for item in after if item["slug"] == "phishing-and-scams")
    assert updated["completed_count"] == path["completed_count"] + 1
    assert updated["percent"] > path["percent"]
