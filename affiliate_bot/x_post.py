"""X (Twitter) API v2 への投稿（OAuth 1.0a ユーザーコンテキスト）。"""
from __future__ import annotations

import logging

from requests_oauthlib import OAuth1Session

from .config import Config

log = logging.getLogger(__name__)

X_ENDPOINT = "https://api.x.com/2/tweets"
URL_WEIGHT = 23  # XはどんなURLも23文字として数える
MAX_WEIGHT = 280


def weighted_len(text: str) -> int:
    """Xの文字数カウント（半角=1、全角など=2）の簡易版。"""
    total = 0
    for ch in text:
        o = ord(ch)
        total += 1 if o <= 0x10FF or 0x2000 <= o <= 0x200D or 0x2010 <= o <= 0x201F else 2
    return total


def compose_tweet(body: str, url: str) -> str:
    """【PR】表記 + 本文 + URL を280ウェイト以内に収める。"""
    head = "【PR】"
    tail = f"\n{url}\n#PR"
    fixed = weighted_len(head) + URL_WEIGHT + weighted_len("\n\n#PR")
    budget = MAX_WEIGHT - fixed
    text = body.strip().replace("\n", " ")
    while weighted_len(text) > budget:
        text = text[:-1]
    if text != body.strip().replace("\n", " "):
        text = text.rstrip("、。 ") + "…"
        while weighted_len(text) > budget:
            text = text[:-2] + "…"
    return f"{head}{text}{tail}"


def post_tweet(cfg: Config, text: str) -> str:
    session = OAuth1Session(
        cfg.x_api_key,
        client_secret=cfg.x_api_secret,
        resource_owner_key=cfg.x_access_token,
        resource_owner_secret=cfg.x_access_token_secret,
    )
    res = session.post(X_ENDPOINT, json={"text": text}, timeout=30)
    if res.status_code not in (200, 201):
        raise RuntimeError(f"X投稿エラー {res.status_code}: {res.text[:300]}")
    return str(res.json()["data"]["id"])
