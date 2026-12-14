"""OpenAI による商品選定と紹介文の生成。"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass

from openai import OpenAI

from .config import Config
from .rakuten import Item

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """あなたは日本のECに詳しいアフィリエイトブログの編集者です。
与えられた商品候補の中から、一般の読者にとって最も紹介する価値が高い商品を1つ選び、紹介文を作ります。

厳守ルール:
- 事実は「商品データ」に書かれている内容だけを使う。サイズ・性能・素材・効果などを推測や創作で足さない。
- 「最安」「No.1」「絶対」「必ず治る」など、根拠のない断定や誇大表現、医薬的な効能の主張は使わない。
- 自分が使ったことがあるような体験談は書かない（実際には使っていないため）。
- レビュー評価・件数は商品データの数値をそのまま使ってよい。
- 日本語で、読みやすく自然な文章にする。
- 出力は必ず指定のJSONのみ。"""

USER_TEMPLATE = """次の商品候補から1つ選んでください。

# 商品候補
{candidates}

# 出力JSON形式
{{
  "index": 選んだ商品の番号(整数),
  "reason": "その商品を選んだ理由（内部メモ。1文）",
  "title": "ブログ記事タイトル。32文字以内。商品名をそのまま長く並べず、読者の悩みや用途が伝わる形に",
  "lead": "導入文。2〜3文。読者の悩みや場面から入る",
  "points": ["商品データに基づく特徴・おすすめポイント。3〜4個。各60文字以内"],
  "recommended_for": "こんな人におすすめ。1〜2文",
  "caution": "購入前に確認したい点。1文。データから分からないことは『サイズや仕様は商品ページでご確認ください』のように書く",
  "tweet": "X投稿用の紹介文。リンクとハッシュタグは含めない。全角で70文字以内。絵文字は多くても1つ"
}}"""


@dataclass
class Article:
    item: Item
    title: str
    lead: str
    points: list[str]
    recommended_for: str
    caution: str
    tweet: str
    reason: str


def _describe(items: list[Item]) -> str:
    blocks = []
    for i, it in enumerate(items):
        caption = " ".join(it.caption.split())[:300]
        blocks.append(
            f"[{i}] 商品名: {it.name[:100]}\n"
            f"    価格: {it.price}円 / ショップ: {it.shop}\n"
            f"    レビュー: {it.review_average}点（{it.review_count}件）\n"
            f"    説明: {caption}"
        )
    return "\n".join(blocks)


def generate_article(cfg: Config, candidates: list[Item]) -> Article:
    client = OpenAI(api_key=cfg.openai_api_key)
    resp = client.chat.completions.create(
        model=cfg.openai_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_TEMPLATE.format(candidates=_describe(candidates))},
        ],
        response_format={"type": "json_object"},
    )
    data = json.loads(resp.choices[0].message.content)
    idx = int(data["index"])
    if not 0 <= idx < len(candidates):
        raise ValueError(f"AIが範囲外の番号を返しました: {idx}")
    log.info("AIが選定: [%d] %s（理由: %s）", idx, candidates[idx].name[:40], data.get("reason", ""))
    return Article(
        item=candidates[idx],
        title=str(data["title"]).strip(),
        lead=str(data["lead"]).strip(),
        points=[str(p).strip() for p in data["points"]][:4],
        recommended_for=str(data["recommended_for"]).strip(),
        caution=str(data["caution"]).strip(),
        tweet=str(data["tweet"]).strip(),
        reason=str(data.get("reason", "")),
    )
