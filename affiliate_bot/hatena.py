"""はてなブログ AtomPub 投稿。"""
from __future__ import annotations

import html
import logging
import xml.etree.ElementTree as ET

import requests

from .ai import Article
from .config import Config

log = logging.getLogger(__name__)

ATOM_NS = "http://www.w3.org/2005/Atom"


def build_body_html(article: Article) -> str:
    it = article.item
    e = html.escape
    points = "\n".join(f"<li>{e(p)}</li>" for p in article.points)
    image = (
        f'<p><a href="{e(it.link)}" target="_blank" rel="nofollow sponsored noopener">'
        f'<img src="{e(it.image_url)}" alt="{e(it.name[:60])}" /></a></p>'
        if it.image_url
        else ""
    )
    return f"""<p><strong>【PR】この記事には広告（楽天アフィリエイト）が含まれています。</strong></p>
<p>{e(article.lead)}</p>
{image}
<h3>商品情報</h3>
<ul>
<li>商品名: {e(it.name)}</li>
<li>価格: {it.price:,}円（掲載時点。変動する場合があります）</li>
<li>ショップ: {e(it.shop)}</li>
<li>レビュー: {it.review_average:.2f}点（{it.review_count:,}件）</li>
</ul>
<h3>おすすめポイント</h3>
<ul>
{points}
</ul>
<h3>こんな人におすすめ</h3>
<p>{e(article.recommended_for)}</p>
<h3>購入前のチェック</h3>
<p>{e(article.caution)}</p>
<p><a href="{e(it.link)}" target="_blank" rel="nofollow sponsored noopener"><strong>▶ 楽天市場で価格・在庫を見る</strong></a></p>
<p><small>価格・在庫・レビューは記事作成時点の情報です。最新の情報はリンク先でご確認ください。</small></p>"""


def post_entry(cfg: Config, article: Article) -> str:
    """記事を公開して、公開URLを返す。"""
    body = build_body_html(article)
    entry = ET.Element("entry", {"xmlns": ATOM_NS, "xmlns:app": "http://www.w3.org/2007/app"})
    ET.SubElement(entry, "title").text = f"【PR】{article.title}"
    author = ET.SubElement(entry, "author")
    ET.SubElement(author, "name").text = cfg.hatena_id
    content = ET.SubElement(entry, "content", {"type": "text/html"})
    content.text = body
    ET.SubElement(entry, "category", {"term": cfg.hatena_category})
    control = ET.SubElement(entry, "{http://www.w3.org/2007/app}control")
    ET.SubElement(control, "{http://www.w3.org/2007/app}draft").text = "no"

    xml = ET.tostring(entry, encoding="utf-8", xml_declaration=True)
    url = f"https://blog.hatena.ne.jp/{cfg.hatena_id}/{cfg.hatena_blog_id}/atom/entry"
    res = requests.post(
        url,
        data=xml,
        headers={"Content-Type": "application/xml; charset=utf-8"},
        auth=(cfg.hatena_id, cfg.hatena_api_key),
        timeout=30,
    )
    if res.status_code != 201:
        raise RuntimeError(f"はてなブログ投稿エラー {res.status_code}: {res.text[:300]}")

    root = ET.fromstring(res.content)
    for link in root.findall(f"{{{ATOM_NS}}}link"):
        if link.get("rel") == "alternate":
            return link.get("href", "")
    raise RuntimeError("はてなブログの応答から記事URLを取得できませんでした")
