# 楽天アフィリエイト自動運用ボット

楽天市場の商品をAIが選び、紹介文を作って **はてなブログ** と **X** に自動投稿します。

```
楽天商品検索API → 条件フィルタ(レビュー/価格/未紹介) → OpenAIが1品選定＋執筆
   → はてなブログに公開 → XにURL付きで投稿 → state/posted.json に記録
```

## 1. 必要なキー

| 用途 | 取得先 | 環境変数 |
|---|---|---|
| 楽天 | [楽天ウェブサービス](https://webservice.rakuten.co.jp/) でアプリ登録（`applicationId` と `accessKey`）、楽天アフィリエイトで `affiliateId` | `RAKUTEN_APPLICATION_ID` `RAKUTEN_ACCESS_KEY` `RAKUTEN_AFFILIATE_ID` |
| OpenAI | OpenAI Platform | `OPENAI_API_KEY` |
| はてな | ブログ管理 > 設定 > 詳細設定 > AtomPub のAPIキー | `HATENA_ID` `HATENA_BLOG_ID` `HATENA_API_KEY` |
| X | X Developer Portal。アプリ権限を **Read and write** にしてから Access Token を発行 | `X_API_KEY` `X_API_SECRET` `X_ACCESS_TOKEN` `X_ACCESS_TOKEN_SECRET` |

**楽天APIの注意（2026年の新基盤）**: 旧 `app.rakuten.co.jp` は廃止済みです。`openapi.rakuten.co.jp` を使い、
`applicationId` + `accessKey` + **Referer ヘッダ**が必要です。Refererにはアプリ登録時の「WebサイトURL」を `RAKUTEN_REFERER` に設定してください。
エンドポイントのバージョン部分（`/20220601`）は `RAKUTEN_ENDPOINT` で変更できます。公式ドキュメントで最新版を確認してください。

## 2. ローカルで試す（必ず DRY_RUN から）

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env    # 値を埋める（DRY_RUN=true のまま）
python -m affiliate_bot.main
```

DRY_RUN=true では、楽天検索とAI生成だけを実行し、ブログ本文・ツイート案を画面に表示します（投稿はしません）。
内容に問題がなければ `DRY_RUN=false` にすると実際に投稿します。

## 3. GitHub Actions で毎日自動実行

1. このフォルダをGitHubのリポジトリにpush（**privateリポジトリ推奨**）
2. Settings > Secrets and variables > Actions に、上の表のキーを **Secrets** として登録
3. 同じ画面の **Variables** に `RAKUTEN_REFERER`、（任意）`OPENAI_MODEL`、`SEARCH_KEYWORDS` を登録
4. Actions タブ > affiliate-post > Run workflow で手動実行（既定は dry_run=true）
5. 問題なければ `dry_run=false` で1回実行し、以降は `.github/workflows/post.yml` の cron（毎日12:00/20:00 JST）で自動実行

投稿済み商品は `state/posted.json` に保存され、ワークフローが自動コミットします（同じ商品を重複紹介しません）。

## 4. 運用上の注意

- **PR表記は自動で入ります**（記事タイトル先頭・本文冒頭・ツイート）。日本ではステルスマーケティング規制の対象なので、外さないでください。
- 「使ってみた」などの体験談は書かせない設計です。AIには商品データにない事実を書かないよう指示していますが、**最初の数日は公開された記事を目視で確認**してください。
- 楽天アフィリエイトの規約（リンクの表示方法、価格表示の更新頻度など）と、X・はてなブログの自動投稿ルールは、最新のものを各サイトで確認してください。
- X APIは有料枠（従量課金）の場合があります。投稿頻度を増やす前に料金体系を確認してください。
- 投稿頻度が多すぎるとスパム扱いされるリスクがあります。最初は1日1〜2回程度から。

## 5. カスタマイズ

- 取り扱うジャンル: `SEARCH_KEYWORDS`
- 選定の厳しさ: `MIN_REVIEW_AVERAGE` / `MIN_REVIEW_COUNT` / `MIN_PRICE` / `MAX_PRICE`
- 文体・構成: `affiliate_bot/ai.py` のプロンプト、`affiliate_bot/hatena.py` の `build_body_html`
- ツイートのリンク先: `X_LINK_TARGET=blog`（記事へ誘導）/ `affiliate`（楽天へ直リンク）
