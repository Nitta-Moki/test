"""楽天市場商品検索API（2026年新基盤: openapi.rakuten.co.jp）クライアント。

新基盤では applicationId + accessKey に加えて Referer ヘッダが必須。
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

import requests

from .config import Config

log = logging.getLogger(__name__)


@dataclass
class Item:
    code: str
    name: str
    price: int
    shop: str
    caption: str
    image_url: str
    review_average: float
    review_count: int
    item_url: str
    affiliate_url: str

    @property
    def link(self) -> str:
        return self.affiliate_url or self.item_url


def _first_image(raw) -> str:
    """formatVersion により画像は文字列/辞書どちらでも来るので両対応。"""
    if not raw:
        return ""
    first = raw[0]
    if isinstance(first, dict):
        first = first.get("imageUrl", "")
    # サムネイルのサイズ指定（?_ex=128x128）を大きくする
    return first.split("?")[0] + "?_ex=300x300" if first else ""


def _parse(raw: dict) -> Item:
    return Item(
        code=str(raw.get("itemCode", "")),
        name=str(raw.get("itemName", "")).strip(),
        price=int(raw.get("itemPrice", 0) or 0),
        shop=str(raw.get("shopName", "")),
        caption=str(raw.get("itemCaption", "")),
        image_url=_first_image(raw.get("mediumImageUrls")),
        review_average=float(raw.get("reviewAverage", 0) or 0),
        review_count=int(raw.get("reviewCount", 0) or 0),
        item_url=str(raw.get("itemUrl", "")),
        affiliate_url=str(raw.get("affiliateUrl", "") or ""),
    )


def search_items(cfg: Config, keyword: str, hits: int = 30) -> list[Item]:
    params = {
        "applicationId": cfg.rakuten_app_id,
        "accessKey": cfg.rakuten_access_key,
        "affiliateId": cfg.rakuten_affiliate_id,
        "keyword": keyword,
        "hits": hits,
        "sort": "-reviewCount",
        "minPrice": cfg.min_price,
        "maxPrice": cfg.max_price,
        "imageFlag": 1,
        "availability": 1,
        "format": "json",
        "formatVersion": 2,
    }
    # Referer が無いと 403 になる（サーバー側からは自動付与されない）
    headers = {"Referer": cfg.rakuten_referer, "Origin": cfg.rakuten_referer.rstrip("/")}
    res = requests.get(cfg.rakuten_endpoint, params=params, headers=headers, timeout=20)
    if res.status_code != 200:
        raise RuntimeError(f"楽天API エラー {res.status_code}: {res.text[:300]}")
    data = res.json()
    items = []
    for entry in data.get("Items", []):
        raw = entry.get("Item", entry) if isinstance(entry, dict) else {}
        items.append(_parse(raw))
    log.info("楽天API: キーワード『%s』で %d 件取得", keyword, len(items))
    return items


def filter_candidates(cfg: Config, items: list[Item], posted: set[str]) -> list[Item]:
    result = []
    for it in items:
        if not it.code or it.code in posted or not it.affiliate_url:
            continue
        if it.review_average < cfg.min_review_average or it.review_count < cfg.min_review_count:
            continue
        result.append(it)
    return result
