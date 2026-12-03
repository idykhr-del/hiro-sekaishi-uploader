# hiro-sekaishi-uploader

「ヒロ先生の世界史教室」（@otona_sekaishi）に動画をアップロードする個人用ツール。
Google Cloud プロジェクト `ryuto-reels`（表示名 Yukihiro Personal Automation）の OAuth クライアント `hiro-sekaishi-uploader` を使う。

## 初回セットアップ（Mac）

~~~bash
cd hiro-sekaishi-uploader
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
~~~

ダウンロードしたクライアントの JSON を、このフォルダに `client_secret.json` という名前で置く。
（`.gitignore` に入っているので GitHub には上がらない）

## テストアップロード

数秒の動画を用意して:

~~~bash
python upload.py --file test.mp4 --title "アップロードテスト" --privacy private
~~~

1. ブラウザで Google ログインが開く
2. アカウント選択で **ヒロ先生の世界史教室** を選ぶ（idykhr@gmail.com 本体の「gjc」ではない）
3. 「このアプリは Google で確認されていません」と出たら「続行」（テストモードのため）
4. アップロードの許可を出す
5. ターミナルに `完了: https://youtu.be/...` と出れば成功

2回目以降は `token.json` が使われ、ログインは不要。

## 本番の例

~~~bash
python upload.py \
  --file ep01.mp4 \
  --title "【大人の学び直し】ローマ帝国はなぜ滅びたのか" \
  --description-file ep01.txt \
  --tags 世界史,学び直し,ローマ帝国 \
  --thumbnail ep01.jpg \
  --publish-at 2027-01-10T19:00:00+09:00
~~~

## 注意

- API 監査が通るまでは、API で上げた動画は非公開に固定される。
- `client_secret.json` と `token.json` は人に渡さない。アクセスは https://myaccount.google.com/permissions から取り消せる。

## 監査用ページ（GitHub Pages）

`docs/` を GitHub Pages で公開する。

- 説明ページ: `docs/index.html`
- プライバシーポリシー: `docs/privacy.html`
