"""環境変数から設定を読み込む。"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _load_dotenv(path: Path) -> None:
    """依存を増やさないための簡易 .env 読み込み（既存の環境変数を優先）。"""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _need(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"環境変数 {name} が設定されていません")
    return value


@dataclass
class Config:
    dry_run: bool
    # 楽天
    rakuten_app_id: str
    rakuten_access_key: str
    rakuten_affiliate_id: str
    rakuten_referer: str
    rakuten_endpoint: str
    keywords: list[str]
    min_review_average: float
    min_review_count: int
    min_price: int
    max_price: int
    # OpenAI
    openai_api_key: str
    openai_model: str
    # はてな
    hatena_id: str
    hatena_blog_id: str
    hatena_api_key: str
    hatena_category: str
    # X
    x_api_key: str
    x_api_secret: str
    x_access_token: str
    x_access_token_secret: str
    x_link_target: str
    state_path: Path = field(default_factory=lambda: Path("state/posted.json"))


def load_config(require_secrets: bool = True) -> Config:
    _load_dotenv(Path(".env"))
    dry_run = _bool("DRY_RUN", True)

    def get(name: str, default: str = "") -> str:
        return os.getenv(name, default).strip()

    # DRY_RUN でも楽天とOpenAIは実際に呼ぶので必須。投稿系は本番時のみ必須。
    if require_secrets:
        for name in ("RAKUTEN_APPLICATION_ID", "RAKUTEN_ACCESS_KEY", "RAKUTEN_AFFILIATE_ID", "OPENAI_API_KEY"):
            _need(name)
        if not dry_run:
            for name in (
                "HATENA_ID", "HATENA_BLOG_ID", "HATENA_API_KEY",
                "X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_TOKEN_SECRET",
            ):
                _need(name)

    keywords = [k.strip() for k in get("SEARCH_KEYWORDS", "人気 おすすめ").split(",") if k.strip()]
    return Config(
        dry_run=dry_run,
        rakuten_app_id=get("RAKUTEN_APPLICATION_ID"),
        rakuten_access_key=get("RAKUTEN_ACCESS_KEY"),
        rakuten_affiliate_id=get("RAKUTEN_AFFILIATE_ID"),
        rakuten_referer=get("RAKUTEN_REFERER", "https://example.com/"),
        rakuten_endpoint=get(
            "RAKUTEN_ENDPOINT",
            "https://openapi.rakuten.co.jp/ichibams/api/IchibaItem/Search/20220601",
        ),
        keywords=keywords,
        min_review_average=float(get("MIN_REVIEW_AVERAGE", "4.2")),
        min_review_count=int(get("MIN_REVIEW_COUNT", "30")),
        min_price=int(get("MIN_PRICE", "1000")),
        max_price=int(get("MAX_PRICE", "30000")),
        openai_api_key=get("OPENAI_API_KEY"),
        openai_model=get("OPENAI_MODEL", "gpt-5-mini"),
        hatena_id=get("HATENA_ID"),
        hatena_blog_id=get("HATENA_BLOG_ID"),
        hatena_api_key=get("HATENA_API_KEY"),
        hatena_category=get("HATENA_CATEGORY", "おすすめ商品"),
        x_api_key=get("X_API_KEY"),
        x_api_secret=get("X_API_SECRET"),
        x_access_token=get("X_ACCESS_TOKEN"),
        x_access_token_secret=get("X_ACCESS_TOKEN_SECRET"),
        x_link_target=get("X_LINK_TARGET", "blog"),
    )
