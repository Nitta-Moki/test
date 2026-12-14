"""投稿済み商品の記録（同じ商品を二重に紹介しないため）。"""
from __future__ import annotations

import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

JST = timezone(timedelta(hours=9))


def load_posted(path: Path) -> dict:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def save_posted(path: Path, posted: dict, code: str, name: str, blog_url: str, tweet_id: str) -> None:
    posted[code] = {
        "name": name,
        "blog_url": blog_url,
        "tweet_id": tweet_id,
        "posted_at": datetime.now(JST).isoformat(timespec="seconds"),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(posted, ensure_ascii=False, indent=2), encoding="utf-8")
