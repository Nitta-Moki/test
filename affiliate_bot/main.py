"""エントリポイント: 商品検索 → AI選定・執筆 → はてなブログ → X。

実行:  python -m affiliate_bot.main
"""
from __future__ import annotations

import logging
import random
import sys

from . import ai, hatena, rakuten, state, x_post
from .config import load_config

log = logging.getLogger("affiliate_bot")


def run() -> int:
    cfg = load_config()
    posted = state.load_posted(cfg.state_path)

    # 1) 候補を集める（キーワードをランダムに並べ、候補が見つかるまで試す）
    keywords = cfg.keywords[:]
    random.shuffle(keywords)
    candidates: list[rakuten.Item] = []
    for kw in keywords:
        items = rakuten.search_items(cfg, kw)
        candidates = rakuten.filter_candidates(cfg, items, set(posted))
        if candidates:
            break
    if not candidates:
        log.error("条件に合う未紹介の商品が見つかりませんでした（条件の緩和やキーワード追加を検討してください）")
        return 1
    candidates = candidates[:10]

    # 2) AIが1つ選んで紹介文を作る
    article = ai.generate_article(cfg, candidates)
    item = article.item

    if cfg.dry_run:
        log.info("=== DRY RUN（投稿しません）===")
        print(f"\n[記事タイトル] 【PR】{article.title}")
        print(f"[商品] {item.name}\n[価格] {item.price}円 / レビュー {item.review_average}（{item.review_count}件）")
        print(f"[アフィリエイトURL] {item.link}")
        print("\n[ブログ本文HTML]\n" + hatena.build_body_html(article))
        print("\n[ツイート案]\n" + x_post.compose_tweet(article.tweet, "https://example.hatenablog.com/entry/xxxx"))
        return 0

    # 3) はてなブログへ投稿
    blog_url = hatena.post_entry(cfg, article)
    log.info("はてなブログ投稿完了: %s", blog_url)

    # 4) Xへ投稿（失敗してもブログ側の重複を避けるため、先に記録を保存する）
    tweet_url = blog_url if cfg.x_link_target == "blog" else item.link
    tweet_text = x_post.compose_tweet(article.tweet, tweet_url)
    tweet_id = ""
    try:
        tweet_id = x_post.post_tweet(cfg, tweet_text)
        log.info("X投稿完了: tweet_id=%s", tweet_id)
    except Exception:
        log.exception("X投稿に失敗しました（ブログは投稿済み）")
        state.save_posted(cfg.state_path, posted, item.code, item.name, blog_url, "")
        return 2

    state.save_posted(cfg.state_path, posted, item.code, item.name, blog_url, tweet_id)
    return 0


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    try:
        sys.exit(run())
    except Exception:
        log.exception("実行に失敗しました")
        sys.exit(1)


if __name__ == "__main__":
    main()
